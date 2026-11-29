# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
# This file is part of py-oxytempel. See the LICENSE file for details.
"""Pruebas del archivo de Tempel: escritura, lectura y vuelta a Oxygen."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import oxytempel as ox  # noqa: E402
from oxytempel import Sym  # noqa: E402

DATA = ROOT / "tests" / "data" / "code-templates.xml"


class Names(unittest.TestCase):
    def test_names(self):
        cases = {"cit quote q ref": "cit-quote-q-ref", ">>> app": "app", "#BO": "bo",
                 "xml:id auto": "xml-id-auto", 'rdg @type="ort" @ana=""': "rdg-type-ort-ana",
                 "foreign > gloss  @ana=lexeme": "foreign-gloss-ana-lexeme", "corr,": "corr",
                 "Value-of": "value-of", "!": "template", "#": "template", "1": "t-1",
                 "canción": "canción"}
        for name, expected in cases.items():
            self.assertEqual(ox.tempel_name(name), expected, name)

    def test_duplicates_get_numbers(self):
        a = ox.Template("ab", "text/xml", "1")
        b = ox.Template("AB", "text/xml", "2")
        eld = ox.to_tempel([a, b])
        self.assertIn("(ab ", eld)
        self.assertIn("(ab-2 ", eld)


class Lisp(unittest.TestCase):
    def test_strings_round_trip(self):
        for s in ['a "b" \\c', "línea\nnueva\ttab", "\x01\x1f", "¶ ü 漢", ""]:
            with self.subTest(s):
                self.assertEqual(ox.read_lisp(ox.lisp_string(s)), [s])

    def test_reader(self):
        forms = ox.read_lisp("""; comentario
            (a "x\\
y" 12 :k (1 . 2) 'q #'f ?a [v w]) ; fin""")
        self.assertEqual(forms, [[Sym("a"), "xy", 12, Sym(":k"), ox._Cons((1, 2)),
                                  [Sym("quote"), Sym("q")], [Sym("function"), Sym("f")], 97,
                                  [Sym("v"), Sym("w")]]])

    def test_reader_errors(self):
        for bad in ['(a "b', "(a", ")"]:
            with self.assertRaises(ox.LispError):
                ox.read_lisp(bad)


class Import(unittest.TestCase):
    def setUp(self):
        self.templates = ox.read_oxygen(DATA)

    def test_sections(self):
        eld = ox.to_tempel(self.templates)
        headers = [(m, c) for m, c, _ in ox.read_tempel(eld)]
        self.assertIn((["fundamental-mode"], None), headers)
        self.assertIn((["nxml-mode"], None), headers)
        self.assertIn((["nxml-mode"], [Sym("oxytempel-type-p"), "xsl"]), headers)

    def test_app(self):
        t = next(t for t in self.templates if t.name == ">>> app")
        elts = ox.oxygen_to_elements(t.text)
        self.assertEqual(elts[:3], ['<app xml:id="', [Sym("ox-id")], '">'])
        self.assertIn([Sym("ox-nl"), "  "], elts)
        self.assertIn(Sym("q"), elts)
        self.assertIn([Sym("ox-sel")], elts)
        self.assertIn([Sym("ox-xpath"), "//listWit/witness[@ana='inprogress']/@xml:id"], elts)

    def test_full_round_trip(self):
        # las 365, a Tempel y de vuelta: el mismo archivo
        eld = ox.to_tempel(self.templates)
        warnings = []
        back = ox.oxygen_order(ox.from_tempel(eld, warnings.append))
        self.assertEqual(warnings, [])
        self.assertEqual(ox.write_oxygen(back), DATA.read_text(encoding="utf-8"))

    def test_html_description(self):
        t = next(t for t in self.templates if t.name == "op_ChangeAttributeOperation"
                 and t.ctype == "text/css")
        eld = ox.to_tempel([t])
        self.assertIn(":doc \"Description:", eld)
        self.assertIn(":oxygen-description \"<html>", eld)

    def test_disabled(self):
        t = ox.Template("off", "text/xml", "x", enabled=False)
        eld = ox.to_tempel([t])
        self.assertIn("fundamental-mode :when nil", eld)
        (back,) = ox.from_tempel(eld)
        self.assertFalse(back.enabled)
        self.assertEqual(back.ctype, "text/xml")

    def test_unknown_type(self):
        t = ox.Template("x", "text/rnc", "y")
        self.assertEqual(ox.section_of(t), 'fundamental-mode :when (oxytempel-type-p "rnc")')
        (back,) = ox.from_tempel(ox.to_tempel([t]))
        self.assertEqual(back.ctype, "text/rnc")


class ExportHandWritten(unittest.TestCase):
    """Plantillas escritas a mano en Tempel, sin datos de Oxygen."""

    def export(self, eld):
        warnings = []
        return ox.from_tempel(eld, warnings.append), warnings

    def test_fields(self):
        (t,), w = self.export('nxml-mode\n(tag "<" (p "tag" tag) ">" r "</" tag ">" n)\n')
        self.assertEqual(t.name, "tag")
        self.assertEqual(t.ctype, "text/xml")
        self.assertEqual(t.text, "<${ask('tag', generic, 'tag', @tag)}>${selection}</${answer(@tag)}>\n")
        self.assertEqual(w, [])

    def test_first_field_is_caret(self):
        (t,), _ = self.export('nxml-mode\n(v-a "wit=\\"#" p "\\" type=\\"x\\"" p)\n')
        self.assertEqual(t.text, 'wit="#${caret}" type="x"')

    def test_q_is_caret(self):
        (t,), _ = self.export('nxml-mode\n(x "a" p "b" q)\n')
        self.assertEqual(t.text, "ab${caret}")

    def test_id_and_date(self):
        (t,), _ = self.export("nxml-mode\n(x \"<p xml:id=\\\"\" (list 'l (nv-random-id)) \"\\\">\" "
                              "(format-time-string \"%Y-%m-%d\"))\n")
        self.assertEqual(t.text, '<p xml:id="${id}">${date(yyyy-MM-dd)}')

    def test_mirror(self):
        (t,), _ = self.export('nxml-mode\n(x (s a) "-" a)\n')
        self.assertEqual(t.text, "${ask('a', generic, @a)}-${answer(@a)}")

    def test_unknown_form(self):
        (t,), w = self.export('nxml-mode\n(x "a" (my-function) "b")\n')
        self.assertEqual(t.text, "ab")
        self.assertEqual(len(w), 1)

    def test_mode_without_type(self):
        found, w = self.export('latex-mode\n(it "\\\\textit{" r "}")\n')
        self.assertEqual(found, [])
        self.assertIn("no Oxygen content type", w[0])

    def test_only_oxygen(self):
        eld = ox.to_tempel([ox.Template("a b", "text/xml", "x")]) + '\n(hand "y")\n'
        names = [t.name for t in ox.from_tempel(eld, only_oxygen=True)]
        self.assertEqual(names, ["a b"])

    def test_java_date(self):
        self.assertEqual(ox.java_date("%Y-%m-%dT%H:%M"), "yyyy-MM-dd'T'HH:mm")
        self.assertIsNone(ox.java_date("%j"))


if __name__ == "__main__":
    unittest.main()
