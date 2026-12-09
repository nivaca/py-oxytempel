# Changelog

*(Español: [CHANGELOG_es.md](CHANGELOG_es.md))*

## Unreleased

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

## 0.1.2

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
- Spanish documentation and cheatsheet: «línea de comandos» for the
  command line, instead of «línea de órdenes».

## 0.1.1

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

## 0.1.0

- First version.  `oxytempel.py import` converts the code templates file
  exported by Oxygen XML Editor into a Tempel file, leaving out Oxygen's
  stock templates (`--all` keeps them); `export` writes Tempel files back
  in Oxygen's format; `list` shows which templates are one's own; `xpath`
  evaluates `${xpath_eval(...)}` for Emacs; `install` copies the Emacs
  files.
- `elisp/oxytempel.el`: the elements of the converted templates
  (selection, ids, questions, XPath, dates, indentation), the cursor at
  `${caret}`, and the Oxygen shortcuts under `C-c C-y`.
