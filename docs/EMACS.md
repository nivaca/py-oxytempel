Using your Oxygen templates in Emacs
====================================

*(Español: [EMACS_es.md](EMACS_es.md). A summary, one page for Emacs
and one for the command line:
[cheatsheet/oxytempel-cheatsheet.pdf](cheatsheet/oxytempel-cheatsheet.pdf).
Everything in detail, with an index: [MANUAL_en.pdf](MANUAL_en.pdf).
A first try, step by step, with pictures: [TUTORIAL.md](TUTORIAL.md).)*

This guide is for someone who has code templates in Oxygen XML Editor and
wants to use them in Emacs.  It goes from the installation to the daily
use, and ends with what to do when something does not work.  The
templates are inserted by [Tempel](https://github.com/minad/tempel);
py-oxytempel converts them and makes them behave as they did in Oxygen.


1. What is needed
-----------------

- Emacs 29.1 or later, with the package Tempel (straight.el installs it
  with oxytempel; otherwise, from GNU ELPA or MELPA).
- Python 3.14 or later.
- saxonche (`pip install saxonche`), only if some template uses
  `${xpath_eval(...)}`.  Without it those templates still work, but the
  computed part is left empty.

Oxygen is not needed in the computer where Emacs runs: only its templates
file.


2. Installing
-------------

There are three ways.  Whichever is used, `oxytempel.el` must have
`oxytempel.py` beside it, or the command `oxytempel` in the `PATH`: it
calls it to evaluate XPath.

**With straight.el.**  If Emacs packages are managed with
[straight.el](https://github.com/radian-software/straight.el), this form
in the init file installs oxytempel from its repository, and Tempel with
it.  oxytempel is loaded, and its mode turned on, when the first XML file
is opened, not at startup:

```elisp
(use-package tempel
  :straight t)

(use-package oxytempel
  :straight (:host github :repo "nivaca/py-oxytempel")
  :hook (nxml-mode . oxytempel-mode))   ; with the first XML file
```

The keys of section 7 are bound in that first XML buffer too.  Templates
of no particular type (offered in every mode) are only there after the
first XML file of the session; to have them from the start, write
`:demand t` and `:config (oxytempel-mode 1)` in place of the `:hook`
line.

The recipe needs no `:files`: straight.el takes `lisp/oxytempel.el` by
itself, and links it into its build folder; `oxytempel.el` follows that
link back to the clone, where `oxytempel.py` is, and uses it for XPath.
straight.el keeps the clone in
`~/.emacs.d/straight/repos/py-oxytempel/` (under `straight-base-dir`), and
its `oxytempel.py` is also the command line of section 3; a short name for
it, in the shell:

```sh
alias oxytempel='python3 ~/.emacs.d/straight/repos/py-oxytempel/oxytempel.py'
```

(in fish, the same with `alias oxytempel 'python3 ...'`).  To update:
`M-x straight-pull-package RET oxytempel`, then restart Emacs, which
rebuilds it.  If the versions are frozen (`straight-freeze-versions`),
freeze them again afterwards.

**From the RPM, on Fedora.**  The RPM of the release installs the command
`oxytempel`, and `oxytempel.el` in Emacs's `site-lisp`, where Emacs finds
it without more configuration.  Tempel must still be installed in Emacs.

```sh
sudo rpm --import RPM-GPG-KEY-py-oxytempel
sudo dnf install ./py-oxytempel-0.1.7-1.fc45.noarch.rpm
```

**By hand.**  Unpack the source (`.zip` or `.tar.gz`) and copy the two
files that Emacs needs to a folder of your own:

```sh
python3 oxytempel.py install ~/.emacs.d/lisp
```

This puts `oxytempel.el` and `oxytempel.py` side by side.

In the commands below, `oxytempel` is the RPM's command (or the alias
above); from the source, write `python3 oxytempel.py`.


3. Converting the templates
---------------------------

There are two ways to get the templates out of Oxygen.

**Export them.**  In Oxygen, *Options > Preferences > Editor > Templates >
Code Templates*, button *Export*.  This writes an XML file, for example
`code templates.xml`.

**Read Oxygen's settings file directly.**  Oxygen keeps its preferences,
templates included, in one file, which `oxytempel` can read as it is.  On
Linux it is `~/.com.oxygenxml/oxyOptionsSa29.0.xml` (the number is
Oxygen's version).  This is useful when the templates have changed since
the last export, since there is nothing to export.  If a template was
changed while Oxygen is still open, close Oxygen first, so that the file
has the change.

Then look at what is there, and convert:

```sh
oxytempel list
oxytempel import -o ~/.emacs.d/oxygen.eld
```

Given no file, both read the newest settings file in `~/.com.oxygenxml`,
and say which; an exported file is given as the first argument.  `list`
marks each template as `own` or as one of Oxygen's stock templates (309 of
them, for XSLT, XSD, XQuery and so on), with its shortcut and the key it
gets in Emacs.  `import` converts only one's own, unless `--all` is given,
and names the keys it gives.  The result, `oxygen.eld`, is a Tempel file:
plain Emacs Lisp data, one template per list, which can be read and
edited by hand.

`import` overwrites the file it writes, and keeps the old one as
`oxygen.eld~`, until the next import.  Keep your own Tempel templates in
another file (Tempel's usual `templates` or `tempel.eld`), never in
`oxygen.eld`, or the next import will remove them.  If two shortcuts would
give the same key in Emacs, `import` says so.

**From Emacs.**  Once oxytempel is installed, `M-x oxytempel-import` does
the same without a terminal: it offers Oxygen's newest settings file (RET
takes it), writes `oxytempel-templates-file`, and binds the new keys at
once, in every buffer.  With `C-u`, the stock templates come too.


4. Configuring Emacs
--------------------

With straight.el, the `use-package` form of section 2 is all.  Otherwise,
the least that is needed, in the init file:

```elisp
(add-to-list 'load-path "~/.emacs.d/lisp")   ; not needed with the RPM
(require 'oxytempel)
(oxytempel-mode 1)
```

`oxytempel-mode` adds `oxygen.eld` to `tempel-path`, so Tempel offers
those templates beside your own, and binds the keys of the templates that
had a shortcut in Oxygen (section 7).  If `oxygen.eld` is not in
`user-emacs-directory`, say where it is, before turning the mode on:

```elisp
(setopt oxytempel-templates-file "~/Dropbox/emacs/oxygen.eld")
```

With straight.el, put it in the `:custom` of the `use-package` form,
`(oxytempel-templates-file "~/Dropbox/emacs/oxygen.eld")`, which is set
before the mode is first turned on.

Tempel itself has no keys to insert a template; one binds them.  A usual
configuration, with `use-package` and straight.el (without straight.el,
leave out the `:straight` lines):

```elisp
(use-package tempel
  :straight t
  :bind (("M-+" . tempel-complete)   ; complete the name at point
         ("M-*" . tempel-insert)     ; choose from a list
         :map tempel-map
         ("TAB" . tempel-next)       ; next field
         ("<tab>" . tempel-next)
         ("S-TAB" . tempel-previous) ; previous field
         ("<backtab>" . tempel-previous)))

(use-package oxytempel
  :straight (:host github :repo "nivaca/py-oxytempel")
  :hook (nxml-mode . oxytempel-mode)    ; with the first XML file
  :custom (oxytempel-templates-file "~/Dropbox/emacs/oxygen.eld"))
```

The keys `M-+` and `M-*` are only a suggestion, the ones Tempel's README
uses; any free key will do.  This guide calls them by their command.

Tab and Shift+Tab are bound twice on purpose.  In a graphical Emacs the
Tab key is first the event `<tab>`, which becomes `TAB` only if no active
map binds `<tab>`; a mode that binds it (Org, some completion
interfaces) would then take the key from the template's fields.  With
`<tab>` and `<backtab>` in `tempel-map` too, Tempel wins while a template
is active.

To expand a template by typing its exact name and completing (TAB, if
`tab-always-indent` is `complete`, or `M-TAB`), put `tempel-expand` first
in `completion-at-point-functions`; `nxml-mode` is a text mode, so XML is
covered:

```elisp
(defun my-tempel-setup-capf ()
  (add-hook 'completion-at-point-functions #'tempel-expand -90 t))
(dolist (hook '(prog-mode-hook text-mode-hook conf-mode-hook))
  (add-hook hook #'my-tempel-setup-capf))
```

A template of one's own can have a key: `(tempel-insert 'NAME)` inserts
it by name.  The manual (`MANUAL_en.pdf`, section 4.4) has a whole
configuration of this kind.


5. Inserting a template
-----------------------

A template is offered only where it applies.  Those of type XML go in
`nxml-mode`; those of XSLT, XSD and Schematron also go in `nxml-mode`, but
only in a file with their extension (`.xsl` or `.xslt`, `.xsd`, `.sch`);
those of no particular type, everywhere.  Templates that were turned off
in Oxygen are converted, but never offered.

There are three ways to insert one:

- `M-x tempel-insert` shows the list of templates and inserts the one
  chosen.
- `tempel-complete` completes the name typed before the cursor: type `cit`
  and call it, and the templates whose names begin with `cit` are offered.
- `tempel-expand` inserts the template whose name is exactly the word
  before the cursor.  It is often put in `completion-at-point-functions`,
  so that TAB does it.

The names are those of Oxygen, made into words that can be typed: in
lower case, with every run of spaces and signs made a hyphen, and none at
the ends, so `cit quote q ref` is `cit-quote-q-ref`, and `>>> app` is
`app`.  The original name is kept in the template (`:oxygen-name`), and
its Oxygen description, if it had one, is the template's `:doc`.

**The Oxygen menu.**  In a graphical Emacs, a buffer with templates of
its own type (XML, XSLT, CSS...) has an *Oxygen* menu in the menu bar: the
templates with a key first, then all of them in *All Templates*, and the
commands of this guide (list, import, export, open `oxygen.eld`,
customize, the manual).

**The list.**  `M-x oxytempel-list-templates` shows the templates of the
buffer in a table, with their key, Oxygen shortcut, names and
description.  RET inserts the template of the line in the buffer, `o`
shows it in `oxygen.eld`, `g` reads them again, `q` closes the list.

**Wrapping text.**  Select the text (the region), then insert a template
that uses `${selection}`: the text goes where `${selection}` was.  If the
template uses `${selection}` more than once, the selected text stays at
the first place and a copy goes at the others.  Without a selection, the
place is left empty.

**Indentation.**  A template of several lines is indented from the line
where it is inserted, as in Oxygen: inside an indented `<div>`, every line
of the template starts at that `<div>`'s indentation plus its own.


6. Inside a template
--------------------

While a template is being filled in, it is *active*, and its fields can be
visited.  The keys are Tempel's:

| Key | Command | What it does |
|---|---|---|
| `M-}` or `M-down` (TAB, if bound) | `tempel-next` | the next field |
| `M-{` or `M-up` (S-TAB, if bound) | `tempel-previous` | the previous field |
| `M-<` / `M->` | `tempel-beginning` / `tempel-end` | the first / last field |
| `M-k` | `tempel-kill` | empty the current field |
| `M-RET` | `tempel-done` | finish the template |
| `ESC ESC ESC` | `tempel-abort` | remove the template just inserted |

**The cursor.**  Oxygen leaves the cursor at `${caret}`; so does Emacs.
The fields before it (a value computed with XPath, say) are still there,
and `tempel-previous` goes back to them.  If you prefer Tempel's way,
where the cursor starts at the first field, set
`oxytempel-start-at-caret` to nil.

**Questions.**  `${ask(...)}` becomes a question in the minibuffer,
asked when the template is inserted.  When the question has a list of
values, it offers them with completion, and only those are accepted
(except in an *editable combo box*, which takes any text).  A question of
type `url` reads a file name; `relative_url` gives it relative to the
current file.  The answer of a question with an id, `${ask(..., @wit)}`,
is reused by every `${answer(@wit)}` of the template, and asked only once.
The answers are remembered: `M-p` in the minibuffer brings back the
earlier ones.

**XPath.**  `${xpath_eval(...)}` is computed on the whole document before
anything is inserted, with Saxon.  The names without a prefix are in the
namespace of the root element, as in Oxygen, so `//witness` finds the
witnesses of a TEI document; the prefix `tei:` works too, even if the
document does not declare it.  The result is put in a field: `tempel-next` accepts it and goes on,
typing replaces it.  To have it as fixed text,
as in Oxygen, set `oxytempel-xpath-editable` to nil.

**Ids and dates.**  Each `${id}` is a new identifier of 11 letters and
digits, which begins with a letter, so it is a valid `xml:id`.  To make
them in another way, give your own function (section 8).  `${date(...)}`
writes the date with the Java pattern of Oxygen (`yyyy-MM-dd` is
2026-11-29).

**Other variables.**  `${user}`, `${cfn}` (file name without extension),
`${cfne}`, `${cf}`, `${cfu}`, `${cfd}`, `${uuid}`, `${timeStamp}` and
`${env(NAME)}` are filled in.  Any other is left empty, with a message in
the echo area.


7. Keys from Oxygen's shortcuts
-------------------------------

A template that had a shortcut in Oxygen gets a key under
`oxytempel-key-prefix`, which is `C-c C-y`, followed by the last letter of
the shortcut, in lower case.  So Ctrl+Alt+E becomes `C-c C-y e`, and
Ctrl+Alt+Shift+I becomes `C-c C-y i`.  Oxygen's keys could not be kept as
they were: in Emacs, Ctrl+B and Ctrl+E already move the cursor.

The keys are bound when a buffer's major mode starts, and only for the
templates that apply in that mode; turning `oxytempel-mode` on binds them
in the buffers already open too, and turning it off takes them away.  So:

- `C-c C-y C-h` lists the keys of the current buffer, and `C-h k C-c C-y e`
  tells which template a key inserts (the command is called
  `oxytempel-insert-NAME`; its help gives the Oxygen name, shortcut and
  description).  which-key shows the names of the templates.
- If two shortcuts end in the same letter, only one of them keeps the key.
  The other template is still inserted by name.  `import` warns about it.
- A shortcut that ends in a function key or another special key
  (`alt F12`, the context menu key) gets no key in Emacs.

Set `oxytempel-key-prefix` to another prefix, or to nil to bind no keys at
all.  Set with `setopt` or Customize, the change takes effect at once, in
every buffer.

Keys of one's own can go under `C-c C-y` too (say `C-c C-y t`, in
`nxml-mode-map`, for a template of `tempel.eld`), but only with a letter
that no Oxygen shortcut of that mode ends in: the Oxygen keys are bound
each time a mode starts, after the init file, and would replace it.
`oxytempel list` shows the shortcuts.  `#` is taken too: see below.

**References to ids.**  In an XML buffer, `C-c C-y #`
(`oxytempel-insert-id-reference`) lists the ids of the document (every
`xml:id`, and `id`), in the order of the document, each with its element
and the start of its text, and inserts the one chosen.  After a `#`, as
in `corresp="#`, it inserts only the id; elsewhere, `#` and the id.  The
key is there even where there are no templates.  Inside an attribute
value, after a `#`, `completion-at-point` (`C-M-i`, or Corfu's popup)
offers the same ids.  Inside `wit`, both offer only the witnesses (the
ids of `<witness>` and `<listWit>`), and the key lets one choose several,
separated by commas, which go in as `#A #C`.  The option
`oxytempel-id-attributes` says which attributes do this, and with which
elements: add `("who" "person")`, say, for speakers.


8. Options
----------

All are in `M-x customize-group RET oxytempel`, or can be set with
`setopt` in the init file.

| Option | Default | Meaning |
|---|---|---|
| `oxytempel-templates-file` | `oxygen.eld` in `user-emacs-directory` | the file written by `oxytempel import` |
| `oxytempel-key-prefix` | `"C-c C-y"` | the prefix of the keys; nil for none |
| `oxytempel-start-at-caret` | t | start at `${caret}`, not at the first field |
| `oxytempel-xpath-editable` | t | put the XPath result in an editable field |
| `oxytempel-id-function` | `oxytempel-random-id` | the function that makes the ids |
| `oxytempel-python` | `"python3"` | the Python that runs `oxytempel.py` |
| `oxytempel-script` | `oxytempel.py` beside `oxytempel.el`, or in straight.el's clone | otherwise the command `oxytempel` is used |
| `oxytempel-id-attributes` | `wit`: witness, listWit | attributes that offer only the ids of some elements |
| `oxytempel-type-extensions` | xsl, xsd, sch, xpath | the file extensions of each Oxygen editor type |

`oxytempel-id-function` may name a function that is defined later, in a
file loaded after this one:

```elisp
(setopt oxytempel-id-function #'my-new-id)
```

If the function is still not defined when an id is needed, the built-in
one is used, and a warning says so once.


9. Changing the templates
-------------------------

`oxygen.eld` can be edited in Emacs like any file.  Tempel notices when it
changes and reads it again; there is no need to restart.  Each template
looks like this:

```elisp
(ab-type-comment "<ab type=\"comment\">"
                 (ox-nl "  ") (ox-sel)
                 (ox-nl "") "</ab>"
                 :oxygen-name "ab type=comment"
                 :oxygen-type "text/xml")
```

The name comes first; then strings, which are inserted as they are, and
elements: `(ox-sel)` is `${selection}`, `(ox-nl "  ")` is a new line with
two more spaces, `q` (not in this one) is `${caret}`, and so on (the table in the README
has them all).  Tempel's own elements (`p` for a field, `r` for the
region, and the others) can be used too.  The properties at the end keep
what Oxygen needs to take the template back.

When the templates change in Oxygen instead, import them again (section
3).  An import replaces `oxygen.eld`, edits by hand included (the old file
stays as `oxygen.eld~`); to keep those, export them to Oxygen first
(section 10).  `M-x oxytempel-open-templates-file` visits the file.


10. Back to Oxygen
------------------

```sh
oxytempel export ~/.emacs.d/oxygen.eld -o back.xml
```

and in Oxygen, *Options > Preferences > Editor > Templates > Code
Templates*, button *Import*.  A file that was imported and not changed
comes back exactly as it was.  Several files can be given; templates
written by hand in Tempel are converted too (their fields become
`${ask}` and `${answer}`, `r` becomes `${selection}`), and what has no
equivalent in Oxygen is left out, with a warning.  `--only-oxygen` takes
only the templates that came from Oxygen.

From Emacs, `M-x oxytempel-export` writes `oxytempel-templates-file` to
`~/code-templates.xml` (or another file, if one is given); with `C-u`, the
other files of `tempel-path` go too.


11. When something does not work
--------------------------------

**A template is not offered.**  Check the mode (`C-h m`): XML templates
are offered only in `nxml-mode`, and those of XSLT, XSD and Schematron
only in files with their extension.  Check that Tempel reads the file:
`C-h v tempel-path` must include `oxygen.eld`.  Templates turned off in
Oxygen are never offered.  `M-x oxytempel-list-templates` shows those the
buffer has.

**There is no Oxygen menu.**  It is there only in a graphical Emacs, with
the menu bar on, and in buffers with templates of their own type, not
only those of `text/any`.

**"oxytempel: XPath failed: ..."**  saxonche is missing for the Python
that `oxytempel-python` names (try `python3 -c "import saxonche"`), or the
document is not well formed (Saxon reads the whole buffer).  The message
names the cause.

**"oxytempel: neither oxytempel.py nor the oxytempel command found"**.
`oxytempel.py` is not beside `oxytempel.el`, and the command `oxytempel`
is not in the `PATH`.  With straight.el, check that the clone has
`oxytempel.py` (a recipe with a `:files` of its own must leave the `.el`
as a link); by hand, run `oxytempel.py install` again; or set
`oxytempel-script`.

**"${...} is not supported in Emacs"**.  The template uses an Oxygen
variable that means nothing outside Oxygen (an Author mode one, for
example).  It is left empty; edit the template if it matters.

**"oxytempel-id-function `...' is not defined"**.  The function given to
`oxytempel-id-function` does not exist (yet).  The ids are still made, by
`oxytempel-random-id`; check the name and that its file is loaded.

**A key says "No template with the shortcut ... here"**.  The template
does not apply in this buffer (an XSLT one in a `.xml` file, say), or it
is no longer in `oxygen.eld`.

**An import lost my changes.**  They are in `oxygen.eld~`, the file the
import replaced.

**The templates work, but differently from Oxygen.**  Look at the
template in `oxygen.eld`: the conversion keeps everything, and an element
the Emacs side cannot do is kept as `(ox-var "...")`.
