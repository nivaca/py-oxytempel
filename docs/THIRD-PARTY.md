Open-source software used by py-oxytempel
=========================================

py-oxytempel is free software, under the GNU General Public License,
version 3 or later (GPL-3.0-or-later).  It is made of its own files only:
no code of the programs below is copied into this repository.  They are
installed separately, and each keeps its own licence.

What the program runs with
--------------------------

| Software | What it is used for | Licence |
|---|---|---|
| [Python](https://www.python.org/) 3.14 or later, with its standard library | The language of `oxytempel.py` | Python Software Foundation License (PSF-2.0) |
| [GNU Emacs](https://www.gnu.org/software/emacs/) 29.1 or later | Runs `lisp/oxytempel.el` | GPL-3.0-or-later |
| [Tempel](https://github.com/minad/tempel), by Daniel Mendler | The template package that `oxytempel.el` extends and whose file format `oxytempel.py` writes and reads | GPL-3.0-or-later |
| [compat](https://github.com/emacs-compat/compat), by Daniel Mendler and others | Needed by Tempel | GPL-3.0-or-later |
| [saxonche](https://pypi.org/project/saxonche/) (SaxonC-HE, by Saxonica), optional | Evaluates `${xpath_eval(...)}` with XPath 3.1 | Mozilla Public License 2.0 (MPL-2.0) |

What was learnt from other projects
-----------------------------------

- **Tempel**, by Daniel Mendler, <https://github.com/minad/tempel>,
  GPL-3.0-or-later.  Its source, `tempel.el`, was read (not copied) to
  learn the format of its template files (sections by mode, the `:when`
  condition, the properties `:doc` and `:ann`), the elements a template
  may contain, the hook `tempel-user-elements`, and how `tempel--insert`
  handles the region and the fields.  `oxytempel.el` puts an advice around
  `tempel--insert`, an internal function of Tempel, so it depends on its
  arguments staying `(TEMPLATE REGION)`.

Oxygen XML Editor, by Syncro Soft, is proprietary software, and none of its code
is part of py-oxytempel.  The format of its code templates file was taken
from a file exported by Oxygen and from its manual page *Code Templates
Preferences*; the list in `data/oxygen-stock.json` names its stock
templates (type, name and a checksum of the text), not their text.  The
test file `tests/data/code-templates.xml` is a whole file exported by
Oxygen, so it does hold the text of those stock templates; it is kept
only for the tests.

What makes the pictures of the tutorial
---------------------------------------

`tools/screenshots.py` makes the pictures of `docs/TUTORIAL.md` with
these programs; none of them is needed to use py-oxytempel.

| Software | What it is used for | Licence |
|---|---|---|
| [Vertico](https://github.com/minad/vertico), by Daniel Mendler | The lists in the minibuffer | GPL-3.0-or-later |
| [Corfu](https://github.com/minad/corfu), by Daniel Mendler | The list of templates at the cursor | GPL-3.0-or-later |
| [Modus themes](https://protesilaos.com/emacs/modus-themes), by Protesilaos Stavrou, part of GNU Emacs | The colours (Modus Operandi) | GPL-3.0-or-later |
| [DejaVu fonts](https://dejavu-fonts.github.io/) | The font (DejaVu Sans Mono) | Bitstream Vera Fonts licence, and public domain |
| [Xvfb](https://www.x.org/), of the X.Org project | A screen without a monitor, where Emacs runs | MIT |
| [xdotool](https://github.com/jordansissel/xdotool), by Jordan Sissel | Opens the menu and presses keys from outside Emacs | BSD-3-Clause |
| [ImageMagick](https://imagemagick.org/) | Takes the screenshots and trims them | ImageMagick License |

What is used to test and release it
-----------------------------------

| Software | What it is used for | Licence |
|---|---|---|
| Python's `unittest` | The Python tests | PSF-2.0 |
| ERT, part of GNU Emacs | The Emacs tests, in `tests/oxytempel-tests.el` | GPL-3.0-or-later |
| [GnuPG](https://gnupg.org/) | Signs the release files and the tag, and checks the signatures | GPL-3.0-or-later |
| [RPM](https://rpm.org/) (rpm-build, rpm-sign) | Builds and signs the RPM, and checks its signature | GPL-2.0-or-later |
