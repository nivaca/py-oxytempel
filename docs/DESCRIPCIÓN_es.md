# py-oxytempel 0.1.7: descripción

## Análisis

py-oxytempel lleva a Emacs las plantillas de código de Oxygen XML Editor,
como plantillas de Tempel, y las devuelve a Oxygen.  Nació de una
necesidad concreta: usar en Emacs las 56 plantillas que su autor había
hecho en Oxygen para sus ediciones TEI (las del aparato crítico, que
llenan `<lem>` y `<rdg>` con los testigos del documento, y las de citas,
glosas, notas y abreviaturas), sin reescribirlas a mano y sin perder la
posibilidad de volver a Oxygen.

De ahí salieron los requisitos.  Importar solo las plantillas propias, y
no las 309 que trae Oxygen.  Conservar lo que hace cada variable de
Oxygen: `${selection}` envuelve el texto seleccionado; `${caret}` dice
dónde queda el cursor; `${id}` da un identificador nuevo; `${ask(...)}`
pregunta un valor; `${xpath_eval(...)}` lo calcula sobre el documento;
`${date(...)}` pone la fecha.  Mantener la sangría relativa de las
plantillas de varias líneas.  Dar teclas a las plantillas que tenían
atajo.  Y exportar de nuevo al formato de Oxygen, tanto lo importado como
lo que se escriba a mano en Tempel, de modo que la ida y la vuelta de un
archivo sin cambios dé el mismo archivo, byte a byte.

## Diseño

El programa tiene dos partes.  `oxytempel.py`, en Python, convierte entre
los dos formatos y evalúa XPath; `lisp/oxytempel.el`, en Emacs Lisp,
define lo que necesitan las plantillas convertidas para funcionar.

`oxytempel.py` lee el archivo de Oxygen (una lista de `codeTemplateItem`
con tipo, texto, descripción, nombre, estado y atajo) y corta cada texto
en trozos literales y variables.  Cada variable pasa a un elemento propio
de la plantilla de Tempel: `q` para `${caret}`, y `(ox-sel)`, `(ox-id)`,
`(ox-ask ...)`, `(ox-answer ...)`, `(ox-xpath ...)`, `(ox-date ...)` para
las demás; las que no conoce se guardan como `(ox-var "...")`, con su
texto intacto.  Cada salto de línea, con la sangría de la línea que
sigue, se vuelve `(ox-nl "  ")`.  El nombre, el tipo, el atajo y la
descripción de Oxygen quedan como propiedades de la plantilla
(`:oxygen-name`, `:oxygen-type`, `:oxygen-key`, `:doc`), y con ellas la
exportación restituye el original.

Las plantillas se agrupan en secciones por modo de Emacs: `nxml-mode`
para XML; el mismo modo con una condición `:when` sobre la extensión del
archivo para XSLT, XSD y Schematron; `fundamental-mode` para las de
cualquier tipo.  Las desactivadas van a una sección que nunca se ofrece.
Los nombres se vuelven nombres que se pueden escribir en el búfer
(`cit quote q ref` queda en `cit-quote-q-ref`).

La lista de plantillas de fábrica, `data/oxygen-stock.json`, guarda el
tipo, el nombre y una suma SHA-256 del texto de cada una.  Una plantilla
de fábrica que se haya editado ya no coincide, y cuenta como propia.

### Referencias a ids

Fuera de las plantillas, `oxytempel.el` copia otra costumbre de Oxygen:
con el cursor después del `#` de `corresp="#`, una tecla muestra los ids
del documento para escoger uno.  `C-c C-y #`
(`oxytempel-insert-id-reference`) lee del búfer todos los `xml:id` (y
los `id`), en su orden, y muestra cada uno con su elemento y las primeras
palabras de su texto, porque un id como `uvk_ycv_51c` no dice nada por sí
solo.  La misma lista sirve a `completion-at-point` dentro del valor de un
atributo, después de `#`.  La tecla se asigna en todo búfer XML, haya o
no plantillas; `#` no choca con ningún atajo de Oxygen, que siempre
termina en una letra o en una tecla de función.  En `wit` solo se ofrecen
los testigos (`<witness>`, `<listWit>`), y se pueden escoger varios, que
entran como `#A #C`; la opción `oxytempel-id-attributes` dice qué
atributos se comportan así y con qué elementos.  Los ids se guardan hasta
que cambia el búfer, y el texto de cada uno se lee solo cuando se muestra:
con 8000 ids, una lectura toma 0,017 s y una tecla 2 ms.

## Implementación

`oxytempel.py` está escrito en Python 3.14, con la biblioteca estándar
(ElementTree para leer el XML) y, solo para XPath, saxonche (Saxon HE).
`oxytempel.el` necesita Emacs 29.1 y Tempel.  Son unas 1.300 líneas de
Python y 820 de Lisp, más las pruebas.

### El fin de una variable

Una expresión de `xpath_eval` puede llevar paréntesis, comillas y llaves,
y el manual de Oxygen muestra un `${date(...)}` dentro de un `ask`, con
comillas dentro de comillas.  El lector cuenta paréntesis y salta lo que
va entre comillas; así resuelve todos los casos del archivo y del manual.

### La selección, la sangría y el cursor

Un elemento de Tempel no ve la región seleccionada ni el lugar donde
empezó la plantilla.  `oxytempel.el` envuelve con un *advice* la función
`tempel--insert`, que sí recibe la región, y durante la inserción de una
plantilla de Oxygen guarda la región y la sangría de la línea.  Así
`(ox-sel)` deja el texto seleccionado en su sitio la primera vez y pone
una copia las siguientes, y cada `(ox-nl ...)` sangra a partir de la
línea de partida.  Al terminar, el cursor pasa al campo de `q`, como en
Oxygen; los campos anteriores siguen a mano con S-TAB.

### XPath

Emacs no tiene XPath.  `oxytempel.el` manda el búfer a `oxytempel.py
xpath`, que evalúa con Saxon todas las expresiones de la plantilla de una
vez, antes de que Tempel escriba nada (una plantilla a medio insertar
deja el documento mal formado).  Como en Oxygen, los nombres sin prefijo
están en el espacio de nombres de la raíz, y `tei:` y otros prefijos
corrientes se declaran si el documento no lo hace.  El resultado queda
en un campo que se puede corregir.

### Preguntas, fechas y atajos

`${ask}` es una pregunta en el minibúfer, con compleción si trae valores;
la respuesta se guarda para `${answer(@id)}`.  Los patrones de fecha de
Java se traducen a los de `format-time-string`.  Los atajos de Oxygen se
vuelven teclas bajo `C-c C-y`, con la última letra del atajo.

### Una opción que se fija antes de tiempo

`oxytempel-id-function` puede nombrar una función que todavía no existe,
porque se define en un archivo que Emacs carga después: el tipo de la
opción admite ese símbolo, y `setopt` no protesta.  Si al pedir un id la
función sigue sin existir, lo hace `oxytempel-random-id`, con un aviso
que sale una sola vez, en lugar de un error.

### Dónde está oxytempel.py

`oxytempel.el` busca `oxytempel.py` primero a su lado (como los deja
`oxytempel install`), y luego en el clon de straight.el: straight.el
enlaza `lisp/oxytempel.el` en su carpeta de compilación, y
`oxytempel.el` sigue ese enlace hasta el clon y mira en su carpeta y en
la de arriba.  Si no lo halla, usa la orden `oxytempel` del RPM.

### Menú, lista e importación desde Emacs

En un Emacs gráfico, los búferes con plantillas de su propio tipo tienen
un menú *Oxygen*, que se arma al abrirse (un `menu-item` con `:filter`):
las plantillas con tecla, todas en un submenú, y las órdenes.
`oxytempel-list-templates` las muestra en una tabla desde la que RET
inserta.  `oxytempel-import` propone el archivo de preferencias más nuevo
de Oxygen, llama a `oxytempel.py import` y reasigna las teclas en todos
los búferes; como Tempel compara fechas en segundos enteros, vacía además
su caché.  Cada tecla se asigna como `("abbr @ana" . ORDEN)`, así que
which-key muestra el nombre de la plantilla, y oxytempel recuerda lo que
asignó: al apagar el modo lo quita, y un prefijo nuevo vale enseguida.
En Python, `list` e `import` buscan solos el archivo de Oxygen, `import`
guarda el anterior con `~` y avisa si dos atajos dan la misma tecla.

### Guía, hojas de referencia y manual

Hay una guía (`docs/EMACS_es.md`), una hoja de referencia de dos páginas
y un manual de unas treinta páginas, con índice, en cada lengua.  Hojas y
manuales están en LaTeX; `tools/cheatsheet.py` comprueba que cada hoja
quepa en dos páginas.  Los PDF se guardan en git y se adjuntan firmados a
cada versión.

## Validación

Hay 105 pruebas en siete archivos, que `tools/test.py` corre en paralelo,
cada archivo en un proceso propio.  `test_oxygen.py` lee el archivo
exportado por Oxygen y lo vuelve a escribir idéntico, separa las 56
plantillas propias de las de fábrica y prueba el lector de variables con
los casos difíciles del manual.  `test_tempel.py` prueba los nombres, el
lector y el escritor de Lisp, las secciones, la ida y la vuelta de las 365
plantillas y la exportación de plantillas escritas a mano.
`test_cli.py` corre las órdenes como programa (el archivo de Oxygen
hallado solo, la copia `~`, las columnas de `list`, los mensajes de
error, los ejemplos de los tutoriales de ida y vuelta), y el XPath sobre documentos TEI, sin espacio de nombres y mal
formados.  `test_emacs.py`
corre, en un Emacs sin configuración, las 40 pruebas ERT de
`tests/oxytempel-tests.el`, que insertan las plantillas reales en un
documento TEI y miran el resultado: la selección, los testigos
calculados, el lugar del cursor, la sangría, las preguntas, las teclas,
una función de ids que no existe y dónde se encuentra `oxytempel.py` y el XPath en un búfer que visita
un archivo (un error que venía desde 0.1.0: con saxonche 13, el URI base
del documento ya no se puede asignar como atributo, y esos valores
salían vacíos), además del menú, la lista, importar y exportar desde
Emacs, el cambio de prefijo, las teclas que se van con el modo y los ids
de un documento, listados, insertados y completados (solo los testigos
en `wit`).
`test_docs.py` contrasta las guías,
los manuales y las hojas de referencia con el código: que exista cada opción y función
que nombran, que cada opción esté documentada, que las órdenes sean
reales, que la receta de straight.el sea la sencilla y encuentre el
archivo de Lisp, que los enlaces lleven a algo, que los dos manuales
tengan las mismas secciones y la versión del programa, y que los PDF no
sean más viejos que su LaTeX.
`test_zenodo.py` reúne el depósito de una versión firmada con una clave
de prueba, comprueba sus firmas y lo sube a un Zenodo de mentira.
`test_release.py` comprueba que las versiones coinciden y que la clave
fijada es la que se publica, y firma y verifica con una clave desechable en
un `GNUPGHOME` temporal.  El RPM corre las mismas pruebas en su `%check`,
y el archivo Lisp compila sin avisos.

El ejemplo del tutorial sacó a la luz dos errores, que ahora tienen sus
pruebas: importar un `${ask(...)}` con valores se detenía con un error
de Python desde la 0.1.0, y, después de escribir en `${caret}`,
`tempel-previous` terminaba la plantilla en vez de volver al campo del
XPath.  Las 24 imágenes de cada tutorial se revisaron una por una.  Los manuales se
compilan sin ninguna línea que se salga al margen, y ruff no encuentra
nada en el código.

## Plataforma

Funciona donde funcionen Python 3.14 y Emacs 29.1 o posteriores; se
desarrolló y probó en Fedora Linux 45 con Emacs 31.  Necesita Tempel (y
compat, que Tempel requiere) y, para las plantillas con `${xpath_eval}`,
saxonche.  No necesita internet: todo ocurre en el computador, y el
documento se pasa a Saxon por la entrada estándar.

## Ambiente

Fue desarrollado en Python y Emacs Lisp, en Fedora Linux 45, con Emacs
31.1.  El código está en GitHub (github.com/nivaca/py-oxytempel), donde
se publican también las versiones: un RPM firmado para Fedora y el código en `.zip` y `.tar.gz`,
cada archivo con su firma, `SHA256SUMS` firmado y la clave pública
y las dos hojas de referencia y los dos manuales (`tools/release.py`; véase
`packaging/RELEASING.md`).  Desde la 0.1.3, cada versión se deposita
también en Zenodo, con el código de la etiqueta y los mismos archivos
firmados (`tools/zenodo.py`, `.zenodo.json`); el DOI de concepto,
10.5281/zenodo.25062493, lleva siempre a la más nueva.  El RPM instala la orden `oxytempel`, pone
`oxytempel.el` en el `site-lisp` de Emacs, y deja la guía, las hojas y los
manuales entre su documentación.  Un tutorial con imágenes, en español
(`docs/TUTORIAL_es.md`) y en inglés (`docs/TUTORIAL.md`), recorre un
documento de ejemplo (`docs/tutorial/`); `tools/screenshots.py` rehace
sus imágenes en un Emacs limpio sobre una
pantalla virtual (Xvfb), con ImageMagick y xdotool.

Desde el código fuente, se exportan las plantillas desde Oxygen (*Options >
Preferences > Editor > Templates > Code Templates > Export*), o se toma su
archivo de preferencias tal cual, y se corre:

    python3 oxytempel.py import -o ~/.emacs.d/oxygen.eld
    python3 oxytempel.py install ~/.emacs.d/lisp

(sin archivo, `import` lee el archivo de preferencias más nuevo de
`~/.com.oxygenxml`; uno exportado se da como primer argumento).

Con straight.el, la parte de Emacs se instala desde el repositorio con
la receta `(:host github :repo "nivaca/py-oxytempel")`, sin `:files`,
porque `oxytempel.el` está en `lisp/`, con `:hook (nxml-mode .
oxytempel-mode)`, que lo carga y enciende el modo con el primer búfer XML
(las teclas quedan también en ese búfer); el clon sirve también de línea de
comandos.  Sin straight.el basta con `(require 'oxytempel)` y
`(oxytempel-mode 1)`.  Las opciones están en el grupo `oxytempel` de
`customize`: el archivo de plantillas (`oxytempel-templates-file`), el
prefijo de las teclas, la función de los ids, si el resultado de XPath es
editable y si el cursor empieza en `${caret}`.  La vuelta a Oxygen es
`python3 oxytempel.py export ~/.emacs.d/oxygen.eld -o vuelta.xml`, que se
importa en la misma página de preferencias.  Desde Emacs, `M-x
oxytempel-import` y `M-x oxytempel-export` hacen lo mismo, y el menú
*Oxygen* las reúne.
