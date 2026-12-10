#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
# This file is part of py-oxytempel. See the LICENSE file for details.
"""Hace las capturas del tutorial (docs/TUTORIAL.md):

    python3 tools/screenshots.py [-o CARPETA] [--keep]

Escribe docs/img/tutorial-NOMBRE_en.png. Corre un Emacs limpio (-Q) en una
pantalla virtual (Xvfb), a escala 2, con un HOME temporal que solo tiene el
ejemplo del tutorial (docs/tutorial/): nunca lee la configuración del usuario
ni sus ajustes de Oxygen. tools/screenshots.el configura Emacs como lo
explica el tutorial y manda las teclas de cada paso; aquí se recortan las
capturas al marco de Emacs: lo negro de alrededor se quita.

Necesita Xvfb, ImageMagick (import, magick), xdotool, Emacs con Tempel,
compat, Vertico y Corfu (instalados con straight.el o package.el, o en
TEMPEL_DIR, COMPAT_DIR, VERTICO_DIR, CORFU_DIR), y saxonche para la
plantilla de XPath.
"""

import argparse
import glob
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "img"
SAMPLE = ROOT / "docs" / "tutorial"
PACKAGES = ("tempel", "compat", "vertico", "corfu")
# Una plantilla propia, escrita en Tempel, para la parte de los campos
OWN_TEMPLATES = """nxml-mode

(div "<div type=\\"" (p "chapter") "\\" n=\\"" (p "1") "\\">" n> q n "</div>" >)
"""


def find_emacs() -> str | None:
    """A real Emacs (not a wrapper around emacsclient)."""
    candidates = [os.environ.get("EMACS")] + [str(p) for p in sorted(Path("/usr/bin").glob("emacs-[0-9]*"))]
    candidates += [shutil.which("emacs")]
    for c in filter(None, candidates):
        try:
            out = subprocess.run([c, "--version"], capture_output=True, text=True, timeout=30).stdout
        except (OSError, subprocess.TimeoutExpired):
            continue
        if out.startswith("GNU Emacs"):
            return c
    return None


def find_package(name: str) -> str | None:
    """The folder of an installed Emacs package NAME."""
    if os.environ.get(f"{name.upper()}_DIR"):
        return os.environ[f"{name.upper()}_DIR"]
    home = Path.home() / ".emacs.d"
    for pattern in (f"straight/build/{name}", f"elpa/{name}-[0-9]*"):
        found = sorted(glob.glob(str(home / pattern)))
        if found and (Path(found[-1]) / f"{name}.el").exists():
            return found[-1]
    return None


def make_home(home: Path) -> None:
    """The temporary HOME: the sample document, Oxygen's file and an own template."""
    shutil.copy(SAMPLE / "sample.xml", home / "sample.xml")
    shutil.copy(SAMPLE / "code-templates.xml", home / "code-templates.xml")
    emacs_d = home / ".emacs.d"
    emacs_d.mkdir()
    (emacs_d / "tempel.eld").write_text(OWN_TEMPLATES, encoding="utf-8")


def start_xvfb() -> tuple[subprocess.Popen, str]:
    """An Xvfb with a black screen; its display, as Xvfb chose it."""
    read, write = os.pipe()
    xvfb = subprocess.Popen(["Xvfb", "-displayfd", str(write), "-screen", "0", "2400x1700x24",
                             "-br", "-nolisten", "tcp"], pass_fds=[write],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    os.close(write)
    with os.fdopen(read) as f:
        number = f.readline().strip()
    if not number:
        xvfb.kill()
        sys.exit("screenshots.py: Xvfb did not start")
    return xvfb, f":{number}"


def trim(raw: Path, out: Path) -> None:
    """The Emacs frame alone: the black of the screen around it goes."""
    # 256 colores bastan para texto (no se nota la diferencia) y pesan un tercio
    subprocess.run(["magick", str(raw), "-trim", "+repage", "-dither", "None", "-colors", "256", "-strip",
                    "-define", "png:compression-level=9", "-define", "png:compression-filter=5", str(out)],
                   check=True)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Make the screenshots of the tutorial.")
    parser.add_argument("-o", "--output", type=Path, default=OUT, help="where the PNG files go")
    parser.add_argument("--keep", action="store_true", help="keep the temporary folder, to look at it")
    args = parser.parse_args(argv)

    # Lo que hace falta, antes de empezar
    for tool in ("Xvfb", "import", "magick", "xdotool"):
        if not shutil.which(tool):
            sys.exit(f"screenshots.py: {tool} is not installed")
    emacs = find_emacs()
    if not emacs:
        sys.exit("screenshots.py: no Emacs found (set EMACS)")
    dirs = {name: find_package(name) for name in PACKAGES}
    missing = [name for name, d in dirs.items() if not d]
    if missing:
        sys.exit(f"screenshots.py: Emacs packages not found: {', '.join(missing)}")

    tmp = Path(tempfile.mkdtemp(prefix="oxytempel-shots-"))
    home, raw = tmp / "home", tmp / "raw"
    home.mkdir()
    raw.mkdir()
    make_home(home)
    done = tmp / "done"

    xvfb, display = start_xvfb()
    env = {k: v for k, v in os.environ.items() if k not in ("WAYLAND_DISPLAY", "EMACS_SOCKET_NAME")}
    env.update(HOME=str(home), DISPLAY=display, GDK_BACKEND="x11", GDK_SCALE="2",
               LANG="en_US.UTF-8", SHOTS_RAW=str(raw), SHOTS_DONE=str(done))
    # saxonche puede estar en el site del usuario, que con otro HOME no se encuentra
    env.setdefault("PYTHONUSERBASE", str(Path.home() / ".local"))
    command = [emacs, "-Q"]
    for d in dirs.values():
        command += ["-L", d]
    command += ["-L", str(ROOT / "lisp"), "-l", str(ROOT / "tools" / "screenshots.el")]
    try:
        subprocess.run(command, env=env, cwd=home, timeout=300,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        sys.exit(f"screenshots.py: Emacs took too long (see {tmp})")
    finally:
        xvfb.terminate()
        xvfb.wait()

    status = done.read_text(encoding="utf-8") if done.exists() else "Emacs ended without finishing"
    if status != "ok":
        sys.exit(f"screenshots.py: {status} (see {tmp})")

    # Recortadas, con el sufijo de la lengua
    args.output.mkdir(parents=True, exist_ok=True)
    shots = sorted(raw.glob("*.png"))
    for shot in shots:
        trim(shot, args.output / f"tutorial-{shot.stem}_en.png")
    print(f"{len(shots)} screenshots in {args.output}")
    if args.keep:
        print(f"the temporary folder is {tmp}")
    else:
        shutil.rmtree(tmp)
    return 0


if __name__ == "__main__":
    sys.exit(main())
