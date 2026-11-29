;;; oxytempel-tests.el --- Pruebas de oxytempel.el -*- lexical-binding: t; -*-

;; SPDX-License-Identifier: GPL-3.0-or-later
;; Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
;; This file is part of py-oxytempel.  See the LICENSE file for details.

;;; Commentary:

;; Las corre tests/test_emacs.py:
;;   emacs -Q --batch -L TEMPEL -L COMPAT -L lisp -l tests/oxytempel-tests.el \
;;         -f ert-run-tests-batch-and-exit
;; OXYTEMPEL_ELD es el oxygen.eld que acaba de escribir «oxytempel import».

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
    (should (eq (keymap-lookup nxml-mode-map "C-c C-y i") 'oxytempel-insert-xml-id-auto))))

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
  (oxytempel-mode -1)
  (unwind-protect
      (progn
        (should-not (member oxytempel-templates-file (ensure-list tempel-path)))
        (should-not (memq #'oxytempel--element tempel-user-elements)))
    (oxytempel-mode 1)))

;;; oxytempel-tests.el ends here
