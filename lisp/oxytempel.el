;;; oxytempel.el --- Plantillas de Oxygen XML Editor en Tempel -*- lexical-binding: t; -*-

;; SPDX-License-Identifier: GPL-3.0-or-later
;; Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
;; Author: Nicolas Vaughan <nicolasvaughan@proton.me>
;; Version: 0.1.6
;; Package-Requires: ((emacs "29.1") (tempel "1.0"))
;; This file is part of py-oxytempel.  See the LICENSE file for details.

;;; Commentary:

;; Define los elementos (ox-...) que escribe “oxytempel import” en
;; oxygen.eld, para que las plantillas de Oxygen hagan en Emacs lo que
;; hacían allá:
;;
;;   (ox-nl INDENT)   salto de línea, con la sangría de la línea donde
;;                    empezó la plantilla más INDENT
;;   (ox-sel)         ${selection}: el texto seleccionado (la primera vez
;;                    queda en su sitio; las siguientes, una copia)
;;   (ox-id)          ${id}: un identificador nuevo
;;   (ox-ask ...)     ${ask(...)}: una pregunta en el minibúfer
;;   (ox-answer ID)   ${answer(@ID)}: la respuesta de un ask anterior
;;   (ox-xpath EXPR)  ${xpath_eval(EXPR)}: calculado con Saxon sobre el
;;                    documento, en un campo que se puede corregir
;;   (ox-date PAT)    ${date(PAT)}, con un patrón de Java
;;   (ox-var RAW)     cualquier otra variable: ${user}, ${cfn}, ${env(X)}...
;;
;; Uso:
;;
;;   (require 'oxytempel)
;;   (oxytempel-mode 1)
;;
;; The mode adds `oxytempel-templates-file' to `tempel-path', and binds
;; the Oxygen shortcuts under `oxytempel-key-prefix'.  In the buffers
;; that have templates of their own type (XML, XSLT...) it adds an
;; "Oxygen" menu to the menu bar.
;;
;; Órdenes:
;;
;;   M-x oxytempel-list-templates   las plantillas del búfer, con sus teclas
;;   M-x oxytempel-import           importa de Oxygen y vuelve a asignar las teclas
;;   M-x oxytempel-export           escribe un archivo que Oxygen puede importar
;;   M-x oxytempel-manual           abre el manual

;;; Code:

(require 'cl-lib)
(require 'subr-x)
(require 'url-util)

(defvar tempel-path)
(defvar tempel-user-elements)
(defvar tempel--active)
(defvar tempel--path-templates)
(declare-function tempel-insert "tempel" (template-or-name))
(declare-function tempel-path-templates "tempel" ())
(declare-function tempel--templates "tempel" ())
(declare-function tempel--done "tempel" (&optional st))
(declare-function tempel--find "tempel" (dir))
(declare-function tempel-previous "tempel" (&optional n))


;;;; Opciones

(defgroup oxytempel nil
  "Oxygen XML Editor code templates in Tempel."
  :group 'tempel
  :prefix "oxytempel-")

(defcustom oxytempel-templates-file
  (expand-file-name "oxygen.eld" user-emacs-directory)
  "The Tempel file written by `oxytempel import'."
  :type 'file)

(defcustom oxytempel-python "python3"
  "The Python (3.14 or later) that runs oxytempel.py."
  :type 'string)

(defun oxytempel--find-script (file)
  "Where oxytempel.py is, seen from FILE (this file, or its .elc); nil if nowhere.
It looks beside FILE (as `oxytempel install' leaves them), and beside
the true file of its .el and one folder up: straight.el links lisp/oxytempel.el
into its build folder, and the true file is in the clone, whose top has
oxytempel.py."
  (when file
    (let* ((el (concat (file-name-sans-extension file) ".el"))
           ;; el .el puede ser un enlace (straight.el): su carpeta de verdad
           (real (and (file-exists-p el) (file-name-directory (file-truename el))))
           (dirs (delq nil (list (file-name-directory file)
                                 real
                                 (and real (file-name-directory (directory-file-name real)))))))
      ;; el primero que exista
      (cl-loop for dir in dirs
               for py = (expand-file-name "oxytempel.py" dir)
               when (file-exists-p py) return py))))

(defcustom oxytempel-script
  ;; o nil, y entonces se usa la orden oxytempel (la del RPM)
  (oxytempel--find-script (or load-file-name buffer-file-name))
  "Where oxytempel.py is; it evaluates ${xpath_eval(...)}.
By default it is found beside oxytempel.el, or in the repository that
straight.el (or a link) took oxytempel.el from.  nil runs the command
`oxytempel' (as the RPM installs it) instead."
  :type '(choice (const :tag "The oxytempel command" nil) file))

(defcustom oxytempel-key-prefix "C-c C-y"
  "Prefix of the keys of templates with an Oxygen shortcut.
The key is the prefix and the shortcut's last letter, in lower case:
Oxygen's Ctrl+Alt+E becomes C-c C-y e.  nil binds nothing.
Set with `setopt' or Customize, the change applies at once."
  :type '(choice (const :tag "No keys" nil) string)
  ;; with the mode on, the old keys go and the new ones are bound
  :set (lambda (sym value)
         (set-default-toplevel-value sym value)
         (when (bound-and-true-p oxytempel-mode)
           (oxytempel--rebind-all))))

(defcustom oxytempel-id-function #'oxytempel-random-id
  "Function that returns a new id for ${id}.
It may name a function that is defined later (in a file loaded after
this one).  If it is still undefined when an id is needed,
`oxytempel-random-id' is used instead, with a warning."
  ;; el símbolo puede no ser función todavía: setopt no debe protestar
  :type '(choice function (symbol :tag "Function defined later")))

(defcustom oxytempel-xpath-editable t
  "Non-nil puts the result of ${xpath_eval(...)} in an editable field.
Otherwise it is inserted as fixed text, as Oxygen does."
  :type 'boolean)

(defcustom oxytempel-start-at-caret t
  "Non-nil leaves point at ${caret} after inserting a template.
The fields before it are still reached with S-TAB."
  :type 'boolean)

(defcustom oxytempel-id-attributes
  '(("wit" "witness" "listWit"))
  "Attributes whose references offer only the ids of some elements.
Each entry is (ATTRIBUTE ELEMENT...): inside ATTRIBUTE, the references
to ids list only those of the ELEMENTs, and the key lets one choose
several at once.  In other attributes, every id is offered."
  :type '(alist :key-type (string :tag "Attribute")
                :value-type (repeat (string :tag "Element"))))

(defcustom oxytempel-type-extensions
  '(("xsl" "xsl" "xslt") ("xsd" "xsd") ("sch" "sch") ("xpath" "xpath"))
  "File extensions of each Oxygen editor type, for `oxytempel-type-p'."
  :type '(alist :key-type string :value-type (repeat string)))


;;;; Estado de una inserción

;; Se ligan (con let) mientras Tempel inserta una plantilla de Oxygen.
(defvar oxytempel--region nil "Region bounds (BEG . END) of the insertion.")
(defvar oxytempel--base "" "Indentation of the line where the template begins.")
(defvar oxytempel--selection nil "The selected text, once (ox-sel) has taken it.")
(defvar oxytempel--answers nil "Answers of (ox-ask ... :id ID), as (ID . ANSWER).")
(defvar oxytempel--xpath nil "Results of the template's XPath expressions, (EXPR . VALUE).")

(defvar oxytempel-ask-history nil "History of the answers to (ox-ask ...).")


;;;; Funciones de apoyo

(defun oxytempel-type-p (type)
  "Non-nil if the current file is of Oxygen editor TYPE (\"xsl\", \"xsd\"...)."
  (when-let* ((file buffer-file-name)
              (ext (file-name-extension file)))
    (member (downcase ext)
            (or (cdr (assoc type oxytempel-type-extensions)) (list type)))))

(defun oxytempel-random-id ()
  "Return a random id of 11 letters and digits, as Oxygen's ${id}.
It begins with a letter, so it is a valid xml:id."
  (let ((chars "abcdefghijklmnopqrstuvwxyz0123456789"))
    (concat (string (aref chars (random 26)))
            (cl-loop repeat 10 concat (string (aref chars (random 36)))))))

;; Para avisar una sola vez por sesión
(defvar oxytempel--id-warned nil "Non-nil once the undefined id function was reported.")

(defun oxytempel--new-id ()
  "Return a new id from `oxytempel-id-function', or a random one."
  (if (functionp oxytempel-id-function)
      (funcall oxytempel-id-function)
    ;; la función no existe (aún): se usa la propia y se avisa
    (unless oxytempel--id-warned
      (setq oxytempel--id-warned t)
      (display-warning 'oxytempel
                       (format "oxytempel-id-function `%S' is not defined; using oxytempel-random-id"
                               oxytempel-id-function)))
    (oxytempel-random-id)))

(defun oxytempel--uuid ()
  "A random UUID (version 4)."
  (format "%04x%04x-%04x-4%03x-%04x-%04x%04x%04x"
          (random 65536) (random 65536) (random 65536) (random 4096)
          (logior #x8000 (random 16384))
          (random 65536) (random 65536) (random 65536)))

(defun oxytempel--plist (template)
  "Properties (:key value ...) of TEMPLATE."
  (cl-loop for x on template if (keywordp (car x)) return x))

(defun oxytempel--find (tree head)
  "All the elements (HEAD ...) in TREE, in order."
  (let (found)
    (cl-labels ((walk (x)
                  (when (consp x)
                    (if (eq (car x) head)
                        (push x found)
                      ;; también dentro de (l ...) y demás listas
                      (while (consp x)
                        (walk (car x))
                        (setq x (cdr x)))))))
      (walk tree))
    (nreverse found)))

(defun oxytempel--ours-p (template)
  "Non-nil if TEMPLATE came from Oxygen or uses (ox-...) elements."
  (or (plist-get (oxytempel--plist template) :oxygen-name)
      (cl-some (lambda (head) (oxytempel--find template head))
               '(ox-nl ox-sel ox-id ox-ask ox-xpath ox-date ox-var ox-answer))))


;;;; La orden externa

(defun oxytempel--program ()
  "The program and first arguments that run oxytempel.py, as a list."
  (if oxytempel-script
      (list oxytempel-python oxytempel-script)
    ;; no script: the command the RPM installs
    (list (or (executable-find "oxytempel")
              (error "oxytempel: neither oxytempel.py nor the oxytempel command found")))))

(defun oxytempel--run (&rest args)
  "Run oxytempel.py with ARGS; return (STATUS . OUTPUT), stderr included."
  (with-temp-buffer
    (let* ((coding-system-for-read 'utf-8)
           (program (oxytempel--program))
           (status (apply #'call-process (car program) nil t nil
                          (append (cdr program) args))))
      (cons status (string-trim (buffer-string))))))


;;;; XPath

(defun oxytempel--file-uri (file)
  "FILE as a file: URI."
  (concat "file://"
          (mapconcat (lambda (s) (url-hexify-string s)) (split-string file "/") "/")))

(defun oxytempel--xpath-batch (exprs)
  "Evaluate EXPRS on the whole buffer at once; return ((EXPR . VALUE) ...).
A failure is reported in the echo area and gives empty values."
  (let ((out (generate-new-buffer " *oxytempel-xpath*"))
        (err (make-temp-file "oxytempel-")))
    (unwind-protect
        (let* ((command (oxytempel--program))
               (program (car command))
               (args (append (cdr command)
                             (list "xpath")
                             (when buffer-file-name
                               (list "--base-uri" (oxytempel--file-uri buffer-file-name)))
                             (cons "--" exprs)))
               (status (save-restriction
                         (widen)
                         (let ((coding-system-for-write 'utf-8)
                               (coding-system-for-read 'utf-8))
                           (apply #'call-process-region (point-min) (point-max)
                                  program nil (list out err) nil args)))))
          (if (not (eql status 0))
              (progn
                (message "oxytempel: XPath failed: %s"
                         (string-trim (with-temp-buffer
                                        (insert-file-contents err)
                                        (buffer-string))))
                (mapcar (lambda (e) (cons e "")) exprs))
            (let ((results (with-current-buffer out
                             (json-parse-string (buffer-string) :object-type 'alist)))
                  errors)
              (prog1
                  (cl-loop for e in exprs
                           for r across results
                           collect (cons e (or (alist-get 'value r)
                                               (progn (push (alist-get 'error r) errors)
                                                      ""))))
                ;; un solo mensaje con todos los errores
                (when errors
                  (message "oxytempel: %s"
                           (string-join (delete-dups (nreverse errors)) "; ")))))))
      (kill-buffer out)
      (delete-file err))))

(defun oxytempel--xpath-value (expr)
  "The value of EXPR in the current insertion."
  (or (cdr (assoc expr oxytempel--xpath))
      ;; fuera de una inserción de Oxygen: se calcula aquí mismo
      (cdar (oxytempel--xpath-batch (list expr)))))


;;;; Preguntas, fechas y variables

(defun oxytempel--ask (message plist)
  "Ask MESSAGE in the minibuffer, as Oxygen's ${ask(...)}.
PLIST has :type, :values ((REAL . SHOWN) ...), :default and :id."
  (let* ((id (plist-get plist :id))
         (type (plist-get plist :type))
         (values (plist-get plist :values))
         (default (plist-get plist :default))
         (prompt (format-prompt (string-remove-suffix ":" (string-trim message))
                                default))
         (answer
          (cond
           ;; la misma pregunta (@id) se contesta una sola vez
           ((and id (assoc id oxytempel--answers))
            (cdr (assoc id oxytempel--answers)))
           (values (oxytempel--choose prompt type values default))
           ((equal type "password") (read-passwd prompt))
           ((member type '("url" "relative_url"))
            (let ((file (read-file-name prompt nil default)))
              (if (and (equal type "relative_url") buffer-file-name)
                  (file-relative-name file (file-name-directory buffer-file-name))
                file)))
           (t (read-string prompt nil 'oxytempel-ask-history default)))))
    (when id
      (push (cons id answer) oxytempel--answers))
    answer))

(defun oxytempel--choose (prompt type values default)
  "Choose among VALUES ((REAL . SHOWN) ...); return the REAL value.
DEFAULT may name either a real or a shown value."
  (let* ((shown (mapcar #'cdr values))
         (default (or (cdr (assoc default values))
                      (and (member default shown) default)))
         ;; editable_combobox admite un valor que no está en la lista
         (free (equal type "editable_combobox"))
         (choice (completing-read prompt shown nil (not free) nil
                                  'oxytempel-ask-history default)))
    (or (car (rassoc choice values)) choice)))

(defconst oxytempel--date-codes
  '(("yyyy" . "%Y") ("yy" . "%y") ("y" . "%Y")
    ("MMMM" . "%B") ("MMM" . "%b") ("MM" . "%m") ("M" . "%-m")
    ("dd" . "%d") ("d" . "%-d") ("HH" . "%H") ("H" . "%-H")
    ("hh" . "%I") ("h" . "%-I") ("mm" . "%M") ("m" . "%-M")
    ("ss" . "%S") ("s" . "%-S") ("SSS" . "%3N") ("a" . "%p")
    ("EEEE" . "%A") ("EEE" . "%a") ("E" . "%a")
    ("XXX" . "%:z") ("Z" . "%z") ("z" . "%Z"))
  "Java SimpleDateFormat letters and their `format-time-string' codes.")

(defun oxytempel-date-format (pattern)
  "The `format-time-string' format of the Java date PATTERN."
  (let ((i 0) (n (length pattern)) out)
    (while (< i n)
      (let ((c (aref pattern i)))
        (cond
         ;; 'texto' literal; '' es una comilla
         ((and (eq c ?') (< (1+ i) n) (eq (aref pattern (1+ i)) ?'))
          (push "'" out)
          (setq i (+ i 2)))
         ((eq c ?')
          ;; hasta la comilla que cierra; dentro, '' vale una comilla
          (setq i (1+ i))
          (while (and (< i n)
                      (or (not (eq (aref pattern i) ?'))
                          (and (< (1+ i) n) (eq (aref pattern (1+ i)) ?'))))
            (let ((ch (aref pattern i)))
              (push (cond ((eq ch ?%) "%%") (t (string ch))) out)
              (setq i (+ i (if (eq ch ?') 2 1)))))
          (setq i (1+ i)))
         ((or (<= ?a c ?z) (<= ?A c ?Z))
          (let ((j i))
            (while (and (< j n) (eq (aref pattern j) c))
              (setq j (1+ j)))
            (let ((run (substring pattern i j)))
              ;; la tirada más larga que se conoce, y lo que sobre otra vez
              (push (or (cdr (assoc run oxytempel--date-codes))
                        (cdr (assoc (substring run 0 1) oxytempel--date-codes))
                        run)
                    out))
            (setq i j)))
         (t (push (if (eq c ?%) "%%" (string c)) out)
            (setq i (1+ i))))))
    (apply #'concat (nreverse out))))

(defun oxytempel--var (raw)
  "The value of the Oxygen variable ${RAW}."
  (let ((file (or buffer-file-name ""))
        (raw (string-trim raw)))
    (pcase raw
      ("user" user-login-name)
      ("cfn" (file-name-base file))
      ("cfne" (file-name-nondirectory file))
      ("cf" file)
      ("cfu" (if buffer-file-name (oxytempel--file-uri file) ""))
      ("cfd" (if buffer-file-name (directory-file-name (file-name-directory file)) ""))
      ("uuid" (oxytempel--uuid))
      ("timeStamp" (format "%d" (floor (* 1000 (float-time)))))
      ((rx bos "env(" (let var (+ (not ")"))) ")" eos) (or (getenv var) ""))
      (_ (message "oxytempel: ${%s} is not supported in Emacs" raw)
         ""))))


;;;; Elementos

(defun oxytempel--take-selection ()
  "The text of (ox-sel): the region the first time, a copy after."
  (cond
   (oxytempel--selection)
   (oxytempel--region
    ;; el texto seleccionado sigue en el búfer, justo después del punto
    (let ((end (cdr oxytempel--region)))
      (setq oxytempel--selection (buffer-substring-no-properties (point) end))
      (goto-char end)
      ""))
   (t "")))

(defun oxytempel--element (elt)
  "Tempel user element for the (ox-...) elements of oxygen.eld."
  (pcase elt
    (`(ox-nl . ,rest) (concat "\n" oxytempel--base (car rest)))
    ('(ox-sel) (oxytempel--take-selection))
    ('(ox-id) (oxytempel--new-id))
    (`(ox-xpath ,expr)
     (let ((value (oxytempel--xpath-value expr)))
       (if oxytempel-xpath-editable (list 'p value) value)))
    (`(ox-date ,pattern) (format-time-string (oxytempel-date-format pattern)))
    (`(ox-answer ,id) (or (cdr (assoc id oxytempel--answers)) ""))
    (`(ox-ask ,message . ,plist) (oxytempel--ask message plist))
    (`(ox-var ,raw) (oxytempel--var raw))))

(defun oxytempel--base-indent ()
  "The whitespace that opens the current line."
  (save-excursion
    (buffer-substring-no-properties (line-beginning-position)
                                    (progn (back-to-indentation) (point)))))

(defun oxytempel--caret-enter (ov)
  "Enter action of the ${caret} field OV, in place of Tempel's `tempel--done'.
Going forward, it finishes the template, as Tempel's q does.  Going back
\(`tempel-previous', from text typed at the caret), it goes on to the
field before, so that the fields before the caret can still be reached."
  (if (eq this-command 'tempel-previous)
      ;; sin campo anterior, se queda aquí, con la plantilla activa
      (when (tempel--find -1)
        (tempel-previous 1))
    (tempel--done ov)))

(defun oxytempel--goto-caret (depth)
  "Move to the q field of the template just inserted, if it is still active.
DEPTH is how many templates were active before."
  (when (> (length tempel--active) depth)
    (when-let* ((ov (cl-find-if (lambda (ov)
                                  (eq (overlay-get ov 'tempel--enter) #'tempel--done))
                                (cdar (car tempel--active)))))
      ;; Point starts here, so a step back must not end the template
      (overlay-put ov 'tempel--enter #'oxytempel--caret-enter)
      (goto-char (overlay-start ov)))))

(defun oxytempel--insert-advice (insert template region)
  "Around `tempel--insert' (INSERT): set up TEMPLATE's state, given REGION."
  (if (not (oxytempel--ours-p template))
      (funcall insert template region)
    (let* ((exprs (delete-dups (mapcar #'cadr (oxytempel--find template 'ox-xpath))))
           (depth (length tempel--active))
           (oxytempel--region region)
           (oxytempel--base (oxytempel--base-indent))
           (oxytempel--selection nil)
           (oxytempel--answers nil)
           ;; el XPath se evalúa antes de tocar el búfer, sobre el documento entero
           (oxytempel--xpath (and exprs (oxytempel--xpath-batch exprs))))
      (funcall insert template region)
      (when oxytempel-start-at-caret
        (oxytempel--goto-caret depth)))))


;;;; Atajos

(defconst oxytempel--modifiers
  '(("ctrl" . "Ctrl") ("control" . "Ctrl") ("alt" . "Alt") ("shift" . "Shift")
    ("meta" . "Meta") ("M1" . "Ctrl") ("M2" . "Shift") ("M3" . "Alt"))
  "Oxygen's names of the modifiers, and how its menus show them.
M1 is Command on macOS, Ctrl elsewhere.")

(defun oxytempel--shortcut (accelerator)
  "ACCELERATOR (\"ctrl alt E\", \"M1 B\") as Oxygen shows it: Ctrl+Alt+E."
  (let ((parts (split-string accelerator)))
    (mapconcat #'identity
               (append (mapcar (lambda (m) (or (cdr (assoc m oxytempel--modifiers)) m))
                               (butlast parts))
                       ;; the key itself: a letter in upper case, or F12 and the like
                       (let ((last (car (last parts))))
                         (list (if (= (length last) 1) (upcase last) last))))
               "+")))

(defun oxytempel--key (accelerator)
  "The key under `oxytempel-key-prefix' for an Oxygen ACCELERATOR, or nil."
  (when-let* ((oxytempel-key-prefix)
              (last (car (last (split-string accelerator))))
              ((= (length last) 1)))
    (concat oxytempel-key-prefix " " (downcase last))))

(defun oxytempel--here ()
  "The templates from Oxygen that apply in the current buffer."
  (when (require 'tempel nil t)
    (cl-remove-if-not (lambda (tpl) (plist-get (oxytempel--plist tpl) :oxygen-name))
                      (tempel-path-templates))))

(defun oxytempel--own-type-p (template)
  "Non-nil if TEMPLATE has a type of its own (XML, XSLT...), not text/any."
  (not (equal (plist-get (oxytempel--plist template) :oxygen-type) "text/any")))

(defun oxytempel-insert-by-key (accelerator)
  "Insert the template of the current buffer whose Oxygen shortcut is ACCELERATOR."
  (if-let* ((tpl (cl-find-if (lambda (tpl)
                               (equal (plist-get (oxytempel--plist tpl) :oxygen-key)
                                      accelerator))
                             (tempel--templates))))
      (tempel-insert (car tpl))
    (user-error "No template with the shortcut %s here" (oxytempel--shortcut accelerator))))

(defvar oxytempel--menu
  `(menu-item "Oxygen" ,(make-sparse-keymap) :filter oxytempel--menu-filter)
  "The Oxygen menu of the menu bar; its items are made when it opens.")

;; Lo que se asignó, para quitarlo al apagar el modo o al cambiar el prefijo
(defvar oxytempel--bound nil
  "The keys oxytempel bound, as (MAP . KEY).")

(defun oxytempel--bind (map key definition)
  "Bind KEY to DEFINITION in MAP, and remember it."
  (keymap-set map key definition)
  ;; eq for the map: equal would walk whole keymaps
  (unless (cl-find-if (lambda (b) (and (eq (car b) map) (equal (cdr b) key)))
                      oxytempel--bound)
    (push (cons map key) oxytempel--bound)))

(defun oxytempel--bind-keys ()
  "Bind the Oxygen shortcuts of the templates of the current buffer.
The keys go in the mode's map; the command looks the template up when
it is called, so a key works only where its template applies.  The
\"Oxygen\" menu goes there too, if the buffer has templates of its own
type.  In XML buffers, `oxytempel-key-prefix' and # inserts a reference
to an id, with or without templates."
  ;; la tecla de las referencias a ids, en todo búfer XML
  (when-let* ((map (current-local-map))
              (oxytempel-key-prefix)
              ((derived-mode-p 'nxml-mode)))
    (oxytempel--bind map (concat oxytempel-key-prefix " #")
                     (cons "id reference" #'oxytempel-insert-id-reference)))
  (when-let* ((map (current-local-map))
              (here (oxytempel--here)))
    (dolist (tpl here)
      (let* ((plist (oxytempel--plist tpl))
             (acc (plist-get plist :oxygen-key))
             (key (and acc (oxytempel--key acc))))
        (when key
          ;; una orden con nombre, que se lea bien en C-h k
          (let ((cmd (intern (format "oxytempel-insert-%s" (car tpl))))
                (name (plist-get plist :oxygen-name))
                (doc (plist-get plist :doc)))
            (defalias cmd (lambda () (interactive) (oxytempel-insert-by-key acc))
              (concat (format "Insert the template \"%s\" (Oxygen shortcut %s)."
                              name (oxytempel--shortcut acc))
                      (and doc (concat "\n\n" doc))))
            ;; (NAME . COMMAND): which-key shows the template's name
            (oxytempel--bind map key (cons name cmd))))))
    (when (cl-some #'oxytempel--own-type-p here)
      (oxytempel--bind map "<menu-bar> <oxytempel>" oxytempel--menu))))

(defun oxytempel--unbind-all ()
  "Take away every key and menu that oxytempel bound."
  (pcase-dolist (`(,map . ,key) oxytempel--bound)
    (keymap-unset map key t))
  (setq oxytempel--bound nil))

(defun oxytempel--rebind-all ()
  "Bind the keys again in every buffer, as for a new prefix or file."
  (oxytempel--unbind-all)
  (dolist (buf (buffer-list))
    ;; los minibúferes no: sus mapas no son de un modo de edición
    (unless (minibufferp buf)
      (with-current-buffer buf
        (oxytempel--bind-keys)))))


;;;; Menú

(defun oxytempel--menu-entry (template)
  "The menu item that inserts TEMPLATE."
  (let* ((plist (oxytempel--plist template))
         (acc (plist-get plist :oxygen-key))
         (key (and acc (oxytempel--key acc)))
         (doc (plist-get plist :doc)))
    (apply #'vector (plist-get plist :oxygen-name)
           `(tempel-insert ',(car template))
           :help (or doc (format "Insert the template %s" (car template)))
           ;; the key, only if it has one
           (and key (list :keys key)))))

(defun oxytempel--menu-items ()
  "The items of the Oxygen menu, for the current buffer."
  (let* ((here (oxytempel--here))
         (keyed (cl-remove-if-not
                 (lambda (tpl) (let ((acc (plist-get (oxytempel--plist tpl) :oxygen-key)))
                                 (and acc (oxytempel--key acc))))
                 here))
         (by-name (sort (copy-sequence here)
                        (lambda (a b) (string< (plist-get (oxytempel--plist a) :oxygen-name)
                                               (plist-get (oxytempel--plist b) :oxygen-name))))))
    (append
     ;; arriba, las que tienen tecla; luego todas, en un submenú
     (mapcar #'oxytempel--menu-entry keyed)
     (list (cons "All Templates"
                 (or (mapcar #'oxytempel--menu-entry by-name)
                     (list ["No templates here" ignore :enable nil])))
           "---"
           ["Insert a Template..." tempel-insert]
           ["Insert an id Reference..." oxytempel-insert-id-reference
            :enable (derived-mode-p 'nxml-mode)]
           ["List the Templates" oxytempel-list-templates]
           "---"
           ["Import from Oxygen..." oxytempel-import]
           ["Export to Oxygen..." oxytempel-export]
           ["Open the Templates File" oxytempel-open-templates-file]
           "---"
           ["Customize" (customize-group 'oxytempel)]
           ["Read the Manual" oxytempel-manual]))))

(defun oxytempel--menu-filter (_binding)
  "Make the Oxygen menu when it opens."
  (easy-menu-create-menu "Oxygen" (oxytempel--menu-items)))

(defun oxytempel-open-templates-file ()
  "Visit `oxytempel-templates-file'."
  (interactive)
  (find-file oxytempel-templates-file))


;;;; Lista de plantillas

(defvar-local oxytempel--origin nil "The buffer whose templates are listed.")

(defvar-keymap oxytempel-list-mode-map
  :doc "Keys of the list of Oxygen templates."
  "RET" #'oxytempel-list-insert
  "o" #'oxytempel-list-visit)

(define-derived-mode oxytempel-list-mode tabulated-list-mode "Oxygen Templates"
  "The Oxygen templates that apply in a buffer, with their keys.
\\<oxytempel-list-mode-map>\\[oxytempel-list-insert] inserts the template of the line in that
buffer, \\[oxytempel-list-visit] shows it in the templates file, \\[revert-buffer] reads them
again.

\\{oxytempel-list-mode-map}"
  (setq tabulated-list-format [("Key" 10 t) ("Shortcut" 17 t) ("Template" 24 t)
                               ("Tempel name" 22 t) ("Description" 0 nil)]
        tabulated-list-padding 1)
  (add-hook 'tabulated-list-revert-hook #'oxytempel--list-entries nil t)
  (tabulated-list-init-header))

(defun oxytempel--list-entries ()
  "Fill `tabulated-list-entries' with the templates of the listed buffer."
  (unless (buffer-live-p oxytempel--origin)
    (user-error "The buffer of these templates is no longer there"))
  (setq tabulated-list-entries
        (mapcar (lambda (tpl)
                  (let* ((plist (oxytempel--plist tpl))
                         (acc (plist-get plist :oxygen-key))
                         (doc (plist-get plist :doc)))
                    (list (car tpl)
                          (vector (or (and acc (oxytempel--key acc)) "")
                                  (if acc (oxytempel--shortcut acc) "")
                                  (plist-get plist :oxygen-name)
                                  (symbol-name (car tpl))
                                  ;; the first line is enough
                                  (if doc (car (split-string doc "\n")) "")))))
                (with-current-buffer oxytempel--origin (oxytempel--here)))))

;;;###autoload
(defun oxytempel-list-templates ()
  "List the Oxygen templates of the current buffer, with their keys."
  (interactive)
  (let ((origin (current-buffer)))
    (with-current-buffer (get-buffer-create (format "*Oxygen templates: %s*" (buffer-name)))
      (oxytempel-list-mode)
      (setq oxytempel--origin origin)
      (oxytempel--list-entries)
      (tabulated-list-print)
      (pop-to-buffer (current-buffer)))))

(defun oxytempel-list-insert ()
  "Insert the template of this line in the listed buffer."
  (interactive)
  (let ((name (or (tabulated-list-get-id) (user-error "No template on this line")))
        (origin oxytempel--origin))
    (unless (buffer-live-p origin)
      (user-error "The buffer of these templates is no longer there"))
    (quit-window)
    (pop-to-buffer origin)
    (tempel-insert name)))

(defun oxytempel-list-visit ()
  "Show the template of this line in `oxytempel-templates-file'."
  (interactive)
  (let* ((name (or (tabulated-list-get-id) (user-error "No template on this line")))
         (tpl (assq name (with-current-buffer oxytempel--origin (oxytempel--here))))
         (plist (oxytempel--plist tpl)))
    (find-file-other-window oxytempel-templates-file)
    (goto-char (point-min))
    ;; el nombre y el tipo de Oxygen, juntos, dicen cuál es
    (if (re-search-forward (concat (regexp-quote (format ":oxygen-name %S" (plist-get plist :oxygen-name)))
                                   "[ \t\n]+"
                                   (regexp-quote (format ":oxygen-type %S" (plist-get plist :oxygen-type))))
                           nil t)
        (progn (goto-char (match-beginning 0))
               (ignore-errors (backward-up-list))
               (recenter 0))
      (message "Template %s not found in %s" name oxytempel-templates-file))))


;;;; Importar y exportar

(defun oxytempel--settings-version (file)
  "The version in the name of Oxygen's settings FILE, as a list."
  (if (string-match "\\([0-9]+\\(?:\\.[0-9]+\\)*\\)\\.xml\\'" file)
      (version-to-list (match-string 1 file))
    '(0)))

(defun oxytempel--oxygen-settings ()
  "Oxygen's settings files in ~/.com.oxygenxml, the newest version first."
  (sort (file-expand-wildcards (expand-file-name "~/.com.oxygenxml/oxy*OptionsSa*.xml") t)
        (lambda (a b) (version-list-< (oxytempel--settings-version b)
                                      (oxytempel--settings-version a)))))

(defun oxytempel--reload ()
  "Read the templates file again, and bind its keys."
  ;; Tempel compares times in whole seconds: two imports in one second would go unseen
  (setq tempel--path-templates nil)
  (when (bound-and-true-p oxytempel-mode)
    (oxytempel--rebind-all)))

;;;###autoload
(defun oxytempel-import (file &optional all)
  "Import the code templates of the Oxygen FILE into `oxytempel-templates-file'.
FILE is Oxygen's settings file (it offers the newest in ~/.com.oxygenxml),
or a file exported from Oxygen's Code Templates.  With a prefix argument
\(ALL), Oxygen's stock templates come too.  The previous templates file
is kept with a ~ at the end of its name; then the templates and their
keys are read again."
  (interactive
   (let ((default (car (oxytempel--oxygen-settings))))
     (list (read-file-name (format-prompt "Import the templates of"
                                          (and default (abbreviate-file-name default)))
                           (and default (file-name-directory default)) default t)
           current-prefix-arg)))
  (let ((buf (get-file-buffer oxytempel-templates-file)))
    ;; cambios sin guardar en oxygen.eld se perderían
    (when (and buf (buffer-modified-p buf)
               (not (y-or-n-p (format "%s has unsaved changes; import anyway? "
                                      (buffer-name buf)))))
      (user-error "Nothing imported"))
    (pcase-let ((`(,status . ,out)
                 (apply #'oxytempel--run "import" (expand-file-name file)
                        "-o" (expand-file-name oxytempel-templates-file)
                        (and all '("--all")))))
      (unless (eql status 0)
        (user-error "%s" out))
      (when buf
        (with-current-buffer buf (revert-buffer t t t)))
      (oxytempel--reload)
      (message "%s" out))))

;;;###autoload
(defun oxytempel-export (file &optional all)
  "Write the templates of `oxytempel-templates-file' to FILE, for Oxygen.
With a prefix argument (ALL), the templates of the other files of
`tempel-path' go too.  In Oxygen, FILE is imported in Options >
Preferences > Editor > Templates > Code Templates, button Import."
  (interactive
   (list (read-file-name (format-prompt "Export to the Oxygen file" "~/code-templates.xml")
                         "~/" "~/code-templates.xml")
         current-prefix-arg))
  (setq file (expand-file-name file))
  (when (and (file-exists-p file)
             (not (y-or-n-p (format "%s exists; replace it? " (abbreviate-file-name file)))))
    (user-error "Nothing exported"))
  (let ((files (delete-dups
                (cons (expand-file-name oxytempel-templates-file)
                      (and all (cl-loop for path in (ensure-list tempel-path)
                                        nconc (file-expand-wildcards path t)))))))
    (pcase-let ((`(,status . ,out) (apply #'oxytempel--run "export" (append files (list "-o" file)))))
      (unless (eql status 0)
        (user-error "%s" out))
      (message "%s; in Oxygen: Code Templates, Import" out))))


;;;; Manual

(defun oxytempel-manual (&optional spanish)
  "Open the manual of oxytempel, a PDF.
With a prefix argument (SPANISH), the Spanish one."
  (interactive "P")
  (let* ((name (if spanish "MANUAL_es.pdf" "MANUAL_en.pdf"))
         ;; en el clon de straight.el, o donde lo deja el RPM
         (dirs (list (and oxytempel-script
                          (expand-file-name "docs" (file-name-directory oxytempel-script)))
                     "/usr/share/doc/py-oxytempel"))
         (file (cl-loop for dir in dirs
                        for f = (and dir (expand-file-name name dir))
                        when (and f (file-exists-p f)) return f)))
    (if file
        (find-file-other-window file)
      (browse-url (concat "https://github.com/nivaca/py-oxytempel/blob/main/docs/" name)))))


;;;; Modo

(defun oxytempel--setup-tempel ()
  "Hook oxytempel into Tempel."
  (unless (member oxytempel-templates-file (ensure-list tempel-path))
    (setq tempel-path (append (ensure-list tempel-path) (list oxytempel-templates-file))))
  (add-hook 'tempel-user-elements #'oxytempel--element)
  (advice-add 'tempel--insert :around #'oxytempel--insert-advice)
  ;; in the buffers already open, too
  (oxytempel--rebind-all))

;;;###autoload
;;;; Referencias a ids

(defconst oxytempel--id-regexp
  "[ \t\n]\\(?:xml:\\)?id[ \t\n]*=[ \t\n]*\\([\"']\\)\\([^\"'<>]+\\)\\1"
  "An xml:id (or id) attribute; group 2 is its value.")

(defun oxytempel--id-text (start name)
  "The first words of the element NAME whose start tag has its id at START."
  (save-excursion
    (goto-char start)
    (if (not (search-forward ">" nil t))
        ""
      ;; hasta el cierre del elemento, o 300 caracteres
      (let* ((limit (min (point-max) (+ (point) 300)))
             (end (or (and name (save-excursion
                                  (and (search-forward (concat "</" name) limit t)
                                       (match-beginning 0))))
                      limit))
             ;; el texto que sigue, sin etiquetas y con los espacios juntos
             (text (string-trim
                    (replace-regexp-in-string
                     "[ \t\n]+" " "
                     (replace-regexp-in-string
                      "<[^>]*>" " " (buffer-substring-no-properties (point) end))))))
        (if (> (length text) 40) (concat (substring text 0 40) "…") text)))))

(defun oxytempel--scan-ids ()
  "The ids of the current buffer, as (ID ELEMENT . POSITION), in order.
Only the names of the elements are read here; their text is read later,
for the ids that are shown."
  (let ((seen (make-hash-table :test #'equal))
        ids)
    (save-excursion
      (save-restriction
        (widen)
        (goto-char (point-min))
        (while (re-search-forward oxytempel--id-regexp nil t)
          (let ((id (match-string-no-properties 2))
                (start (match-beginning 0)))
            ;; un id repetido, una vez (con una tabla: una lista sería cuadrática)
            (unless (gethash id seen)
              (puthash id t seen)
              (save-excursion
                (goto-char start)
                ;; el nombre: el de la etiqueta que abre antes del atributo
                (let ((name (and (search-backward "<" nil t)
                                 (looking-at "<\\([^ \t\n/>!?]+\\)")
                                 (match-string-no-properties 1))))
                  (push (cons id (cons name start)) ids))))))))
    (nreverse ids)))

;; Los ids del búfer, para no leerlo entero a cada tecla
(defvar-local oxytempel--ids-cache nil
  "The last ids read, as (TICK PLACE . IDS).")

(defun oxytempel--cached-ids (&optional place)
  "The ids of the buffer, read again only if it changed.
PLACE is where a completion began: while it is the same, the ids are
not read again, since only that attribute value is being typed."
  (let ((tick (buffer-chars-modified-tick)))
    (if (and oxytempel--ids-cache
             (or (eql (car oxytempel--ids-cache) tick)
                 (and place (eql (cadr oxytempel--ids-cache) place))))
        (progn
          ;; el lugar nuevo, para las teclas que siguen
          (when place (setcar (cdr oxytempel--ids-cache) place))
          (cddr oxytempel--ids-cache))
      (let ((ids (oxytempel--scan-ids)))
        (setq oxytempel--ids-cache (cons tick (cons place ids)))
        ids))))

(defun oxytempel-document-ids ()
  "The ids of the current buffer, as (ID ELEMENT . TEXT), in document order.
They are the values of every xml:id (and id) attribute."
  (mapcar (lambda (id) (cons (car id) (cons (cadr id) (oxytempel--id-text (cddr id) (cadr id)))))
          (oxytempel--scan-ids)))

(defun oxytempel--attribute-at-point ()
  "The name of the attribute whose value point is in, or nil."
  (save-excursion
    (save-match-data
      ;; el espacio antes del nombre: si no, looking-back toma solo su última letra
      (when (looking-back "[ \t\n]\\([-_.:[:alnum:]]+\\)[ \t\n]*=[ \t\n]*[\"'][^\"'<>]*"
                          (max (point-min) (- (point) 2000)))
        (match-string-no-properties 1)))))

(defun oxytempel--ids-here (&optional attribute place)
  "The ids to offer inside ATTRIBUTE (by default, the one at point).
Only those of its elements in `oxytempel-id-attributes', if it has an
entry there and the document has any; otherwise all of them.  PLACE is
passed to `oxytempel--cached-ids'."
  (let* ((ids (oxytempel--cached-ids place))
         (attribute (or attribute (oxytempel--attribute-at-point)))
         (elements (cdr (assoc attribute oxytempel-id-attributes)))
         (some (and elements
                    (cl-remove-if-not (lambda (id) (member (cadr id) elements)) ids))))
    (or some ids)))

(defun oxytempel--id-table (ids)
  "A completion table of IDS that keeps the order of the document."
  (lambda (string pred action)
    (if (eq action 'metadata)
        `(metadata (category . oxytempel-id)
                   (display-sort-function . identity)
                   (cycle-sort-function . identity))
      (complete-with-action action ids string pred))))

(defun oxytempel--id-annotation (ids)
  "An annotation function that shows the element and the text of each of IDS.
The text is read when an id is shown, once, and kept."
  (let ((table (make-hash-table :test #'equal))
        (buffer (current-buffer)))
    (dolist (id ids)
      ;; una copia: la caché guarda posiciones
      (puthash (car id) (cons (cadr id) (cddr id)) table))
    (lambda (id)
      (when-let* ((info (gethash id table)))
        ;; (ELEMENT . POSITION) se vuelve (ELEMENT . TEXT) la primera vez
        (when (integerp (cdr info))
          (setcdr info (if (buffer-live-p buffer)
                           (with-current-buffer buffer (oxytempel--id-text (cdr info) (car info)))
                         "")))
        (format "  <%s> %s" (or (car info) "?") (cdr info))))))

;;;###autoload
(defun oxytempel-insert-id-reference ()
  "Choose one of the ids of the document, and insert a reference to it.
The list shows each xml:id with its element and the start of its text,
in the order of the document.  After a \"#\", only the id is inserted;
elsewhere, \"#\" and the id.  Inside an attribute of
`oxytempel-id-attributes', as @wit, only the ids of its elements are
offered (the witnesses), and several can be chosen, separated by commas:
they go in as \"#A #C\"."
  (interactive)
  (let* ((attribute (oxytempel--attribute-at-point))
         ;; en @wit y los demás de `oxytempel-id-attributes', varios a la vez
         (several (assoc attribute oxytempel-id-attributes))
         (ids (or (oxytempel--ids-here attribute) (user-error "No xml:id in this document")))
         (chosen (let ((completion-extra-properties
                        (list :annotation-function (oxytempel--id-annotation ids))))
                   (if several
                       (completing-read-multiple (format "References in @%s (several with ,): " attribute)
                                                 (oxytempel--id-table ids) nil t)
                     (list (completing-read "Reference to id: " (oxytempel--id-table ids) nil t))))))
    (setq chosen (remove "" chosen))
    (unless chosen
      (user-error "No id chosen"))
    (insert (if (eq (char-before) ?#) "" "#")
            (mapconcat #'identity chosen " #"))))

(defun oxytempel-id-completion-at-point ()
  "Complete an id after a \"#\" in an attribute value, as in corresp=\"#\".
For `completion-at-point-functions'."
  (when (looking-back "=[ \t]*[\"'][^\"'<>]*#\\([-_.:[:alnum:]]*\\)" (line-beginning-position))
    ;; la búsqueda de los ids cambia los datos de la coincidencia
    (let* ((beg (match-beginning 1))
           (end (match-end 1))
           ;; mientras se escribe en el mismo lugar, los ids no se leen otra vez
           (ids (oxytempel--ids-here nil beg)))
      (when ids
        (list beg end (oxytempel--id-table ids)
              :annotation-function (oxytempel--id-annotation ids)
              :exclusive 'no)))))

(defun oxytempel--setup-ids ()
  "In an XML buffer, complete ids after \"#\" (as `completion-at-point')."
  (when (derived-mode-p 'nxml-mode)
    (add-hook 'completion-at-point-functions #'oxytempel-id-completion-at-point nil t)))


(define-minor-mode oxytempel-mode
  "Use the Oxygen code templates of `oxytempel-templates-file' in Tempel.
Their shortcuts get keys under `oxytempel-key-prefix', and the buffers
with templates of their own type get an \"Oxygen\" menu."
  :global t
  :group 'oxytempel
  (if oxytempel-mode
      (progn
        (if (featurep 'tempel)
            (oxytempel--setup-tempel)
          (with-eval-after-load 'tempel
            (when oxytempel-mode (oxytempel--setup-tempel))))
        (add-hook 'after-change-major-mode-hook #'oxytempel--bind-keys)
        (add-hook 'after-change-major-mode-hook #'oxytempel--setup-ids)
        ;; los búferes XML que ya están abiertos
        (dolist (buf (buffer-list))
          (with-current-buffer buf (oxytempel--setup-ids))))
    ;; deshacer lo que hizo el modo, teclas y menú incluidos
    (remove-hook 'after-change-major-mode-hook #'oxytempel--bind-keys)
    (remove-hook 'after-change-major-mode-hook #'oxytempel--setup-ids)
    (dolist (buf (buffer-list))
      (with-current-buffer buf
        (remove-hook 'completion-at-point-functions #'oxytempel-id-completion-at-point t)))
    (oxytempel--unbind-all)
    (when (featurep 'tempel)
      (setq tempel-path (remove oxytempel-templates-file (ensure-list tempel-path)))
      (remove-hook 'tempel-user-elements #'oxytempel--element)
      (advice-remove 'tempel--insert #'oxytempel--insert-advice))))

(provide 'oxytempel)
;;; oxytempel.el ends here
