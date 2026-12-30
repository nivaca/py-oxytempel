How py-oxytempel was made
=========================

py-oxytempel carries the code templates of Oxygen XML Editor into Emacs,
as templates of Tempel, and brings them back.  It has two parts: a Python
program, `oxytempel.py`, which converts the file that Oxygen exports into
a Tempel file and the other way round; and an Emacs Lisp file,
`oxytempel.el`, which makes the converted templates do in Emacs what they
did in Oxygen.  Nicolas Vaughan made it in November 2026, to use in
Emacs the fifty-odd templates he had made in Oxygen for his TEI editions:
those for the critical apparatus (`<app>`, `<lem>`, `<rdg>` with the
witnesses filled in), for quotations, glosses and notes.  Here I explain how it was made,
in fifteen stages.

py-oxytempel is free software, under the GNU General Public License,
version 3 or later.  It runs with Python and GNU Emacs, extends Tempel,
by Daniel Mendler (GPL-3.0-or-later), and uses Saxon, through saxonche
(MPL-2.0), for the XPath expressions; `docs/THIRD-PARTY.md` lists them.

Nicolas Vaughan is Associate Professor of Literature at the School of Arts
and Humanities of the Universidad de los Andes, Bogotá, Colombia.

1. One's own templates and the stock ones
-----------------------------------------

Oxygen exports all its code templates in one XML file, and the file I had
held 365: 56 of my own and 309 that Oxygen brings (XSLT, XSD, XQuery,
Schematron, and the CSS operations of its Author mode, which mean nothing
outside Oxygen).  The first thing was to tell them apart.  The rule that
works is the description: every stock template has one, and almost none
of mine; the two of mine that have one (`date_time` and `lb`) are named by
hand.  But a rule like that is not something to apply each time, so
`tools/stock.py` applies it once and writes `data/oxygen-stock.json`, with
the type, the name and a SHA-256 of the text of each stock template.  A
stock template that one has edited no longer matches its checksum, and
counts as one's own, which is what one would want.

2. Variables into elements, and the way back
--------------------------------------------

An Oxygen template is a string with variables inside: `${caret}`,
`${selection}`, `${id}`, `${ask('xml:lang', input_type, 'lat')}`,
`${xpath_eval(...)}`, `${date(yyyy-MM-dd)}` and some others.  A Tempel
template is a Lisp list of strings and elements.  I made each variable an
element of its own (`(ox-sel)`, `(ox-id)`, `(ox-ask ...)`,
`(ox-xpath ...)`, `(ox-date ...)`), and kept every variable I do not know
as `(ox-var "...")`, with its text untouched, so nothing is lost.  Only
`${caret}` became a plain Tempel element, `q`, which is the same thing.

Finding where a variable ends was the first problem: an `xpath_eval` may
have parentheses, quotes and even braces inside, and the manual shows a
`${date(...)}` inside an `ask`, with quotes inside the quotes.  The scanner
counts parentheses and skips what is quoted, and that is enough for every
case in the file and in the manual.

I wanted the conversion to be checked by itself, so the test from the
start was the round trip: the 365 templates, converted to Tempel and back,
must give the same file, byte for byte.  This forced some decisions.  The
writer of the Oxygen format copies its tabs and its escapes (`&lt;` but not
`&gt;`, except in `]]>`); `ask` is written back in the form of the manual,
and when an original does not follow it, its text is kept in a `:raw`
property; and the templates keep, as properties, their Oxygen name, type,
shortcut and description.  Names are another thing: Tempel names must be
typed in the buffer, so `cit quote q ref` became `cit-quote-q-ref` and
`>>> app` became `app`.  The templates go in sections by Emacs mode, and
the XSLT, XSD and Schematron ones, which share `nxml-mode`, are kept apart
by a `:when` condition on the file's extension.

3. The Emacs side
-----------------

Tempel lets a package add elements, through `tempel-user-elements`, and
`oxytempel.el` defines all the `ox-` ones there.  Two things could not be
done that way, because an element does not see the selected region nor the
place where the template began.  For those I put an advice around
`tempel--insert`, which receives the region: while a template of Oxygen is
inserted, the advice keeps the region and the indentation of the line.
With that, `(ox-sel)` leaves the selected text where it is the first time
and inserts a copy the next times (`title ed/ms` uses the selection twice),
and each new line, `(ox-nl "  ")`, is indented from the line where the
template starts, as Oxygen does.  Tempel's own selection element, `r`,
would not do: without a selection it becomes a field that ends the
template when one reaches it, and the cursor could then never get to the
place of `${caret}`.

Oxygen leaves the cursor at `${caret}`; Tempel at the first field.  After
the insertion, the advice moves the cursor to the field of `q`, and the
fields before it are still reached with S-TAB
(`oxytempel-start-at-caret`).  `${ask}` became a question in the
minibuffer, with completion when there is a list of values and the answer
kept for `${answer(@id)}`; the Java date patterns are translated to those
of `format-time-string`.  The ids are made by `oxytempel-id-function`,
which can be one's own function.

4. XPath on the document
------------------------

Eight of my templates take the witnesses from the document with
`${xpath_eval(...)}`: the ones marked `ok` for `<lem>`, the one `in
progress` for `<rdg>`.  Emacs has no XPath, so `oxytempel.el` sends the
buffer to `oxytempel.py xpath`, which evaluates the expressions with Saxon,
all those of the template in one call.  It must be done before Tempel
writes anything, because a template half inserted makes the document
ill-formed.  Oxygen lets one write `//witness` in a TEI document without a
prefix, so unprefixed names are taken in the namespace of the root, and
`tei:` and other usual prefixes are declared if the document does not
declare them.  The result goes in a field: Tab keeps it, typing replaces
it (`oxytempel-xpath-editable`).

5. Shortcuts, and the templates written in Emacs
------------------------------------------------

Five templates had a shortcut in Oxygen.  The same keys could not be used
in Emacs (Ctrl+B moves the cursor back), so each one gets the last letter
of its shortcut under `C-c C-y`: Ctrl+Alt+E is `C-c C-y e`.  The keys are
bound when a mode starts, from the templates that apply there.

The export also takes templates written by hand in Tempel, which have no
Oxygen properties.  Their named fields become `${ask(...)}` the first time
and `${answer(@name)}` after; `r` becomes `${selection}`; the first field,
when there is no `q`, becomes `${caret}`; `(nv-random-id)` and
`format-time-string` become `${id}` and `${date(...)}`.  What has no
equivalent, such as an arbitrary Lisp form or a LaTeX mode, is left out
with a warning.

6. A package, and signed releases
---------------------------------

Like my other programs, py-oxytempel is published as a signed RPM for
Fedora and as its source in `.zip` and `.tar.gz`, on GitHub and Codeberg.
The RPM puts the program in `/usr/share/py-oxytempel`, with its list of
stock templates, the command `oxytempel` in `/usr/bin`, and
`oxytempel.el` in Emacs's `site-lisp`.  There `oxytempel.el` has no
`oxytempel.py` beside it, so when it finds none it calls the command.
`tools/release.py` makes the files, signs each one and `SHA256SUMS` with
the project's key, checks every signature as a user would, with only the
published key, signs the tag and checks it, and only then pushes and
publishes; the scripts are those of py-pdftools, cut down to what this
project needs.

7. An option defined too early, a guide and a cheatsheet
---------------------------------------------------------

The first days of real use showed a small fault.  My configuration set
`oxytempel-id-function` to `nv-random-id`, a function of mine defined in a
file that Emacs loads later, and `setopt`, which checks the value against
the option's type, warned at every start that the value was not a
function.  It was true at that moment, and harmless, but a user without
that function would have had something worse: an error each time a
template asked for an id.  The option now accepts the name of a function
not yet defined, and when an id is needed and the function still does not
exist, the built-in one makes it, with a warning shown once.  I left the
order of my own configuration as it was; a package should not depend on
it.

The other thing was the documentation.  The README is enough to install
the program, but not to use it every day, and it says nothing about what
happens inside a template or why a key does nothing.  So there is now a
guide for the Emacs user, `docs/EMACS.md`, with its Spanish version, which
goes from the installation to the problems one meets, and a cheatsheet,
also in both languages.  Its first version put everything on one page,
but the Python commands and the Emacs keys were mixed there, and they are
used at different moments: one converts the templates now and then, and
inserts them every day.  So it has two pages, the first for Emacs (the
setup, the keys, the variables, the options) and the second for the
command line.  The cheatsheets are written in LaTeX, with a common preamble
(`mypreamble.tex`), and `tools/cheatsheet.py` compiles them with LuaLaTeX
and checks that each still has its two pages, so that nothing has
overflowed.  The PDFs are kept in git, so
that the source and the RPM carry them without needing LaTeX, and they are
attached, signed, to each release; `tools/release.py` refuses to publish
if a PDF is older than its source.  Writing the guide also showed two
things that the README did not say: that Oxygen's settings file can be
converted as it is, without an export, and that a shortcut ending in a
function key, such as Alt+F12, gets no key in Emacs.

The first version of the guide gave only the RPM and a copy by hand, but
I manage my Emacs packages with straight.el, and so will others.  The
repository was not made for it: `oxytempel.el` is in `elisp/`, and
straight.el, like package.el, looks for the Lisp at the top.  A recipe
with `:files ("elisp/oxytempel.el" "oxytempel.py")` solves it, and brings
the Python file beside the Lisp one, where `oxytempel.el` looks for it;
`oxytempel.py` finds its data through the link, because it resolves its
own path.  I tried the recipe in an Emacs without configuration, with a
straight.el directory of its own, and then with my own configuration.
The recipe first had `:after tempel`, which looked natural, but Tempel is
loaded late, at the first key that uses it, and the files opened before
would have had no keys.  `:demand t` fixed that by loading oxytempel at
startup, which is more than needed: the templates are for XML, so the
recipe now loads it with the first XML buffer,
`:hook (nxml-mode . oxytempel-mode)`.  The keys are bound in that same
buffer, because the mode adds its function to
`after-change-major-mode-hook`, which Emacs runs after `nxml-mode-hook`;
the test showed it.  The price is small: a template of no type is offered
only after the first XML file.

8. A recipe with nothing to explain
------------------------------------

The recipe of stage 7 worked, but it needed a line, `:files`, that every
user had to copy and nobody would understand without reading why.  It
came from two decisions of the first version: the Lisp file was in a
folder named `elisp/`, and it looked for `oxytempel.py` only in its own
folder.  straight.el, like package.el, takes by itself the `.el` files at
the top of a repository and in `lisp/`, and nothing else; so the folder
became `lisp/`, and `oxytempel.el` learnt a second place to look.
straight.el does not copy files into its build folder, it links them, so
`oxytempel.el` there is a link to `lisp/oxytempel.el` in the clone.
Emacs loads the compiled `.elc`, which is not a link, but the `.el` is
beside it; `oxytempel.el` follows that link to the clone, and looks for
`oxytempel.py` in its folder and in the one above, which is the top of
the clone.  The places of before still come first: the file beside it,
as `oxytempel install` leaves them, and the command of the RPM when
there is none.  Three ERT tests build each of these layouts in a
temporary folder, links included.  The recipe is now only
`(:host github :repo "nivaca/py-oxytempel")`.

Trying that recipe with a real file, not a scratch buffer, showed an
older fault, there since the first version: every `${xpath_eval(...)}`
came out empty.  For a buffer that visits a file, Emacs passes the file
as the document's base URI, and `oxytempel.py` set it on Saxon's
document builder as an attribute, which saxonche 13 no longer allows; the
error was reported as a document "not well-formed", and the fields were
left empty.  It now calls `set_base_uri`.  None of the tests had a buffer
with a file, so none saw it; now one test of the command line and one of
Emacs have one, and the Emacs one fails with the old code.

9. GitHub only
--------------

From 0.1.2 the releases are on GitHub only.  The Codeberg repository is
no longer kept up to date, and `tools/release.py` lost its steps and
options for Codeberg, with the small module that spoke to its API, which
a few days before had replaced the `tea` command.  The README, the guides
and the description name GitHub only.  `uv.lock` is now kept in git with
the code, as in my other projects.

10. A manual
------------

The guide and the cheatsheet say how to use the program, but not all of
it: the types of `${ask}`, the letters of a date pattern, the
properties of each template, the exit status of the command line, what
each message means.  I wanted a manual with everything, in the same form
as those of my other programs, py-words and py-abbr: LaTeX, with memoir,
Junicode and an index made by makeindex, built by `latexmk` in `docs/`
(`latexmkrc` and the index style `manual.ist` were copied from py-abbr),
in English and in Spanish, about thirty pages each.  It has a section for
each part of the work (installing, getting the templates out of Oxygen,
configuring Emacs, inserting, the fields, the keys, the file of
templates, the way back, the command line), one for every option, a
table of all the keys, and a list of the problems with their remedies.

Writing it was also a check of the code.  Each statement was compared
with `oxytempel.el`, `oxytempel.py` and Tempel's own source, and some
that I had in mind were wrong: Tempel shows the `:doc` of a template as
its documentation, not beside its name; a question stopped with `C-g`
leaves in the buffer what was already inserted.  The examples of
`list`, `import` and `xpath` are the program's real output.  The tests
see the manuals as they see the guides: every option has its section in
both, the names of functions and subcommands exist, the straight.el
recipe is the plain one, the two have the same sections, the version is
the program's, and the PDFs, kept in git, are not older than their
LaTeX; `tools/release.py` refuses them too if they are, and attaches
them, signed, to the release.

11. A menu, a list, and imports from Emacs
------------------------------------------

With everything in place, the daily use still had rough edges.  To see
which templates a buffer had, and their keys, I had to run `oxytempel
list` in a terminal, or press `C-c C-y C-h`, which shows command names.
After a change in Oxygen, I went to the terminal again to import, and
then reverted every open buffer to get the new keys.  I only use Emacs
in its graphical form, so I wanted a menu as well.

In Emacs there are now four commands.  `oxytempel-list-templates` shows
the templates of a buffer in a table (key, shortcut, both names, the
description); RET inserts the template of the line where the list was
called from.  `oxytempel-import` finds Oxygen's newest settings file in
`~/.com.oxygenxml` and offers it, runs the import, and binds the keys
again in every buffer.  `oxytempel-export` does the way back, and
`oxytempel-manual` opens the manual.  An *Oxygen* menu, made when it
opens, lists the templates with their keys, then all of them, then the
commands.  It is put only in buffers that have templates of their own
type.  The templates of type `text/any` apply everywhere, and otherwise
every buffer would have had the menu.  Batch Emacs does not draw menus,
so the menu was checked in a real graphical frame of `emacs -Q`.

The keys needed some care.  Each is bound as `("abbr @ana" . COMMAND)`:
`keymap-lookup` and `C-h k` still see the command, but which-key shows
the name of the template.  oxytempel now remembers what it binds.  So
turning the mode off takes the keys and the menu away (before, they
stayed), and a new `oxytempel-key-prefix`, given with `setopt`, replaces
them at once.  The first version of the rebinding left out the buffers
whose names begin with a space, to avoid the internal ones.  Those of
`with-temp-buffer`, where the tests run, are named so too, and three
tests failed.  What must be left out is the minibuffers, whose maps
belong to no editing mode.  Another detail came from Tempel: it notices
a changed file by its modification time, in whole seconds, so a second
import in the same second would have gone unseen.  The import clears
Tempel's cache.

The command line changed in the same direction.  `list` and `import`
read the newest settings file when no file is given.  `import` keeps the
file it overwrites as `oxygen.eld~`, names the keys it gives, and warns
when two shortcuts would give the same key.  `list` prints aligned
columns, with each shortcut as Oxygen shows it (`Ctrl+Alt+E`, not `ctrl
alt E` or `M1 B`) and the Emacs key, in colour on a terminal (not with
`NO_COLOR`).  The errors name the file and say in a few words what is
wrong, where before they printed Python's own message.  A mistyped
subcommand gets a suggestion (Python 3.14's `suggest_on_error`).

The manuals, guides and cheatsheets describe all this.  Updating the
manuals brought up an old mistake: `\~` in LaTeX is an accent, so
`oxygen.eld\~` and a lone `\~` came out wrong in the PDFs; they are
`\textasciitilde{}` now.  The first page of each cheatsheet had to be
rearranged to stay on one page: the example of a template went out, and
the table of problems moved to the second column.

This work, with the manual of stage 10, was released as version 0.1.3.

12. Zenodo
----------

My public projects are also kept on Zenodo, each version with a DOI of
its own, and py-oxytempel had not been there yet.  I took
`tools/zenodo.py` and its tests from py-abbr as they are: they read the
name of the project from the published key, so nothing in them had to
change.  `.zenodo.json` holds what Zenodo asks for (the author with his
ORCID and university, the licence, the keywords, English and Spanish).
`tools/release.py` now deposits each release last, after GitHub: it
collects the source of the tag and the same signed files in
`build/zenodo/`, checks every signature with the published key alone,
uploads them and publishes them.  It checks at the start that there is
a token, so that a release does not stop halfway, after GitHub.

0.1.3 had already been published on GitHub when this was added, and
`build/release/` had been deleted.  So its files were taken back from the
GitHub release (they are the signed ones, and `collect` checks them
against `SHA256SUMS` and the key) and deposited by hand:
10.5281/zenodo.25062494.  The concept DOI, which always leads to the
newest version, is 10.5281/zenodo.25062493.

The READMEs, which give that DOI, came out with version 0.1.4, the
first release to go to Zenodo by itself.

13. A tutorial with pictures
----------------------------

The guide and the manual say everything, but a new user learns faster
by doing a thing once and seeing it done. So I wrote a tutorial,
`docs/TUTORIAL.md`, and then its Spanish version, `docs/TUTORIAL_es.md`,
that goes through one small TEI document: six
templates, written as Oxygen exports them, are imported, listed, and
inserted by name, by key, with a question and with XPath, and then a
template is written by hand for Tempel. The files are in
`docs/tutorial/`, so that one can follow with the same ones; the Spanish
tutorial has its own sample, a Spanish text with templates whose
descriptions and questions are in Spanish, and its own pictures, made
by the same steps with a table of the words that change.

I wanted the pictures to be real, and to be made again when the program
changes, not taken by hand once. `tools/screenshots.py` starts an Xvfb
screen, at scale 2 so that the pictures stay sharp on large screens, and
an Emacs with no configuration and a temporary home folder;
`tools/screenshots.el` sets it up as the tutorial does and sends it the
keys of each step, as if they were typed, and ImageMagick takes the
screen. Some things did not go as planned. Emacs built for pgtk opens a
window "Warning" under X, which spoiled the cropping, so it is unmapped
at the start. A GTK menu stops Emacs's timers while it is open, so the
**Oxygen** menu is opened and taken from a process outside Emacs, with
xdotool. And which-key did not see the second key of `C-c C-y` when it
came through `unread-command-events`; those two keys are real key
presses, sent by xdotool.

The sample found two errors of the program itself. Importing a template
whose `${ask(...)}` offers values stopped with a Python error, and had
done so since 0.1.0: the dotted pairs were built with two arguments
where the class takes one, and no test converted such a question; now
one does, and the sample goes there and back byte for byte. The other
was in Emacs. After typing at `${caret}`, `tempel-previous` stopped at
the start of what was typed, which Tempel takes as the end of the
template, and the template ended; the XPath field before it could not
be reached, though the manual said it could. Now, going back, that place
leads on to the field before it, and going forward still ends the
template, as in Tempel. A smaller thing came with it: the messages of
`import` and `export` showed the whole path of a file in the home
folder; now they show it with `~`.

All this was released as version 0.1.5.

14. References to ids
---------------------

One thing of Oxygen I missed in Emacs had nothing to do with templates.
Oxygen remembers the ids of a document: with the caret after the `#` of
`corresp="#`, a key shows every `xml:id`, and one is chosen from the
list.  In a TEI edition, where glosses, notes and readings point to
passages by their id (and ids like `uvk_ycv_51c` cannot be remembered),
this is used all the time.

So `C-c C-y #` (`oxytempel-insert-id-reference`) does the same.  It
reads the ids from the buffer, every `xml:id` and `id`, in the order of
the document, and shows each one with its element and the first words
of its text, since the id alone says nothing; the chosen one goes in
after the `#`, or with a `#` of its own elsewhere.  The same list is a
`completion-at-point` function, active after a `#` inside an attribute
value, so that Corfu, or `C-M-i`, offers the ids while typing.  The key
is bound in every XML buffer, also where there are no templates, under
the same prefix; `#` cannot clash with an Oxygen shortcut, which always
ends in a letter or a function key.

Then the witnesses.  In `wit` only the ids of `<witness>` (and
`<listWit>`) make sense, and a reading often has more than one; so there
the list holds only those, and the key takes several at once, which go
in as `#A #C`.  An option, `oxytempel-id-attributes`, says which
attributes behave so and with which elements, so that `who` can offer
the persons of a drama in the same way.  Finding the attribute at point
had its own trap: searching backwards, `looking-back` is happy with the
shortest match, and took the `t` of `wit` for the attribute's name,
until the name was made to start after a space.

In my own editions the lists were slow to open, and slower with Corfu,
which asks again at each key.  Measured on a document with 8,000 ids, one
reading took 0.34 seconds, and showing the list as much again.  Three
things were to blame: the check for repeated ids looked through a list
(so the time grew with the square of the ids), the text beside each id
was read for all of them though only a dozen are seen, and the whole
document was read again at every key.  Now a hash table catches the
repeated ids, the text is read only for the ids shown, and the ids are
kept until the buffer changes, or, while completing, as long as the
typing is in the same place.  A reading takes 0.017 seconds, and a key
2 milliseconds.

All this was released as version 0.1.6.


15. Loose ends
--------------

After 0.1.6 I went back to what had been left aside.  The tutorial
did not know the references to ids, and its picture of the menu showed
it without the new item; it got a section of its own, between the fields
and the template written by hand, with three pictures in each language,
and the samples gave their paragraph an `xml:id`, so that the list has
something besides the witnesses.  The cheatsheets had a separate section
for the ids, which pushed a page out of its place; the two rows went
into the table of keys instead.

The manuals had carried about 26 lines that ran into the margin since
the first version.  Most were Lisp in code blocks, and went with a
smaller font for them; the option names, long words in narrow columns,
now may break after a hyphen (a small macro in expl3 that adds a break
point after each one); and the long error messages of the last chapter
wrap as labels.  None is left.  Last, the copy of `tools/zenodo.py` and
its test, which py-oxytempel shares with py-abbr, lost its long lines
and one-letter names in both projects at once, so that they stay the
same file.

All this was released as version 0.1.7.

Two first attempts were wrong, and the tests showed it: the text shown
for an id ran past the end of its element, and the completion took its
bounds from match data that the search for the ids had already
overwritten.  In the same version the changelogs got the date of each
release, and the Spanish angle quotes were replaced everywhere by
curly ones.


In version 0.1.8 the quotes of the Spanish manual are curly, as in my other
texts.  The LaTeX package csquotes prints the angle ones in its Spanish
style, and I had not seen it; a test looks now for that style.  The deposit
for Zenodo became a `.zip` with only the source of the tag.

Testing
-------

There are 107 tests in seven files, which `tools/test.py` runs in parallel.
`test_oxygen.py` (16) reads the exported file and writes it back byte for
byte, separates the 56 own templates from the stock ones, and checks the
scanner and `ask` on the hard cases of the manual, and a question with
values there and back.  `test_tempel.py` (20)
checks the names, the Lisp reader and writer, the sections, the round trip
of the 365 templates, and the export of templates written by hand.
`test_cli.py` (25) runs the commands as a program: the settings file
found by itself, the backup, the samples of the tutorials there and back, the
home folder written as `~`, the columns and colours of `list`, the
messages for a missing file or one that is not XML, the shortcuts and
their keys, and the XPath on TEI documents with and without namespace
and on broken ones.  `test_emacs.py`
runs, in an Emacs without configuration, the 40 ERT tests of
`tests/oxytempel-tests.el`, which insert the real templates in a TEI
document and look at the result: the selection, the computed witnesses,
the place of the cursor (and the way back from it), the indentation, the questions, the keys, an
id function that is not defined, where `oxytempel.py` is found, XPath
in a buffer that visits a file, the menu, the list, the import and
export from Emacs, a new prefix, the keys taken away with the
mode, and the ids of a document, listed, inserted and completed (only the
witnesses in `wit`).  `test_docs.py` (18) checks the guides, the two tutorials,
the manuals and the cheatsheets against the code: every option and function they name
exists, every option is documented, the commands are real ones, the
straight.el recipe is the plain one and finds the Lisp file, the links
lead somewhere, the two manuals have the same sections and the
program's version, the PDFs are not older than their LaTeX, and every
picture that `tools/screenshots.el` takes is shown in each tutorial,
which have the same sections.
`test_zenodo.py` (22) collects a deposit from a release made with a
throwaway key, checks its signatures, and uploads it to a fake Zenodo
server, with the README as its description and each new version under
the first.  `test_release.py` (5) checks that the versions agree, that the pinned key
is the published one, and signs and verifies with a throwaway key in a
temporary `GNUPGHOME` (and fails, as it should, with the wrong key).  The
RPM runs the same tests in its `%check`.

Before the tests were written, the templates were also inserted one by
one in Emacs 31, and the results read; the pictures of the tutorial
were looked at one by one as well.  py-oxytempel has 21 files of code,
packaging and tests, with about 6,400 lines, besides the two guides, the
two tutorials (340 lines each),
LaTeX of the cheatsheets (540 lines) and that of the two manuals (3,400
lines).
