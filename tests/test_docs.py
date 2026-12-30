# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
# This file is part of py-oxytempel. See the LICENSE file for details.
"""Pruebas de la guía de Emacs, de los manuales y de las hojas de referencia.

Que lo que nombran exista en oxytempel.el y en la orden, que los enlaces
lleven a algo y que los PDF estén al día con sus fuentes en LaTeX.
"""

import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import release  # noqa: E402

GUIDES = [ROOT / "docs" / "EMACS.md", ROOT / "docs" / "EMACS_es.md"]
# El tutorial, con sus capturas (tools/screenshots.py)
TUTORIALS = [ROOT / "docs" / "TUTORIAL.md", ROOT / "docs" / "TUTORIAL_es.md"]
STEPS = (ROOT / "tools" / "screenshots.el").read_text(encoding="utf-8")
SHEETS = [ROOT / f"{s}.tex" for s in release.CHEATSHEETS]
MANUALS = [ROOT / f"{m}.tex" for m in release.MANUALS]
ELISP = (ROOT / "lisp" / "oxytempel.el").read_text(encoding="utf-8")
# Lo que define oxytempel.el: opciones, funciones, órdenes y el modo
DEFINED = set(re.findall(r"^\((?:defcustom|defun|defvar|define-minor-mode) (oxytempel-[\w-]+)", ELISP, re.M))
# Nombres que no son símbolos de Lisp
NOT_SYMBOLS = {"oxytempel-cheatsheet", "oxytempel-cheatsheet_es", "oxytempel-insert-NAME",
               "oxytempel-insert-NOMBRE", "oxytempel-tests", "oxytempel-insert-ex"}


def text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


class Guides(unittest.TestCase):
    def test_named_symbols_exist(self):
        # toda opción u orden oxytempel-... que se nombra está definida
        for path in GUIDES + TUTORIALS + SHEETS + MANUALS:
            # (no py-oxytempel-0.1.1, que es un archivo)
            for name in set(re.findall(r"(?<![\w-])oxytempel-[\w-]*\w", text(path))) - NOT_SYMBOLS:
                with self.subTest(file=path.name, name=name):
                    self.assertIn(name, DEFINED)

    def test_every_option_is_documented(self):
        # each defcustom appears in both guides
        options = re.findall(r"^\(defcustom (oxytempel-[\w-]+)", ELISP, re.M)
        self.assertGreater(len(options), 5)
        for path in GUIDES:
            for option in options:
                with self.subTest(file=path.name, option=option):
                    self.assertIn(f"`{option}`", text(path))

    def test_sheet_options(self):
        # en las hojas van sin el prefijo común: \cmd{-key-prefix}
        options = re.findall(r"^\(defcustom oxytempel(-[\w-]+)", ELISP, re.M)
        for path in SHEETS:
            for option in options:
                with self.subTest(file=path.name, option=option):
                    self.assertIn(rf"\cmd{{{option}}}", text(path))

    def test_manual_options(self):
        # every defcustom has its own subsection in both manuals
        options = re.findall(r"^\(defcustom (oxytempel-[\w-]+)", ELISP, re.M)
        for path in MANUALS:
            for option in options:
                with self.subTest(file=path.name, option=option):
                    self.assertIn(rf"\subsection{{\texttt{{{option}}}}}", text(path))

    def test_subcommands_exist(self):
        # las órdenes que nombran las guías y las hojas, en el --help
        out = subprocess.run([sys.executable, str(ROOT / "oxytempel.py"), "--help"], capture_output=True,
                             text=True, check=True).stdout
        for path in GUIDES + SHEETS + MANUALS:
            # una orden (en minúsculas; CMD y ORDEN son marcadores): al principio
            # de una línea, entre `...` o en \cmd{...}
            pattern = r"(?:^|^\$ |`|\\cmd\{|\\texttt\{)(?:python3 )?oxytempel(?:\.py)? ([a-z]\w*)"
            if path in MANUALS:
                # en LaTeX, una línea que empieza por “oxytempel” puede ser prosa:
                # solo “$ oxytempel”, \texttt{oxytempel ...} y la sinopsis (ARCHIVO, [-o ...])
                pattern = (r"(?:^\$ |\\texttt\{)(?:python3 )?oxytempel(?:\.py)? ([a-z]\w*)"
                           r"|^oxytempel ([a-z]\w*)(?= [A-Z\[]| -|$)")
            found = {m if isinstance(m, str) else "".join(m) for m in re.findall(pattern, text(path), re.M)}
            for sub in found:
                with self.subTest(file=path.name, command=sub):
                    self.assertIn(sub, out)

    def test_straight_recipe(self):
        # cada documento da la receta de straight.el, sin :files
        docs = GUIDES + TUTORIALS + SHEETS + MANUALS + [ROOT / "README.md", ROOT / "README_es.md"]
        for path in docs:
            with self.subTest(file=path.name):
                # sin los \ind ni los \\ del LaTeX, y los espacios juntos
                body = re.sub(r"\s+", " ", re.sub(r"\\ind\b|\\\\", " ", text(path)))
                self.assertRegex(body, r':straight \(:host github :repo "nivaca/py-oxytempel"\)')
                self.assertNotIn(':files (', body)

    def test_straight_default_files(self):
        # straight.el's default :files takes *.el at the top and lisp/*.el:
        # here, exactly lisp/oxytempel.el, and oxytempel.py at the top of the clone
        found = sorted(str(f.relative_to(ROOT)) for f in [*ROOT.glob("*.el"), *ROOT.glob("lisp/*.el")])
        self.assertEqual(found, ["lisp/oxytempel.el"])
        self.assertTrue((ROOT / "oxytempel.py").is_file())

    def test_links(self):
        # los enlaces relativos de las guías y de los README llevan a archivos que existen
        for path in GUIDES + TUTORIALS + [ROOT / "README.md", ROOT / "README_es.md"]:
            for link in re.findall(r"\]\(([^)#:]+)\)", text(path)):
                with self.subTest(file=path.name, link=link):
                    self.assertTrue((path.parent / link).exists())

    def test_same_sections(self):
        # the two guides have the same numbered sections
        counts = [len(re.findall(r"^\d+\. .+\n-+$", text(p), re.M)) for p in GUIDES]
        self.assertEqual(counts[0], counts[1])
        self.assertGreater(counts[0], 5)


class Tutorial(unittest.TestCase):
    def test_same_sections(self):
        # the two tutorials have the same numbered sections
        counts = [len(re.findall(r"^\d+\. .+\n-+$", text(p), re.M)) for p in TUTORIALS]
        self.assertEqual(counts[0], counts[1])
        self.assertGreater(counts[0], 10)

    def test_every_screenshot_is_shown(self):
        # each (:shot NAME) of tools/screenshots.el is in the tutorial, and is there
        shots = re.findall(r'\(:(?:shot|menu) "([\w-]+)"', STEPS)
        self.assertGreater(len(shots), 10)
        for path in TUTORIALS:
            lang = "es" if path.stem.endswith("_es") else "en"
            shown = re.findall(r"!\[[^]]*\]\(img/tutorial-([\w-]+)_" + lang + r"\.png\)", text(path))
            self.assertEqual(shown, shots, path.name)
            for name in shots:
                with self.subTest(file=path.name, shot=name):
                    self.assertTrue((ROOT / "docs" / "img" / f"tutorial-{name}_{lang}.png").is_file())


class Cheatsheets(unittest.TestCase):
    def test_pdfs_exist(self):
        for sheet in release.CHEATSHEETS:
            pdf = ROOT / f"{sheet}.pdf"
            with self.subTest(pdf=pdf.name):
                self.assertTrue(pdf.is_file())
                self.assertEqual(pdf.read_bytes()[:5], b"%PDF-")

    def test_pdfs_not_stale(self):
        # (fuera de git, en el RPM, no hay historia que comparar)
        if not (ROOT / ".git").exists():
            self.skipTest("not a git checkout")
        self.assertEqual(release.stale_cheatsheets(), [])


class Manuals(unittest.TestCase):
    def test_pdfs_exist(self):
        for manual in release.MANUALS:
            pdf = ROOT / f"{manual}.pdf"
            with self.subTest(pdf=pdf.name):
                self.assertTrue(pdf.is_file())
                self.assertEqual(pdf.read_bytes()[:5], b"%PDF-")

    def test_pdfs_not_stale(self):
        if not (ROOT / ".git").exists():
            self.skipTest("not a git checkout")
        self.assertEqual(release.stale_manuals(), [])

    def test_same_sections(self):
        # los dos manuales tienen las mismas secciones y subsecciones
        counts = [len(re.findall(r"^\\(?:sub)*section\{", text(p), re.M)) for p in MANUALS]
        self.assertEqual(counts[0], counts[1])
        self.assertGreater(counts[0], 30)

    def test_curly_quotes(self):
        # Las comillas son siempre “ ”; el estilo spanish de csquotes pone las angulares
        for path in MANUALS:
            with self.subTest(file=path.name):
                self.assertNotRegex(text(path), "style=spanish|[\u00ab\u00bb]")

    def test_same_version(self):
        # the manuals say the program's version
        for path in MANUALS:
            with self.subTest(file=path.name):
                self.assertIn(rf"\newcommand*{{\version}}{{{release.VERSION}}}", text(path))


if __name__ == "__main__":
    unittest.main()
