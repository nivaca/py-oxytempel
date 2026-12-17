# Registro de cambios

Los cambios notables de py-oxytempel.  Los paquetes de cada versión
están en las [publicaciones de
GitHub](https://github.com/nivaca/py-oxytempel/releases).

*(English: [CHANGELOG.md](CHANGELOG.md))*

## Sin publicar

- El depósito de Zenodo lleva el código de la etiqueta en un `.zip`
  (`py-oxytempel-VERSIÓN-source.zip`, hecho con `git archive`, con los
  manuales), con su firma, un `SHA256SUMS` firmado y la clave pública; antes
  era un `.tar.gz`, y llevaba al lado los paquetes de la versión, que ahora
  quedan solo en GitHub. `tools/zenodo.py` sigue aceptando un depósito con
  `.tar.gz`, como los borradores de antes.

## 0.1.7 — 2026-12-16

- Los tutoriales tienen una sección nueva, “Referencias a ids”, con tres
  imágenes: `C-c C-y #` en `corresp`, los testigos en `wit` y el
  resultado.  Sus ejemplos le dan un `xml:id` al párrafo, y la imagen del
  menú muestra la entrada nueva.  24 imágenes en cada lengua.
- Las hojas de referencia tienen las teclas de los ids en la tabla de
  teclas, con `wit`.
- Los manuales no tienen líneas que se salgan al margen: los bloques de
  código un tamaño más pequeños, nombres de opciones que se parten después
  de sus guiones y mensajes de error largos que pasan a otra línea.
- `tools/zenodo.py` y `tests/test_zenodo.py`, como en py-abbr, y
  `tools/release.py` pasan ruff sin líneas largas.

## 0.1.6 — 2026-12-16

- **Referencias a ids**, como en Oxygen: en un búfer XML, `C-c C-y #`
  (`oxytempel-insert-id-reference`) muestra todos los `xml:id` del
  documento, en su orden, con su elemento y el comienzo de su texto, e
  inserta el que se escoja; después de un `#`, como en `corresp="#`, solo
  el id.  Dentro del valor de un atributo, después de `#`,
  `completion-at-point` (`C-M-i`, o Corfu) también completa los ids.  La
  tecla está aun en los búferes sin plantillas, y el menú Oxygen tiene la
  orden.
- Dentro de `wit`, las referencias ofrecen solo los testigos
  (`<witness>`, `<listWit>`), y `C-c C-y #` deja escoger varios a la vez,
  que entran como `#A #C`.  La nueva opción `oxytempel-id-attributes` dice
  qué atributos hacen esto, y con qué elementos.
- Las listas de ids se abren rápido en documentos largos: los ids se leen
  otra vez solo cuando cambia el búfer (no a cada tecla que se escribe en
  el mismo atributo), y el texto de cada id solo para los que se ven.  En
  un documento con 8000 ids, una tecla tarda ahora 2 ms en vez de 0,6 s.
- Los registros de cambios dan la fecha de cada versión.

## 0.1.5 — 2026-12-10

- Un tutorial con imágenes, en inglés (`docs/TUTORIAL.md`) y en español
  (`docs/TUTORIAL_es.md`): un documento TEI de ejemplo y seis plantillas
  (`docs/tutorial/`, un ejemplo para cada lengua), que se importan, se
  listan y se insertan por nombre, con una tecla, con una pregunta y con
  XPath, y una plantilla escrita a mano.  `tools/screenshots.py` vuelve a
  hacer sus 21 imágenes para cada lengua, en un Emacs sin configuración y
  en una pantalla virtual.  El RPM instala los dos tutoriales con el resto
  de la documentación.
- Corregido: importar una plantilla con `${ask(...)}` que ofrece valores
  (`combobox`, `radio`...) se detenía con un error de Python, en todas
  las versiones desde la 0.1.0.
- Corregido: después de escribir en `${caret}`, `tempel-previous`
  (`S-TAB`) terminaba la plantilla en vez de volver a los campos
  anteriores (el resultado de un XPath, por ejemplo).
- Los mensajes de `import` y `export` nombran con `~` un archivo de la
  carpeta personal.

## 0.1.4 — 2026-12-10

- Cada versión se deposita también en Zenodo, con el código y los mismos
  archivos firmados (`tools/zenodo.py`, copiado de py-abbr, y
  `.zenodo.json`); `tools/release.py` lo hace al final, después de GitHub.
  La 0.1.3 es la primera:
  [10.5281/zenodo.25062494](https://doi.org/10.5281/zenodo.25062494); el
  DOI de concepto, que lleva siempre a la versión más nueva, es
  [10.5281/zenodo.25062493](https://doi.org/10.5281/zenodo.25062493).

## 0.1.3 — 2026-12-10

- Emacs: un menú *Oxygen* en la barra de menús de los búferes con
  plantillas de su propio tipo (XML, XSLT...), con las plantillas que
  tienen tecla, todas en un submenú, y las órdenes de abajo.
- Emacs: `M-x oxytempel-list-templates` muestra las plantillas del búfer
  en una tabla (tecla, atajo de Oxygen, nombres, descripción); RET
  inserta una, `o` la muestra en `oxygen.eld`.
- Emacs: `M-x oxytempel-import` importa del archivo de preferencias más
  nuevo de Oxygen (u otro) y asigna enseguida las teclas nuevas, en todos
  los búferes; `M-x oxytempel-export` escribe un archivo para Oxygen;
  `M-x oxytempel-open-templates-file` y `M-x oxytempel-manual`.
- Emacs: which-key muestra los nombres de las plantillas bajo `C-c C-y`,
  y `C-h k` da de cada tecla el nombre en Oxygen, el atajo y la
  descripción.  Encender el modo asigna las teclas también en los búferes
  ya abiertos; apagarlo quita las teclas y el menú; un
  `oxytempel-key-prefix` nuevo, fijado con `setopt` o con Customize, vale
  enseguida.
- Línea de comandos: `list` e `import` leen el archivo de preferencias
  más nuevo de `~/.com.oxygenxml` si no se les da archivo.  `import`
  guarda el archivo que sobrescribe como `SALIDA~`, nombra las teclas que
  asigna y avisa si dos atajos darían la misma tecla.  `list` escribe
  columnas alineadas, con el atajo como lo muestra Oxygen (`Ctrl+Alt+E`)
  y la tecla de Emacs, en color en una terminal (`NO_COLOR` lo quita).
  Los errores nombran el archivo y dicen en pocas palabras qué falla; un
  subcomando mal escrito recibe una sugerencia.
- Manuales: una `~` escrita en el LaTeX como `\~` salía como acento en
  los PDF; corregido.
- Un manual del usuario, en español y en inglés (`docs/MANUAL_es.pdf`,
  `docs/MANUAL_en.pdf`, compuestos con LuaLaTeX a partir de su `.tex`):
  la instalación, cómo sacar las plantillas de Oxygen, la configuración,
  cada opción y cada tecla, el archivo de plantillas, la vuelta a
  Oxygen, la línea de comandos y qué hacer cuando algo falla, con un
  índice.  Los trae el RPM, y van adjuntos a la versión publicada.
  Las hojas de referencia lo nombran en su encabezado, junto a la guía.
- La configuración de Tempel en los manuales, las guías y las hojas de
  referencia asigna `<tab>` y `<backtab>` en `tempel-map`, además de `TAB`
  y `S-TAB` (en un Emacs gráfico, un modo que asigne `<tab>` le quitaría
  la tecla a los campos), y muestra `tempel-expand` en
  `completion-at-point-functions`.  Los manuales y las guías dicen cuándo
  una tecla propia puede compartir el prefijo `C-c C-y` con las de Oxygen.
- La clave de firma tiene ahora nivaca@fastmail.com como dirección
  principal, y conserva nicolasvaughan@proton.me como segunda, para que
  las etiquetas más antiguas se sigan verificando
  (`packaging/RPM-GPG-KEY-py-oxytempel`).  El guion de publicación
  (`tools/release.py`) pone la etiqueta con nivaca@fastmail.com como
  dirección de quien etiqueta, para que GitHub la muestre como
  verificada; los commits conservan la suya.

## 0.1.2 — 2026-12-01

- Corregido: las plantillas con `${xpath_eval(...)}` daban un valor vacío
  en todo búfer que visita un archivo.  Emacs pasa entonces el archivo
  como URI base, y `oxytempel.py` lo asignaba de una manera que saxonche
  13 rechaza (`base_uri` ya no se puede asignar; ahora se usa
  `set_base_uri`).  El error venía desde 0.1.0; las pruebas usaban búferes
  sin archivo, y ahora una tiene archivo.
- El archivo de Emacs Lisp está ahora en `lisp/` (estaba en `elisp/`),
  donde straight.el y package.el buscan por sí solos.  La receta de
  straight.el no necesita `:files`: `(:host github :repo
  "nivaca/py-oxytempel")`.
- `oxytempel-script` encuentra también `oxytempel.py` siguiendo el
  enlace que straight.el hace a `oxytempel.el`, en el clon, de modo que
  las plantillas con XPath funcionan con esa receta sencilla.
- Las versiones se publican solo en GitHub; el repositorio de Codeberg ya
  no se mantiene al día.
- La documentación y la hoja de referencia en español dicen “línea de
  comandos”, en vez de “línea de órdenes”.

## 0.1.1 — 2026-11-29

- `oxytempel-id-function` puede nombrar una función que se define
  después, en un archivo que se carga tras `oxytempel.el`: `setopt` ya no
  avisa al arrancar, y si la función sigue sin existir cuando hace falta
  un id, se usa `oxytempel-random-id`, con un aviso, en lugar de dar un
  error.
- Una guía para quien usa Emacs, `docs/EMACS_es.md` (y `docs/EMACS.md`),
  y una hoja de referencia de dos páginas, una para Emacs (teclas,
  opciones) y otra para la línea de comandos, en español y en inglés (`docs/cheatsheet/`, que compila
  `tools/cheatsheet.py`).  Las hojas también se adjuntan a la versión.
- La instalación con straight.el, en el README, la guía y la hoja de
  referencia: una receta de `use-package` que toma del repositorio
  `elisp/oxytempel.el` y `oxytempel.py`, de modo que XPath funciona y el
  clon sirve también de línea de comandos.  Carga oxytempel con el primer
  búfer XML (`:hook (nxml-mode . oxytempel-mode)`), que tiene igual sus
  teclas.
- El README dice que el archivo de preferencias de Oxygen se puede
  convertir tal cual, sin exportar.

## 0.1.0 — 2026-11-29

- Primera versión.  `oxytempel.py import` convierte el archivo de
  plantillas de código que exporta Oxygen XML Editor en uno de Tempel, y
  deja fuera las plantillas de fábrica de Oxygen (`--all` las conserva);
  `export` escribe archivos de Tempel en el formato de Oxygen; `list`
  muestra qué plantillas son propias; `xpath` evalúa `${xpath_eval(...)}`
  para Emacs; `install` copia los archivos de Emacs.
- `elisp/oxytempel.el`: los elementos de las plantillas convertidas
  (selección, ids, preguntas, XPath, fechas, sangría), el cursor en
  `${caret}` y los atajos de Oxygen bajo `C-c C-y`.
