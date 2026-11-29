#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
# This file is part of py-oxytempel. See the LICENSE file for details.
"""Escribe data/oxygen-stock.json, la lista de plantillas de fábrica de Oxygen.

    python3 tools/stock.py ARCHIVO.xml [--own TIPO:NOMBRE ...]

Toma como de fábrica las plantillas de ARCHIVO que tienen descripción: todas
las que trae Oxygen la tienen, y las propias casi nunca.  Las propias que sí
la tienen se nombran con --own (p. ej. --own text/xml:date_time).  De cada una
guarda el tipo, el nombre y el SHA-256 del texto, de modo que una plantilla de
fábrica editada después cuenta como propia.
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import oxytempel  # noqa: E402


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="tools/stock.py",
                                     description="Write the list of Oxygen's stock templates.")
    parser.add_argument("file", help="a code templates file exported by Oxygen")
    parser.add_argument("--own", action="append", default=[], metavar="TYPE:NAME",
                        help="a template with a description that is not a stock one")
    parser.add_argument("-o", "--output", default=str(oxytempel.STOCK_FILE))
    args = parser.parse_args(argv)
    own = {tuple(s.split(":", 1)) for s in args.own}
    stock = []
    for t in oxytempel.read_oxygen(Path(args.file)):
        # con descripción y no nombrada como propia
        if t.description and (t.ctype, t.name) not in own:
            stock.append({"type": t.ctype, "name": t.name, "sha256": oxytempel._signature(t)})
    data = {"comment": "Stock code templates of Oxygen XML Editor (type, name, SHA-256 of the "
                       "text), written by tools/stock.py.",
            "templates": stock}
    Path(args.output).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n",
                                 encoding="utf-8")
    print(f"{len(stock)} stock templates written to {args.output}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
