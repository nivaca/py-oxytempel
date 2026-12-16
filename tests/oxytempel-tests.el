;;; oxytempel-tests.el --- Pruebas de oxytempel.el -*- lexical-binding: t; -*-

;; SPDX-License-Identifier: GPL-3.0-or-later
;; Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
;; This file is part of py-oxytempel.  See the LICENSE file for details.

;;; Commentary:

;; Las corre tests/test_emacs.py:
;;   emacs -Q --batch -L TEMPEL -L COMPAT -L lisp -l tests/oxytempel-tests.el \
;;         -f ert-run-tests-batch-and-exit
;; OXYTEMPEL_ELD es el oxygen.eld que acaba de escribir “oxytempel import”.

;;; Code:

(require 'ert)
(require 'tempel)
(require 'nxml-mode)
(require 'oxytempel)
(require 'cus-edit)

(setq tempel-path (make-temp-name "/nonexistent/none")
      oxytempel-templates-file (getenv "OXYTEMPEL_ELD"))
(oxytempel-mode 1)
;; sin mensajes de esquema en la salida
(setq rng-nxml-auto-validate-flag nil)

(defconst oxytempel-tests-data
  (expand-file-name "data/code-templates.xml"
                    (file-name-directory (or load-file-name buffer-file-name)))
  "The Oxygen file of the tests.")

(defconst oxytempel-tests-doc
  (concat "<TEI xmlns=\"http://www.tei-c.org/ns/1.0\"><teiHeader><fileDesc><sourceDesc>"
          "<listWit><witness xml:id=\"A\" ana=\"ok\"/><witness xml:id=\"B\" ana=\"ok\"/>"
          "<witness xml:id=\"C\" ana=\"inprogress\"/></listWit></sourceDesc></fileDesc>"
          "</teiHeader><text><body>\n    <p>uno @ dos</p></body></text></TEI>")
  "A TEI document; @ marks where the template goes.")

(defun oxytempel-tests-insert (name &optional selection answers)
  "Insert template NAME in the test document, replacing @ by SELECTION.
With SELECTION, it is selected first.  ANSWERS are popped by the
minibuffer prompts.  Return the paragraph, with | at point."
  (with-temp-buffer
    (insert oxytempel-tests-doc)
    (nxml-mode)
    (transient-mark-mode 1)
    (goto-char (point-min))
    (search-forward "@")
    (replace-match (or selection "") t t)
    (when selection
      (set-mark (- (point) (length selection)))
      (activate-mark))
    (cl-letf (((symbol-function 'read-string)
               (lambda (_prompt &optional _init _hist default &rest _)
                 (or (pop answers) default)))
              ((symbol-function 'completing-read)
               (lambda (_prompt _coll &optional _pred _req _init _hist default &rest _)
                 (or (pop answers) default))))
      (tempel-insert name))
    ;; el punto, sin escribir (escribir borraría un valor por defecto)
    (let ((pt (point)))
      (concat (buffer-substring-no-properties
               (save-excursion (search-backward "<p>")) pt)
              "|"
              (buffer-substring-no-properties
               pt (save-excursion (search-forward "</p>")))))))

;; El id cambia cada vez: se compara con una expresión regular
(ert-deftest oxytempel-app ()
  (let ((out (oxytempel-tests-insert 'app "palabra")))
    (should (string-match-p
             (concat "\\`<p>uno <app xml:id=\"[a-z][a-z0-9]\\{10\\}\">\n"
                     "      <lem wit=\"#A #B\">\n"
                     "        palabra\n"
                     "      </lem>\n"
                     "      <rdg wit=\"#C\">\n"
                     "        |\n"
                     "      </rdg>\n"
                     "    </app> dos</p>\\'")
             out))))

(ert-deftest oxytempel-app-without-selection ()
  (should (string-match-p "<lem wit=\"#A #B\">\n        \n      </lem>"
                          (oxytempel-tests-insert 'app))))

(ert-deftest oxytempel-caret-before-selection ()
  ;; ${caret}${selection}: el cursor delante del texto
  (should (string-match-p "xml:lang=\"cym\"\n        xml:id=\"[a-z0-9]+\">\n        |texto\n"
                          (oxytempel-tests-insert 'cit-quote-q-ref "texto" '("cym")))))

(ert-deftest oxytempel-ask-default ()
  (should (equal (oxytempel-tests-insert 'foreign "verbum")
                 "<p>uno <foreign xml:lang=\"lat\">\n      verbum|\n    </foreign> dos</p>")))

(ert-deftest oxytempel-selection-twice ()
  (should (equal (oxytempel-tests-insert 'title-ed-ms "Ed1")
                 "<p>uno <title ref=\"#Ed1\" type=\"ed\">Ed1</title>| dos</p>")))

(ert-deftest oxytempel-selection-and-ask ()
  (should (string-match-p "\\`<p>uno lema<note xml:id=\"[a-z0-9]+\" ana=\"lemaL\">"
                          (oxytempel-tests-insert 'note-xml-id "lema" '("L")))))

(ert-deftest oxytempel-xpath-field ()
  ;; sin ${caret}: el cursor en el campo calculado, que conserva su valor
  (should (equal (oxytempel-tests-insert 'lb) "<p>uno <lb ed=\"#|A\"/> dos</p>")))

(ert-deftest oxytempel-xpath-visiting-a-file ()
  ;; un búfer con archivo manda --base-uri: el XPath debe seguir funcionando
  (with-temp-buffer
    (insert oxytempel-tests-doc)
    (setq buffer-file-name "/tmp/una carpeta/doc.xml")
    (unwind-protect
        (should (equal (oxytempel--xpath-batch '("base-uri(/)" "string(//witness[1]/@xml:id)"))
                       '(("base-uri(/)" . "file:///tmp/una%20carpeta/doc.xml")
                         ("string(//witness[1]/@xml:id)" . "A"))))
      (setq buffer-file-name nil))))

(ert-deftest oxytempel-xpath-fixed ()
  (let ((oxytempel-xpath-editable nil))
    (should (equal (oxytempel-tests-insert 'lb) "<p>uno <lb ed=\"#A\"/>| dos</p>"))))

(ert-deftest oxytempel-start-at-caret ()
  (should (string-match-p "<rdg wit=\"#C\">\n      |\n    </rdg>"
                          (oxytempel-tests-insert 'rdg-current-witness)))
  ;; sin la opción, Tempel empieza en el primer campo
  (let ((oxytempel-start-at-caret nil))
    (should (string-match-p "<rdg wit=\"#|C\">"
                            (oxytempel-tests-insert 'rdg-current-witness)))))

(ert-deftest oxytempel-previous-from-typed-caret ()
  ;; lo escrito en ${caret} no cierra la plantilla al volver: tempel-previous
  ;; sigue hasta el campo de antes (el del XPath), y la plantilla sigue activa
  (with-temp-buffer
    (insert oxytempel-tests-doc)
    (nxml-mode)
    (goto-char (point-min))
    (search-forward "@")
    (replace-match "" t t)
    (tempel-insert 'rdg-current-witness)
    (insert "x")
    (let ((this-command 'tempel-previous))
      (tempel-previous 1))
    (should tempel--active)
    (should (looking-at-p "C\">"))
    ;; hacia adelante, como en Tempel: al final de lo escrito en ${caret},
    ;; que termina la plantilla
    (let ((this-command 'tempel-next))
      (tempel-next 1))
    (should (looking-back "#C\">\n *x" (line-beginning-position 0)))
    (should-not tempel--active)))

(ert-deftest oxytempel-date ()
  (should (equal (oxytempel-tests-insert 'date-time)
                 (format "<p>uno <!--%s-->| dos</p>" (format-time-string "%Y-%m-%d")))))

(ert-deftest oxytempel-id-function ()
  (let ((oxytempel-id-function (lambda () "fijo")))
    (should (equal (oxytempel-tests-insert 'xml-id-auto)
                   "<p>uno xml:id=\"fijo|\" dos</p>"))))

(ert-deftest oxytempel-id-function-undefined ()
  ;; un símbolo sin definir: id aleatorio, sin error
  (let ((oxytempel-id-function 'oxytempel-tests-no-such-function)
        (oxytempel--id-warned t))
    (should (string-match-p "xml:id=\"[a-z][a-z0-9]\\{10\\}|\""
                            (oxytempel-tests-insert 'xml-id-auto)))))

(ert-deftest oxytempel-id-function-type ()
  ;; the type accepts a symbol that is not a function yet
  (should (widget-apply (widget-convert (get 'oxytempel-id-function 'custom-type))
                        :match 'oxytempel-tests-no-such-function)))

(defmacro oxytempel-tests-with-dir (var &rest body)
  "Run BODY with VAR bound to a new temporary folder, deleted after."
  (declare (indent 1))
  `(let ((,var (file-name-as-directory (make-temp-file "oxytempel-" t))))
     (unwind-protect (progn ,@body)
       (delete-directory ,var t))))

(defun oxytempel-tests-touch (file)
  "Make FILE, empty, with its folders."
  (make-directory (file-name-directory file) t)
  (write-region "" nil file nil 'silent))

(ert-deftest oxytempel-find-script-straight ()
  ;; como straight.el: build/ enlaza lisp/oxytempel.el del clon, y el .elc es propio
  (oxytempel-tests-with-dir dir
    (let ((clone (concat dir "repos/py-oxytempel/"))
          (build (concat dir "build/oxytempel/")))
      (oxytempel-tests-touch (concat clone "lisp/oxytempel.el"))
      (oxytempel-tests-touch (concat clone "oxytempel.py"))
      (make-directory build t)
      (make-symbolic-link (concat clone "lisp/oxytempel.el") (concat build "oxytempel.el"))
      (oxytempel-tests-touch (concat build "oxytempel.elc"))
      (should (equal (oxytempel--find-script (concat build "oxytempel.elc"))
                     (concat clone "oxytempel.py"))))))

(ert-deftest oxytempel-find-script-beside ()
  ;; as `oxytempel install' leaves them, and in the source itself
  (oxytempel-tests-with-dir dir
    (oxytempel-tests-touch (concat dir "oxytempel.el"))
    (oxytempel-tests-touch (concat dir "oxytempel.py"))
    (should (equal (oxytempel--find-script (concat dir "oxytempel.el"))
                   (concat dir "oxytempel.py"))))
  (oxytempel-tests-with-dir dir
    (oxytempel-tests-touch (concat dir "lisp/oxytempel.el"))
    (oxytempel-tests-touch (concat dir "oxytempel.py"))
    (should (equal (oxytempel--find-script (concat dir "lisp/oxytempel.el"))
                   (concat dir "oxytempel.py")))))

(ert-deftest oxytempel-find-script-none ()
  ;; sin oxytempel.py (el RPM en site-lisp): nil, y se usa la orden
  (oxytempel-tests-with-dir dir
    (oxytempel-tests-touch (concat dir "site-lisp/oxytempel.el"))
    (should-not (oxytempel--find-script (concat dir "site-lisp/oxytempel.el"))))
  (should-not (oxytempel--find-script nil)))

(ert-deftest oxytempel-random-id ()
  (dotimes (_ 20)
    (should (string-match-p "\\`[a-z][a-z0-9]\\{10\\}\\'" (oxytempel-random-id)))))

(ert-deftest oxytempel-date-format ()
  (should (equal (oxytempel-date-format "yyyy-MM-dd'T'HH:mm:ss") "%Y-%m-%dT%H:%M:%S"))
  (should (equal (oxytempel-date-format "d/M/yy, EEEE") "%-d/%-m/%y, %A"))
  (should (equal (oxytempel-date-format "'it''s' 100%") "it's 100%%")))

(ert-deftest oxytempel-type-p ()
  (with-temp-buffer
    (setq buffer-file-name "/tmp/a.XSLT")
    (should (oxytempel-type-p "xsl"))
    (should-not (oxytempel-type-p "xsd"))
    (setq buffer-file-name nil)
    (should-not (oxytempel-type-p "xsl"))))

(ert-deftest oxytempel-xsl-templates-only-in-xsl ()
  (with-temp-buffer
    (nxml-mode)
    (should-not (assq 'value-of (tempel--templates)))
    (setq buffer-file-name "/tmp/x.xsl")
    (should (assq 'value-of (tempel--templates)))
    (setq buffer-file-name nil)))

(ert-deftest oxytempel-vars ()
  (with-temp-buffer
    (setq buffer-file-name "/tmp/dir/doc.xml")
    (should (equal (oxytempel--var "cfn") "doc"))
    (should (equal (oxytempel--var "cfne") "doc.xml"))
    (should (equal (oxytempel--var "cfd") "/tmp/dir"))
    (should (equal (oxytempel--var "user") user-login-name))
    (should (equal (oxytempel--var "env(HOME)") (getenv "HOME")))
    (should (string-match-p "\\`[0-9a-f]\\{8\\}-[0-9a-f]\\{4\\}-4" (oxytempel--var "uuid")))
    (should (equal (oxytempel--var "unknown") ""))
    (setq buffer-file-name nil)))

(ert-deftest oxytempel-ask-choices ()
  (let ((oxytempel--answers nil))
    (cl-letf (((symbol-function 'completing-read)
               (lambda (&rest _) "Linux")))
      (should (equal (oxytempel--ask "OS" '(:type "combobox"
                                            :values (("win" . "Windows") ("lnx" . "Linux"))
                                            :id "os"))
                     "lnx")))
    ;; el mismo @id no vuelve a preguntar
    (should (equal (oxytempel--ask "OS" '(:id "os")) "lnx"))))

(ert-deftest oxytempel-keys ()
  (with-temp-buffer
    (nxml-mode)
    (should (eq (keymap-lookup nxml-mode-map "C-c C-y b") 'oxytempel-insert-abbr-ana))
    (should (eq (keymap-lookup nxml-mode-map "C-c C-y e") 'oxytempel-insert-ex))
    (should (eq (keymap-lookup nxml-mode-map "C-c C-y i") 'oxytempel-insert-xml-id-auto))
    ;; which-key lee el nombre de la plantilla en la asignación
    (should (equal (cadr (assq ?b (keymap-lookup nxml-mode-map "C-c C-y"))) "abbr @ana"))
    (should (string-prefix-p "Insert the template \"ex\" (Oxygen shortcut Ctrl+Alt+E)."
                             (documentation 'oxytempel-insert-ex)))))

(ert-deftest oxytempel-shortcut ()
  (should (equal (oxytempel--shortcut "ctrl alt shift I") "Ctrl+Alt+Shift+I"))
  (should (equal (oxytempel--shortcut "M1 b") "Ctrl+B"))
  (should (equal (oxytempel--shortcut "alt F12") "Alt+F12"))
  (should-error (oxytempel-insert-by-key "ctrl alt shift Z") :type 'user-error))

(ert-deftest oxytempel-menu ()
  (with-temp-buffer
    (nxml-mode)
    (should (keymap-lookup nxml-mode-map "<menu-bar> <oxytempel>"))
    (let ((items (oxytempel--menu-items)))
      ;; arriba, las que tienen tecla, con la tecla
      (should (equal (aref (car items) 0) "abbr @ana"))
      (should (equal (plist-get (append (seq-drop (car items) 2) nil) :keys) "C-c C-y b"))
      (should (assoc "All Templates" items))
      (should (keymapp (oxytempel--menu-filter nil)))))
  ;; text-mode solo tiene plantillas text/any: ni menú
  (with-temp-buffer
    (text-mode)
    (should-not (keymap-lookup text-mode-map "<menu-bar> <oxytempel>"))))

(ert-deftest oxytempel-prefix-change ()
  (with-temp-buffer
    (nxml-mode)
    (unwind-protect
        (progn
          (customize-set-variable 'oxytempel-key-prefix "C-c t")
          ;; at once, without opening the buffer again
          (should (eq (keymap-lookup nxml-mode-map "C-c t e") 'oxytempel-insert-ex))
          (should-not (keymap-lookup nxml-mode-map "C-c C-y e"))
          (customize-set-variable 'oxytempel-key-prefix nil)
          (should-not (keymap-lookup nxml-mode-map "C-c t e")))
      (customize-set-variable 'oxytempel-key-prefix "C-c C-y"))
    (should (eq (keymap-lookup nxml-mode-map "C-c C-y e") 'oxytempel-insert-ex))))

(ert-deftest oxytempel-list ()
  (with-temp-buffer
    (nxml-mode)
    (insert "x")
    (let ((origin (current-buffer)))
      (oxytempel-list-templates)
      (with-current-buffer (format "*Oxygen templates: %s*" (buffer-name origin))
        (should (eq major-mode 'oxytempel-list-mode))
        (let ((ex (cadr (assq 'ex tabulated-list-entries))))
          (should (equal (aref ex 0) "C-c C-y e"))
          (should (equal (aref ex 1) "Ctrl+Alt+E"))
          (should (equal (aref ex 2) "ex")))
        ;; RET inserta en el búfer de origen
        (goto-char (point-min))
        (while (not (eq (tabulated-list-get-id) 'pilcrow))
          (forward-line 1))
        (oxytempel-list-insert))
      (should (eq (current-buffer) origin))
      (should (equal (buffer-string) "x¶"))
      (kill-buffer (format "*Oxygen templates: %s*" (buffer-name origin))))))

(ert-deftest oxytempel-oxygen-settings ()
  (oxytempel-tests-with-dir dir
    (let ((process-environment (cons (concat "HOME=" dir) process-environment)))
      (dolist (v '("3.0" "29.0" "27.1"))
        (oxytempel-tests-touch (format "%s.com.oxygenxml/oxyOptionsSa%s.xml" dir v)))
      (should (equal (mapcar #'file-name-nondirectory (oxytempel--oxygen-settings))
                     '("oxyOptionsSa29.0.xml" "oxyOptionsSa27.1.xml" "oxyOptionsSa3.0.xml"))))))

(ert-deftest oxytempel-import-export ()
  (oxytempel-tests-with-dir dir
    (let ((oxytempel-templates-file (concat dir "oxygen.eld"))
          (back (concat dir "back.xml")))
      (write-region "a mano" nil oxytempel-templates-file nil 'silent)
      ;; the commands return their message (batch Emacs has no echo area)
      (should (string-match-p "56 templates written.*\nkeys under C-c C-y: b d e i p\nthe previous file is in oxygen.eld~"
                              (oxytempel-import oxytempel-tests-data)))
      ;; el anterior, con ~
      (should (equal (with-temp-buffer
                       (insert-file-contents (concat oxytempel-templates-file "~"))
                       (buffer-string))
                     "a mano"))
      (should (file-exists-p oxytempel-templates-file))
      (should (string-match-p "56 templates written to .*; in Oxygen" (oxytempel-export back)))
      (should (with-temp-buffer (insert-file-contents back)
                                (search-forward "<serialized" nil t)))
      (should-error (oxytempel-import (concat dir "none.xml")) :type 'user-error))))

(ert-deftest oxytempel-key-inserts ()
  (with-temp-buffer
    (nxml-mode)
    (insert "x")
    (oxytempel-insert-by-key "ctrl alt shift P")
    (should (equal (buffer-string) "x¶"))))

(ert-deftest oxytempel-other-templates-untouched ()
  ;; una plantilla escrita a mano no pasa por oxytempel
  (with-temp-buffer
    (nxml-mode)
    (let ((oxytempel--base "MAL"))
      (tempel-insert '("a" n "b"))
      (should (equal (buffer-string) "a\nb")))))

(ert-deftest oxytempel-mode-off ()
  (with-temp-buffer
    (nxml-mode)
    (should (keymap-lookup nxml-mode-map "C-c C-y e"))
    (oxytempel-mode -1)
    (unwind-protect
        (progn
          (should-not (member oxytempel-templates-file (ensure-list tempel-path)))
          (should-not (memq #'oxytempel--element tempel-user-elements))
          ;; las teclas y el menú se van con el modo
          (should-not (keymap-lookup nxml-mode-map "C-c C-y e"))
          (should-not (keymap-lookup nxml-mode-map "<menu-bar> <oxytempel>")))
      (oxytempel-mode 1))
    ;; and they come back, in the buffer already open too
    (should (eq (keymap-lookup nxml-mode-map "C-c C-y e") 'oxytempel-insert-ex))))

;;; oxytempel-tests.el ends here


;;;; Referencias a ids

(defconst oxytempel-tests-ids-doc
  (concat "<TEI><text><body>\n<p><foreign xml:lang=\"lat\" xml:id=\"uvk_ycv_51c\">\n"
          "  patriarcharum\n</foreign> y <seg id='s2'>otro <hi>segmento</hi></seg>"
          " <seg xml:id=\"uvk_ycv_51c\">repetido</seg></p>\n"
          "<p><gloss xml:lang=\"spa\" corresp=\"#@\"/></p></body></text></TEI>")
  "A document with ids; @ marks point.")

(defmacro oxytempel-tests-with-ids (&rest body)
  "Run BODY in a buffer with `oxytempel-tests-ids-doc', point at @."
  `(with-temp-buffer
     (insert oxytempel-tests-ids-doc)
     (nxml-mode)
     (goto-char (point-min))
     (search-forward "@")
     (delete-char -1)
     ,@body))

(ert-deftest oxytempel-ids-of-document ()
  "The ids, in order, once each, with their element and their text."
  (oxytempel-tests-with-ids
   (should (equal (oxytempel-document-ids)
                  '(("uvk_ycv_51c" "foreign" . "patriarcharum") ("s2" "seg" . "otro segmento"))))))

(ert-deftest oxytempel-id-reference-after-hash ()
  "After #, only the id goes in; elsewhere, # and the id."
  (oxytempel-tests-with-ids
   (cl-letf (((symbol-function 'completing-read) (lambda (&rest _) "uvk_ycv_51c")))
     (oxytempel-insert-id-reference)
     (should (looking-back "corresp=\"#uvk_ycv_51c" (line-beginning-position)))
     (insert " ")
     (oxytempel-insert-id-reference)
     (should (looking-back "#uvk_ycv_51c #uvk_ycv_51c" (line-beginning-position))))))

(ert-deftest oxytempel-id-completion-at-point ()
  "After # in an attribute value, the ids complete; elsewhere, nothing."
  (oxytempel-tests-with-ids
   (should (memq #'oxytempel-id-completion-at-point completion-at-point-functions))
   (insert "uvk")
   (let ((capf (oxytempel-id-completion-at-point)))
     (should capf)
     (should (equal (buffer-substring (nth 0 capf) (nth 1 capf)) "uvk"))
     (should (equal (all-completions "uvk" (nth 2 capf)) '("uvk_ycv_51c")))
     (should (equal (funcall (plist-get (nthcdr 3 capf) :annotation-function) "s2")
                    "  <seg> otro segmento")))
   ;; en el texto, fuera de un atributo, no
   (goto-char (point-min))
   (search-forward "patriarch")
   (should-not (oxytempel-id-completion-at-point))))

(ert-deftest oxytempel-id-key ()
  "The key is there in XML buffers, even without templates."
  (with-temp-buffer
    (nxml-mode)
    (let ((b (keymap-lookup (current-local-map) "C-c C-y #")))
      ;; (NAME . COMMAND), o solo la orden
      (should (eq (if (consp b) (cdr b) b) #'oxytempel-insert-id-reference)))))

(ert-deftest oxytempel-id-witnesses ()
  "In @wit, only the witnesses, and several at once."
  (with-temp-buffer
    (insert oxytempel-tests-doc)
    (nxml-mode)
    (goto-char (point-min))
    (search-forward "<p>")
    (insert "<seg xml:id=\"s1\">x</seg><rdg wit=\"\"/>")
    (backward-char 3)
    (should (equal (oxytempel--attribute-at-point) "wit"))
    (should (equal (mapcar #'car (oxytempel--ids-here)) '("A" "B" "C")))
    (cl-letf (((symbol-function 'completing-read-multiple) (lambda (&rest _) '("A" "C"))))
      (oxytempel-insert-id-reference))
    (should (looking-back "wit=\"#A #C" (line-beginning-position)))
    ;; la completación, también solo con los testigos
    (insert " #")
    (should (equal (all-completions "" (nth 2 (oxytempel-id-completion-at-point)))
                   '("A" "B" "C")))
    ;; en otro atributo, todos
    (goto-char (point-min))
    (search-forward "xml:id=\"s")
    (should (member "s1" (mapcar #'car (oxytempel--ids-here))))))

(ert-deftest oxytempel-ids-cache ()
  "The ids are read again when the buffer changes, not while typing at the same place."
  (oxytempel-tests-with-ids
   (let ((ids (oxytempel--cached-ids)))
     ;; sin cambios, la misma lista
     (should (eq (oxytempel--cached-ids) ids))
     ;; un id nuevo en otra parte aparece
     (save-excursion
       (goto-char (point-min))
       (search-forward "<body>")
       (insert "<seg xml:id=\"nuevo\"/>"))
     (should (assoc "nuevo" (oxytempel--cached-ids)))
     ;; escribiendo en el mismo lugar de la completación, no se lee otra vez
     (let ((place (point))
           (before (oxytempel--cached-ids (point))))
       (insert "uv")
       (should (eq (oxytempel--cached-ids place) before))))))
