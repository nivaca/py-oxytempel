# Releasing py-oxytempel

1. Set the new version in `pyproject.toml`, `oxytempel.py` (`VERSION`),
   `lisp/oxytempel.el` (`;; Version:`) and the spec, with a changelog
   entry, and add it to `CHANGELOG.md` and `CHANGELOG_es.md`:

   ```bash
   rpmdev-bumpspec -n 0.2.0 -c "What changed" \
       -u "Nicolas Vaughan <nicolasvaughan@proton.me>" packaging/py-oxytempel.spec
   ```

   `tests/test_release.py` fails while the versions differ.

   If the cheatsheets changed (`docs/cheatsheet/*.tex`, or the version),
   rebuild them with `python3 tools/cheatsheet.py` (LuaLaTeX) and commit the
   PDFs; `tools/release.py` refuses a PDF older than its LaTeX.  The same
   for the manuals (`docs/MANUAL_en.tex`, `docs/MANUAL_es.tex`, whose
   `\version` is the program's): `cd docs && latexmk MANUAL_en.tex
   MANUAL_es.tex`, and commit the two PDFs.

2. Commit, then publish:

   ```bash
   python3 tools/release.py --notes-file NOTES.md
   ```

   This runs the tests (in parallel); makes the source as `.tar.gz` and
   `.zip` and the signed RPM (`packaging/build-rpm.sh --sign`, which checks
   the RPM's signature with `rpmkeys -K` in a temporary `--dbpath`); signs
   every file (`FILE.asc`), with `SHA256SUMS` and its signature, and checks
   each one with only the published key, in a temporary `GNUPGHOME`
   (`tools/sign_release.py`); tags `vVERSION`, signed, and checks the tag
   (`git tag --verify`); pushes to GitHub (`origin`); and attaches the
   files, their signatures, `SHA256SUMS`, its signature, the two
   cheatsheet and manual PDFs (signed too) and `packaging/RPM-GPG-KEY-py-oxytempel`
   to the GitHub release.  Last, it deposits the release on Zenodo
   (`tools/zenodo.py collect --packages`, then `upload --publish`): the
   source of the tag and the same signed files, with a new DOI under the
   concept DOI 10.5281/zenodo.25062493; the metadata are in `.zenodo.json`.
   It needs a Zenodo token (`$ZENODO_TOKEN`, or the keyring:
   `secret-tool store --label="Zenodo token" service zenodo`), checked at
   the start; `--zenodo-draft` leaves the deposit as a draft, and
   `--no-zenodo` leaves Zenodo out.  `--dry-run` only shows the commands.

   Everything is made in `build/release/`, `build/zenodo/` and `build/rpm/`;
   `build/release/` and `build/zenodo/` are deleted once published. Only the newest `.rpm`, `.tar.gz` and `.zip`
   are kept, in `dist/`.

The signing key is the project's (`SIGNING_KEY` in
`packaging/build-rpm.sh`); its public part is
`packaging/RPM-GPG-KEY-py-oxytempel`. gpg asks for its passphrase.
