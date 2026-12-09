# Cambios

*(English: [CHANGELOG.md](CHANGELOG.md))*

## Sin publicar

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

## 0.1.2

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
- La documentación y la hoja de referencia en español dicen «línea de
  comandos», en vez de «línea de órdenes».

## 0.1.1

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

## 0.1.0

- Primera versión.  `oxytempel.py import` convierte el archivo de
  plantillas de código que exporta Oxygen XML Editor en uno de Tempel, y
  deja fuera las plantillas de fábrica de Oxygen (`--all` las conserva);
  `export` escribe archivos de Tempel en el formato de Oxygen; `list`
  muestra qué plantillas son propias; `xpath` evalúa `${xpath_eval(...)}`
  para Emacs; `install` copia los archivos de Emacs.
- `elisp/oxytempel.el`: los elementos de las plantillas convertidas
  (selección, ids, preguntas, XPath, fechas, sangría), el cursor en
  `${caret}` y los atajos de Oxygen bajo `C-c C-y`.
