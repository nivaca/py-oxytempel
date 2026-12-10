#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
# This file is part of py-oxytempel. See the LICENSE file for details.
"""oxytempel: plantillas de código de Oxygen XML Editor en Tempel (Emacs), y de vuelta.

Órdenes:
    oxytempel import [ARCHIVO.xml] [-o SALIDA.eld] [--all]
    oxytempel export ARCHIVO.eld ... [-o SALIDA.xml]
    oxytempel list [ARCHIVO.xml] [--all]
    oxytempel xpath EXPR ... < DOCUMENTO.xml
    oxytempel install CARPETA

«import» lee el archivo que exporta Oxygen (Preferences > Editor > Templates >
Code Templates > Export) y escribe un archivo de plantillas de Tempel; deja
fuera las plantillas de fábrica de Oxygen, salvo con --all.  Sin ARCHIVO, lee
el archivo de opciones de Oxygen más nuevo de ~/.com.oxygenxml.  «export» hace el
camino inverso: escribe un archivo que Oxygen puede importar.  Las variables
de Oxygen (${caret}, ${selection}, ${id}, ${ask(...)}, ${xpath_eval(...)},
${date(...)} y las demás) pasan a elementos propios (ox-...), que define
lisp/oxytempel.el; así la ida y la vuelta no pierden nada.

«xpath» es lo que llama Emacs para ${xpath_eval(...)}: evalúa las expresiones
con Saxon (saxonche) sobre el documento que recibe por la entrada estándar y
escribe los resultados en JSON.  «install» copia oxytempel.el y este archivo a
la carpeta de Lisp de Emacs.
"""

import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

VERSION = "0.1.5"
HERE = Path(__file__).resolve().parent
STOCK_FILE = HERE / "data" / "oxygen-stock.json"

# Textos de la ayuda (en inglés: es lo que ve el usuario)
DESCRIPTION = ("Convert Oxygen XML Editor code templates to Tempel templates for Emacs, "
               "and back.")
HELP_IMPORT = "convert an Oxygen code templates file to a Tempel file"
HELP_EXPORT = "convert Tempel files to an Oxygen code templates file"
HELP_LIST = "list the templates of an Oxygen file, marking the stock ones"
HELP_XPATH = "evaluate XPath expressions on the XML document read from stdin (used by Emacs)"
HELP_INSTALL = "copy oxytempel.el and oxytempel.py to an Emacs Lisp folder"
HELP_FILE = ("Oxygen's settings file (oxyOptionsSa*.xml) or an export of its code templates "
             "(default: the newest settings file in ~/.com.oxygenxml)")


# ---------------------------------------------------------------------------
# Plantillas de Oxygen
# ---------------------------------------------------------------------------

@dataclass
class Template:
    """Una plantilla de código, con los campos del archivo de Oxygen."""
    name: str                       # renderString
    ctype: str                      # contentType: text/xml, text/xsl...
    text: str                       # unparsedInsertString
    description: str = ""           # descriptionString (a veces HTML)
    enabled: bool = True
    accelerator: str | None = None  # "M1 B", "ctrl alt shift D"...


def read_oxygen(path: Path) -> list[Template]:
    """Read the templates of a file exported by Oxygen."""
    root = ET.parse(path).getroot()
    found = []
    for item in root.iter("codeTemplateItem"):
        fields = {}
        for field in item.findall("field"):
            child = field[0] if len(field) else None
            # <null/> vale None; <String></String> vale ""
            if child is None or child.tag == "null":
                fields[field.get("name")] = None
            else:
                fields[field.get("name")] = child.text or ""
        found.append(Template(
            name=fields.get("renderString") or "",
            ctype=fields.get("contentType") or "text/any",
            text=fields.get("unparsedInsertString") or "",
            description=fields.get("descriptionString") or "",
            enabled=(fields.get("enabled") or "true") == "true",
            accelerator=fields.get("accelerator")))
    return found


def _xml_text(s: str) -> str:
    """Escape text as Oxygen does: & and <, and > only after ]]."""
    return s.replace("&", "&amp;").replace("<", "&lt;").replace("]]>", "]]&gt;")


def write_oxygen(templates: list[Template]) -> str:
    """The text of an Oxygen code templates file, byte for byte in Oxygen's format."""
    t6 = "\t" * 6
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<serialized xml:space="preserve">',
           "\t<serializableOrderedMap>",
           "\t\t<entry>",
           "\t\t\t<String>code-templates</String>",
           "\t\t\t<codeTemplateItem-array>"]

    def field(name, value):
        out.append(f'\t\t\t\t\t<field name="{name}">')
        out.append(t6 + value)
        out.append("\t\t\t\t\t</field>")

    for t in templates:
        out.append("\t\t\t\t<codeTemplateItem>")
        field("contentType", f"<String>{_xml_text(t.ctype)}</String>")
        field("unparsedInsertString", f"<String>{_xml_text(t.text)}</String>")
        field("descriptionString", f"<String>{_xml_text(t.description)}</String>")
        field("renderString", f"<String>{_xml_text(t.name)}</String>")
        field("enabled", f"<Boolean>{'true' if t.enabled else 'false'}</Boolean>")
        field("accelerator", "<null/>" if t.accelerator is None
              else f"<String>{_xml_text(t.accelerator)}</String>")
        out.append("\t\t\t\t</codeTemplateItem>")
    out += ["\t\t\t</codeTemplateItem-array>", "\t\t</entry>", "\t</serializableOrderedMap>",
            "</serialized>"]
    # Oxygen no pone salto de línea al final
    return "\n".join(out)


def oxygen_order(templates: list[Template]) -> list[Template]:
    """Templates in Oxygen's own order: by content type, then by name."""
    return sorted(templates, key=lambda t: (t.ctype, t.name))


# --- Plantillas de fábrica ---

def _signature(t: Template) -> str:
    return hashlib.sha256(t.text.encode("utf-8")).hexdigest()


def load_stock() -> set[tuple[str, str, str]]:
    """The stock templates of Oxygen, as (type, name, sha256 of the text)."""
    if not STOCK_FILE.exists():
        return set()
    data = json.loads(STOCK_FILE.read_text(encoding="utf-8"))
    return {(e["type"], e["name"], e["sha256"]) for e in data["templates"]}


def is_stock(t: Template, stock: set) -> bool:
    """A stock template that is still as Oxygen ships it (one edited counts as one's own)."""
    return (t.ctype, t.name, _signature(t)) in stock


# ---------------------------------------------------------------------------
# Variables de Oxygen: ${...}
# ---------------------------------------------------------------------------

@dataclass
class Var:
    """Una variable ${...}: su nombre y lo que va entre paréntesis (o None)."""
    raw: str          # todo lo que hay entre ${ y }
    name: str
    args: str | None


def _closing(text: str, start: int, opening: str, closing: str) -> int:
    """Index of the CLOSING that ends what starts at START, skipping quoted text
    and nested parentheses; -1 if there is none."""
    depth = 0
    quote = None
    i = start
    while i < len(text):
        c = text[i]
        if quote:
            if c == quote:
                quote = None
        elif c in "'\"":
            quote = c
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
        elif c == closing and depth == 0:
            return i
        i += 1
    return -1


def split_oxygen(text: str) -> list:
    """TEXT cut into literal strings and Var objects."""
    parts: list = []
    pos = 0
    while True:
        i = text.find("${", pos)
        if i < 0:
            break
        end = _closing(text, i + 2, "{", "}")
        if end < 0:
            # una ${ sin cerrar se queda como texto
            break
        if i > pos:
            parts.append(text[pos:i])
        raw = text[i + 2:end]
        m = re.match(r"\s*([A-Za-z_][\w.-]*)\s*(\()?", raw)
        if m and m.group(2):
            # el argumento: lo que hay entre el primer ( y el último )
            close = raw.rfind(")")
            parts.append(Var(raw, m.group(1), raw[m.end():close] if close >= m.end() else None))
        else:
            parts.append(Var(raw, raw.strip(), None))
        pos = end + 1
    if pos < len(text):
        parts.append(text[pos:])
    return parts


def _split_top(s: str, sep: str) -> list[str]:
    """S cut at each SEP that is not inside quotes or parentheses."""
    out, cur, depth, quote = [], [], 0, None
    for c in s:
        if quote:
            cur.append(c)
            if c == quote:
                quote = None
            continue
        if c in "'\"":
            quote = c
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
        elif c == sep and depth == 0:
            out.append("".join(cur))
            cur = []
            continue
        cur.append(c)
    out.append("".join(cur))
    return out


def _unquote(s: str) -> str | None:
    """The content of a string in single quotes, or None if S is not one."""
    s = s.strip()
    if len(s) >= 2 and s[0] == s[-1] == "'":
        return s[1:-1]
    return None


def parse_ask(args: str) -> dict | None:
    """The parts of ask(ARGS): message, type, values, default, id; None if they
    don't follow the documented form."""
    found: dict = {}
    pieces = [p.strip() for p in _split_top(args, ",")]
    if not pieces or _unquote(pieces[0]) is None:
        return None
    found["message"] = _unquote(pieces[0])
    for p in pieces[1:]:
        if p.startswith("@"):
            found["id"] = p[1:]
        elif p.startswith("(") and p.endswith(")"):
            values = []
            for pair in _split_top(p[1:-1], ";"):
                if not pair.strip():
                    continue
                kv = _split_top(pair, ":")
                real = _unquote(kv[0])
                shown = _unquote(kv[1]) if len(kv) == 2 else real
                if real is None or shown is None:
                    return None
                values.append((real, shown))
            found["values"] = values
        elif _unquote(p) is not None and "default" not in found:
            found["default"] = _unquote(p)
        elif re.fullmatch(r"[A-Za-z_]+", p) and "type" not in found and "default" not in found:
            found["type"] = p
        else:
            return None
    return found


def render_ask(a: dict) -> str:
    """ask(...) written back in Oxygen's documented form."""
    parts = [f"'{a['message']}'"]
    if "type" in a:
        parts.append(a["type"])
    if "values" in a:
        parts.append("(" + ";".join(f"'{r}':'{s}'" for r, s in a["values"]) + ")")
    if "default" in a:
        parts.append(f"'{a['default']}'")
    if "id" in a:
        parts.append("@" + a["id"])
    return "ask(" + ", ".join(parts) + ")"


# ---------------------------------------------------------------------------
# Elementos de Tempel en Python
# ---------------------------------------------------------------------------

class Sym(str):
    """A Lisp symbol (a str subclass, so it compares by name)."""

    def __repr__(self):
        return f"Sym({str(self)!r})"


def oxygen_to_elements(text: str) -> list:
    """The Tempel elements of an Oxygen template text."""
    out: list = []
    for part in split_oxygen(text):
        if isinstance(part, str):
            _literal(part, out)
            continue
        name, args = part.name, part.args
        if name == "caret" and args is None:
            out.append(Sym("q"))
        elif name == "selection" and args is None:
            out.append([Sym("ox-sel")])
        elif name == "id" and args is None:
            out.append([Sym("ox-id")])
        elif name == "xpath_eval" and args is not None:
            out.append([Sym("ox-xpath"), args])
        elif name == "date" and args is not None:
            out.append([Sym("ox-date"), args])
        elif name == "answer" and args is not None and args.strip().startswith("@"):
            out.append([Sym("ox-answer"), args.strip()[1:]])
        elif name == "ask" and args is not None and (a := parse_ask(args)) is not None:
            out.append(_ask_element(a, part.raw))
        else:
            # el resto (${user}, ${cfn}, ${env(X)}...) se guarda tal cual
            out.append([Sym("ox-var"), part.raw])
    return out


def _ask_element(a: dict, raw: str) -> list:
    """(ox-ask MESSAGE :type T :values ((R . S)...) :default D :id I [:raw RAW])."""
    elt: list = [Sym("ox-ask"), a["message"]]
    if "type" in a:
        elt += [Sym(":type"), a["type"]]
    if "values" in a:
        # _Cons es una tupla: recibe el par entero
        elt += [Sym(":values"), [_Cons((r, s)) for r, s in a["values"]]]
    if "default" in a:
        elt += [Sym(":default"), a["default"]]
    if "id" in a:
        elt += [Sym(":id"), a["id"]]
    # Si la forma no es la canónica, se guarda el original para la vuelta
    if render_ask(a) != raw:
        elt += [Sym(":raw"), raw]
    return elt


class _Cons(tuple):
    """A dotted pair (CAR . CDR)."""


def _literal(s: str, out: list) -> None:
    """Literal text: each newline, with the spaces that open the next line, becomes
    (ox-nl INDENT), which keeps the template's indentation relative to the line
    where it is inserted."""
    lines = s.split("\n")
    if lines[0]:
        out.append(lines[0])
    for line in lines[1:]:
        indent = re.match(r"[ \t]*", line).group(0)
        out.append([Sym("ox-nl"), indent])
        if line[len(indent):]:
            out.append(line[len(indent):])


# ---------------------------------------------------------------------------
# Escritura de Lisp
# ---------------------------------------------------------------------------

def lisp(x) -> str:
    """X written as Lisp."""
    if isinstance(x, Sym):
        return str(x)
    if isinstance(x, bool):
        return "t" if x else "nil"
    if isinstance(x, str):
        return lisp_string(x)
    if isinstance(x, int):
        return str(x)
    if isinstance(x, _Cons):
        return f"({lisp(x[0])} . {lisp(x[1])})"
    if isinstance(x, (list, tuple)):
        return "(" + " ".join(lisp(e) for e in x) + ")"
    if x is None:
        return "nil"
    raise TypeError(f"cannot write {x!r} as Lisp")


def lisp_string(s: str) -> str:
    """S as a Lisp string literal."""
    out = ['"']
    for c in s:
        if c in '"\\':
            out.append("\\" + c)
        elif c == "\n":
            out.append("\\n")
        elif c == "\t":
            out.append("\\t")
        elif ord(c) < 32 or ord(c) == 127:
            # control characters, as \xHH followed by "\ " to end the escape
            out.append(f"\\x{ord(c):x}\\ ")
        else:
            out.append(c)
    out.append('"')
    return "".join(out)


def tempel_name(name: str) -> str:
    """A name that can be typed in the buffer: lower case, words joined by '-'
    ('cit quote q ref' -> cit-quote-q-ref, '>>> app' -> app)."""
    s = re.sub(r"[\W_]+", "-", name.lower()).strip("-")
    if not s:
        s = "template"
    # un nombre que Lisp leería como número
    if re.fullmatch(r"[-+]?\d+(\.\d*)?", s):
        s = "t-" + s
    return s


# Tipo de Oxygen -> (modos de Emacs, tipo de archivo para :when o None)
TYPES = {
    "text/any": ("fundamental-mode", None),
    "text/xml": ("nxml-mode", None),
    "text/xsl": ("nxml-mode", "xsl"),
    "text/xsd": ("nxml-mode", "xsd"),
    "text/sch": ("nxml-mode", "sch"),
    "text/html": ("html-mode mhtml-mode html-ts-mode", None),
    "text/css": ("css-mode css-ts-mode", None),
    "text/less": ("less-css-mode", None),
    "text/json": ("js-json-mode json-ts-mode json-mode", None),
    "text/markdown": ("markdown-mode", None),
    "text/xquery": ("xquery-mode", None),
    "text/xpath": ("xquery-mode", None),
}
# Sección de las plantillas desactivadas: nunca se ofrecen en Emacs
DISABLED_SECTION = "fundamental-mode :when nil"


def section_of(t: Template) -> str:
    """The header of the Tempel section where T goes."""
    if not t.enabled:
        return DISABLED_SECTION
    modes, filetype = TYPES.get(t.ctype, ("fundamental-mode", None))
    if t.ctype not in TYPES:
        # tipo desconocido: solo en archivos con esa extensión
        filetype = t.ctype.split("/")[-1]
    if filetype:
        return f"{modes} :when (oxytempel-type-p {lisp_string(filetype)})"
    return modes


def _is_html(s: str) -> bool:
    return s.lstrip().lower().startswith("<html")


def html_to_text(s: str) -> str:
    """Plain text of an HTML description, for Tempel's :doc."""
    s = re.sub(r"(?i)<br\s*/?>|</p>|</li>", "\n", s)
    s = re.sub(r"(?i)<li>", "- ", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = s.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")
    return re.sub(r"\n\s*\n+", "\n", s).strip()


def template_to_lisp(t: Template, name: str) -> str:
    """One Tempel template, with what export needs to restore it in Oxygen."""
    elts = oxygen_to_elements(t.text)
    lines = []
    head = f"({name}"
    pad = " " * len(head)
    cur = head
    for e in elts:
        piece = lisp(e)
        # cada (ox-nl ...) abre una línea nueva, para que se lea como la plantilla
        if isinstance(e, list) and e and e[0] == "ox-nl":
            lines.append(cur)
            cur = pad
        cur += " " + piece
    lines.append(cur)
    plist = [(":oxygen-name", t.name), (":oxygen-type", t.ctype)]
    if t.accelerator:
        plist.append((":oxygen-key", t.accelerator))
    if t.description:
        if _is_html(t.description):
            plist.append((":doc", html_to_text(t.description)))
            plist.append((":oxygen-description", t.description))
        else:
            plist.append((":doc", t.description))
    for k, v in plist:
        lines.append(f"{pad} {k} {lisp_string(v)}")
    lines[-1] += ")"
    return "\n".join(lines)


def to_tempel(templates: list[Template], source: str = "") -> str:
    """The text of a Tempel file with TEMPLATES, grouped by section."""
    sections: dict[str, list[Template]] = {}
    for t in templates:
        sections.setdefault(section_of(t), []).append(t)
    today = datetime.date.today().isoformat()
    out = [";;; oxygen.eld --- plantillas de Oxygen para Tempel -*- mode: lisp-data; coding: utf-8 -*-",
           ";;",
           f";; Generado por oxytempel {VERSION} el {today}" + (f" a partir de {source}." if source else "."),
           ";; Se puede editar a mano; «oxytempel export» lo devuelve a Oxygen.",
           ";; Elements: q = ${caret}, (ox-sel) = ${selection}, (ox-id) = ${id},",
           ";; (ox-nl INDENT) = a newline, (ox-ask ...), (ox-xpath ...), (ox-date ...),",
           ";; (ox-var ...) = any other ${...}.  They need oxytempel.el.",
           ""]
    for header, group in sections.items():
        out += [header, ""]
        used: set[str] = set()
        for t in group:
            name = tempel_name(t.name)
            # dos plantillas con el mismo nombre en una sección: -2, -3...
            base, n = name, 2
            while name in used:
                name, n = f"{base}-{n}", n + 1
            used.add(name)
            out += [template_to_lisp(t, name), ""]
    return "\n".join(out)


# ---------------------------------------------------------------------------
# Lectura de Lisp (para export)
# ---------------------------------------------------------------------------

class LispError(ValueError):
    pass


_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "e": "\x1b", "s": " ", "a": "\a", "f": "\f",
            "b": "\b", "v": "\v", "d": "\x7f"}
_DELIMS = set("()[]\";'`,") | set(" \t\n\r\f")


def read_lisp(text: str) -> list:
    """All the forms of TEXT: symbols as Sym, strings as str, lists as list,
    dotted pairs as _Cons, 'X as [quote, X]."""
    pos = 0
    n = len(text)

    def skip():
        nonlocal pos
        while pos < n:
            c = text[pos]
            if c in " \t\n\r\f":
                pos += 1
            elif c == ";":
                # comentario hasta el fin de la línea
                while pos < n and text[pos] != "\n":
                    pos += 1
            else:
                break

    def form():
        nonlocal pos
        skip()
        if pos >= n:
            raise LispError("unexpected end of file")
        c = text[pos]
        if c in "([":
            close = ")" if c == "(" else "]"
            pos += 1
            items = []
            while True:
                skip()
                if pos >= n:
                    raise LispError("unclosed list")
                if text[pos] == close:
                    pos += 1
                    return items
                if text[pos] == "." and pos + 1 < n and text[pos + 1] in _DELIMS:
                    # par con punto: (A . B)
                    pos += 1
                    last = form()
                    skip()
                    if pos >= n or text[pos] != close:
                        raise LispError("bad dotted pair")
                    pos += 1
                    return _Cons((items[0] if len(items) == 1 else items, last))
                items.append(form())
        if c in ")]":
            raise LispError(f"unexpected {c!r} at {pos}")
        if c == '"':
            return string()
        if c in "'`":
            pos += 1
            return [Sym("quote"), form()]
        if c == ",":
            pos += 1
            if pos < n and text[pos] == "@":
                pos += 1
            return form()
        if text.startswith("#'", pos):
            pos += 2
            return [Sym("function"), form()]
        if c == "?":
            # carácter: ?a, ?\n
            pos += 1
            ch = text[pos]
            pos += 1
            if ch == "\\":
                ch = _ESCAPES.get(text[pos], text[pos])
                pos += 1
            return ord(ch)
        return atom()

    def string():
        nonlocal pos
        pos += 1
        out = []
        while pos < n:
            c = text[pos]
            if c == '"':
                pos += 1
                return "".join(out)
            if c == "\\":
                pos += 1
                e = text[pos]
                if e == "\n":
                    pos += 1
                elif e == "x":
                    m = re.match(r"[0-9a-fA-F]+", text[pos + 1:])
                    out.append(chr(int(m.group(0), 16)))
                    pos += 1 + len(m.group(0))
                    # "\ " cierra el escape sin añadir nada
                    if text.startswith("\\ ", pos):
                        pos += 2
                elif e in "uU":
                    size = 4 if e == "u" else 8
                    out.append(chr(int(text[pos + 1:pos + 1 + size], 16)))
                    pos += 1 + size
                elif e == " ":
                    pos += 1
                else:
                    out.append(_ESCAPES.get(e, e))
                    pos += 1
            else:
                out.append(c)
                pos += 1
        raise LispError("unclosed string")

    def atom():
        nonlocal pos
        out = []
        while pos < n and text[pos] not in _DELIMS:
            if text[pos] == "\\":
                pos += 1
            out.append(text[pos])
            pos += 1
        s = "".join(out)
        if re.fullmatch(r"[-+]?\d+", s):
            return int(s)
        return Sym(s)

    forms = []
    while True:
        skip()
        if pos >= n:
            return forms
        forms.append(form())


def read_tempel(text: str) -> list[tuple[list[str], object, list]]:
    """The sections of a Tempel file: (modes, :when condition or None, templates)."""
    data = read_lisp(text)
    sections = []
    i = 0
    while i < len(data):
        modes: list[str] = []
        cond = None
        while i < len(data) and isinstance(data[i], Sym) and not data[i].startswith(":"):
            modes.append(str(data[i]))
            i += 1
        while i < len(data) and isinstance(data[i], Sym) and data[i].startswith(":"):
            if data[i] == ":when" and i + 1 < len(data):
                cond = data[i + 1]
            i += 2
        templates = []
        while i < len(data) and isinstance(data[i], list):
            templates.append(data[i])
            i += 1
        if not modes and not templates:
            raise LispError(f"unexpected {data[i]!r} in the template file")
        sections.append((modes, cond, templates))
    return sections


# ---------------------------------------------------------------------------
# Tempel -> Oxygen
# ---------------------------------------------------------------------------

# Modo de Emacs -> tipo de Oxygen (para plantillas que no vinieron de Oxygen)
MODE_TYPES = {
    "fundamental-mode": "text/any", "nxml-mode": "text/xml", "xml-mode": "text/xml",
    "html-mode": "text/html", "mhtml-mode": "text/html", "html-ts-mode": "text/html",
    "css-mode": "text/css", "css-ts-mode": "text/css", "less-css-mode": "text/less",
    "js-json-mode": "text/json", "json-ts-mode": "text/json", "json-mode": "text/json",
    "markdown-mode": "text/markdown", "gfm-mode": "text/markdown",
    "xquery-mode": "text/xquery",
}
# Formato de fecha: format-time-string -> SimpleDateFormat de Java
TIME_CODES = {"%Y": "yyyy", "%y": "yy", "%m": "MM", "%d": "dd", "%e": "d", "%H": "HH",
              "%M": "mm", "%S": "ss", "%b": "MMM", "%B": "MMMM", "%a": "EEE", "%A": "EEEE",
              "%F": "yyyy-MM-dd", "%T": "HH:mm:ss", "%z": "Z", "%%": "%"}


def _plist(template: list) -> dict:
    """The properties (:key value ...) at the end of a template."""
    for i, x in enumerate(template):
        if isinstance(x, Sym) and x.startswith(":"):
            rest = template[i:]
            return {str(rest[j]): rest[j + 1] for j in range(0, len(rest) - 1, 2)}
    return {}


def _body(template: list) -> list:
    """The elements of a template, without its name and properties."""
    out = []
    for x in template[1:]:
        if isinstance(x, Sym) and x.startswith(":"):
            break
        out.append(x)
    return out


def _element_plist(elt: list) -> dict:
    return {str(elt[j]): elt[j + 1] for j in range(0, len(elt) - 1, 2)
            if isinstance(elt[j], Sym) and elt[j].startswith(":")}


def java_date(fmt: str) -> str | None:
    """A format-time-string format as a Java date pattern, or None."""
    out, i = [], 0
    while i < len(fmt):
        if fmt[i] == "%":
            code = fmt[i:i + 2]
            if code not in TIME_CODES:
                return None
            out.append(TIME_CODES[code])
            i += 2
        else:
            # las letras van entre comillas en Java
            j = i
            while j < len(fmt) and fmt[j] != "%":
                j += 1
            lit = fmt[i:j]
            out.append(f"'{lit}'" if re.search(r"[A-Za-z]", lit) else lit)
            i = j
    return "".join(out)


class Exporter:
    """Turns the elements of one Tempel template into Oxygen text."""

    def __init__(self, name: str, warn):
        self.name = name
        self.warn = warn
        self.asked: set[str] = set()   # campos con nombre ya preguntados
        self.messages: dict[str, str] = {}  # mensajes de (P ...), para el primer uso
        self.has_caret = False
        self.out: list[str] = []

    def run(self, body: list) -> str:
        # sin q, el primer campo de Tempel es donde queda el cursor
        self.has_caret = _contains(body, "q")
        self.first_field = not self.has_caret
        for e in body:
            self.element(e)
        return "".join(self.out)

    def field(self, text=""):
        """An unnamed field: the caret if it is the first one and there is no q."""
        if self.first_field:
            self.first_field = False
            self.out.append("${caret}")
        self.out.append(text)

    def named(self, name: str, default: str | None = None, message: str | None = None):
        """A named field: asked the first time, its answer reused after."""
        if name in self.asked:
            self.out.append(f"${{answer(@{name})}}")
            return
        self.asked.add(name)
        a = {"message": message or self.messages.get(name) or name, "type": "generic"}
        if default:
            a["default"] = default
        a["id"] = name
        self.out.append("${" + render_ask(a) + "}")

    def element(self, e):
        out = self.out
        if isinstance(e, str) and not isinstance(e, Sym):
            out.append(e)
        elif isinstance(e, int):
            self.warn(f"{self.name}: number {e} ignored")
        elif isinstance(e, Sym):
            s = str(e)
            if s == "q":
                out.append("${caret}")
            elif s in ("r", "r>"):
                out.append("${selection}")
            elif s == "p":
                self.field()
            elif s in ("n", "n>"):
                out.append("\n")
            elif s in (">", "&", "%", "o", "nil"):
                pass
            else:
                # un símbolo suelto es el valor de un campo con nombre
                self.named(s)
        elif isinstance(e, list) and e:
            self.compound(e)

    def compound(self, e: list):
        head = str(e[0]) if isinstance(e[0], Sym) else None
        out = self.out
        if head == "ox-nl":
            out.append("\n" + (e[1] if len(e) > 1 else ""))
        elif head == "ox-sel":
            out.append("${selection}")
        elif head == "ox-id":
            out.append("${id}")
        elif head == "ox-xpath":
            out.append(f"${{xpath_eval({e[1]})}}")
        elif head == "ox-date":
            out.append(f"${{date({e[1]})}}")
        elif head == "ox-answer":
            out.append(f"${{answer(@{e[1]})}}")
        elif head == "ox-var":
            out.append("${" + e[1] + "}")
        elif head == "ox-ask":
            p = _element_plist(e[2:])
            if ":raw" in p:
                out.append("${" + p[":raw"] + "}")
                return
            a = {"message": e[1]}
            if ":type" in p:
                a["type"] = p[":type"]
            if ":values" in p:
                a["values"] = [(v[0], v[1]) for v in p[":values"]]
            if ":default" in p:
                a["default"] = p[":default"]
            if ":id" in p:
                a["id"] = p[":id"]
            out.append("${" + render_ask(a) + "}")
        elif head == "s" and len(e) > 1:
            self.named(str(e[1]))
        elif head in ("p", "P", "r", "r>"):
            self.prompt(head, e[1:])
        elif head == "l":
            for x in e[1:]:
                self.element(x)
        elif head == "quote":
            self.element(e[1])
        else:
            self.form(e)

    def prompt(self, head: str, args: list):
        """(p PROMPT NAME NOINSERT) and its relatives."""
        prompt = args[0] if args else None
        name = str(args[1]) if len(args) > 1 and isinstance(args[1], Sym) and args[1] != "nil" else None
        if head in ("r", "r>"):
            self.out.append("${selection}")
            if name:
                self.asked.add(name)
            return
        if prompt is not None and not isinstance(prompt, str):
            # (p FORM ...): el valor calculado, si se sabe traducir
            value = self._form_text(prompt)
            if value is None:
                self.warn(f"{self.name}: field form {lisp(prompt)} has no Oxygen equivalent")
                value = ""
            if name:
                self.asked.add(name)
            self.field(value)
            return
        if name:
            noinsert = head == "P" or (len(args) > 2 and args[2] not in (Sym("nil"), None))
            if noinsert:
                # Oxygen no pregunta sin insertar: se pregunta en el primer uso del nombre
                self.messages[name] = prompt
                return
            self.named(name, prompt if prompt else None)
        else:
            self.field(prompt or "")

    def _form_text(self, f) -> str | None:
        """The Oxygen text of a Lisp form, when there is a known one."""
        if not isinstance(f, list) or not f:
            return None
        head = str(f[0])
        if head in ("nv-random-id", "oxytempel-id"):
            return "${id}"
        if head == "list" and len(f) == 3 and f[1] == [Sym("quote"), Sym("l")]:
            # (list 'l (nv-random-id)): el id fijo de las plantillas a mano
            return self._form_text(f[2])
        if head == "format-time-string" and len(f) >= 2 and isinstance(f[1], str):
            pattern = java_date(f[1])
            return f"${{date({pattern})}}" if pattern else None
        if head in ("user-login-name", "user-full-name"):
            return "${user}"
        if head == "buffer-file-name":
            return "${cf}"
        return None

    def form(self, f: list):
        text = self._form_text(f)
        if text is None:
            self.warn(f"{self.name}: form {lisp(f)} has no Oxygen equivalent; left out")
        else:
            self.out.append(text)


def _contains(body, sym: str) -> bool:
    for e in body:
        if isinstance(e, Sym) and e == sym:
            return True
        if isinstance(e, list) and _contains(e, sym):
            return True
    return False


def _section_type(modes: list[str], cond) -> str | None:
    """The Oxygen type of a section of templates not made by import."""
    if isinstance(cond, list) and len(cond) == 2 and cond[0] == "oxytempel-type-p":
        return f"text/{cond[1]}"
    for m in modes:
        if m in MODE_TYPES:
            return MODE_TYPES[m]
    return None


def from_tempel(text: str, warn=lambda s: None, only_oxygen: bool = False) -> list[Template]:
    """The templates of a Tempel file as Oxygen templates.  Sections whose mode
    has no Oxygen type are left out, with a warning."""
    found = []
    for modes, cond, templates in read_tempel(text):
        disabled = cond == Sym("nil")
        stype = _section_type(modes, cond)
        for tpl in templates:
            if not tpl or not isinstance(tpl[0], Sym):
                continue
            p = _plist(tpl)
            if only_oxygen and ":oxygen-name" not in p:
                continue
            ctype = p.get(":oxygen-type") or stype
            if ctype is None:
                warn(f"{tpl[0]}: mode {' '.join(modes)} has no Oxygen content type; left out")
                continue
            name = p.get(":oxygen-name") or str(tpl[0])
            body = Exporter(name, warn).run(_body(tpl))
            if ":oxygen-description" in p:
                desc = p[":oxygen-description"]
            else:
                desc = p.get(":doc") or ""
            found.append(Template(name=name, ctype=ctype, text=body, description=desc,
                                  enabled=not disabled, accelerator=p.get(":oxygen-key")))
    return found


# ---------------------------------------------------------------------------
# XPath (lo que llama Emacs)
# ---------------------------------------------------------------------------

# Prefijos que se declaran si el documento no los declara
KNOWN_PREFIXES = {
    "tei": "http://www.tei-c.org/ns/1.0",
    "xs": "http://www.w3.org/2001/XMLSchema",
    "xsl": "http://www.w3.org/1999/XSL/Transform",
    "xi": "http://www.w3.org/2001/XInclude",
    "xlink": "http://www.w3.org/1999/xlink",
    "xhtml": "http://www.w3.org/1999/xhtml",
    "mml": "http://www.w3.org/1998/Math/MathML",
    "svg": "http://www.w3.org/2000/svg",
    "sch": "http://purl.oclc.org/dsdl/schematron",
    "mei": "http://www.music-encoding.org/ns/mei",
}


def xpath_eval(document: str, expressions: list[str], base_uri: str | None = None) -> list[dict]:
    """Evaluate each expression on DOCUMENT with Saxon: [{"value": ...} or {"error": ...}].
    As in Oxygen, unprefixed names are in the namespace of the root element."""
    try:
        from saxonche import PySaxonProcessor
    except ImportError:
        return [{"error": "saxonche is not installed (pip install saxonche)"} for _ in expressions]
    with PySaxonProcessor(license=False) as proc:
        try:
            builder = proc.new_document_builder()
            if base_uri:
                # (en saxonche 13, base_uri ya no se puede asignar)
                builder.set_base_uri(base_uri)
            doc = builder.parse_xml(xml_text=document)
        except Exception as e:  # noqa: BLE001 (Saxon lanza excepciones de todo tipo)
            msg = f"the document is not well-formed: {e}"
            return [{"error": msg} for _ in expressions]
        xp = proc.new_xpath_processor()
        xp.set_context(xdm_item=doc)
        # los espacios de nombres que declara la raíz, y luego los conocidos
        prefixes = xp.evaluate("for $p in in-scope-prefixes(/*) return "
                               "concat($p, ' ', namespace-uri-for-prefix($p, /*))")
        declared = {}
        if prefixes is not None:
            for item in prefixes:
                p, _, uri = item.string_value.partition(" ")
                declared[p] = uri
        for p, uri in KNOWN_PREFIXES.items():
            declared.setdefault(p, uri)
        root_ns = xp.evaluate_single("namespace-uri(/*)")
        for p, uri in declared.items():
            if p and p != "xml":
                xp.declare_namespace(p, uri)
        if root_ns is not None and root_ns.string_value:
            xp.declare_namespace("", root_ns.string_value)
        results = []
        for expr in expressions:
            try:
                value = xp.evaluate(expr)
                text = "" if value is None else " ".join(i.string_value for i in value)
                results.append({"value": text})
            except Exception as e:  # noqa: BLE001
                results.append({"error": f"{expr}: {e}"})
        return results


# ---------------------------------------------------------------------------
# Órdenes
# ---------------------------------------------------------------------------

class Failure(Exception):
    """Un error que se le dice al usuario tal cual, sin más."""


# Los modificadores de Oxygen, como los muestra en sus menús (M1 es Command en macOS)
MODIFIERS = {"ctrl": "Ctrl", "control": "Ctrl", "alt": "Alt", "shift": "Shift", "meta": "Meta",
             "M1": "Ctrl", "M2": "Shift", "M3": "Alt"}
# The prefix of the keys in Emacs, unless changed (oxytempel-key-prefix)
KEY_PREFIX = "C-c C-y"


def shortcut(accelerator: str) -> str:
    """ACCELERATOR ("ctrl alt E", "M1 B") as Oxygen shows it: Ctrl+Alt+E."""
    *mods, last = accelerator.split()
    return "+".join([MODIFIERS.get(m, m) for m in mods] + [last.upper() if len(last) == 1 else last])


def emacs_key(accelerator: str | None) -> str | None:
    """The key that oxytempel.el binds for ACCELERATOR, with the usual prefix; None if none."""
    last = (accelerator or "").split()[-1:] or [""]
    # only a letter (or a sign): F12 and the other special keys get none
    return f"{KEY_PREFIX} {last[0].lower()}" if len(last[0]) == 1 else None


def oxygen_settings() -> list[Path]:
    """Oxygen's settings files in ~/.com.oxygenxml, the newest version first."""
    def version(p: Path) -> tuple:
        m = re.search(r"(\d+(?:\.\d+)*)\.xml$", p.name)
        return tuple(int(n) for n in m.group(1).split(".")) if m else ()
    folder = Path.home() / ".com.oxygenxml"
    return sorted(folder.glob("oxy*OptionsSa*.xml"), key=version, reverse=True)


def _source(arg: str | None) -> Path:
    """The Oxygen file to read: ARG, or else the newest settings file."""
    if arg:
        return Path(arg).expanduser()
    found = oxygen_settings()
    if not found:
        raise Failure("no file given, and no Oxygen settings file (oxyOptionsSa*.xml) "
                      "in ~/.com.oxygenxml")
    _note(f"reading {_home(found[0])}")
    return found[0]


def _home(p: Path | str) -> str:
    """P with ~ for the home folder, as it is shown."""
    s, home = str(p), str(Path.home())
    return "~" + s[len(home):] if s == home or s.startswith(home + os.sep) else s


def _read_templates(path: Path) -> list[Template]:
    """The templates of PATH, with an error that names the file."""
    try:
        templates = read_oxygen(path)
    except ET.ParseError as e:
        raise Failure(f"{path}: not an XML file ({e})") from None
    if not templates:
        _note(f"no code templates in {path} (it should be Oxygen's settings file, "
              "or an export of its Code Templates)")
    return templates


def _color(stream) -> bool:
    """Whether STREAM gets colours: a terminal, and no NO_COLOR."""
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("FORCE_COLOR"):
        return True
    return stream.isatty() and os.environ.get("TERM") != "dumb"


def _paint(s: str, code: str, on: bool) -> str:
    return f"\033[{code}m{s}\033[0m" if on else s


def _note(message: str) -> None:
    """A message for the user, on standard error."""
    print(f"oxytempel: {message}", file=sys.stderr)


def _write(text: str, out: str | None) -> None:
    if out in (None, "-"):
        sys.stdout.write(text)
        if not text.endswith("\n"):
            sys.stdout.write("\n")
    else:
        Path(out).expanduser().write_text(text, encoding="utf-8")


def _backup(out: str | None) -> Path | None:
    """Copy OUT to OUT~ before it is written over; the copy, or None."""
    if out in (None, "-"):
        return None
    path = Path(out).expanduser()
    if not path.is_file():
        return None
    backup = path.with_name(path.name + "~")
    shutil.copy2(path, backup)
    return backup


def clashes(templates: list[Template]) -> list[str]:
    """Warnings for shortcuts that end in the same letter in the same Emacs section."""
    seen: dict[tuple[str, str], Template] = {}
    out = []
    for t in templates:
        key = emacs_key(t.accelerator) if t.enabled else None
        if not key:
            continue
        first = seen.setdefault((section_of(t), key), t)
        if first is not t:
            out.append(f"{shortcut(first.accelerator)} ({first.name}) and "
                       f"{shortcut(t.accelerator)} ({t.name}) both give {key}: "
                       "in Emacs only one of them keeps it")
    return out


def cmd_import(args) -> int:
    source = _source(args.file)
    templates = _read_templates(source)
    stock = load_stock()
    if not args.all and not stock:
        _note("no list of stock templates found; importing all of them")
    chosen = [t for t in templates if args.all or not is_stock(t, stock)]
    for w in clashes(chosen):
        _note(w)
    backup = _backup(args.output)
    _write(to_tempel(chosen, source.name), args.output)
    if args.output not in (None, "-"):
        left = len(templates) - len(chosen)
        print(f"{len(chosen)} templates written to {_home(args.output)} ({left} stock ones left out)",
              file=sys.stderr)
        keys = sorted({k[-1] for t in chosen if t.enabled and (k := emacs_key(t.accelerator))})
        if keys:
            print(f"keys under {KEY_PREFIX}: {' '.join(keys)}", file=sys.stderr)
        if backup:
            print(f"the previous file is in {backup.name}", file=sys.stderr)
    return 0


def cmd_export(args) -> int:
    warnings: list[str] = []
    found = []
    for f in args.files:
        path = Path(f).expanduser()
        try:
            found += from_tempel(path.read_text(encoding="utf-8"), warnings.append,
                                 only_oxygen=args.only_oxygen)
        except LispError as e:
            raise Failure(f"{f}: {e}") from None
    for w in warnings:
        _note(w)
    _write(write_oxygen(oxygen_order(found)), args.output)
    if args.output not in (None, "-"):
        print(f"{len(found)} templates written to {_home(args.output)}", file=sys.stderr)
    return 0


def cmd_list(args) -> int:
    stock = load_stock()
    rows = []
    own_count = stock_count = 0
    for t in _read_templates(_source(args.file)):
        own = not is_stock(t, stock)
        own_count += own
        stock_count += not own
        if own or args.all:
            key = emacs_key(t.accelerator) if t.enabled else None
            rows.append(("own" if own else "stock", t.ctype, t.name,
                         shortcut(t.accelerator) if t.accelerator else "", key or ""))
    # aligned columns; no padding after the last one
    widths = [max((len(r[i]) for r in rows), default=0) for i in range(5)]
    color = _color(sys.stdout)
    for r in rows:
        cells = [r[i].ljust(widths[i]) for i in range(5)]
        cells[0] = _paint(cells[0], "32" if r[0] == "own" else "2", color)
        cells[4] = _paint(cells[4], "1", color and bool(r[4]))
        print("  ".join(cells).rstrip())
    if args.all:
        print(f"{own_count} own templates, {stock_count} stock ones", file=sys.stderr)
    else:
        print(f"{own_count} own templates ({stock_count} stock ones not listed; --all lists them)",
              file=sys.stderr)
    return 0


def cmd_xpath(args) -> int:
    document = sys.stdin.read()
    json.dump(xpath_eval(document, args.expressions, args.base_uri), sys.stdout, ensure_ascii=False)
    sys.stdout.write("\n")
    return 0


def cmd_install(args) -> int:
    dest = Path(args.folder).expanduser()
    dest.mkdir(parents=True, exist_ok=True)
    for src in (HERE / "lisp" / "oxytempel.el", Path(__file__).resolve()):
        shutil.copy2(src, dest / src.name)
        print(f"copied {src.name} to {_home(dest)}", file=sys.stderr)
    return 0


def main(argv=None) -> int:
    if sys.version_info < (3, 14):
        print("oxytempel needs Python 3.14 or later", file=sys.stderr)
        return 2
    # suggest_on_error: "oxytempel imprt" suggests "import"
    parser = argparse.ArgumentParser(prog="oxytempel", description=DESCRIPTION,
                                     suggest_on_error=True)
    parser.add_argument("--version", action="version", version=f"oxytempel {VERSION}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("import", help=HELP_IMPORT, description=HELP_IMPORT)
    p.add_argument("file", nargs="?", help=HELP_FILE)
    p.add_argument("-o", "--output", help="the Tempel file to write (default: standard output); "
                                          "an old one is kept as OUTPUT~")
    p.add_argument("--all", action="store_true", help="also import Oxygen's stock templates")
    p.set_defaults(func=cmd_import)

    p = sub.add_parser("export", help=HELP_EXPORT, description=HELP_EXPORT)
    p.add_argument("files", nargs="+", metavar="FILE", help="Tempel files (.eld)")
    p.add_argument("-o", "--output", help="the Oxygen file to write (default: standard output)")
    p.add_argument("--only-oxygen", action="store_true",
                   help="only the templates that came from Oxygen (those with :oxygen-name)")
    p.set_defaults(func=cmd_export)

    p = sub.add_parser("list", help=HELP_LIST, description=HELP_LIST)
    p.add_argument("file", nargs="?", help=HELP_FILE)
    p.add_argument("--all", action="store_true", help="also list the stock templates")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("xpath", help=HELP_XPATH, description=HELP_XPATH)
    p.add_argument("expressions", nargs="+", metavar="EXPR")
    p.add_argument("--base-uri", help="the document's location, for relative URIs")
    p.set_defaults(func=cmd_xpath)

    p = sub.add_parser("install", help=HELP_INSTALL, description=HELP_INSTALL)
    p.add_argument("folder", help="the folder (e.g. ~/.emacs.d/lisp)")
    p.set_defaults(func=cmd_install)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except Failure as e:
        _note(str(e))
    # los errores de archivos, con el nombre y en pocas palabras
    except FileNotFoundError as e:
        _note(f"{e.filename}: no such file")
    except IsADirectoryError as e:
        _note(f"{e.filename}: a folder, not a file")
    except PermissionError as e:
        _note(f"{e.filename}: permission denied")
    except OSError as e:
        _note(f"{e.filename}: {e.strerror}" if e.filename else str(e))
    except (ET.ParseError, LispError) as e:
        _note(str(e))
    return 1


if __name__ == "__main__":
    sys.exit(main())
