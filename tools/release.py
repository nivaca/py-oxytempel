#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
# This file is part of py-oxytempel. See the LICENSE file for details.
"""Publica una versión de py-oxytempel en GitHub (con gh) y en Codeberg (con tea).

    python3 tools/release.py [--notes TEXT | --notes-file FILE] [--no-tests] [--redo]
                             [--only github|codeberg] [--dry-run] [--yes]

La versión es la de pyproject.toml, que debe coincidir con la de oxytempel.py, la del
spec y la de elisp/oxytempel.el.  En orden:

1. comprueba que el repositorio está en main, sin nada pendiente, que las versiones
   coinciden, que están gh, tea, gpg, rpmbuild y rpmsign, y que la clave de firma
   (SIGNING_KEY de packaging/build-rpm.sh) está en gpg;
2. corre las pruebas, en paralelo (tools/test.py);
3. hace en build/release/ el código fuente en .tar.gz y en .zip (git archive de
   HEAD), y el RPM firmado en build/rpm/ (packaging/build-rpm.sh --sign, que comprueba
   la firma con rpmkeys en un --dbpath temporal); el .tar.gz, el .zip y el RPM se
   copian a dist/, en lugar de los de versiones anteriores; las hojas de referencia
   (docs/cheatsheet/*.pdf, que deben estar al día con sus .tex) se copian a
   build/release/, para publicarlas también;
4. firma cada archivo (FILE.asc) y SHA256SUMS, y comprueba cada firma solo con la
   clave pública que se publica, en un GNUPGHOME temporal (tools/sign_release.py);
5. pone en HEAD la etiqueta vVERSION, firmada con la misma clave, y la comprueba
   (git tag --verify) antes de mandarla;
6. manda main y la etiqueta a origin (GitHub) y a codeberg;
7. crea la versión en cada forja, o completa la que haya, con los archivos, sus
   firmas, SHA256SUMS y su firma, y la clave pública.

Al final borra build/release/: las forjas tienen ya lo que había allí.  Antes de
hacer nada muestra las órdenes y pregunta; con --yes no pregunta, con --dry-run
solo las muestra.
"""

import argparse
import json
import re
import shlex
import shutil
import subprocess
import sys
import tomllib
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = "py-oxytempel"
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
TAG = f"v{VERSION}"
TITLE = f"{NAME} {VERSION}"
BRANCH = "main"
# Lo publicado se hace en build/release/; en dist/ quedan solo el .tar.gz, el .zip y el RPM
OUT = "build/release"
TARGZ = f"{OUT}/{NAME}-{VERSION}.tar.gz"
ZIP = f"{OUT}/{NAME}-{VERSION}.zip"
KEPT = ((TARGZ, f"{NAME}-*.tar.gz"), (ZIP, f"{NAME}-*.zip"))
SPEC = f"packaging/{NAME}.spec"
PUBLIC_KEY = f"packaging/RPM-GPG-KEY-{NAME}"
SUMS = f"{OUT}/SHA256SUMS"
# Las hojas de referencia, que se publican aparte; los PDF están en git
CHEATSHEETS = ("docs/cheatsheet/oxytempel-cheatsheet", "docs/cheatsheet/oxytempel-cheatsheet_es")
REMOTES = {"github": "origin", "codeberg": "codeberg"}


def signing_key() -> str:
    """The project's signing key, as packaging/build-rpm.sh pins it."""
    m = re.search(r'SIGNING_KEY="\$\{SIGNING_KEY:-([0-9A-F]{40})\}"',
                  (ROOT / "packaging/build-rpm.sh").read_text(encoding="utf-8"))
    return m.group(1) if m else ""


def versions() -> dict[str, str]:
    """The version written in each place that has one."""
    found = {"pyproject.toml": VERSION}
    for path, pattern in (("oxytempel.py", r'^VERSION = "([^"]+)"'),
                          (SPEC, r"^Version:\s*(\S+)"),
                          ("elisp/oxytempel.el", r"^;; Version: (\S+)")):
        m = re.search(pattern, (ROOT / path).read_text(encoding="utf-8"), re.M)
        found[path] = m.group(1) if m else "(none)"
    return found


def last_commit(*paths: str) -> int:
    """The time of the last commit that changed PATHS (0 if none)."""
    out = subprocess.run(["git", "log", "-1", "--format=%ct", "--", *paths], cwd=ROOT,
                         capture_output=True, text=True).stdout.strip()
    return int(out or 0)


def stale_cheatsheets() -> list[str]:
    """The cheatsheet PDFs committed before their last change in LaTeX."""
    stale = []
    for sheet in CHEATSHEETS:
        # el preámbulo común cuenta para las dos
        source = last_commit(f"{sheet}.tex", "docs/cheatsheet/mypreamble.tex")
        if last_commit(f"{sheet}.pdf") < source:
            stale.append(f"{sheet}.pdf")
    return stale


def rpm_nvr() -> str:
    """NAME-VERSION-RELEASE of the RPM (py-oxytempel-0.1.0-1.fc45)."""
    try:
        return subprocess.run(["rpmspec", "-q", "--srpm", "--qf", "%{name}-%{version}-%{release}", SPEC],
                              cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        sys.exit("release.py: rpmspec cannot read the spec (sudo dnf install rpm-build)")


class Release:
    """The steps, run (or only shown) in order."""

    def __init__(self, args):
        self.args = args
        self.planned: list[tuple[str, list[str]]] = []
        self.forges = [args.only] if args.only else ["github", "codeberg"]
        self.files: list[str] = []

    def read(self, *command, check=True) -> str:
        """The output of COMMAND (which only reads, so it runs even with --dry-run)."""
        out = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
        if check and out.returncode != 0:
            sys.exit(f"release.py: {shlex.join(command)}: {(out.stderr or out.stdout).strip()}")
        return out.stdout.strip() if out.returncode == 0 else ""

    def plan(self, description: str, *command):
        self.planned.append((description, [str(c) for c in command]))

    def run_plan(self):
        print(f"Releasing {TAG}:")
        for description, command in self.planned:
            print(f"\n  # {description}\n  {shlex.join(command)}")
        print()
        if self.args.dry_run:
            return
        if not self.args.yes:
            answer = input("Run these commands? [y/N] ").strip().lower()
            if answer not in ("y", "yes", "s", "sí", "si"):
                sys.exit("Nothing done.")
        for description, command in self.planned:
            print(f"\n==> {description}", flush=True)
            if subprocess.run(command, cwd=ROOT).returncode != 0:
                sys.exit(f"release.py: failed: {shlex.join(command)}\nThe steps before it were done; after "
                         "fixing the cause, run the script again (with --redo if the tag was already moved).")
        print(f"\nReleased {TAG}.")

    # --- comprobaciones

    def check(self):
        tools = ["git", "gpg", "rpmbuild", "rpmsign", "rpmspec"]
        tools += [t for t, f in (("gh", "github"), ("tea", "codeberg")) if f in self.forges]
        for tool in tools:
            if not shutil.which(tool):
                sys.exit(f"release.py: {tool} is not installed")
        # todo se firma, siempre: sin la clave no hay versión
        key = signing_key()
        have = subprocess.run(["gpg", "--batch", "--list-secret-keys", key], capture_output=True).returncode
        if not key or have != 0:
            sys.exit(f"release.py: the signing key {key or '(none pinned)'} is not in this machine's gpg keyring")
        if not (ROOT / PUBLIC_KEY).is_file():
            sys.exit(f"release.py: there is no {PUBLIC_KEY}, the public key published with the release")
        found = versions()
        if len(set(found.values())) != 1:
            sys.exit("release.py: the versions differ: " + ", ".join(f"{p} {v}" for p, v in found.items()))
        # un PDF más viejo que su .tex: falta python3 tools/cheatsheet.py
        stale = stale_cheatsheets()
        if stale:
            sys.exit("release.py: rebuild and commit the cheatsheets (python3 tools/cheatsheet.py): "
                     + ", ".join(stale))
        branch = self.read("git", "rev-parse", "--abbrev-ref", "HEAD")
        if branch != BRANCH:
            sys.exit(f"release.py: on branch {branch}, not {BRANCH}")
        if self.read("git", "status", "--porcelain"):
            message = "there are changes not committed (see git status)"
            if not self.args.dry_run:
                sys.exit(f"release.py: {message}")
            print(f"release.py: (dry run) {message}", file=sys.stderr)

    def repos(self) -> dict[str, str]:
        """{forge: owner/name}, from the push addresses of the remotes."""
        found = {}
        for forge in self.forges:
            url = self.read("git", "remote", "get-url", "--push", REMOTES[forge], check=False)
            m = re.search(r"(github\.com|codeberg\.org)[:/]+([^/]+/[^/]+?)(?:\.git)?/?$", url)
            if not m or ("github" in m[1]) != (forge == "github"):
                sys.exit(f"release.py: the remote {REMOTES[forge]} does not push to {forge} (git remote -v)")
            found[forge] = m[2]
        if "codeberg" in found:
            # un repositorio hecho con «tea repos create» puede tener las versiones apagadas
            api = f"https://codeberg.org/api/v1/repos/{found['codeberg']}"
            try:
                with urllib.request.urlopen(api, timeout=30) as r:
                    has = json.load(r).get("has_releases", True)
            except OSError:
                has = True
            if not has:
                sys.exit(f"release.py: releases are turned off in {found['codeberg']} on Codeberg "
                         "(Settings > Units: Releases)")
        return found

    # --- pasos

    def tests(self):
        if not self.args.no_tests:
            self.plan("Run the tests, in parallel", sys.executable, "tools/test.py")

    def build(self):
        (ROOT / OUT).mkdir(parents=True, exist_ok=True)
        prefix = f"--prefix={NAME}-{VERSION}/"
        self.plan("Make the source as .tar.gz", "git", "archive", "--format=tar.gz", prefix, "--output", TARGZ,
                  "HEAD")
        self.plan("Make the source as .zip", "git", "archive", "--format=zip", prefix, "--output", ZIP, "HEAD")
        self.plan("Make the signed RPM, and check its signature", "packaging/build-rpm.sh", "--sign")
        rpm = f"build/rpm/RPMS/noarch/{rpm_nvr()}.noarch.rpm"
        # en dist/, la última de cada clase (el RPM lo copia build-rpm.sh)
        for path, pattern in KEPT:
            self.plan(f"Keep {Path(path).name} in dist/, in place of older ones", "sh", "-c",
                      f'mkdir -p dist && rm -f dist/{pattern} && cp -p "$0" dist/', path)
        # las hojas, junto a lo demás, para firmarlas allí y no en docs/
        sheets = [f"{OUT}/{Path(s).name}.pdf" for s in CHEATSHEETS]
        self.plan("Copy the cheatsheets to the release", "cp", "-p", *[f"{s}.pdf" for s in CHEATSHEETS], OUT)
        self.files = [TARGZ, ZIP, rpm, *sheets]

    def sign(self):
        signed = list(self.files)
        self.plan("Sign the files, and check each signature with the published key", sys.executable,
                  "tools/sign_release.py", "--key", signing_key(), "--public", PUBLIC_KEY, "--sums", SUMS, *signed)
        self.files = signed + [f"{f}.asc" for f in signed] + [SUMS, f"{SUMS}.asc", PUBLIC_KEY]

    def tag(self):
        head = self.read("git", "rev-parse", "HEAD")
        tagged = self.read("git", "rev-parse", "--verify", "--quiet", f"refs/tags/{TAG}^{{commit}}", check=False)
        if tagged and tagged != head and not self.args.redo:
            sys.exit(f"release.py: {TAG} is already the tag of {tagged[:7]}, not of HEAD ({head[:7]}); "
                     "--redo moves it")
        if tagged != head:
            self.plan("Tag HEAD, signed", "git", "tag", "--force", "--sign", "--local-user", signing_key(), TAG,
                      "--message", TITLE)
        # la firma de la etiqueta se comprueba siempre antes de mandarla
        self.plan("Check the signature of the tag", "git", "tag", "--verify", TAG)
        for forge in self.forges:
            remote = REMOTES[forge]
            self.plan(f"Push {BRANCH} to {remote}", "git", "push", remote, BRANCH)
            force = ["--force"] if self.args.redo else []
            self.plan(f"Push the tag to {remote}", "git", "push", *force, remote, f"refs/tags/{TAG}")

    def notes(self, github: bool) -> list[str]:
        if self.args.notes_file:
            return ["--notes-file" if github else "--note-file", self.args.notes_file]
        if self.args.notes:
            return ["--notes" if github else "--note", self.args.notes]
        return ["--generate-notes"] if github else []

    def github(self, repo: str):
        exists = subprocess.run(["gh", "release", "view", TAG, "--repo", repo], cwd=ROOT,
                                capture_output=True).returncode == 0
        if exists:
            self.plan("GitHub: attach the files to the release (replacing those there)", "gh", "release",
                      "upload", TAG, *self.files, "--clobber", "--repo", repo)
        else:
            self.plan("GitHub: make the release", "gh", "release", "create", TAG, *self.files, "--title", TITLE,
                      "--verify-tag", *self.notes(True), "--repo", repo)

    def codeberg(self, repo: str):
        where = ["--repo", repo, "--login", self.args.tea_login]
        # (en un repositorio aún vacío, tea no encuentra la lista: no hay versiones)
        releases = self.tea_json("releases", "ls", "--limit", "50", *where, check=False)
        if any(TAG in (r.get("tagname"), r.get("tag")) for r in releases):
            names = {a.get("name") for a in self.tea_json("releases", "assets", "ls", TAG, *where)}
            old = [Path(f).name for f in self.files if Path(f).name in names]
            if old:
                self.plan("Codeberg: remove the files of the same name (tea cannot replace them)", "tea",
                          "releases", "assets", "delete", TAG, *old, "--confirm", *where)
            self.plan("Codeberg: attach the files to the release", "tea", "releases", "assets", "create", TAG,
                      *self.files, *where)
        else:
            assets = [a for f in self.files for a in ("--asset", f)]
            self.plan("Codeberg: make the release", "tea", "releases", "create", "--tag", TAG, "--title", TITLE,
                      *self.notes(False), *assets, *where)

    def tea_json(self, *command, check=True) -> list[dict]:
        """The rows tea gives in JSON, with its keys made plain ("tag-_name" is tagname)."""
        out = self.read("tea", *command, "--output", "json", check=check)
        try:
            rows = json.loads(out or "[]")
        except ValueError:
            sys.exit(f"release.py: tea {' '.join(command)}: not JSON: {out[:200]}")
        return [{re.sub(r"[^a-z]", "", k.lower()): v for k, v in row.items()} for row in rows or []]

    def __call__(self):
        self.check()
        repos = self.repos()
        self.tests()
        self.build()
        self.sign()
        self.tag()
        if "github" in repos:
            self.github(repos["github"])
        if "codeberg" in repos:
            self.codeberg(repos["codeberg"])
        self.plan("Delete build/release/ (the forges have it now)", "rm", "-rf", OUT)
        self.run_plan()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="tools/release.py", description=f"Publish a release of {NAME}.")
    notes = parser.add_mutually_exclusive_group()
    notes.add_argument("--notes", help="the notes of a new release")
    notes.add_argument("--notes-file", help="a file with the notes of a new release")
    parser.add_argument("--no-tests", action="store_true", help="do not run the tests")
    parser.add_argument("--redo", action="store_true", help="move the tag to HEAD and replace the files")
    parser.add_argument("--only", choices=("github", "codeberg"), help="publish on one forge only")
    parser.add_argument("--tea-login", default="codeberg", help="the login of tea for Codeberg (default: codeberg)")
    parser.add_argument("--dry-run", action="store_true", help="only show the commands")
    parser.add_argument("--yes", action="store_true", help="do not ask before running them")
    Release(parser.parse_args(argv))()
    return 0


if __name__ == "__main__":
    sys.exit(main())
