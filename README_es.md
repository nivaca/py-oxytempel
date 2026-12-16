# py-oxytempel — las plantillas de código de Oxygen XML Editor en Emacs (Tempel), y de vuelta

*(English: [README.md](README.md))*

**Versión 0.1.6** (`python3 oxytempel.py --version`)

`oxytempel.py` lee el archivo de plantillas de código que exporta Oxygen
XML Editor y escribe uno de plantillas para [Tempel](https://github.com/minad/tempel),
el paquete de plantillas de Emacs. También hace el camino inverso: a
partir de archivos de Tempel escribe uno que Oxygen puede importar.
`lisp/oxytempel.el` hace que las plantillas convertidas se porten en
Emacs como en Oxygen: envuelven la selección, `${id}` da un id nuevo,
`${ask(...)}` pregunta en el minibúfer, `${xpath_eval(...)}` se calcula
sobre el documento con Saxon, el cursor queda en `${caret}` y las
plantillas con atajo reciben una tecla.

Las plantillas de fábrica de Oxygen (309, en `data/oxygen-stock.json`) se dejan fuera,
salvo con `--all`; así solo se importan las propias.

Una guía paso a paso para quien usa Emacs está en
[docs/EMACS_es.md](docs/EMACS_es.md); un tutorial con imágenes, que
recorre paso a paso un documento de ejemplo, en
[docs/TUTORIAL_es.md](docs/TUTORIAL_es.md); y una
hoja de referencia, con una
página para Emacs y otra para la línea de comandos, en
[docs/cheatsheet/oxytempel-cheatsheet_es.pdf](docs/cheatsheet/oxytempel-cheatsheet_es.pdf).
Todo, con cada opción y cada tecla, está en el manual del usuario,
[docs/MANUAL_es.pdf](docs/MANUAL_es.pdf) (en inglés,
[docs/MANUAL_en.pdf](docs/MANUAL_en.pdf)); su fuente es
`docs/MANUAL_es.tex`, que `latexmk` compone con LuaLaTeX en `docs/`.

## Requisitos

- Python 3.14 o posterior.
- Emacs 29.1 o posterior, con Tempel.
- [saxonche](https://pypi.org/project/saxonche/) (`pip install saxonche`),
  solo para las plantillas que usan `${xpath_eval(...)}`.

## Instalación

### En Emacs, con straight.el

[straight.el](https://github.com/radian-software/straight.el) instala la
parte de Emacs desde el repositorio, y Tempel con ella:

```elisp
(use-package tempel
  :straight t)

(use-package oxytempel
  :straight (:host github :repo "nivaca/py-oxytempel")
  :hook (nxml-mode . oxytempel-mode))   ; con el primer archivo XML
```

No hace falta `:files`: straight.el encuentra solo `lisp/oxytempel.el`,
y `oxytempel.el` encuentra `oxytempel.py` en el mismo clon, de modo que
las plantillas con `${xpath_eval(...)}` funcionan sin instalar nada
más.  El mismo clon da la línea
de comandos, `~/.emacs.d/straight/repos/py-oxytempel/oxytempel.py`.  Para
actualizar: `M-x straight-pull-package RET oxytempel`, y se reinicia
Emacs.

### Con el RPM, en Fedora

Con el RPM de la versión (firmado; antes se importa la clave):

```sh
sudo rpm --import RPM-GPG-KEY-py-oxytempel
sudo dnf install ./py-oxytempel-0.1.6-1.fc45.noarch.rpm
```

Instala la orden `oxytempel` y pone `oxytempel.el` en el `site-lisp` de
Emacs.

### A mano

Se corre `oxytempel.py` desde el código fuente (el `.zip` o el `.tar.gz`
de la versión), y se copian los archivos de Emacs con `install`, como se
explica abajo. Cada
archivo de una versión trae su firma (`ARCHIVO.asc`), y `SHA256SUMS` va
firmado también:

```sh
gpg --import RPM-GPG-KEY-py-oxytempel
gpg --verify SHA256SUMS.asc && sha256sum -c SHA256SUMS
```

El código y las versiones están en
[GitHub](https://github.com/nivaca/py-oxytempel). Cada versión desde la
0.1.3 se guarda también en Zenodo, con el código y los mismos archivos
firmados: [10.5281/zenodo.25062493](https://doi.org/10.5281/zenodo.25062493)
(este DOI lleva siempre a la versión más nueva).

## Uso

Se exportan las plantillas desde Oxygen (*Options > Preferences > Editor >
Templates > Code Templates > Export*), o se usa tal cual su archivo de
preferencias (en Linux, `~/.com.oxygenxml/oxyOptionsSa29.0.xml`), y luego:

```sh
python3 oxytempel.py list "code templates.xml"         # cuáles son propias
python3 oxytempel.py import "code templates.xml" -o ~/.emacs.d/oxygen.eld
python3 oxytempel.py install ~/.emacs.d/lisp           # oxytempel.el y .py
```

(con el RPM, `oxytempel` en lugar de `python3 oxytempel.py`; con
straight.el, el `oxytempel.py` de su clon; en ambos casos, sin
`install`).  Sin archivo, `list` e `import` leen el archivo de
preferencias más nuevo de `~/.com.oxygenxml`; `import` guarda el archivo
que reemplaza como `oxygen.eld~`.  En la configuración de Emacs, con straight.el, basta la
forma `use-package` de arriba; si no:

```elisp
(add-to-list 'load-path "~/.emacs.d/lisp")   ; no hace falta con el RPM
(require 'oxytempel)
(oxytempel-mode 1)
```

El modo añade `oxytempel-templates-file` (por omisión `oxygen.eld` en
`user-emacs-directory`) a `tempel-path`. Las plantillas se insertan con
`tempel-complete`, `tempel-expand` o `tempel-insert`, como cualquier otra
de Tempel; para envolver un texto, se selecciona antes.  En un Emacs
gráfico, los búferes XML tienen un menú *Oxygen* con las plantillas y las
órdenes; `M-x oxytempel-list-templates` muestra las plantillas del búfer
con sus teclas, y `M-x oxytempel-import` las vuelve a importar de Oxygen
y asigna enseguida las teclas nuevas.  `C-c C-y #` muestra los
`xml:id` del documento e inserta una referencia a uno, como hace Oxygen
después de `#`.

De vuelta a Oxygen:

```sh
python3 oxytempel.py export ~/.emacs.d/oxygen.eld -o vuelta.xml
```

(o `M-x oxytempel-export`) y se importa `vuelta.xml` en la misma página
de preferencias. También se
pueden exportar plantillas escritas a mano en Tempel (sus campos pasan a
`${ask}` y `${answer}`, `r` a `${selection}`, el primer campo o `q` a
`${caret}`); lo que no tiene equivalente en Oxygen se deja fuera, con un
aviso.

## En qué se convierte cada variable de Oxygen

| Oxygen | En el archivo de Tempel | En Emacs |
|---|---|---|
| `${caret}` | `q` | donde queda el cursor (`oxytempel-start-at-caret`) |
| `${selection}` | `(ox-sel)` | el texto seleccionado; una copia donde se repite |
| `${id}` | `(ox-id)` | `oxytempel-id-function` (11 letras y cifras) |
| `${ask('msg', tipo, (valores), 'omisión', @id)}` | `(ox-ask "msg" :type ... :default ...)` | una pregunta en el minibúfer, con compleción de los valores |
| `${answer(@id)}` | `(ox-answer "id")` | la respuesta dada antes |
| `${xpath_eval(expr)}` | `(ox-xpath "expr")` | el resultado, en un campo editable (`oxytempel-xpath-editable`) |
| `${date(patrón)}` | `(ox-date "patrón")` | la fecha, con el patrón de Java |
| un salto de línea y su sangría | `(ox-nl "  ")` | sangrado a partir de la línea donde empieza la plantilla |
| cualquier otra (`${user}`, `${cfn}`, `${env(X)}`...) | `(ox-var "...")` | su valor, para las corrientes |

Los nombres de las plantillas pasan a nombres que se pueden escribir:
`cit quote q ref` queda en `cit-quote-q-ref`, `>>> app` en `app`. El
nombre original, el tipo, el atajo y la descripción se guardan en la
plantilla (`:oxygen-name`, `:oxygen-type`, `:oxygen-key`, `:doc`), y la
exportación los restituye. Los atajos de Oxygen se vuelven teclas bajo
`oxytempel-key-prefix` (`C-c C-y`) con la última letra del atajo:
Ctrl+Alt+E es `C-c C-y e`.

## Pruebas

```sh
python3 tools/test.py
```

corre las pruebas en paralelo, cada archivo en un proceso propio. Las
de firmas usan una clave desechable, en un `GNUPGHOME` temporal. Las de
Emacs necesitan un `emacs` de verdad (o `EMACS`), y Tempel y compat
(`TEMPEL_DIR`, `COMPAT_DIR`, o los instalados en `~/.emacs.d`).

Cómo se publica una versión está en [packaging/RELEASING.md](packaging/RELEASING.md) (en inglés).

## Licencia

Licencia Pública General de GNU, versión 3 o posterior (GPL-3.0-or-later);
véanse [LICENSE](LICENSE) y [docs/THIRD-PARTY_es.md](docs/THIRD-PARTY_es.md).

Nicolas Vaughan, <nicolasvaughan@proton.me>
