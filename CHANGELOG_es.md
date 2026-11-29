# Cambios

*(English: [CHANGELOG.md](CHANGELOG.md))*

## 0.1.0 (sin publicar)

- Primera versión.  `oxytempel.py import` convierte el archivo de
  plantillas de código que exporta Oxygen XML Editor en uno de Tempel, y
  deja fuera las plantillas de fábrica de Oxygen (`--all` las conserva);
  `export` escribe archivos de Tempel en el formato de Oxygen; `list`
  muestra qué plantillas son propias; `xpath` evalúa `${xpath_eval(...)}`
  para Emacs; `install` copia los archivos de Emacs.
- `elisp/oxytempel.el`: los elementos de las plantillas convertidas
  (selección, ids, preguntas, XPath, fechas, sangría), el cursor en
  `${caret}` y los atajos de Oxygen bajo `C-c C-y`.
