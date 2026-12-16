# py-oxytempel — Oxygen XML Editor code templates in Emacs (Tempel), and back

*(Español: [README_es.md](README_es.md))*

**Version 0.1.7** (`python3 oxytempel.py --version`)

`oxytempel.py` reads the code templates file that Oxygen XML Editor exports
and writes a template file for [Tempel](https://github.com/minad/tempel),
the Emacs template package. It can also do the reverse: it writes, from
Tempel files, a file that Oxygen can import. `lisp/oxytempel.el` makes
the converted templates behave in Emacs as they did in Oxygen: the
selection is wrapped, `${id}` gives a new id, `${ask(...)}` asks in the
minibuffer, `${xpath_eval(...)}` is computed on the document with Saxon,
the cursor ends at `${caret}`, and the templates with a shortcut get a
key.

Oxygen's stock templates (309 of them, in `data/oxygen-stock.json`) are left out unless `--all`
is given, so only one's own templates are imported.

A step-by-step guide for the Emacs user is in
[docs/EMACS.md](docs/EMACS.md); a tutorial with pictures, which goes
through a sample document step by step, in
[docs/TUTORIAL.md](docs/TUTORIAL.md); and a cheatsheet, one page for Emacs and
one for the command line, in
[docs/cheatsheet/oxytempel-cheatsheet.pdf](docs/cheatsheet/oxytempel-cheatsheet.pdf).
Everything, with each option and key, is in the user manual,
[docs/MANUAL_en.pdf](docs/MANUAL_en.pdf) (in Spanish,
[docs/MANUAL_es.pdf](docs/MANUAL_es.pdf)); its source is
`docs/MANUAL_en.tex`, which `latexmk` builds with LuaLaTeX in `docs/`.

## Requirements

- Python 3.14 or later.
- Emacs 29.1 or later, with Tempel.
- [saxonche](https://pypi.org/project/saxonche/) (`pip install saxonche`),
  only for templates that use `${xpath_eval(...)}`.

## Installing

### In Emacs, with straight.el

[straight.el](https://github.com/radian-software/straight.el) installs the
Emacs side from the repository, and Tempel with it:

```elisp
(use-package tempel
  :straight t)

(use-package oxytempel
  :straight (:host github :repo "nivaca/py-oxytempel")
  :hook (nxml-mode . oxytempel-mode))   ; with the first XML file
```

No `:files` is needed: straight.el finds `lisp/oxytempel.el` by itself,
and `oxytempel.el` finds `oxytempel.py` in the same clone, so the
`${xpath_eval(...)}` templates work with no more installing.  The same
clone gives the
command line, `~/.emacs.d/straight/repos/py-oxytempel/oxytempel.py`.  To
update: `M-x straight-pull-package RET oxytempel`, and restart Emacs.

### From the RPM, on Fedora

From the release's RPM (signed; import the key first):

```sh
sudo rpm --import RPM-GPG-KEY-py-oxytempel
sudo dnf install ./py-oxytempel-0.1.7-1.fc45.noarch.rpm
```

It installs the command `oxytempel` and puts `oxytempel.el` in Emacs's
`site-lisp`.

### By hand

Run `oxytempel.py` from the source (`.zip` or `.tar.gz` of the release),
and copy the Emacs files with `install`, as below. Every file of a release has its
signature (`FILE.asc`), and `SHA256SUMS` is signed too:

```sh
gpg --import RPM-GPG-KEY-py-oxytempel
gpg --verify SHA256SUMS.asc && sha256sum -c SHA256SUMS
```

The code and the releases are on
[GitHub](https://github.com/nivaca/py-oxytempel). Every release since
0.1.3 is also kept on Zenodo, with the source and the same signed files:
[10.5281/zenodo.25062493](https://doi.org/10.5281/zenodo.25062493) (this
DOI always leads to the newest version).

## Usage

Export the templates from Oxygen (*Options > Preferences > Editor >
Templates > Code Templates > Export*), or use Oxygen's settings file as it
is (on Linux, `~/.com.oxygenxml/oxyOptionsSa29.0.xml`), then:

```sh
python3 oxytempel.py list "code templates.xml"         # what is one's own
python3 oxytempel.py import "code templates.xml" -o ~/.emacs.d/oxygen.eld
python3 oxytempel.py install ~/.emacs.d/lisp           # oxytempel.el and .py
```

(with the RPM, `oxytempel` in place of `python3 oxytempel.py`; with
straight.el, the `oxytempel.py` of its clone; in both cases, no
`install`).  Without a file, `list` and `import` read the newest settings
file in `~/.com.oxygenxml`; `import` keeps the file it replaces as
`oxygen.eld~`.  In the Emacs configuration, with straight.el, the
`use-package` form above is enough; otherwise:

```elisp
(add-to-list 'load-path "~/.emacs.d/lisp")   ; not needed with the RPM
(require 'oxytempel)
(oxytempel-mode 1)
```

The mode adds `oxytempel-templates-file` (by default `oxygen.eld` in
`user-emacs-directory`) to `tempel-path`. Insert templates with
`tempel-complete`, `tempel-expand` or `tempel-insert`, as any other
Tempel template; to wrap text, select it first.  In a graphical Emacs,
XML buffers have an *Oxygen* menu with the templates and the commands;
`M-x oxytempel-list-templates` shows the templates of the buffer with
their keys, and `M-x oxytempel-import` imports them again from Oxygen
and binds the new keys at once.  `C-c C-y #` lists the `xml:id`s of the
document and inserts a reference to one, as Oxygen does after `#`.

Back to Oxygen:

```sh
python3 oxytempel.py export ~/.emacs.d/oxygen.eld -o back.xml
```

(or `M-x oxytempel-export`) and import `back.xml` in the same preferences
page. Templates written by
hand in Tempel can be exported too (their fields become `${ask}` and
`${answer}`, `r` becomes `${selection}`, the first field or `q` becomes
`${caret}`); what has no equivalent in Oxygen is left out with a warning.

## What each Oxygen variable becomes

| Oxygen | In the Tempel file | In Emacs |
|---|---|---|
| `${caret}` | `q` | where the cursor stays (`oxytempel-start-at-caret`) |
| `${selection}` | `(ox-sel)` | the selected text; a copy where it is repeated |
| `${id}` | `(ox-id)` | `oxytempel-id-function` (11 letters and digits) |
| `${ask('msg', type, (values), 'default', @id)}` | `(ox-ask "msg" :type ... :default ...)` | a question in the minibuffer, with completion for the values |
| `${answer(@id)}` | `(ox-answer "id")` | the answer given before |
| `${xpath_eval(expr)}` | `(ox-xpath "expr")` | the result, in an editable field (`oxytempel-xpath-editable`) |
| `${date(pattern)}` | `(ox-date "pattern")` | the date, with the Java pattern |
| a new line and its indentation | `(ox-nl "  ")` | indented from the line where the template starts |
| anything else (`${user}`, `${cfn}`, `${env(X)}`...) | `(ox-var "...")` | the value, for the common ones |

The template names become names that can be typed: `cit quote q ref`
becomes `cit-quote-q-ref`, `>>> app` becomes `app`. The original name,
type, shortcut and description are kept in the template (`:oxygen-name`,
`:oxygen-type`, `:oxygen-key`, `:doc`), so export restores them. Oxygen's
shortcuts become keys under `oxytempel-key-prefix` (`C-c C-y`), with the
shortcut's last letter: Ctrl+Alt+E is `C-c C-y e`.

## Tests

```sh
python3 tools/test.py
```

runs the tests in parallel, each file in a process of its own. The
signing tests use a throwaway key in a temporary `GNUPGHOME`. The Emacs
tests need a real `emacs` (or `EMACS`), and Tempel and compat
(`TEMPEL_DIR`, `COMPAT_DIR`, or those installed in `~/.emacs.d`).

How to make a release is in [packaging/RELEASING.md](packaging/RELEASING.md).

## Licence

GNU General Public License, version 3 or later (GPL-3.0-or-later); see
[LICENSE](LICENSE) and [docs/THIRD-PARTY.md](docs/THIRD-PARTY.md).

Nicolas Vaughan, <nicolasvaughan@proton.me>
