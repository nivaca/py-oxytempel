# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
# This file is part of py-oxytempel. See the LICENSE file for details.
"""Pruebas de las órdenes de oxytempel.py, corridas como programa."""

import json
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


def run(*args, stdin=None):
    return subprocess.run([sys.executable, str(SCRIPT), *args], input=stdin, capture_output=True,
                          text=True, encoding="utf-8")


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
        sys.path.insert(0, str(ROOT))
        import oxytempel
        self.assertEqual(len(oxytempel.read_oxygen(back)), 56)

    def test_import_all_to_stdout(self):
        done = run("import", str(DATA), "--all")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("op-xsltoperation", done.stdout)

    def test_list(self):
        done = run("list", str(DATA))
        self.assertEqual(len(done.stdout.splitlines()), 56)
        self.assertIn("[M1 B]", done.stdout)
        self.assertEqual(len(run("list", str(DATA), "--all").stdout.splitlines()), 365)

    def test_missing_file(self):
        done = run("import", str(self.tmp / "none.xml"))
        self.assertEqual(done.returncode, 1)
        self.assertIn("oxytempel:", done.stderr)

    def test_bad_lisp(self):
        bad = self.tmp / "bad.eld"
        bad.write_text('nxml-mode\n(x "a', encoding="utf-8")
        done = run("export", str(bad))
        self.assertEqual(done.returncode, 1)
        self.assertIn("unclosed", done.stderr)

    def test_install(self):
        done = run("install", str(self.tmp / "lisp"))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue((self.tmp / "lisp" / "oxytempel.el").exists())
        self.assertTrue((self.tmp / "lisp" / "oxytempel.py").exists())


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
