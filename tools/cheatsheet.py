#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
# This file is part of py-oxytempel. See the LICENSE file for details.
"""Compila las hojas de referencia (docs/cheatsheet/*.tex) a PDF, con LuaLaTeX.

    python3 tools/cheatsheet.py

La versión del encabezado sale de pyproject.toml.  Los PDF quedan junto a los
.tex, en docs/cheatsheet/, y se guardan en git: el RPM y el código fuente los
llevan sin necesitar LaTeX.
"""

import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "docs" / "cheatsheet"
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
# Las dos hojas; mypreamble.tex es el preámbulo común
SHEETS = ("oxytempel-cheatsheet", "oxytempel-cheatsheet_es")
# Página 1, Emacs; página 2, la orden oxytempel
PAGES = 2


def build(name: str, out: Path) -> Path:
    """Compile NAME.tex in OUT (a scratch folder); return the PDF."""
    # dos pasadas: multicol y los recuadros quedan bien en la segunda
    for _ in range(2):
        done = subprocess.run(
            ["lualatex", "-interaction=nonstopmode", "-halt-on-error", f"-output-directory={out}", f"-jobname={name}",
             rf"\def\version{{{VERSION}}}\input{{{name}}}"],
            cwd=DIR, capture_output=True, text=True)
        if done.returncode != 0:
            # las últimas líneas del log dicen el error
            sys.exit(f"cheatsheet.py: {name}.tex failed:\n" + "\n".join(done.stdout.splitlines()[-25:]))
    pdf = out / f"{name}.pdf"
    # cada parte en su página, o algo se salió
    log = (out / f"{name}.log").read_text(encoding="utf-8", errors="replace")
    if f"({PAGES} pages" not in log:
        sys.exit(f"cheatsheet.py: {name}.pdf does not have {PAGES} pages (something overflows)")
    return pdf


def main() -> int:
    if not shutil.which("lualatex"):
        sys.exit("cheatsheet.py: lualatex is not installed")
    with tempfile.TemporaryDirectory() as tmp:
        for name in SHEETS:
            pdf = build(name, Path(tmp))
            shutil.copyfile(pdf, DIR / pdf.name)
            print(f"wrote docs/cheatsheet/{pdf.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
