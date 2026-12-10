# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
# This file is part of py-oxytempel. See the LICENSE file for details.
"""Pruebas de la lectura y escritura del formato de Oxygen.

Usan tests/data/code-templates.xml, un archivo exportado de verdad por
Oxygen (365 plantillas, 56 propias).
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import oxytempel as ox  # noqa: E402

DATA = ROOT / "tests" / "data" / "code-templates.xml"

# Las 56 plantillas propias del archivo de prueba
OWN = {
    ("text/any", "id random"), ("text/xsl", "Text"), ("text/xsl", "Value-of"), ("text/xsl", "mm"),
} | {("text/xml", n) for n in (
    "#BO", ">>> app", "XML Include", "ab ab", "abbr @ana", "app empty lem", "app empty rdg",
    "app inversion", "app var-ort @ana", "choice-abbr-expan", "choice-orig-reg", "cit #BO",
    "cit Singer", "cit basic", "cit cym", "cit enm", "cit internal", "cit ita", "cit lated",
    "cit ms", "cit quote q ref", "cit vulgata", "corr,", "date_time", "ex", "fn", "foreign",
    "foreign > gloss", "foreign > gloss  @ana=lexeme", "foreign @ana=lexeme", "foreign xml:id",
    "gap", "gloss @corresp", "label speaker", "lb", "note xml:id", "p xml:id", "pilcrow",
    "punctus", 'rdg @type="ort" @ana=""', "rdg current witness", "seg @xml:id random",
    "seg correction", "subst add del", "supplied @rend", "surround in comment lines",
    "title SM", "title ed/ms", "title upshape", "title vulgata", "xml:id auto",
    "xml:lang latin")}


class ReadWrite(unittest.TestCase):
    def setUp(self):
        self.templates = ox.read_oxygen(DATA)

    def test_count(self):
        self.assertEqual(len(self.templates), 365)

    def test_fields(self):
        t = next(t for t in self.templates if t.name == "abbr @ana")
        self.assertEqual(t.ctype, "text/xml")
        self.assertEqual(t.text, "<abbr ana=\"${ask('Type:', input_type)}\"/>${caret}${selection}")
        self.assertEqual(t.accelerator, "M1 B")
        self.assertTrue(t.enabled)
        self.assertEqual(t.description, "")

    def test_write_is_byte_exact(self):
        # escribir lo leído da el mismo archivo, byte a byte
        self.assertEqual(ox.write_oxygen(self.templates), DATA.read_text(encoding="utf-8"))

    def test_oxygen_order(self):
        self.assertEqual(ox.oxygen_order(self.templates), self.templates)

    def test_escapes(self):
        t = ox.Template("x", "text/xml", "a & b <c> ]]> d", "", False, "ctrl X")
        out = ox.write_oxygen([t])
        self.assertIn("<String>a &amp; b &lt;c> ]]&gt; d</String>", out)
        self.assertIn("<Boolean>false</Boolean>", out)
        self.assertIn("<String>ctrl X</String>", out)


class Stock(unittest.TestCase):
    def test_own_templates(self):
        stock = ox.load_stock()
        own = {(t.ctype, t.name) for t in ox.read_oxygen(DATA) if not ox.is_stock(t, stock)}
        self.assertEqual(own, OWN)

    def test_edited_stock_is_own(self):
        stock = ox.load_stock()
        t = next(t for t in ox.read_oxygen(DATA) if t.name == "ctn" and t.ctype == "text/xsl")
        self.assertTrue(ox.is_stock(t, stock))
        t.text += " "
        self.assertFalse(ox.is_stock(t, stock))


class Variables(unittest.TestCase):
    def test_split(self):
        parts = ox.split_oxygen("let $${caret} := x")
        self.assertEqual(parts[0], "let $")
        self.assertEqual(parts[1].name, "caret")
        self.assertEqual(parts[2], " := x")

    def test_split_nested_quotes(self):
        # el ejemplo de la documentación: una variable dentro de un ask
        text = "${ask( 'Provide a date',generic,'${date(yyyy-MM-dd'T'HH:MM)}')}!"
        parts = ox.split_oxygen(text)
        self.assertEqual(len(parts), 2)
        self.assertEqual(parts[0].name, "ask")
        self.assertEqual(parts[1], "!")

    def test_split_xpath_with_braces(self):
        parts = ox.split_oxygen("${xpath_eval(concat('}', ')'))}.")
        self.assertEqual(parts[0].args, "concat('}', ')')")
        self.assertEqual(parts[1], ".")

    def test_unclosed(self):
        self.assertEqual(ox.split_oxygen("a ${caret"), ["a ${caret"])

    def test_ask(self):
        a = ox.parse_ask("'Operating System', combobox, ('win':'Microsoft Windows';'lnx':'Linux'), "
                         "'lnx', @os")
        self.assertEqual(a, {"message": "Operating System", "type": "combobox",
                             "values": [("win", "Microsoft Windows"), ("lnx", "Linux")],
                             "default": "lnx", "id": "os"})
        self.assertEqual(ox.render_ask(a), "ask('Operating System', combobox, "
                         "('win':'Microsoft Windows';'lnx':'Linux'), 'lnx', @os)")

    def test_ask_with_values_round_trip(self):
        # los valores son pares con punto, ((R . S) ...), y vuelven tal cual
        text = "${ask('Language', combobox, ('la':'Latin';'grc':'Greek'), 'la')}"
        elts = ox.oxygen_to_elements(text)
        lisp = ox.lisp(elts[0])
        self.assertIn('(("la" . "Latin") ("grc" . "Greek"))', lisp)
        back = ox.Exporter("t", print).run(ox.read_lisp(lisp))
        self.assertEqual(back, text)

    def test_ask_without_quotes_is_not_parsed(self):
        self.assertIsNone(ox.parse_ask("message"))

    def test_ask_odd_spacing_keeps_raw(self):
        elts = ox.oxygen_to_elements("${ask( 'm',generic,'d')}")
        self.assertIn(ox.Sym(":raw"), elts[0])

    def test_all_texts_round_trip(self):
        # cada texto del archivo, a elementos y de vuelta, sin cambios
        for t in ox.read_oxygen(DATA):
            with self.subTest(t.name):
                back = ox.Exporter(t.name, print).run(ox.oxygen_to_elements(t.text))
                self.assertEqual(back, t.text)


if __name__ == "__main__":
    unittest.main()
