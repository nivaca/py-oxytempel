# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
# This file is part of py-oxytempel. See the LICENSE file for details.
"""Pruebas de oxytempel.el dentro de Emacs (tests/oxytempel-tests.el, con ERT).

Importa el archivo de prueba a un oxygen.eld temporal e inserta las
plantillas en un Emacs sin configuración (emacs -Q --batch) que carga Tempel.
Necesitan Emacs (o la variable EMACS), Tempel y compat (TEMPEL_DIR y
COMPAT_DIR, o los que haya instalado straight o package.el en ~/.emacs.d), y
saxonche para las plantillas con ${xpath_eval}.  Si falta algo, se saltan.
"""

import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "tests" / "data" / "code-templates.xml"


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


def has_saxon() -> bool:
    try:
        import saxonche  # noqa: F401
        return True
    except ImportError:
        return False


EMACS = find_emacs()
TEMPEL = find_package("tempel")
COMPAT = find_package("compat")


@unittest.skipUnless(EMACS and TEMPEL and COMPAT, "Emacs, Tempel or compat not found")
@unittest.skipUnless(has_saxon(), "saxonche is not installed")
class Ert(unittest.TestCase):
    def test_ert(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            eld = tmp / "oxygen.eld"
            subprocess.run([sys.executable, str(ROOT / "oxytempel.py"), "import", str(DATA),
                            "-o", str(eld)], check=True, capture_output=True)
            env = {**os.environ, "OXYTEMPEL_ELD": str(eld)}
            done = subprocess.run(
                [EMACS, "-Q", "--batch", "-L", TEMPEL, "-L", COMPAT, "-L", str(ROOT / "elisp"),
                 "--eval", f"(setq oxytempel-python {json.dumps(sys.executable)} "
                           f"oxytempel-script {json.dumps(str(ROOT / 'oxytempel.py'))})",
                 "-l", str(ROOT / "tests" / "oxytempel-tests.el"),
                 "-f", "ert-run-tests-batch-and-exit"],
                capture_output=True, text=True, env=env, timeout=300)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            self.assertIn("unexpected", done.stdout + done.stderr)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
