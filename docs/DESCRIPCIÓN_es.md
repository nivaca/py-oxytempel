# py-oxytempel 0.1.2: descripción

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

## Implementación

`oxytempel.py` está escrito en Python 3.14, con la biblioteca estándar
(ElementTree para leer el XML) y, solo para XPath, saxonche (Saxon HE).
`oxytempel.el` necesita Emacs 29.1 y Tempel.  Son unas 1.140 líneas de
Python y 480 de Lisp, más las pruebas.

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

### Guía, hojas de referencia y manual

Para quien usa Emacs hay una guía, `docs/EMACS_es.md` (y `docs/EMACS.md`
en inglés), y una hoja de referencia en cada lengua, en
`docs/cheatsheet/`, con dos páginas: la primera para Emacs (la
configuración, las teclas, las variables, las opciones) y la segunda para
la línea de comandos, porque lo uno se usa a diario y lo otro de vez en
cuando.  Las hojas están en LaTeX, con un preámbulo común
(`mypreamble.tex`); `tools/cheatsheet.py` las compila con LuaLaTeX y
comprueba que cada una tenga sus dos páginas, señal de que nada se
desbordó.  Los PDF se guardan en git,
de modo que el código fuente y el RPM los llevan sin necesitar LaTeX, y
se adjuntan firmados a cada versión.

El manual del usuario (`docs/MANUAL_es.pdf` y `docs/MANUAL_en.pdf`, unas
treinta páginas cada uno) lo cuenta todo: la instalación, cómo sacar las
plantillas de Oxygen, la configuración, los campos, cada opción con su
sección, una tabla de todas las teclas, el archivo de plantillas, la
vuelta a Oxygen, la línea de comandos y los problemas con su remedio, con
un índice.  Tiene la forma de los manuales de py-words y py-abbr (memoir,
Junicode, makeindex) y lo compone `latexmk` en `docs/`.

## Validación

Hay 70 pruebas en seis archivos, que `tools/test.py` corre en paralelo,
cada archivo en un proceso propio.  `test_oxygen.py` lee el archivo
exportado por Oxygen y lo vuelve a escribir idéntico, separa las 56
plantillas propias de las de fábrica y prueba el lector de variables con
los casos difíciles del manual.  `test_tempel.py` prueba los nombres, el
lector y el escritor de Lisp, las secciones, la ida y la vuelta de las 365
plantillas y la exportación de plantillas escritas a mano.
`test_cli.py` corre las órdenes como programa, y el XPath sobre
documentos TEI, sin espacio de nombres y mal formados.  `test_emacs.py`
corre, en un Emacs sin configuración, las 27 pruebas ERT de
`tests/oxytempel-tests.el`, que insertan las plantillas reales en un
documento TEI y miran el resultado: la selección, los testigos
calculados, el lugar del cursor, la sangría, las preguntas, las teclas,
una función de ids que no existe y dónde se encuentra `oxytempel.py` y el XPath en un búfer que visita
un archivo (un error que venía desde 0.1.0: con saxonche 13, el URI base
del documento ya no se puede asignar como atributo, y esos valores
salían vacíos).  `test_docs.py` contrasta las guías,
los manuales y las hojas de referencia con el código: que exista cada opción y función
que nombran, que cada opción esté documentada, que las órdenes sean
reales, que la receta de straight.el sea la sencilla y encuentre el
archivo de Lisp, que los enlaces lleven a algo, que los dos manuales
tengan las mismas secciones y la versión del programa, y que los PDF no
sean más viejos que su LaTeX.
`test_release.py` comprueba que las versiones coinciden y que la clave
fijada es la que se publica, y firma y verifica con una clave desechable en
un `GNUPGHOME` temporal.  El RPM corre las mismas pruebas en su `%check`,
y el archivo Lisp compila sin avisos.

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
`packaging/RELEASING.md`).  El RPM instala la orden `oxytempel`, pone
`oxytempel.el` en el `site-lisp` de Emacs, y deja la guía, las hojas y los
manuales entre su documentación.

Desde el código fuente, se exportan las plantillas desde Oxygen (*Options >
Preferences > Editor > Templates > Code Templates > Export*), o se toma su
archivo de preferencias tal cual, y se corre:

    python3 oxytempel.py import "code templates.xml" -o ~/.emacs.d/oxygen.eld
    python3 oxytempel.py install ~/.emacs.d/lisp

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
importa en la misma página de preferencias.
