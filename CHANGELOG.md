# Changelog

*(Español: [CHANGELOG_es.md](CHANGELOG_es.md))*

## 0.1.0 (unreleased)

- First version.  `oxytempel.py import` converts the code templates file
  exported by Oxygen XML Editor into a Tempel file, leaving out Oxygen's
  stock templates (`--all` keeps them); `export` writes Tempel files back
  in Oxygen's format; `list` shows which templates are one's own; `xpath`
  evaluates `${xpath_eval(...)}` for Emacs; `install` copies the Emacs
  files.
- `elisp/oxytempel.el`: the elements of the converted templates
  (selection, ids, questions, XPath, dates, indentation), the cursor at
  `${caret}`, and the Oxygen shortcuts under `C-c C-y`.
