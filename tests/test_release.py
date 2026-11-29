# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
# This file is part of py-oxytempel. See the LICENSE file for details.
"""Pruebas de lo que hace una versión: las versiones, la clave y las firmas.

Las firmas se hacen con una clave desechable, en un GNUPGHOME temporal; nunca
con la del proyecto.
"""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import release  # noqa: E402
import sign_release  # noqa: E402


class Versions(unittest.TestCase):
    def test_versions_agree(self):
        found = release.versions()
        self.assertEqual(len(set(found.values())), 1, found)

    @unittest.skipUnless(shutil.which("gpg"), "gpg is not installed")
    def test_pinned_key_is_the_published_one(self):
        key = release.signing_key()
        self.assertRegex(key, r"^[0-9A-F]{40}$")
        # en un GNUPGHOME temporal: dentro de rpmbuild no hay ~/.gnupg
        with tempfile.TemporaryDirectory() as home:
            Path(home).chmod(0o700)
            env = sign_release.bare_env(home)
            out = subprocess.run(["gpg", "--batch", "--with-colons", "--show-keys",
                                  str(ROOT / release.PUBLIC_KEY)], env=env, capture_output=True, text=True,
                                 check=True).stdout
            subprocess.run(["gpgconf", "--kill", "all"], env=env, capture_output=True)
        self.assertIn(f"fpr:::::::::{key}:", out)

    def test_changelog_has_the_version(self):
        for name in ("CHANGELOG.md", "CHANGELOG_es.md"):
            self.assertIn(f"## {release.VERSION}", (ROOT / name).read_text(encoding="utf-8"))


@unittest.skipUnless(shutil.which("gpg"), "gpg is not installed")
class Signing(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.home = self.tmp / "gnupg"
        self.home.mkdir(mode=0o700)
        self.env = sign_release.bare_env(str(self.home))
        # una clave desechable, sin frase de contraseña
        subprocess.run(["gpg", "--batch", "--passphrase", "", "--quick-gen-key", "Test <test@example.org>",
                        "ed25519", "sign", "1d"], env=self.env, check=True, capture_output=True)
        out = subprocess.run(["gpg", "--batch", "--with-colons", "--list-secret-keys"], env=self.env,
                             capture_output=True, text=True, check=True).stdout
        self.fpr = next(line.split(":")[9] for line in out.splitlines() if line.startswith("fpr"))
        self.public = self.tmp / "KEY"
        self.public.write_bytes(subprocess.run(["gpg", "--batch", "--armor", "--export", self.fpr], env=self.env,
                                               capture_output=True, check=True).stdout)

    def tearDown(self):
        subprocess.run(["gpgconf", "--kill", "all"], env=self.env, capture_output=True)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def sign(self, *files) -> int:
        old = os.environ.get("GNUPGHOME")
        os.environ["GNUPGHOME"] = str(self.home)
        try:
            return sign_release.main(["--key", self.fpr, "--public", str(self.public), "--sums",
                                      str(self.tmp / "SHA256SUMS"), *map(str, files)])
        finally:
            if old is None:
                os.environ.pop("GNUPGHOME")
            else:
                os.environ["GNUPGHOME"] = old

    def test_sign_and_verify(self):
        a = self.tmp / "a.zip"
        a.write_bytes(b"zip")
        self.assertEqual(self.sign(a), 0)
        self.assertTrue((self.tmp / "a.zip.asc").exists())
        self.assertTrue((self.tmp / "SHA256SUMS.asc").exists())
        self.assertIn(sign_release.sha256(a), (self.tmp / "SHA256SUMS").read_text())

    def test_wrong_public_key_fails(self):
        a = self.tmp / "a.zip"
        a.write_bytes(b"zip")
        # otra clave publicada: ninguna firma se comprueba
        other = self.tmp / "other"
        other.mkdir(mode=0o700)
        env = sign_release.bare_env(str(other))
        subprocess.run(["gpg", "--batch", "--passphrase", "", "--quick-gen-key", "Other <o@example.org>",
                        "ed25519", "sign", "1d"], env=env, check=True, capture_output=True)
        self.public.write_bytes(subprocess.run(["gpg", "--batch", "--armor", "--export"], env=env,
                                               capture_output=True, check=True).stdout)
        subprocess.run(["gpgconf", "--kill", "all"], env=env, capture_output=True)
        self.assertEqual(self.sign(a), 1)


if __name__ == "__main__":
    unittest.main()
