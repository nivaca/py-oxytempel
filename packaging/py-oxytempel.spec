# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
# RPM de py-oxytempel: packaging/build-rpm.sh lo construye.

Name:           py-oxytempel
Version:        0.1.8
Release:        1%{?dist}
Summary:        Oxygen XML Editor code templates in Emacs (Tempel), and back
License:        GPL-3.0-or-later
URL:            https://github.com/nivaca/py-oxytempel
Source0:        %{name}-%{version}.tar.gz
BuildArch:      noarch
BuildRequires:  python3 >= 3.14
Requires:       python3 >= 3.14
Requires:       emacs-filesystem
# Tempel (de MELPA o GNU ELPA) no está en Fedora: se instala en Emacs

%description
py-oxytempel converts the code templates file exported by Oxygen XML
Editor into a template file for Tempel, the Emacs template package, and
back.  Its Emacs Lisp part, oxytempel.el, makes the converted templates
work as in Oxygen: the selection is wrapped, ids are made, questions are
asked in the minibuffer, ${xpath_eval(...)} is computed on the document
(with saxonche, installed with pip), the cursor ends at ${caret}, and the
templates with a shortcut get a key.

%prep
%autosetup -n %{name}-%{version}

%build
# nada que compilar: Python y Emacs Lisp

%install
# el programa y sus datos juntos, como en el código fuente
install -Dpm 0755 oxytempel.py %{buildroot}%{_datadir}/%{name}/oxytempel.py
install -Dpm 0644 data/oxygen-stock.json %{buildroot}%{_datadir}/%{name}/data/oxygen-stock.json
install -Dpm 0644 lisp/oxytempel.el %{buildroot}%{_datadir}/%{name}/lisp/oxytempel.el
install -d %{buildroot}%{_bindir}
ln -s ../share/%{name}/oxytempel.py %{buildroot}%{_bindir}/oxytempel
# oxytempel.el, para que Emacs lo encuentre sin más
install -Dpm 0644 lisp/oxytempel.el %{buildroot}%{_emacs_sitelispdir}/oxytempel.el

%check
# en paralelo; las de Emacs y XPath se saltan si faltan Tempel o saxonche
export HOME="$PWD/check-home"
%{python3} tools/test.py
%{buildroot}%{_bindir}/oxytempel --version | grep -q '%{version}'

%files
%license LICENSE
%doc README.md README_es.md CHANGELOG.md CHANGELOG_es.md docs/DESCRIPTION.md docs/DESCRIPCIÓN_es.md docs/THIRD-PARTY.md docs/THIRD-PARTY_es.md
%doc docs/EMACS.md docs/EMACS_es.md docs/cheatsheet/oxytempel-cheatsheet.pdf docs/cheatsheet/oxytempel-cheatsheet_es.pdf
%doc docs/MANUAL_en.pdf docs/MANUAL_es.pdf
%doc docs/TUTORIAL.md docs/TUTORIAL_es.md docs/img docs/tutorial
%{_bindir}/oxytempel
%{_datadir}/%{name}/
%{_emacs_sitelispdir}/oxytempel.el

%changelog
* Wed Dec 30 2026 Nicolas Vaughan <nicolasvaughan@proton.me> - 0.1.8-1
- Curly quotes in the Spanish manual, instead of angle ones

* Wed Dec 16 2026 Nicolas Vaughan <nicolasvaughan@proton.me> - 0.1.7-1
- The tutorials show the references to ids; 24 pictures in each language
- Manuals without overfull lines; the id keys in the cheatsheets

* Wed Dec 16 2026 Nicolas Vaughan <nicolasvaughan@proton.me> - 0.1.6-1
- References to ids, as in Oxygen: C-c C-y # and completion after #;
  only the witnesses in @wit, several at once
- Fast id lists in long documents

* Thu Dec 10 2026 Nicolas Vaughan <nicolasvaughan@proton.me> - 0.1.5-1
- A tutorial with pictures, in English and Spanish
- Fixed: importing ${ask} with values failed; tempel-previous from text
  typed at ${caret} ended the template

* Thu Dec 10 2026 Nicolas Vaughan <nicolasvaughan@proton.me> - 0.1.4-1
- Every release is also deposited on Zenodo, with a DOI of its own

* Thu Dec 10 2026 Nicolas Vaughan <nicolasvaughan@proton.me> - 0.1.3-1
- An Oxygen menu, a list of the templates, import and export from Emacs
- Keys named for which-key, taken away with the mode; a new prefix applies
  at once
- Command line: Oxygen's settings file found by itself, a backup on import,
  clearer list and errors
- A user manual, in English and Spanish

* Sun Nov 29 2026 Nicolas Vaughan <nicolasvaughan@proton.me> - 0.1.2-1
- Fix ${xpath_eval} in buffers that visit a file (saxonche 13)
- lisp/ in place of elisp/: straight.el needs no :files; oxytempel.el finds
  oxytempel.py in straight.el's clone
- Releases on GitHub only

* Sun Nov 29 2026 Nicolas Vaughan <nicolasvaughan@proton.me> - 0.1.1-1
- oxytempel-id-function may name a function defined later; a guide for Emacs
  users, and a cheatsheet

* Sun Nov 29 2026 Nicolas Vaughan <nicolasvaughan@proton.me> - 0.1.0-1
- First version
