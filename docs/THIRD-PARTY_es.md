Software libre que usa py-oxytempel
===================================

py-oxytempel es software libre, bajo la Licencia Pública General de GNU,
versión 3 o posterior (GPL-3.0-or-later).  Lo forman solo archivos
propios: no se copió en este repositorio código de ninguno de los
programas siguientes.  Se instalan aparte, y cada uno conserva su licencia.

Con qué funciona
----------------

| Software | Para qué se usa | Licencia |
|---|---|---|
| [Python](https://www.python.org/) 3.14 o posterior, con su biblioteca estándar | El lenguaje de `oxytempel.py` | Python Software Foundation License (PSF-2.0) |
| [GNU Emacs](https://www.gnu.org/software/emacs/) 29.1 o posterior | Corre `lisp/oxytempel.el` | GPL-3.0-or-later |
| [Tempel](https://github.com/minad/tempel), de Daniel Mendler | El paquete de plantillas que amplía `oxytempel.el`, y cuyo formato de archivo escribe y lee `oxytempel.py` | GPL-3.0-or-later |
| [compat](https://github.com/emacs-compat/compat), de Daniel Mendler y otros | Lo necesita Tempel | GPL-3.0-or-later |
| [saxonche](https://pypi.org/project/saxonche/) (SaxonC-HE, de Saxonica), opcional | Evalúa `${xpath_eval(...)}` con XPath 3.1 | Mozilla Public License 2.0 (MPL-2.0) |

Lo aprendido de otros proyectos
-------------------------------

- **Tempel**, de Daniel Mendler, <https://github.com/minad/tempel>,
  GPL-3.0-or-later.  Se leyó su código, `tempel.el` (no se copió), para
  conocer el formato de sus archivos de plantillas (secciones por modo, la
  condición `:when`, las propiedades `:doc` y `:ann`), los elementos que
  admite una plantilla, el gancho `tempel-user-elements` y la manera como
  `tempel--insert` trata la región y los campos.  `oxytempel.el` envuelve
  con un *advice* `tempel--insert`, función interna de Tempel; depende, por
  tanto, de que sus argumentos sigan siendo `(TEMPLATE REGION)`.

Oxygen XML Editor, de Syncro Soft, es software privativo, y nada de su código forma
parte de py-oxytempel.  El formato de su archivo de plantillas se tomó de
un archivo exportado por Oxygen y de la página de su manual *Code
Templates Preferences*; la lista de `data/oxygen-stock.json` nombra sus
plantillas de fábrica (tipo, nombre y una suma de control del texto), no
su texto.  El archivo de prueba `tests/data/code-templates.xml` es un
archivo entero exportado por Oxygen, y sí trae el texto de esas
plantillas; está ahí solo para las pruebas.

Con qué se hacen las imágenes del tutorial
------------------------------------------

`tools/screenshots.py` hace las imágenes de `docs/TUTORIAL.md` con estos
programas; ninguno hace falta para usar py-oxytempel.

| Software | Para qué se usa | Licencia |
|---|---|---|
| [Vertico](https://github.com/minad/vertico), de Daniel Mendler | Las listas del minibúfer | GPL-3.0-or-later |
| [Corfu](https://github.com/minad/corfu), de Daniel Mendler | La lista de plantillas junto al cursor | GPL-3.0-or-later |
| [Modus themes](https://protesilaos.com/emacs/modus-themes), de Protesilaos Stavrou, parte de GNU Emacs | Los colores (Modus Operandi) | GPL-3.0-or-later |
| [Fuentes DejaVu](https://dejavu-fonts.github.io/) | La letra (DejaVu Sans Mono) | Licencia de las fuentes Bitstream Vera, y dominio público |
| [Xvfb](https://www.x.org/), del proyecto X.Org | Una pantalla sin monitor, donde corre Emacs | MIT |
| [xdotool](https://github.com/jordansissel/xdotool), de Jordan Sissel | Abre el menú y oprime teclas desde fuera de Emacs | BSD-3-Clause |
| [ImageMagick](https://imagemagick.org/) | Toma las capturas y las recorta | ImageMagick License |

Con qué se prueba y se publica
-----------------------------

| Software | Para qué se usa | Licencia |
|---|---|---|
| `unittest`, de Python | Las pruebas de Python | PSF-2.0 |
| ERT, parte de GNU Emacs | Las pruebas de Emacs, en `tests/oxytempel-tests.el` | GPL-3.0-or-later |
| [GnuPG](https://gnupg.org/) | Firma los archivos de una versión y la etiqueta, y comprueba las firmas | GPL-3.0-or-later |
| [RPM](https://rpm.org/) (rpm-build, rpm-sign) | Construye y firma el RPM, y comprueba su firma | GPL-2.0-or-later |
