Las plantillas de Oxygen en Emacs
=================================

*(English: [EMACS.md](EMACS.md). Un resumen, con una página para
Emacs y otra para la línea de comandos:
[cheatsheet/oxytempel-cheatsheet_es.pdf](cheatsheet/oxytempel-cheatsheet_es.pdf).
Todo en detalle, con un índice: [MANUAL_es.pdf](MANUAL_es.pdf).
Un primer ensayo, paso a paso y con imágenes:
[TUTORIAL_es.md](TUTORIAL_es.md).)*

Esta guía es para quien tiene plantillas de código en Oxygen XML Editor y
quiere usarlas en Emacs.  Va de la instalación al uso diario, y termina
con qué hacer cuando algo no funciona.  Las plantillas las inserta
[Tempel](https://github.com/minad/tempel); py-oxytempel las convierte y
hace que se comporten como en Oxygen.


1. Qué hace falta
-----------------

- Emacs 29.1 o posterior, con el paquete Tempel (straight.el lo instala
  junto con oxytempel; si no, de GNU ELPA o MELPA).
- Python 3.14 o posterior.
- saxonche (`pip install saxonche`), solo si alguna plantilla usa
  `${xpath_eval(...)}`.  Sin él esas plantillas siguen funcionando, pero
  la parte calculada queda vacía.

Oxygen no tiene que estar en el computador donde corre Emacs: basta con
su archivo de plantillas.


2. Instalación
--------------

Hay tres maneras.  En cualquiera, `oxytempel.el` necesita tener
`oxytempel.py` al lado, o la orden `oxytempel` en el `PATH`: la llama
para evaluar XPath.

**Con straight.el.**  Si los paquetes de Emacs se manejan con
[straight.el](https://github.com/radian-software/straight.el), esta forma
en el archivo de inicio instala oxytempel desde su repositorio, y Tempel
con él.  oxytempel se carga, y su modo se enciende, al abrir el primer
archivo XML, no al arrancar:

```elisp
(use-package tempel
  :straight t)

(use-package oxytempel
  :straight (:host github :repo "nivaca/py-oxytempel")
  :hook (nxml-mode . oxytempel-mode))   ; con el primer archivo XML
```

Las teclas de la sección 7 quedan también en ese primer búfer XML.  Las
plantillas sin tipo (que se ofrecen en cualquier modo) solo aparecen
después del primer archivo XML de la sesión; para tenerlas desde el
arranque, se escriben `:demand t` y `:config (oxytempel-mode 1)` en lugar
de la línea `:hook`.

La receta no necesita `:files`: straight.el toma solo
`lisp/oxytempel.el` y lo enlaza en su carpeta de compilación;
`oxytempel.el` sigue ese enlace hasta el clon, donde está
`oxytempel.py`, y lo usa para XPath.  straight.el guarda el clon en
`~/.emacs.d/straight/repos/py-oxytempel/` (bajo `straight-base-dir`), y
su `oxytempel.py` sirve también de línea de comandos para la sección 3;
un nombre corto para él, en la terminal:

```sh
alias oxytempel='python3 ~/.emacs.d/straight/repos/py-oxytempel/oxytempel.py'
```

(en fish, lo mismo con `alias oxytempel 'python3 ...'`).  Para
actualizar: `M-x straight-pull-package RET oxytempel`, y se reinicia
Emacs, que lo reconstruye.  Si las versiones están congeladas
(`straight-freeze-versions`), se vuelven a congelar después.

**Con el RPM, en Fedora.**  El RPM de la versión instala la orden
`oxytempel`, y `oxytempel.el` en el `site-lisp` de Emacs, donde Emacs lo
encuentra sin más configuración.  Tempel hay que instalarlo aparte, en
Emacs.

```sh
sudo rpm --import RPM-GPG-KEY-py-oxytempel
sudo dnf install ./py-oxytempel-0.1.6-1.fc45.noarch.rpm
```

**A mano.**  Se descomprime el código fuente (`.zip` o `.tar.gz`) y se
copian a una carpeta propia los dos archivos que Emacs necesita:

```sh
python3 oxytempel.py install ~/.emacs.d/lisp
```

Así quedan `oxytempel.el` y `oxytempel.py` uno junto al otro.

En las órdenes que siguen, `oxytempel` es la orden del RPM (o el alias de
arriba); desde el código fuente, escríbase `python3 oxytempel.py`.


3. La conversión
----------------

Las plantillas se pueden sacar de Oxygen de dos maneras.

**Exportarlas.**  En Oxygen, *Options > Preferences > Editor > Templates >
Code Templates*, botón *Export*.  Eso escribe un archivo XML, por ejemplo
`code templates.xml`.

**Leer directamente el archivo de preferencias de Oxygen.**  Oxygen
guarda sus preferencias, plantillas incluidas, en un solo archivo, y
`oxytempel` lo lee tal cual.  En Linux es
`~/.com.oxygenxml/oxyOptionsSa29.0.xml` (el número es la versión de
Oxygen).  Sirve cuando las plantillas cambiaron después de la última
exportación, porque no hay nada que exportar.  Si se cambió una plantilla
con Oxygen todavía abierto, conviene cerrarlo antes, para que el archivo
tenga el cambio.

Luego se mira qué hay y se convierte:

```sh
oxytempel list
oxytempel import -o ~/.emacs.d/oxygen.eld
```

Sin archivo, las dos leen el archivo de preferencias más nuevo de
`~/.com.oxygenxml`, y dicen cuál; un archivo exportado se da como primer
argumento.  `list` marca cada plantilla como propia (`own`) o como una de
las que trae Oxygen (`stock`: 309, de XSLT, XSD, XQuery y demás), con su
atajo y la tecla que recibe en Emacs.  `import` convierte solo las
propias, salvo que se le dé `--all`, y nombra las teclas que asigna.  El
resultado, `oxygen.eld`, es un archivo de Tempel: datos de Emacs Lisp,
una plantilla por lista, que se pueden leer y editar a mano.

`import` sobrescribe el archivo que escribe, y guarda el anterior como
`oxygen.eld~`, hasta la importación siguiente.  Las plantillas de Tempel
propias van en otro archivo (el `templates` o `tempel.eld` de siempre),
nunca en `oxygen.eld`; si no, la siguiente importación las borra.  Si dos
atajos darían la misma tecla en Emacs, `import` lo avisa.

**Desde Emacs.**  Con oxytempel instalado, `M-x oxytempel-import` hace lo
mismo sin terminal: propone el archivo de preferencias más nuevo de
Oxygen (RET lo toma), escribe `oxytempel-templates-file` y asigna las
teclas nuevas enseguida, en todos los búferes.  Con `C-u` vienen también
las de fábrica.


4. La configuración de Emacs
----------------------------

Con straight.el, basta la forma `use-package` de la sección 2.  Si no, lo
mínimo, en el archivo de inicio:

```elisp
(add-to-list 'load-path "~/.emacs.d/lisp")   ; no hace falta con el RPM
(require 'oxytempel)
(oxytempel-mode 1)
```

`oxytempel-mode` añade `oxygen.eld` a `tempel-path`, de modo que Tempel
ofrece esas plantillas junto a las propias, y asigna teclas a las
plantillas que tenían atajo en Oxygen (sección 7).  Si `oxygen.eld` no
está en `user-emacs-directory`, hay que decir dónde está antes de
encender el modo:

```elisp
(setopt oxytempel-templates-file "~/Dropbox/emacs/oxygen.eld")
```

Con straight.el, va en el `:custom` de la forma `use-package`,
`(oxytempel-templates-file "~/Dropbox/emacs/oxygen.eld")`, que se fija
antes de que el modo se encienda por primera vez.

Tempel no trae teclas para insertar plantillas; las pone uno.  Una
configuración corriente, con `use-package` y straight.el (sin
straight.el, se quitan las líneas `:straight`):

```elisp
(use-package tempel
  :straight t
  :bind (("M-+" . tempel-complete)   ; completa el nombre junto al cursor
         ("M-*" . tempel-insert)     ; elige de una lista
         :map tempel-map
         ("TAB" . tempel-next)       ; campo siguiente
         ("<tab>" . tempel-next)
         ("S-TAB" . tempel-previous) ; campo anterior
         ("<backtab>" . tempel-previous)))

(use-package oxytempel
  :straight (:host github :repo "nivaca/py-oxytempel")
  :hook (nxml-mode . oxytempel-mode)    ; con el primer archivo XML
  :custom (oxytempel-templates-file "~/Dropbox/emacs/oxygen.eld"))
```

`M-+` y `M-*` son solo una sugerencia, las del README de Tempel; sirve
cualquier tecla libre.  Esta guía las nombra por su orden.

Tab y Mayús+Tab se asignan dos veces a propósito.  En un Emacs gráfico,
la tecla Tab es primero el evento `<tab>`, que solo se vuelve `TAB` si
ningún mapa activo asigna `<tab>`; un modo que lo asigne (Org, algunas
interfaces de completado) le quitaría la tecla a los campos de la
plantilla.  Con `<tab>` y `<backtab>` también en `tempel-map`, Tempel
gana mientras haya una plantilla activa.

Para expandir una plantilla escribiendo su nombre exacto y completando
(TAB, si `tab-always-indent` vale `complete`, o `M-TAB`), se pone
`tempel-expand` de primero en `completion-at-point-functions`;
`nxml-mode` es un modo de texto, así que el XML queda incluido:

```elisp
(defun mi-tempel-capf ()
  (add-hook 'completion-at-point-functions #'tempel-expand -90 t))
(dolist (hook '(prog-mode-hook text-mode-hook conf-mode-hook))
  (add-hook hook #'mi-tempel-capf))
```

Una plantilla propia puede tener tecla: `(tempel-insert 'NOMBRE)` la
inserta por su nombre.  El manual (`MANUAL_es.pdf`, sección 4.4) trae una
configuración completa de este tipo.


5. Insertar una plantilla
-------------------------

Cada plantilla se ofrece solo donde corresponde.  Las de tipo XML, en
`nxml-mode`; las de XSLT, XSD y Schematron, también en `nxml-mode`, pero
solo en un archivo con su extensión (`.xsl` o `.xslt`, `.xsd`, `.sch`);
las que no tienen tipo, en todas partes.  Las que estaban desactivadas en
Oxygen se convierten, pero no se ofrecen nunca.

Hay tres maneras de insertar una:

- `M-x tempel-insert` muestra la lista de plantillas e inserta la
  elegida.
- `tempel-complete` completa el nombre escrito antes del cursor: se
  escribe `cit`, se llama, y ofrece las plantillas cuyo nombre empieza
  por `cit`.
- `tempel-expand` inserta la plantilla cuyo nombre es exactamente la
  palabra antes del cursor.  Suele ponerse en
  `completion-at-point-functions`, para que lo haga TAB.

Los nombres son los de Oxygen, vueltos palabras que se pueden escribir:
en minúsculas, cada tramo de espacios y signos cambiado por un guion, y
sin guiones en los extremos.  Así `cit quote q ref` es `cit-quote-q-ref`,
y `>>> app` es `app`.  El nombre original se guarda en la plantilla
(`:oxygen-name`), y su descripción de Oxygen, si la tenía, es el `:doc`
de la plantilla.

**El menú Oxygen.**  En un Emacs gráfico, un búfer con plantillas de su
propio tipo (XML, XSLT, CSS...) tiene un menú *Oxygen* en la barra de
menús: primero las plantillas con tecla, luego todas en *All Templates*,
y las órdenes de esta guía (lista, importar, exportar, abrir
`oxygen.eld`, configurar, el manual).

**La lista.**  `M-x oxytempel-list-templates` muestra las plantillas del
búfer en una tabla, con su tecla, su atajo de Oxygen, sus nombres y su
descripción.  RET inserta la plantilla de la línea en el búfer, `o` la
muestra en `oxygen.eld`, `g` las lee otra vez, `q` cierra la lista.

**Envolver texto.**  Se selecciona el texto (la región) y se inserta una
plantilla que use `${selection}`: el texto queda donde estaba
`${selection}`.  Si la plantilla usa `${selection}` más de una vez, el
texto seleccionado se queda en el primer lugar y en los demás va una
copia.  Sin selección, el lugar queda vacío.

**Sangría.**  Una plantilla de varias líneas se sangra a partir de la
línea donde se inserta, como en Oxygen: dentro de un `<div>` sangrado,
cada línea de la plantilla empieza con la sangría de ese `<div>` más la
suya.


6. Dentro de una plantilla
--------------------------

Mientras se llena, la plantilla está *activa* y se puede ir por sus
campos.  Las teclas son las de Tempel:

| Tecla | Orden | Qué hace |
|---|---|---|
| `M-}` o `M-abajo` (TAB, si se asignó) | `tempel-next` | el campo siguiente |
| `M-{` o `M-arriba` (S-TAB, si se asignó) | `tempel-previous` | el campo anterior |
| `M-<` / `M->` | `tempel-beginning` / `tempel-end` | el primer / último campo |
| `M-k` | `tempel-kill` | vacía el campo actual |
| `M-RET` | `tempel-done` | termina la plantilla |
| `ESC ESC ESC` | `tempel-abort` | quita la plantilla recién insertada |

**El cursor.**  Oxygen deja el cursor en `${caret}`, y Emacs también.
Los campos anteriores (un valor calculado con XPath, por ejemplo) siguen
ahí, y `tempel-previous` vuelve a ellos.  Para que el cursor empiece en
el primer campo, como hace Tempel, se pone `oxytempel-start-at-caret` en
nil.

**Preguntas.**  `${ask(...)}` se vuelve una pregunta en el minibúfer, que
se hace al insertar la plantilla.  Si la pregunta trae una lista de
valores, los ofrece con compleción y solo acepta esos (salvo en un
*editable combo box*, que admite cualquier texto).  Una pregunta de tipo
`url` lee un nombre de archivo; `relative_url` lo da relativo al archivo
actual.  La respuesta de una pregunta con id, `${ask(..., @wit)}`, la
reutiliza cada `${answer(@wit)}` de la plantilla, y se pregunta una sola
vez.  Las respuestas se recuerdan: `M-p` en el minibúfer trae las
anteriores.

**XPath.**  `${xpath_eval(...)}` se calcula con Saxon sobre el documento
entero antes de insertar nada.  Los nombres sin prefijo están en el
espacio de nombres del elemento raíz, como en Oxygen, de modo que
`//witness` encuentra los testigos de un documento TEI; el prefijo `tei:`
también sirve, aunque el documento no lo declare.  El resultado queda en
un campo: `tempel-next` lo acepta y sigue, y lo que se escriba lo
reemplaza.  Para tenerlo como texto fijo, como en Oxygen, se pone
`oxytempel-xpath-editable` en nil.

**Ids y fechas.**  Cada `${id}` es un identificador nuevo de 11 letras y
cifras, que empieza por letra y es por eso un `xml:id` válido.  Para
hacerlos de otro modo se da una función propia (sección 8).
`${date(...)}` escribe la fecha con el patrón de Java de Oxygen
(`yyyy-MM-dd` es 2026-11-29).

**Otras variables.**  Se llenan `${user}`, `${cfn}` (el nombre del
archivo sin extensión), `${cfne}`, `${cf}`, `${cfu}`, `${cfd}`, `${uuid}`,
`${timeStamp}` y `${env(NOMBRE)}`.  Cualquier otra queda vacía, con un
mensaje en el área de eco.


7. Teclas a partir de los atajos de Oxygen
------------------------------------------

Una plantilla que tenía atajo en Oxygen recibe una tecla bajo
`oxytempel-key-prefix`, que es `C-c C-y`, seguido de la última letra del
atajo, en minúscula.  Ctrl+Alt+E pasa a ser `C-c C-y e`, y
Ctrl+Alt+Shift+I, `C-c C-y i`.  Las teclas de Oxygen no podían quedarse
como estaban: en Emacs, Ctrl+B y Ctrl+E ya mueven el cursor.

Las teclas se asignan cuando arranca el modo mayor de un búfer, y solo
para las plantillas que valen en ese modo; encender `oxytempel-mode` las
asigna también en los búferes ya abiertos, y apagarlo las quita.  De ahí
que:

- `C-c C-y C-h` muestra las teclas del búfer actual, y `C-h k C-c C-y e`
  dice qué plantilla inserta una tecla (la orden se llama
  `oxytempel-insert-NOMBRE`; su ayuda da el nombre en Oxygen, el atajo y
  la descripción).  which-key muestra los nombres de las plantillas.
- Si dos atajos terminan en la misma letra, solo uno se queda con la
  tecla.  La otra plantilla se sigue insertando por su nombre.  `import`
  lo avisa.
- Un atajo que termina en una tecla de función u otra tecla especial
  (`alt F12`, la tecla del menú contextual) no recibe tecla en Emacs.

`oxytempel-key-prefix` acepta otro prefijo, o nil para no asignar
ninguna tecla.  Fijado con `setopt` o con Customize, el cambio vale
enseguida, en todos los búferes.

Bajo `C-c C-y` pueden ir también teclas propias (por ejemplo `C-c C-y t`,
en `nxml-mode-map`, para una plantilla de `tempel.eld`), pero solo con una
letra en la que no termine ningún atajo de Oxygen de ese modo: las teclas
de Oxygen se asignan cada vez que arranca un modo, después del archivo de
inicio, y la reemplazarían.  `oxytempel list` muestra los atajos.  También `#`
está ocupada: véase lo que sigue.

**Referencias a ids.**  En un búfer XML, `C-c C-y #`
(`oxytempel-insert-id-reference`) muestra los ids del documento (todos
los `xml:id`, y los `id`), en el orden del documento, cada uno con su
elemento y el comienzo de su texto, e inserta el que se escoja.  Después
de un `#`, como en `corresp="#`, inserta solo el id; en otra parte, `#`
y el id.  La tecla está aun donde no hay plantillas.  Dentro del valor de
un atributo, después de un `#`, `completion-at-point` (`C-M-i`, o la
lista de Corfu) ofrece los mismos ids.  Dentro de `wit`, los dos ofrecen solo los
testigos (los ids de `<witness>` y `<listWit>`), y con la tecla se pueden
escoger varios, separados por comas, que entran como `#A #C`.  La opción
`oxytempel-id-attributes` dice qué atributos hacen esto, y con qué
elementos: `("who" "person")`, por ejemplo, para los hablantes.


8. Opciones
-----------

Están todas en `M-x customize-group RET oxytempel`, o se ponen con
`setopt` en el archivo de inicio.

| Opción | Por omisión | Qué es |
|---|---|---|
| `oxytempel-templates-file` | `oxygen.eld` en `user-emacs-directory` | el archivo que escribe `oxytempel import` |
| `oxytempel-key-prefix` | `"C-c C-y"` | el prefijo de las teclas; nil, ninguna |
| `oxytempel-start-at-caret` | t | empezar en `${caret}`, no en el primer campo |
| `oxytempel-xpath-editable` | t | poner el resultado de XPath en un campo editable |
| `oxytempel-id-function` | `oxytempel-random-id` | la función que hace los ids |
| `oxytempel-python` | `"python3"` | el Python que corre `oxytempel.py` |
| `oxytempel-script` | `oxytempel.py` junto a `oxytempel.el`, o en el clon de straight.el | si no, se usa la orden `oxytempel` |
| `oxytempel-id-attributes` | `wit`: witness, listWit | atributos que ofrecen solo los ids de algunos elementos |
| `oxytempel-type-extensions` | xsl, xsd, sch, xpath | las extensiones de archivo de cada tipo de editor de Oxygen |

`oxytempel-id-function` puede nombrar una función que se define después,
en un archivo que se carga más tarde:

```elisp
(setopt oxytempel-id-function #'mi-id-nuevo)
```

Si la función sigue sin existir cuando hace falta un id, se usa la
propia, y un aviso lo dice una vez.


9. Cambiar las plantillas
-------------------------

`oxygen.eld` se edita en Emacs como cualquier archivo.  Tempel nota
cuando cambia y lo vuelve a leer; no hay que reiniciar.  Cada plantilla
tiene esta forma:

```elisp
(ab-type-comment "<ab type=\"comment\">"
                 (ox-nl "  ") (ox-sel)
                 (ox-nl "") "</ab>"
                 :oxygen-name "ab type=comment"
                 :oxygen-type "text/xml")
```

Primero va el nombre; luego cadenas, que se insertan tal cual, y
elementos: `(ox-sel)` es `${selection}`, `(ox-nl "  ")` es un salto de
línea con dos espacios más, `q` (que esta no tiene) es `${caret}`, y así
los demás (la tabla del README los trae todos).  También sirven los
elementos propios de Tempel (`p` para un campo, `r` para la región, y los
otros).  Las propiedades del final guardan lo que Oxygen necesita para
recuperar la plantilla.

Si las plantillas cambian en Oxygen, se importan de nuevo (sección 3).
Una importación reemplaza `oxygen.eld`, con lo editado a mano (el
archivo anterior queda como `oxygen.eld~`); para no perderlo, se exporta
antes a Oxygen (sección 10).  `M-x oxytempel-open-templates-file` abre el
archivo.


10. De vuelta a Oxygen
----------------------

```sh
oxytempel export ~/.emacs.d/oxygen.eld -o vuelta.xml
```

y en Oxygen, *Options > Preferences > Editor > Templates > Code
Templates*, botón *Import*.  Un archivo importado y sin cambios vuelve
exactamente como era.  Se pueden dar varios archivos; las plantillas
escritas a mano en Tempel también se convierten (sus campos pasan a
`${ask}` y `${answer}`, `r` pasa a `${selection}`), y lo que no tiene
equivalente en Oxygen se deja fuera, con un aviso.  `--only-oxygen` toma
solo las plantillas que vinieron de Oxygen.

Desde Emacs, `M-x oxytempel-export` escribe `oxytempel-templates-file` en
`~/code-templates.xml` (o en otro archivo, si se da); con `C-u` van
también los demás archivos de `tempel-path`.


11. Cuando algo no funciona
---------------------------

**No se ofrece una plantilla.**  Revísese el modo (`C-h m`): las
plantillas XML se ofrecen solo en `nxml-mode`, y las de XSLT, XSD y
Schematron solo en archivos con su extensión.  Revísese también que
Tempel lea el archivo: `C-h v tempel-path` tiene que incluir
`oxygen.eld`.  Las plantillas desactivadas en Oxygen no se ofrecen nunca.
`M-x oxytempel-list-templates` muestra las que tiene el búfer.

**No aparece el menú Oxygen.**  Solo está en un Emacs gráfico, con la
barra de menús visible, y en búferes con plantillas de su propio tipo, no
solo las de `text/any`.

**"oxytempel: XPath failed: ..."**  Falta saxonche en el Python que
nombra `oxytempel-python` (pruébese `python3 -c "import saxonche"`), o el
documento no está bien formado (Saxon lee el búfer entero).  El mensaje
dice la causa.

**"oxytempel: neither oxytempel.py nor the oxytempel command found"**.
No hay `oxytempel.py` junto a `oxytempel.el`, y la orden `oxytempel` no
está en el `PATH`.  Con straight.el, revísese que el clon tenga
`oxytempel.py` (una receta con `:files` propio debe dejar el `.el` como
enlace); a mano, hay que correr de nuevo `oxytempel.py install`; o se
fija `oxytempel-script`.

**"${...} is not supported in Emacs"**.  La plantilla usa una variable
de Oxygen que fuera de Oxygen no significa nada (una del modo Author, por
ejemplo).  Queda vacía; si importa, edítese la plantilla.

**"oxytempel-id-function `...' is not defined"**.  La función dada a
`oxytempel-id-function` no existe (todavía).  Los ids se hacen igual, con
`oxytempel-random-id`; revísese el nombre y que su archivo se cargue.

**Una tecla dice "No template with the shortcut ... here"**.  La
plantilla no vale en este búfer (una de XSLT en un archivo `.xml`, por
ejemplo), o ya no está en `oxygen.eld`.

**Una importación borró mis cambios.**  Están en `oxygen.eld~`, el
archivo que la importación reemplazó.

**Las plantillas funcionan, pero no igual que en Oxygen.**  Mírese la
plantilla en `oxygen.eld`: la conversión lo guarda todo, y un elemento
que Emacs no sabe hacer queda como `(ox-var "...")`.
