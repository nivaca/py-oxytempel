Tutorial: las plantillas de Oxygen en Emacs, con Tempel
=======================================================

*(English: [TUTORIAL.md](TUTORIAL.md))*

Este tutorial es para quien tiene plantillas de código en Oxygen XML
Editor, o quiere tener unas parecidas, y va a escribir XML en Emacs.
Recorre paso a paso un documento TEI pequeño: se importan las
plantillas, se miran, se insertan de cuatro maneras distintas, y al final
se escribe una a mano. Cada paso trae una imagen de lo que Emacs muestra
en ese momento.

Se puede seguir con los mismos archivos, que están en
[docs/tutorial/](tutorial/):

- [`ejemplo.xml`](tutorial/ejemplo.xml), un documento TEI corto, con
  tres testigos inventados;
- [`plantillas.xml`](tutorial/plantillas.xml), seis plantillas tal como
  las exporta Oxygen (*Options > Preferences > Editor > Templates > Code
  Templates*, *Export*).

Copie los dos a una carpeta suya antes de empezar, para que los
originales queden como están.

Las imágenes se hicieron con Emacs 31 y su tema Modus Operandi, con
[tools/screenshots.py](../tools/screenshots.py), que recorre estos mismos
pasos en un Emacs sin ninguna otra configuración. Su Emacs puede verse
un poco distinto, y no importa; los menús y los mensajes de Emacs están
en inglés, como en cualquier Emacs. Dos cosas cambian lo que se ve más
que el resto: las listas del minibúfer son de
[Vertico](https://github.com/minad/vertico), y la que aparece junto al
cursor, de [Corfu](https://github.com/minad/corfu). Los dos son
opcionales; sin ellos, Emacs muestra las mismas opciones en una ventana
`*Completions*`.

El manual ([MANUAL_es.pdf](MANUAL_es.pdf)) explica en detalle cada
opción y cada tecla; la guía [EMACS_es.md](EMACS_es.md) es una referencia
más breve. Este tutorial muestra el camino y les deja los detalles a
ellos.


1. Qué hace falta
-----------------

- Emacs 29.1 o posterior. which-key, que se usa en el paso 12, viene con
  Emacs 30.1 o posterior.
- Python 3.14 o posterior.
- El paquete de Python `saxonche`, solo para las plantillas que calculan
  XPath (paso 9): `python3 -m pip install --user saxonche`.
- Oxygen no hace falta. Si está instalado, Emacs puede leer las
  plantillas directamente de sus preferencias; si no, basta un archivo
  exportado desde él, como el de este ejemplo.


2. Preparar Emacs
-----------------

Con [straight.el](https://github.com/radian-software/straight.el), ponga
esto en su archivo de inicio:

```elisp
(use-package tempel
  :straight t
  :custom
  ;; Sus plantillas propias; oxytempel agrega después el archivo de Oxygen
  (tempel-path (expand-file-name "tempel.eld" user-emacs-directory))
  :bind (("M-+" . tempel-complete)      ; completar el nombre antes del cursor
         ("M-*" . tempel-insert)        ; elegir de una lista
         :map tempel-map
         ("TAB" . tempel-next)          ; campo siguiente
         ("<tab>" . tempel-next)
         ("S-TAB" . tempel-previous)    ; campo anterior
         ("<backtab>" . tempel-previous)))

(use-package oxytempel
  :straight (:host github :repo "nivaca/py-oxytempel")
  :hook (nxml-mode . oxytempel-mode))

;; Opcional: las listas de las imágenes
(use-package vertico :straight t :init (vertico-mode 1))
(use-package corfu :straight t :init (global-corfu-mode 1))
(which-key-mode 1)                      ; Emacs 30.1 o posterior
```

Sin straight.el, instale `tempel` (y, si quiere, `vertico` y `corfu`) con
`M-x package-install`, quite las líneas `:straight` y cargue oxytempel
desde un clon del repositorio, como explica el manual en su sección
“La instalación”.

`M-+` y `M-*` son solo una sugerencia. Tempel no asigna por sí mismo
ninguna tecla para insertar una plantilla; cualquier tecla libre sirve.


3. Abrir el documento
---------------------

Abra `ejemplo.xml` (`C-x C-f`). Emacs lo edita en el modo nXML:

![El documento TEI de ejemplo, abierto en Emacs](img/tutorial-01-sample_es.png)

Todavía no hay un menú **Oxygen** en la barra de menús: aparece solo en
los búferes que tienen plantillas, y por ahora no hay ninguna.


4. Importar las plantillas
--------------------------

`M-x oxytempel-import` pregunta qué archivo importar. Si Oxygen está
instalado, ofrece su propio archivo de preferencias, que ya tiene todas
sus plantillas, y basta con `RET`. Aquí, dele el del ejemplo:

![oxytempel-import pregunta qué archivo importar](img/tutorial-02-import-prompt_es.png)

Las plantillas se convierten y se escriben en `~/.emacs.d/oxygen.eld`
(la opción `oxytempel-templates-file` puede ponerlo en otra parte). El
mensaje dice cuántas se escribieron y qué teclas recibieron:

![El mensaje después de importar: seis plantillas, teclas a f n p](img/tutorial-03-imported_es.png)

El menú **Oxygen** ya está ahí. Cuatro de las seis plantillas tenían un
atajo en Oxygen (Ctrl+Alt+A, Ctrl+Alt+F, Ctrl+Alt+N, Ctrl+Alt+P), y cada
una se volvió una tecla bajo el prefijo `C-c C-y`, con la última letra
del atajo: `C-c C-y a`, `C-c C-y f`, `C-c C-y n`, `C-c C-y p`.

Las plantillas de fábrica de Oxygen (más de trescientas) se dejan por
fuera; `C-u M-x oxytempel-import` las trae también. Importar otra vez
reemplaza el archivo y guarda el anterior como `oxygen.eld~`.


5. Mirar las plantillas
-----------------------

`M-x oxytempel-open-templates-file` abre el archivo que se escribió. Es
Emacs Lisp corriente, en el formato de Tempel, y se puede cambiar a mano:

![oxygen.eld: las plantillas convertidas, en el formato de Tempel](img/tutorial-04-templates-file_es.png)

Cada plantilla es una lista: su nombre (`app`), luego las piezas que
inserta, y luego lo que vino de Oxygen (`:oxygen-name`, `:oxygen-type`,
`:oxygen-key`, `:doc`), que se conserva para que la plantilla pueda
volver a Oxygen sin cambios. Entre las piezas:

- `q` es donde se queda el cursor, el `${caret}` de Oxygen;
- `(ox-sel)` es el texto seleccionado, `${selection}`;
- `(ox-ask ...)` es una pregunta, `${ask(...)}`;
- `(ox-xpath ...)` es una expresión XPath que se calcula sobre el
  documento, `${xpath_eval(...)}`;
- `(ox-date ...)` es la fecha de hoy, y `(ox-nl "  ")` una línea nueva
  con su sangría.

Una mirada más rápida es `M-x oxytempel-list-templates`, que muestra en
una tabla las plantillas del búfer: tecla, atajo de Oxygen, nombre en
Oxygen, nombre en Tempel y descripción. `RET` sobre una fila inserta esa
plantilla; `q` cierra la tabla.

![La lista de las plantillas, debajo del documento](img/tutorial-05-list_es.png)


6. Insertar una plantilla por su nombre
---------------------------------------

Ponga el cursor en una línea vacía dentro de `<revisionDesc>` y oprima
`M-+` (`tempel-complete`). Si no hay nada escrito antes del cursor, se
ofrecen todas las plantillas, cada una con el comienzo de su texto:

![M-+ sin nada escrito: se ofrecen todas las plantillas](img/tutorial-06-complete_es.png)

Escriba unas letras del nombre y la lista se reduce. Con `ch` solo queda
`change`:

![Después de escribir ch, solo queda change](img/tutorial-07-complete-ch_es.png)

`RET` la inserta. El `${date(yyyy-MM-dd)}` de la plantilla se volvió la
fecha de hoy, y el cursor está donde lo dejaría Oxygen, en `${caret}`,
dentro del elemento. Escriba el texto:

![El elemento change, con la fecha de hoy y el texto escrito](img/tutorial-08-change_es.png)

Si el nombre ya está completo antes del cursor (`change`), `M-+` inserta
la plantilla de una vez, sin la lista.


7. Envolver una selección con una tecla
---------------------------------------

La mayoría de las plantillas están hechas para envolver texto.
Seleccione una palabra, aquí *Boecio* (con el ratón, o con `C-SPC` y las
flechas):

![La palabra Boecio seleccionada](img/tutorial-09-select_es.png)

y oprima `C-c C-y p`, la tecla de `persName`. La palabra queda dentro
del elemento, donde estaba `${selection}`, y el cursor espera en el
atributo `ref`, después del `#`:

![Boecio dentro de persName, el cursor en ref](img/tutorial-10-persname_es.png)

Escriba la referencia (`boecio`) y siga escribiendo.

Una plantilla también se puede usar sin selección: entonces los lugares
de `${selection}` quedan vacíos.


8. Responder una pregunta
-------------------------

Seleccione el verso latino, de *Carmina* a *modos*, y oprima
`C-c C-y f`, la tecla de `foreign`. Esta plantilla tiene una pregunta,
`${ask('Lengua del pasaje', combobox, ...)}`, y Emacs la hace en el
minibúfer, con sus valores para escoger:

![La pregunta de foreign: latín, griego o italiano](img/tutorial-11-ask_es.png)

Los valores que se muestran (Latín, Griego, Italiano) son los que
muestra Oxygen; lo que entra en el documento es el código que tiene cada
uno en la plantilla (`la`, `grc`, `it`). `RET` toma el valor por
defecto, latín. Mientras la pregunta está abierta, el elemento está
escrito solo a medias, así que nXML puede agregar un comentario suyo
después de la pregunta, como el *[Missing closing delimiter]* de la
imagen; se va al responder.

![El verso dentro de foreign, con xml:lang="la"](img/tutorial-12-foreign_es.png)

`C-g` en lugar de una respuesta detiene la plantilla; `C-/` (deshacer)
quita lo que ya se había escrito de ella. Una pregunta de tipo
`editable_combobox`, como la de la plantilla `note` (`C-c C-y n`), acepta
cualquier respuesta, no solo los valores ofrecidos.


9. Campos y XPath
-----------------

Seleccione *venerable* y oprima `C-c C-y a`, la tecla de `app`. Esta
plantilla calcula con XPath los testigos del documento (todos los
`xml:id` de los elementos `<witness>`, cada uno con un `#`) y los pone
en el `wit` del lema. El cursor se queda en la lectura, en `${caret}`:

![La entrada del aparato: el lema con todos los testigos, el cursor en la lectura](img/tutorial-13-app_es.png)

El valor calculado, `#A #B #C`, es un *campo*: un texto que la plantilla
todavía conoce y que se puede cambiar. Escriba el testigo de la lectura
(`B`) y oprima `S-TAB` (`tempel-previous`): el cursor vuelve al campo
del lema.

![S-TAB: de vuelta en el campo del lema](img/tutorial-14-app-back_es.png)

Lo que se escribe en un campo reemplaza lo que tenía; aquí habría que
quitar del lema el testigo de la lectura, y `#A #C` sería lo correcto.
Mientras una plantilla está activa, estas teclas se mueven por ella:

| Tecla | Qué hace |
|---|---|
| `TAB` | el campo siguiente; después del último, la plantilla termina |
| `S-TAB` | el campo anterior |
| `M-RET` | termina la plantilla donde está |
| `ESC ESC ESC` | quita la plantilla que se acaba de insertar |

`TAB` y `S-TAB` hacen esto solo con la configuración del paso 2; las
teclas propias de Tempel para lo mismo, `M-}` y `M-{`, funcionan en
cualquier caso.


10. Referencias a ids
---------------------

En TEI un elemento apunta a otro por su id: una nota al pasaje que
comenta, una lectura a sus testigos.  El párrafo del ejemplo tiene uno,
`xml:id="p1"`, y los testigos tienen los suyos.  Abra una línea después
del párrafo, escriba `<note corresp="#` y oprima `C-c C-y #`
(`oxytempel-insert-id-reference`).  Muestra todos los ids del documento,
en su orden, cada uno con su elemento y las primeras palabras de su
texto:

![C-c C-y # después de corresp="#: los ids del documento](img/tutorial-15-ids_es.png)

Escoja `p1`.  Después de un `#` entra solo el id; en otra parte la tecla
escribe también el `#`.  Cierre el elemento y escriba la nota.

Dentro de `wit` la lista es más corta.  Ponga el cursor en la lectura,
después de `#B` y un espacio, y oprima otra vez `C-c C-y #`: ahora solo
se ofrecen los testigos, y se pueden escoger varios a la vez, separados
por comas:

![En wit, solo los testigos](img/tutorial-16-ids-wit_es.png)

Escriba `C` y `RET`. La lectura tiene ahora dos testigos:

![La lectura con #B #C](img/tutorial-17-ids-done_es.png)

Los ids también se completan mientras se escribe: dentro de un
atributo, después de un `#`, `C-M-i` (o la lista de Corfu) ofrece los
mismos.  La opción `oxytempel-id-attributes` dice qué atributos ofrecen
solo algunos elementos, como hace `wit`; el manual explica cómo agregar
`who`, por ejemplo.


11. Una plantilla propia
------------------------

Las plantillas también se pueden escribir directamente para Tempel, en
el archivo de `tempel-path` (`~/.emacs.d/tempel.eld` en la configuración
del paso 2). Esta inserta un `<div>` con dos campos, su tipo y su
número:

```elisp
nxml-mode

(div "<div type=\"" (p "capítulo") "\" n=\"" (p "1") "\">" n> q n "</div>" >)
```

`nxml-mode` dice en qué búferes se ofrecen las plantillas que siguen.
Luego cada pieza: `(p "capítulo")` es un campo, que empieza con el texto
`capítulo`; `n>` es una línea nueva, con sangría; `q` es donde termina
la plantilla; `>` le pone sangría a la línea. El README de Tempel
enumera todos los elementos.

Guarde el archivo, abra una línea después del párrafo y oprima `M-*`
(`tempel-insert`). Muestra todas las plantillas del búfer, las suyas y
las de Oxygen, en una sola lista:

![M-* muestra todas las plantillas del búfer, primero la propia](img/tutorial-18-insert_es.png)

Escriba `div` y `RET`. El cursor está en el primer campo, que muestra
`capítulo`; lo que se escriba lo reemplaza, y si no se escribe nada, se
queda:

![El div insertado, el cursor en su primer campo](img/tutorial-19-div_es.png)

Escriba `parte`: reemplaza a `capítulo`. `TAB` lleva al segundo campo,
el número, que puede quedarse como está:

![Después de TAB, el cursor en el segundo campo](img/tutorial-20-div-next_es.png)

Un `TAB` más, y el cursor queda en `q`, dentro del elemento, donde va el
texto. La plantilla terminó:

![El div terminado, con su texto](img/tutorial-21-div-done_es.png)

Una plantilla propia también puede ir a Oxygen: `M-x oxytempel-export`
escribe un archivo que Oxygen importa (*Code Templates*, *Import*). Con
`C-u`, agrega las plantillas de `tempel.eld` a las de `oxygen.eld`.


12. Volver a encontrar las teclas
---------------------------------

Nadie recuerda todas las teclas. Oprima `C-c C-y` y espere: which-key
muestra lo que viene después, con los nombres de las plantillas:

![which-key después de C-c C-y: a app, f foreign, n note, p persName](img/tutorial-22-which-key_es.png)

`C-h k` y una tecla dicen qué hace: aquí, `C-h k C-c C-y p` da la
plantilla, su atajo de Oxygen y su descripción en Oxygen.

![C-h k C-c C-y p: la ayuda de la tecla](img/tutorial-23-help_es.png)

Y el menú **Oxygen** lo tiene todo: las plantillas con tecla, todas
ellas en *All Templates*, y las órdenes de este tutorial (insertar, las
referencias a ids, listar, importar, exportar, abrir el archivo), con el
manual al final.

![El menú Oxygen](img/tutorial-24-menu_es.png)


13. De aquí en adelante
-----------------------

Con sus propias plantillas, el camino es el mismo de aquí: impórtelas de
Oxygen (`M-x oxytempel-import`, `RET`) e insértelas con `M-+`, `M-*`,
sus teclas o el menú. Cuando cambien en Oxygen, impórtelas otra vez;
cuando las cambie en Emacs, expórtelas.

Algunas cosas que este tutorial dejó por fuera están en el manual: las
otras variables de Oxygen que se entienden (`${id}`, `${user}`, los
nombres de archivo), cómo hacer ids con una forma propia
(`oxytempel-id-function`), otro prefijo para las teclas
(`oxytempel-key-prefix`), la línea de comandos (`oxytempel list`,
`import`, `export`) y qué hacer cuando algo no funciona.
