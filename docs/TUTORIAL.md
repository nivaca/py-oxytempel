A tutorial: Oxygen's templates in Emacs, with Tempel
====================================================

*(Español: [TUTORIAL_es.md](TUTORIAL_es.md))*

This tutorial is for someone who has code templates in Oxygen XML Editor,
or wants to have templates like them, and is going to write XML in
Emacs. It goes step by step through one small TEI document: the
templates are imported, looked at, inserted in four different ways, and
then one is written by hand. Every step has a picture of what Emacs
shows at that moment.

You can follow it with the same files. They are in
[docs/tutorial/](tutorial/):

- [`sample.xml`](tutorial/sample.xml), a short TEI document, with three
  made-up witnesses;
- [`code-templates.xml`](tutorial/code-templates.xml), six templates as
  Oxygen exports them (*Options > Preferences > Editor > Templates > Code
  Templates*, *Export*).

Copy both to a folder of your own before you start, so that the
originals stay as they are.

The pictures were made with Emacs 31 and its Modus Operandi theme, by
[tools/screenshots.py](../tools/screenshots.py), which runs these same
steps in an Emacs with nothing else configured. Your Emacs may look a
little different, and that does not matter. Two things change what you
see more than the rest: the lists in the minibuffer come from
[Vertico](https://github.com/minad/vertico), and the list that pops up
at the cursor comes from [Corfu](https://github.com/minad/corfu). Both
are optional; without them, Emacs shows the same candidates in a
`*Completions*` window.

The manual ([MANUAL_en.pdf](MANUAL_en.pdf)) explains every option and
key in detail; the guide [EMACS.md](EMACS.md) is a shorter reference.
This tutorial shows the way through, and leaves the details to them.


1. What you need
----------------

- Emacs 29.1 or later. which-key, used in step 12, comes with Emacs
  30.1 or later.
- Python 3.14 or later.
- The Python package `saxonche`, only for templates that compute
  XPath (step 9): `python3 -m pip install --user saxonche`.
- Oxygen is not needed. If it is installed, Emacs can read its templates
  directly from its settings; if not, a file exported from it is enough,
  like the sample here.


2. Setting up Emacs
-------------------

With [straight.el](https://github.com/radian-software/straight.el), put
this in your init file:

```elisp
(use-package tempel
  :straight t
  :custom
  ;; Your own templates; oxytempel adds Oxygen's file after this one
  (tempel-path (expand-file-name "tempel.eld" user-emacs-directory))
  :bind (("M-+" . tempel-complete)      ; complete the name before point
         ("M-*" . tempel-insert)        ; choose from a list
         :map tempel-map
         ("TAB" . tempel-next)          ; next field
         ("<tab>" . tempel-next)
         ("S-TAB" . tempel-previous)    ; previous field
         ("<backtab>" . tempel-previous)))

(use-package oxytempel
  :straight (:host github :repo "nivaca/py-oxytempel")
  :hook (nxml-mode . oxytempel-mode))

;; Optional: the lists of the pictures
(use-package vertico :straight t :init (vertico-mode 1))
(use-package corfu :straight t :init (global-corfu-mode 1))
(which-key-mode 1)                      ; Emacs 30.1 or later
```

Without straight.el, install `tempel` (and, if you like, `vertico` and
`corfu`) with `M-x package-install`, leave out the `:straight` lines,
and load oxytempel from a clone of the repository, as the manual
explains in its section "Installing it".

`M-+` and `M-*` are only a suggestion. Tempel binds no keys of its own
to insert a template; any free key does the same.


3. Opening the document
-----------------------

Open `sample.xml` (`C-x C-f`). Emacs edits it in nXML mode:

![The sample TEI document, open in Emacs](img/tutorial-01-sample_en.png)

There is no **Oxygen** menu in the menu bar yet: it appears only in
buffers that have templates, and there are none so far.


4. Importing the templates
--------------------------

`M-x oxytempel-import` asks for the file to import. If Oxygen is
installed, it offers Oxygen's own settings file, which already holds all
your templates, so `RET` is enough. Here, give the sample:

![oxytempel-import asks for the file to import](img/tutorial-02-import-prompt_en.png)

The templates are converted and written to `~/.emacs.d/oxygen.eld` (the
option `oxytempel-templates-file` can put it elsewhere). The message
says how many were written, and which keys they got:

![The message after importing: six templates, keys a f n p](img/tutorial-03-imported_en.png)

The **Oxygen** menu is there now. Four of the six templates had a
shortcut in Oxygen (Ctrl+Alt+A, Ctrl+Alt+F, Ctrl+Alt+N, Ctrl+Alt+P), and
each became a key under the prefix `C-c C-y`, with the shortcut's last
letter: `C-c C-y a`, `C-c C-y f`, `C-c C-y n`, `C-c C-y p`.

Oxygen's own stock templates (more than three hundred) are left out;
`C-u M-x oxytempel-import` brings them too. Importing again replaces
the file, and keeps the previous one as `oxygen.eld~`.


5. Looking at the templates
---------------------------

`M-x oxytempel-open-templates-file` opens the file that was written. It
is plain Emacs Lisp, in Tempel's format, and can be changed by hand:

![oxygen.eld: the converted templates, in Tempel's format](img/tutorial-04-templates-file_en.png)

Each template is a list: its name (`app`), then the pieces it inserts,
then what came from Oxygen (`:oxygen-name`, `:oxygen-type`,
`:oxygen-key`, `:doc`), which is kept so that the template can go back to
Oxygen unchanged. In the pieces:

- `q` is where the cursor stays, Oxygen's `${caret}`;
- `(ox-sel)` is the selected text, `${selection}`;
- `(ox-ask ...)` is a question, `${ask(...)}`;
- `(ox-xpath ...)` is an XPath expression computed on the document,
  `${xpath_eval(...)}`;
- `(ox-date ...)` is today's date, and `(ox-nl "  ")` a new line with
  its indentation.

A quicker look is `M-x oxytempel-list-templates`, which shows the
templates of the current buffer in a table: key, Oxygen shortcut, name
in Oxygen, name in Tempel, and description. `RET` on a row inserts that
template; `q` closes the table.

![The list of templates, below the document](img/tutorial-05-list_en.png)


6. Inserting a template by its name
-----------------------------------

Put the cursor on an empty line inside `<revisionDesc>` and press `M-+`
(`tempel-complete`). With nothing typed before the cursor, every
template is offered, each with the beginning of its text:

![M-+ with nothing typed: every template is offered](img/tutorial-06-complete_en.png)

Type a few letters of the name, and the list narrows. With `ch`, only
`change` is left:

![After typing ch, only change is left](img/tutorial-07-complete-ch_en.png)

`RET` inserts it. The `${date(yyyy-MM-dd)}` of the template has become
today's date, and the cursor is where Oxygen would leave it, at
`${caret}`, inside the element. Type the text:

![The change element, with today's date and the text typed](img/tutorial-08-change_en.png)

If you type a name that is complete (`change`) and press `M-+`, the
template is inserted at once, without the list.


7. Wrapping a selection with a key
----------------------------------

Most templates are made to wrap text. Select a word, here *Boethius*
(with the mouse, or with `C-SPC` and the arrows):

![The word Boethius selected](img/tutorial-09-select_en.png)

and press `C-c C-y p`, the key of `persName`. The word is now inside the
element, where `${selection}` was, and the cursor waits in the `ref`
attribute, after the `#`:

![Boethius wrapped in persName, the cursor in ref](img/tutorial-10-persname_en.png)

Type the reference (`boethius`), and go on writing.

A template can be used without a selection too: then the places of
`${selection}` stay empty.


8. Answering a question
-----------------------

Select the Latin verse, from *Carmina* to *modos*, and press
`C-c C-y f`, the key of `foreign`. This template has a question,
`${ask('Language of the passage', combobox, ...)}`, and Emacs asks it in
the minibuffer, with its values to choose from:

![The question of foreign: Latin, Greek or Italian](img/tutorial-11-ask_en.png)

The values shown (Latin, Greek, Italian) are those that Oxygen shows;
what goes into the document is the code beside each one in the template
(`la`, `grc`, `it`). `RET` takes the default, Latin. While the question
is open, the element is only half written, so nXML may add a remark of
its own after the prompt, like the *[Missing closing delimiter]* of the
picture; it goes away when the question is answered.

![The verse inside foreign, with xml:lang="la"](img/tutorial-12-foreign_en.png)

`C-g` instead of an answer stops the template; `C-/` (undo) takes away
what was already written of it. A question of the kind
`editable_combobox`, as in the template `note` (`C-c C-y n`), takes any
answer, not only the values offered.


9. Fields, and XPath
--------------------

Select *venerable* and press `C-c C-y a`, the key of `app`. This
template computes the witnesses of the document with XPath (all the
`xml:id` of the `<witness>` elements, each with a `#`), and puts them in
the `wit` of the lemma. The cursor stays in the reading, at
`${caret}`:

![The apparatus entry: the lemma with every witness, the cursor in the reading](img/tutorial-13-app_en.png)

The computed value, `#A #B #C`, is a *field*: text that the template
still knows, which can be changed. Type the witness of the reading
(`B`), then press `S-TAB` (`tempel-previous`): the cursor goes back to
the field of the lemma.

![S-TAB: back in the field of the lemma](img/tutorial-14-app-back_en.png)

Typing in a field replaces what it had; here, the witness of the
reading should be taken out of the lemma, so `#A #C` would be right.
While a template is active, these keys move through it:

| Key | What it does |
|---|---|
| `TAB` | the next field; after the last one, the template ends |
| `S-TAB` | the previous field |
| `M-RET` | ends the template where it is |
| `ESC ESC ESC` | takes away the template just inserted |

`TAB` and `S-TAB` do this only with the configuration of step 2;
Tempel's own keys for it, `M-}` and `M-{`, work in any case.


10. References to ids
---------------------

TEI points from one element to another by its id: a note to the passage
it comments, a reading to its witnesses.  The paragraph of the sample
has one, `xml:id="p1"`, and the witnesses have theirs.  Open a line
after the paragraph, type `<note corresp="#` and press `C-c C-y #`
(`oxytempel-insert-id-reference`).  It lists every id of the document,
in its order, each with its element and the first words of its text:

![C-c C-y # after corresp="#: the ids of the document](img/tutorial-15-ids_en.png)

Choose `p1`.  After a `#` only the id goes in; elsewhere the key writes
the `#` too.  Close the element and write the note.

Inside `wit` the list is shorter.  Put the cursor in the reading, after
`#B` and a space, and press `C-c C-y #` again: now only the witnesses
are offered, and several can be chosen at once, separated by commas:

![In wit, only the witnesses](img/tutorial-16-ids-wit_en.png)

Type `C` and `RET`.  The reading now has two witnesses:

![The reading with #B #C](img/tutorial-17-ids-done_en.png)

The ids also complete while typing: inside an attribute, after a `#`,
`C-M-i` (or Corfu's popup) offers the same ones.  The option
`oxytempel-id-attributes` says which attributes offer only some
elements, as `wit` does; the manual tells how to add `who`, for one.


11. A template of your own
--------------------------

Templates can also be written directly for Tempel, in the file of
`tempel-path` (`~/.emacs.d/tempel.eld` in the configuration of step 2).
This one inserts a `<div>` with two fields, its type and its number:

```elisp
nxml-mode

(div "<div type=\"" (p "chapter") "\" n=\"" (p "1") "\">" n> q n "</div>" >)
```

`nxml-mode` says in which buffers the templates that follow are
offered. Then each piece: `(p "chapter")` is a field, which starts
with the text `chapter`; `n>` is a new line, indented; `q` is where the template
ends; `>` indents the line. Tempel's README lists every element.

Save the file, open a line after the paragraph, and press `M-*`
(`tempel-insert`). It shows all the templates of the buffer, yours and
those of Oxygen, in one list:

![M-* lists every template of the buffer, the own one first](img/tutorial-18-insert_en.png)

Type `div` and `RET`. The cursor is in the first field, which shows
`chapter`; what is typed replaces it, and if nothing is typed, it stays:

![The div inserted, the cursor in its first field](img/tutorial-19-div_en.png)

Type `section`: it replaces `chapter`. `TAB` goes to the second field,
the number, which can stay as it is:

![After TAB, the cursor in the second field](img/tutorial-20-div-next_en.png)

One more `TAB`, and the cursor is at `q`, inside the element, where the
text goes. The template has ended:

![The div finished, with its text](img/tutorial-21-div-done_en.png)

A template of your own can go to Oxygen as well: `M-x oxytempel-export`
writes a file that Oxygen imports (*Code Templates*, *Import*). With
`C-u`, it adds the templates of `tempel.eld` to those of `oxygen.eld`.


12. Finding the keys again
--------------------------

Nobody remembers every key. Press `C-c C-y` and wait: which-key shows
what comes after it, with the names of the templates:

![which-key after C-c C-y: a app, f foreign, n note, p persName](img/tutorial-22-which-key_en.png)

`C-h k` and a key say what it does: here, `C-h k C-c C-y p` gives the
template, its Oxygen shortcut, and its description in Oxygen.

![C-h k C-c C-y p: the help of the key](img/tutorial-23-help_en.png)

And the **Oxygen** menu has everything: the templates with a key, all
of them under *All Templates*, and the commands of this tutorial
(insert, the references to ids, list, import, export, open the file),
with the manual at the end.

![The Oxygen menu](img/tutorial-24-menu_en.png)


13. From here
-------------

With your own templates, the round is the same as here: import them
from Oxygen (`M-x oxytempel-import`, `RET`), and insert them with `M-+`,
`M-*`, their keys or the menu. When they change in Oxygen, import them
again; when you change them in Emacs, export them.

Some things this tutorial left out are in the manual: the other
variables of Oxygen that are understood (`${id}`, `${user}`, the file
names), how to make ids of your own form (`oxytempel-id-function`),
another prefix for the keys (`oxytempel-key-prefix`), the command line
(`oxytempel list`, `import`, `export`), and what to do when something
does not work.
