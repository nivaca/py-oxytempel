;;; oxytempel.el --- Plantillas de Oxygen XML Editor en Tempel -*- lexical-binding: t; -*-

;; SPDX-License-Identifier: GPL-3.0-or-later
;; Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
;; Author: Nicolas Vaughan <nicolasvaughan@proton.me>
;; Version: 0.1.2
;; Package-Requires: ((emacs "29.1") (tempel "1.0"))
;; This file is part of py-oxytempel.  See the LICENSE file for details.

;;; Commentary:

;; Define los elementos (ox-...) que escribe «oxytempel import» en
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
;; the Oxygen shortcuts under `oxytempel-key-prefix'.

;;; Code:

(require 'cl-lib)
(require 'subr-x)
(require 'url-util)

(defvar tempel-path)
(defvar tempel-user-elements)
(defvar tempel--active)
(declare-function tempel-insert "tempel" (template-or-name))
(declare-function tempel-path-templates "tempel" ())
(declare-function tempel--templates "tempel" ())
(declare-function tempel--done "tempel" (&optional st))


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
Oxygen's Ctrl+Alt+E becomes C-c C-y e.  nil binds nothing."
  :type '(choice (const :tag "No keys" nil) string))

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
        (let* ((program (if oxytempel-script oxytempel-python
                          (or (executable-find "oxytempel")
                              (error "oxytempel: neither oxytempel.py nor the oxytempel command found"))))
               (args (append (and oxytempel-script (list oxytempel-script))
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

(defun oxytempel--goto-caret (depth)
  "Move to the q field of the template just inserted, if it is still active.
DEPTH is how many templates were active before."
  (when (> (length tempel--active) depth)
    (when-let* ((ov (cl-find-if (lambda (ov)
                                  (eq (overlay-get ov 'tempel--enter) #'tempel--done))
                                (cdar (car tempel--active)))))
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

(defun oxytempel--key (accelerator)
  "The key under `oxytempel-key-prefix' for an Oxygen ACCELERATOR, or nil."
  (when-let* ((last (car (last (split-string accelerator))))
              ((= (length last) 1)))
    (concat oxytempel-key-prefix " " (downcase last))))

(defun oxytempel-insert-by-key (accelerator)
  "Insert the template of the current buffer whose Oxygen shortcut is ACCELERATOR."
  (if-let* ((tpl (cl-find-if (lambda (tpl)
                               (equal (plist-get (oxytempel--plist tpl) :oxygen-key)
                                      accelerator))
                             (tempel--templates))))
      (tempel-insert (car tpl))
    (user-error "No template with the shortcut %s here" accelerator)))

(defun oxytempel--bind-keys ()
  "Bind the Oxygen shortcuts of the templates of the current buffer.
The keys go in the mode's map; the command looks the template up when
it is called, so a key works only where its template applies."
  (when (and oxytempel-key-prefix (current-local-map)
             (require 'tempel nil t))
    ;; tempel-path-templates ya filtra por modo y condición
    (dolist (tpl (tempel-path-templates))
      (when-let* ((acc (plist-get (oxytempel--plist tpl) :oxygen-key))
                  (key (oxytempel--key acc)))
        ;; una orden con nombre, que se lea bien en which-key y C-h k
        (let ((cmd (intern (format "oxytempel-insert-%s" (car tpl)))))
          (defalias cmd (lambda () (interactive) (oxytempel-insert-by-key acc))
            (format "Insert the template with the Oxygen shortcut %s." acc))
          (keymap-set (current-local-map) key cmd))))))


;;;; Modo

(defun oxytempel--setup-tempel ()
  "Hook oxytempel into Tempel."
  (unless (member oxytempel-templates-file (ensure-list tempel-path))
    (setq tempel-path (append (ensure-list tempel-path) (list oxytempel-templates-file))))
  (add-hook 'tempel-user-elements #'oxytempel--element)
  (advice-add 'tempel--insert :around #'oxytempel--insert-advice))

;;;###autoload
(define-minor-mode oxytempel-mode
  "Use the Oxygen code templates of `oxytempel-templates-file' in Tempel."
  :global t
  :group 'oxytempel
  (if oxytempel-mode
      (progn
        (if (featurep 'tempel)
            (oxytempel--setup-tempel)
          (with-eval-after-load 'tempel
            (when oxytempel-mode (oxytempel--setup-tempel))))
        (add-hook 'after-change-major-mode-hook #'oxytempel--bind-keys))
    ;; deshacer lo que hizo el modo
    (remove-hook 'after-change-major-mode-hook #'oxytempel--bind-keys)
    (when (featurep 'tempel)
      (setq tempel-path (remove oxytempel-templates-file (ensure-list tempel-path)))
      (remove-hook 'tempel-user-elements #'oxytempel--element)
      (advice-remove 'tempel--insert #'oxytempel--insert-advice))))

(provide 'oxytempel)
;;; oxytempel.el ends here
