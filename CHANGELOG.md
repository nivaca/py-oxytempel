# Changelog

All notable changes to py-oxytempel.  The packages of each version are
in the [releases on GitHub](https://github.com/nivaca/py-oxytempel/releases).

*(Español: [CHANGELOG_es.md](CHANGELOG_es.md))*

## Unreleased

- The Zenodo deposit holds the source of the tag as a `.zip`
  (`py-oxytempel-VERSION-source.zip`, made by `git archive`, manuals
  included), with its signature, a signed `SHA256SUMS` and the public key;
  before, it was a `.tar.gz`, with the packages of the release beside it,
  which now stay on GitHub only. `tools/zenodo.py` still takes a deposit
  with a `.tar.gz`, as older drafts have.

## 0.1.7 — 2026-12-16

- The tutorials have a new section, "References to ids", with three
  pictures: `C-c C-y #` in `corresp`, the witnesses in `wit`, and the
  result.  Their samples give the paragraph an `xml:id`, and the picture
  of the menu shows the new item.  24 pictures in each language.
- The cheatsheets have the id keys in the table of keys, with `wit`.
- The manuals have no lines that run into the margin: code blocks a size
  smaller, option names that break after their hyphens, and long error
  messages that wrap.
- `tools/zenodo.py` and `tests/test_zenodo.py`, as in py-abbr, and
  `tools/release.py` pass ruff with no long lines.

## 0.1.6 — 2026-12-16

- **References to ids**, as in Oxygen: in an XML buffer, `C-c C-y #`
  (`oxytempel-insert-id-reference`) lists every `xml:id` of the document,
  in order, with its element and the start of its text, and inserts the
  one chosen; after a `#`, as in `corresp="#`, only the id.  In an
  attribute value, after `#`, `completion-at-point` (`C-M-i`, or Corfu)
  completes the ids too.  The key is there even in buffers with no
  templates, and the Oxygen menu has the command.
- Inside `wit`, the references offer only the witnesses (`<witness>`,
  `<listWit>`), and `C-c C-y #` lets one choose several at once, which
  go in as `#A #C`.  The new option `oxytempel-id-attributes` says which
  attributes do this, and with which elements.
- The lists of ids open fast in long documents: the ids are read again
  only when the buffer changes (not at each key typed in the same
  attribute), and the text beside each id only for those shown.  In a
  document with 8,000 ids, a key now takes 2 ms instead of 0.6 s.
- The changelogs give the date of each version.

## 0.1.5 — 2026-12-10

- A tutorial with pictures, in English (`docs/TUTORIAL.md`) and Spanish
  (`docs/TUTORIAL_es.md`): a sample TEI document and six templates
  (`docs/tutorial/`, one sample for each language), imported, listed,
  inserted by name, by key, with a question, with XPath, and a template
  written by hand.  `tools/screenshots.py` makes its 21 pictures again
  for each language, in an Emacs without configuration on a virtual
  screen.  The RPM installs both tutorials with the rest of the
  documentation.
- Fixed: importing a template with `${ask(...)}` that offers values
  (`combobox`, `radio`...) stopped with a Python error, in every version
  since 0.1.0.
- Fixed: after typing at `${caret}`, `tempel-previous` (`S-TAB`) ended
  the template instead of going back to the fields before it (an XPath
  result, for example).
- The messages of `import` and `export` name a file in the home folder
  with `~`.

## 0.1.4 — 2026-12-10

- Every release is also deposited on Zenodo, with the source and the same
  signed files (`tools/zenodo.py`, copied from py-abbr, and `.zenodo.json`);
  `tools/release.py` does it last, after GitHub.  0.1.3 is the first:
  [10.5281/zenodo.25062494](https://doi.org/10.5281/zenodo.25062494); the
  concept DOI, which always leads to the newest version, is
  [10.5281/zenodo.25062493](https://doi.org/10.5281/zenodo.25062493).

## 0.1.3 — 2026-12-10

- Emacs: an *Oxygen* menu in the menu bar of the buffers that have
  templates of their own type (XML, XSLT...), with the templates that
  have a key, all of them in a submenu, and the commands below.
- Emacs: `M-x oxytempel-list-templates` shows the templates of the buffer
  in a table (key, Oxygen shortcut, names, description); RET inserts one,
  `o` shows it in `oxygen.eld`.
- Emacs: `M-x oxytempel-import` imports from Oxygen's newest settings file
  (or another) and binds the new keys at once, in every buffer;
  `M-x oxytempel-export` writes a file for Oxygen;
  `M-x oxytempel-open-templates-file` and `M-x oxytempel-manual`.
- Emacs: which-key shows the names of the templates under `C-c C-y`, and
  `C-h k` gives each key's Oxygen name, shortcut and description.  Turning
  the mode on binds the keys in the buffers already open too; turning it
  off takes the keys and the menu away; a new `oxytempel-key-prefix`, set
  with `setopt` or Customize, applies at once.
- Command line: `list` and `import` read Oxygen's newest settings file in
  `~/.com.oxygenxml` when no file is given.  `import` keeps the file it
  overwrites as `OUTPUT~`, names the keys it gives, and warns when two
  shortcuts would give the same key.  `list` prints aligned columns, with
  the shortcut as Oxygen shows it (`Ctrl+Alt+E`) and the Emacs key, in
  colour on a terminal (`NO_COLOR` turns it off).  Errors name the file
  and say briefly what is wrong; a mistyped subcommand gets a suggestion.
- Manuals: a `~` written in the LaTeX as `\~` came out as an accent in the
  PDFs; fixed.
- A user manual, in English and Spanish (`docs/MANUAL_en.pdf`,
  `docs/MANUAL_es.pdf`, made with LuaLaTeX from their `.tex`): the
  installation, getting the templates out of Oxygen, the configuration,
  every option and key, the file of templates, the way back to Oxygen,
  the command line and what to do when something goes wrong, with an
  index.  The RPM brings them, and they are attached to the release.
  The cheatsheets name it in their header, beside the guide.
- The Tempel configuration in the manuals, guides and cheatsheets binds
  `<tab>` and `<backtab>` in `tempel-map` besides `TAB` and `S-TAB` (in a
  graphical Emacs, a mode that binds `<tab>` would otherwise take the key
  from the fields), and shows `tempel-expand` in
  `completion-at-point-functions`.  The manuals and guides say when a key
  of one's own can share the prefix `C-c C-y` with the Oxygen keys.
- The signing key has nivaca@fastmail.com as its primary address now,
  and keeps nicolasvaughan@proton.me as a second one, so that the older
  tags still verify (`packaging/RPM-GPG-KEY-py-oxytempel`).  The release
  script (`tools/release.py`) makes the tag with nivaca@fastmail.com as
  the tagger's address, so that GitHub shows the tag as verified; the
  commits keep their own address.

## 0.1.2 — 2026-12-01

- Fixed: the `${xpath_eval(...)}` templates gave an empty value in every
  buffer that visits a file.  Emacs then passes the file as base URI, and
  `oxytempel.py` assigned it in a way that saxonche 13 refuses
  (`base_uri` is no longer writable; `set_base_uri` is used now).  The
  bug was there since 0.1.0; the tests used buffers without a file, and
  now one has a file.
- The Emacs Lisp file is now in `lisp/` (it was in `elisp/`), where
  straight.el and package.el look by themselves.  The straight.el recipe
  needs no `:files`: `(:host github :repo "nivaca/py-oxytempel")`.
- `oxytempel-script` also finds `oxytempel.py` through the link that
  straight.el makes to `oxytempel.el`, in the clone, so the XPath
  templates work with that plain recipe.
- Releases are published on GitHub only; the Codeberg repository is no
  longer kept up to date.
- Spanish documentation and cheatsheet: “línea de comandos” for the
  command line, instead of “línea de órdenes”.

## 0.1.1 — 2026-11-29

- `oxytempel-id-function` may name a function that is defined later, in a
  file loaded after `oxytempel.el`: `setopt` no longer warns at startup,
  and if the function is still undefined when an id is needed,
  `oxytempel-random-id` is used, with a warning, instead of an error.
- A guide for the Emacs user, `docs/EMACS.md` (and `docs/EMACS_es.md`),
  and a cheatsheet of two pages, one for Emacs (keys, options) and one
  for the command line, in English and Spanish (`docs/cheatsheet/`, built with `tools/cheatsheet.py`).  The
  cheatsheets are also attached to the release.
- Installing with straight.el, in the README, the guide and the
  cheatsheet: a `use-package` recipe that takes `elisp/oxytempel.el` and
  `oxytempel.py` from the repository, so XPath works and the clone also
  serves as the command line.  It loads oxytempel with the first XML
  buffer (`:hook (nxml-mode . oxytempel-mode)`), whose keys are bound all
  the same.
- The README says that Oxygen's settings file can be converted as it is,
  with no export.

## 0.1.0 — 2026-11-29

- First version.  `oxytempel.py import` converts the code templates file
  exported by Oxygen XML Editor into a Tempel file, leaving out Oxygen's
  stock templates (`--all` keeps them); `export` writes Tempel files back
  in Oxygen's format; `list` shows which templates are one's own; `xpath`
  evaluates `${xpath_eval(...)}` for Emacs; `install` copies the Emacs
  files.
- `elisp/oxytempel.el`: the elements of the converted templates
  (selection, ids, questions, XPath, dates, indentation), the cursor at
  `${caret}`, and the Oxygen shortcuts under `C-c C-y`.
