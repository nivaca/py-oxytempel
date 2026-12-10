# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
# This file is part of py-oxytempel. See the LICENSE file for details.
"""Pruebas de las órdenes de oxytempel.py, corridas como programa."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "oxytempel.py"
DATA = ROOT / "tests" / "data" / "code-templates.xml"

TEI = ('<TEI xmlns="http://www.tei-c.org/ns/1.0"><teiHeader><fileDesc><sourceDesc><listWit>'
       '<witness xml:id="A" ana="ok"/><witness xml:id="B" ana="ok"/>'
       '<witness xml:id="C" ana="inprogress"/></listWit></sourceDesc></fileDesc></teiHeader></TEI>')


sys.path.insert(0, str(ROOT))
import oxytempel as ox  # noqa: E402


def run(*args, stdin=None, env=None):
    # no colours, as when the output goes to a file
    env = {k: v for k, v in (env or os.environ).items() if k != "FORCE_COLOR"}
    return subprocess.run([sys.executable, str(SCRIPT), *args], input=stdin, capture_output=True,
                          text=True, encoding="utf-8", env=env)


def has_saxon() -> bool:
    try:
        import saxonche  # noqa: F401
        return True
    except ImportError:
        return False


class Commands(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_version(self):
        done = run("--version")
        self.assertEqual(done.returncode, 0)
        self.assertIn("oxytempel", done.stdout)

    def test_import_export(self):
        eld = self.tmp / "oxygen.eld"
        done = run("import", str(DATA), "-o", str(eld))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("56 templates", done.stderr)
        back = self.tmp / "back.xml"
        done = run("export", str(eld), "-o", str(back))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("56 templates", done.stderr)
        # Oxygen tiene que poder leerlo: es XML bien formado, con las 56
        self.assertEqual(len(ox.read_oxygen(back)), 56)

    def test_home_abbreviated(self):
        # A file under HOME is named with ~, as Emacs shows it
        env = dict(os.environ, HOME=str(self.tmp))
        done = run("import", str(DATA), "-o", str(self.tmp / "oxygen.eld"), env=env)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("templates written to ~/oxygen.eld (", done.stderr)

    def test_tutorial_sample_round_trip(self):
        # The tutorials' samples (questions with values, XPath, dates) come back byte for byte
        for name in ("code-templates.xml", "plantillas.xml"):
            with self.subTest(sample=name):
                sample = ROOT / "docs" / "tutorial" / name
                eld, back = self.tmp / "oxygen.eld", self.tmp / "back.xml"
                done = run("import", str(sample), "-o", str(eld))
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertIn("keys under C-c C-y: a f n p", done.stderr)
                done = run("export", str(eld), "-o", str(back))
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual(back.read_bytes(), sample.read_bytes())

    def test_import_summary_and_backup(self):
        eld = self.tmp / "oxygen.eld"
        done = run("import", str(DATA), "-o", str(eld))
        self.assertIn("keys under C-c C-y: b d e i p", done.stderr)
        self.assertNotIn("previous", done.stderr)
        # the second time, the old file is kept as oxygen.eld~
        eld.write_text("a mano", encoding="utf-8")
        done = run("import", str(DATA), "-o", str(eld))
        self.assertIn("the previous file is in oxygen.eld~", done.stderr)
        self.assertEqual((self.tmp / "oxygen.eld~").read_text(encoding="utf-8"), "a mano")

    def test_default_file(self):
        # sin ARCHIVO: el archivo de opciones más nuevo de ~/.com.oxygenxml
        folder = self.tmp / ".com.oxygenxml"
        folder.mkdir()
        for v in ("27.1", "29.0", "3.0"):
            shutil.copy(DATA, folder / f"oxyOptionsSa{v}.xml")
        (folder / "oxyOptionsSa29.0.xml").write_text("<serialized/>", encoding="utf-8")
        done = run("list", env={**os.environ, "HOME": str(self.tmp)})
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("reading ~/.com.oxygenxml/oxyOptionsSa29.0.xml", done.stderr)
        self.assertIn("no code templates in", done.stderr)
        self.assertEqual(done.stdout, "")

    def test_no_default_file(self):
        done = run("import", env={**os.environ, "HOME": str(self.tmp)})
        self.assertEqual(done.returncode, 1)
        self.assertIn("no Oxygen settings file", done.stderr)

    def test_import_all_to_stdout(self):
        done = run("import", str(DATA), "--all")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("op-xsltoperation", done.stdout)

    def test_list(self):
        done = run("list", str(DATA))
        lines = done.stdout.splitlines()
        self.assertEqual(len(lines), 56)
        # Ctrl+B (M1 B en el archivo) y su tecla, en columnas alineadas
        abbr = next(line for line in lines if "abbr @ana" in line)
        self.assertRegex(abbr, r"^own  text/xml  abbr @ana +Ctrl\+B +C-c C-y b$")
        self.assertEqual(len({line.index("Ctrl") for line in lines if "Ctrl" in line}), 1)
        self.assertNotIn("\033", done.stdout)
        self.assertIn("56 own templates (309 stock ones not listed", done.stderr)
        self.assertEqual(len(run("list", str(DATA), "--all").stdout.splitlines()), 365)

    def test_list_colour(self):
        done = run("list", str(DATA), env={**os.environ, "NO_COLOR": "1"})
        self.assertNotIn("\033", done.stdout)
        env = {**os.environ, "FORCE_COLOR": "1"}
        env.pop("NO_COLOR", None)
        done = subprocess.run([sys.executable, str(SCRIPT), "list", str(DATA)], capture_output=True,
                              text=True, encoding="utf-8", env=env)
        self.assertIn("\033[32mown", done.stdout)

    def test_missing_file(self):
        done = run("import", str(self.tmp / "none.xml"))
        self.assertEqual(done.returncode, 1)
        self.assertEqual(done.stderr.strip(), f"oxytempel: {self.tmp / 'none.xml'}: no such file")

    def test_not_xml(self):
        bad = self.tmp / "bad.xml"
        bad.write_text("not xml", encoding="utf-8")
        done = run("list", str(bad))
        self.assertEqual(done.returncode, 1)
        self.assertIn(f"{bad}: not an XML file", done.stderr)
        done = run("list", str(self.tmp))
        self.assertIn("a folder, not a file", done.stderr)

    def test_suggestion(self):
        done = run("imprt")
        self.assertEqual(done.returncode, 2)
        self.assertIn("maybe you meant 'import'", done.stderr)

    def test_bad_lisp(self):
        bad = self.tmp / "bad.eld"
        bad.write_text('nxml-mode\n(x "a', encoding="utf-8")
        done = run("export", str(bad))
        self.assertEqual(done.returncode, 1)
        self.assertIn("unclosed", done.stderr)
        self.assertIn(f"{bad}:", done.stderr)

    def test_install(self):
        done = run("install", str(self.tmp / "lisp"))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue((self.tmp / "lisp" / "oxytempel.el").exists())
        self.assertTrue((self.tmp / "lisp" / "oxytempel.py").exists())


class Keys(unittest.TestCase):
    def test_shortcut(self):
        self.assertEqual(ox.shortcut("ctrl alt E"), "Ctrl+Alt+E")
        self.assertEqual(ox.shortcut("ctrl alt shift I"), "Ctrl+Alt+Shift+I")
        self.assertEqual(ox.shortcut("M1 b"), "Ctrl+B")
        self.assertEqual(ox.shortcut("M1 M3 E"), "Ctrl+Alt+E")
        self.assertEqual(ox.shortcut("alt F12"), "Alt+F12")

    def test_emacs_key(self):
        self.assertEqual(ox.emacs_key("ctrl alt E"), "C-c C-y e")
        self.assertEqual(ox.emacs_key("M1 B"), "C-c C-y b")
        self.assertIsNone(ox.emacs_key("alt F12"))
        self.assertIsNone(ox.emacs_key(None))

    def test_clashes(self):
        def tpl(name, acc, ctype="text/xml"):
            return ox.Template(name=name, ctype=ctype, text="", accelerator=acc)
        found = ox.clashes([tpl("ex", "ctrl alt E"), tpl("em", "ctrl E"),
                            tpl("other", "ctrl E", "text/css"), tpl("no", "alt F12")])
        self.assertEqual(found, ["Ctrl+Alt+E (ex) and Ctrl+E (em) both give C-c C-y e: "
                                 "in Emacs only one of them keeps it"])


@unittest.skipUnless(has_saxon(), "saxonche is not installed")
class XPath(unittest.TestCase):
    def xpath(self, doc, *exprs):
        done = run("xpath", "--", *exprs, stdin=doc)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def test_default_namespace(self):
        # como en Oxygen: //witness encuentra los elementos TEI
        r = self.xpath(TEI, "string-join(//witness[@ana='ok']/concat('#', @xml:id), ' ')",
                       "//listWit/witness[@ana='inprogress']/@xml:id")
        self.assertEqual(r, [{"value": "#A #B"}, {"value": "C"}])

    def test_tei_prefix(self):
        r = self.xpath(TEI, "/tei:TEI/tei:teiHeader[1]//tei:witness[1]/@xml:id")
        self.assertEqual(r, [{"value": "A"}])

    def test_sequence_and_empty(self):
        r = self.xpath(TEI, "//witness/@xml:id", "//nothing")
        self.assertEqual(r, [{"value": "A B C"}, {"value": ""}])

    def test_no_namespace(self):
        r = self.xpath("<r><a>1</a><a>2</a></r>", "sum(//a)")
        self.assertEqual(r, [{"value": "3"}])

    def test_errors(self):
        r = self.xpath("<r><a></r>", "//a")
        self.assertIn("not well-formed", r[0]["error"])
        r = self.xpath(TEI, "//witness[", "count(//witness)")
        self.assertIn("error", r[0])
        self.assertEqual(r[1], {"value": "3"})

    def test_expression_starting_with_dash(self):
        self.assertEqual(self.xpath("<r/>", "-1"), [{"value": "-1"}])

    def test_base_uri(self):
        # Emacs always gives --base-uri for a buffer that visits a file
        uri = "file:///tmp/una%20carpeta/doc.xml"
        done = run("xpath", "--base-uri", uri, "--", "base-uri(/)", "count(//witness)", stdin=TEI)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(done.stdout), [{"value": uri}, {"value": "3"}])


if __name__ == "__main__":
    unittest.main()
