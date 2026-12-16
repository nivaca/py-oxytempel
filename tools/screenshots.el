;;; screenshots.el --- las capturas del tutorial  -*- lexical-binding: t; -*-

;; SPDX-License-Identifier: GPL-3.0-or-later
;; Copyright (C) 2026 Nicolas Vaughan <nicolasvaughan@proton.me>
;; This file is part of py-oxytempel. See the LICENSE file for details.

;;; Commentary:

;; Lo carga tools/screenshots.py en un Emacs limpio (-Q), en una pantalla
;; virtual (Xvfb) y con un HOME temporal.  Configura Emacs como lo hace el
;; tutorial (Tempel, oxytempel, Vertico, Corfu, which-key) y recorre los
;; pasos de `shots-steps': teclas que se mandan como si alguien las
;; escribiera, y capturas de la pantalla entera.  El marco queda lejos de
;; la esquina, sobre negro, y screenshots.py lo recorta quitando el negro.
;;
;; Variables de entorno: SHOTS_RAW (la carpeta de las capturas sin
;; recortar), SHOTS_DONE (el archivo que se escribe al terminar, con
;; "ok" o con el error) y SHOTS_LANG (en o es: el ejemplo y lo que se
;; escribe en él).

;;; Code:

(require 'subr-x)

(defvar shots-raw (getenv "SHOTS_RAW"))
(defvar shots-done (getenv "SHOTS_DONE"))
(defvar shots-lang (or (getenv "SHOTS_LANG") "en"))

;; Lo que cambia con la lengua del tutorial: el archivo de ejemplo, lo que
;; se escribe y lo que se selecciona
(defconst shots-texts
  '(("en" (sample . "sample.xml") (templates . "code") (draft . "First draft.")
     (name . "Boethius") (ref . "boethius") (div-type . "section")
     (div-text . "Text of the section.") (note . "On the poem."))
    ("es" (sample . "ejemplo.xml") (templates . "plan") (draft . "Primer borrador.")
     (name . "Boecio") (ref . "boecio") (div-type . "parte")
     (div-text . "Texto de la parte.") (note . "Sobre el poema."))))

(defun shots-t (key)
  "The text KEY in the language of the tutorial."
  (or (alist-get key (cdr (assoc shots-lang shots-texts)))
      (error "No text %s for %s" key shots-lang)))

;; ------------------------------------------------------------------
;; El aspecto: lo de siempre, sin barra de herramientas ni parpadeo

(setq inhibit-startup-screen t
      ring-bell-function #'ignore
      use-short-answers t
      ;; nada de “You can run the command ... with M-x ...”, que tapa los mensajes
      suggest-key-bindings nil
      extended-command-suggest-shorter nil
      ;; The frame starts away from the corner, on a black screen, so that
      ;; screenshots.py can trim it.
      default-frame-alist '((left . 24) (top . 24) (width . 100) (height . 30)
                            (tool-bar-lines . 0) (vertical-scroll-bars . nil)))
(blink-cursor-mode -1)
(tool-bar-mode -1)
(scroll-bar-mode -1)
;; Long lines wrap at words, without arrows in the fringe; not in tables
(add-hook 'nxml-mode-hook #'visual-line-mode)
(add-hook 'lisp-data-mode-hook #'visual-line-mode)
(load-theme 'modus-operandi t)
(set-face-attribute 'default nil :family "DejaVu Sans Mono" :height 110)

;; ------------------------------------------------------------------
;; La configuración del tutorial

(require 'tempel)
(keymap-global-set "M-+" #'tempel-complete)
(keymap-global-set "M-*" #'tempel-insert)
(keymap-set tempel-map "TAB" #'tempel-next)
(keymap-set tempel-map "<tab>" #'tempel-next)
(keymap-set tempel-map "S-TAB" #'tempel-previous)
(keymap-set tempel-map "<backtab>" #'tempel-previous)
(setq tempel-path (expand-file-name "tempel.eld" user-emacs-directory))

(require 'oxytempel)
(oxytempel-mode 1)

;; Completion in the minibuffer and in the buffer, as in the pictures
(require 'vertico)
(vertico-mode 1)
(require 'corfu)
(global-corfu-mode 1)
(which-key-mode 1)
(setq which-key-idle-delay 0.4)

;; ------------------------------------------------------------------
;; Los pasos

(defun shots-sample ()
  "Select the window of the sample document, and make its buffer current."
  (select-window (get-buffer-window (shots-t 'sample)))
  (set-buffer (shots-t 'sample)))

(defun shots-region (from to)
  "Select from the start of FROM to the end of TO, in the sample document."
  (shots-sample)
  (goto-char (point-min))
  (search-forward from)
  (let ((start (match-beginning 0)))
    ;; TO se busca desde el comienzo de FROM: pueden ser la misma palabra
    (goto-char start)
    (search-forward to)
    (set-mark start)
    (activate-mark)))

(defun shots-new-line-after (text)
  "Open an indented line after the line that has TEXT, in the sample document."
  (shots-sample)
  (goto-char (point-min))
  (search-forward text)
  (end-of-line)
  (newline-and-indent))

(defvar shots-steps
  `(;; El documento de ejemplo, recién abierto
    (:eval (progn (find-file ,(concat "~/" (shots-t 'sample)))
                  (delete-other-windows)
                  (goto-char (point-min))
                  (message nil)))
    (:wait 1.0)
    (:shot "01-sample")
    ;; Importar las plantillas desde Emacs
    (:keys "M-x") (:type "oxytempel-import") (:keys "RET") (:wait 0.6)
    (:type ,(shots-t 'templates)) (:wait 0.6)
    (:shot "02-import-prompt")
    (:keys "RET") (:wait 2.5)
    (:shot "03-imported")
    ;; El archivo que resultó
    (:keys "M-x") (:type "oxytempel-open-templates-file") (:keys "RET") (:wait 0.8)
    (:eval (progn (goto-char (point-min)) (search-forward "(app ") (beginning-of-line)
                  (recenter 0) (message nil)))
    (:wait 0.4)
    (:shot "04-templates-file")
    (:eval (progn (switch-to-buffer ,(shots-t 'sample)) (delete-other-windows)))
    ;; La lista de las plantillas
    (:keys "M-x") (:type "oxytempel-list-templates") (:keys "RET") (:wait 0.8)
    (:eval (message nil))
    (:shot "05-list")
    (:keys "q")
    (:eval (progn (delete-other-windows) (message nil)))
    ;; Completar un nombre: change, en revisionDesc
    (:eval (shots-new-line-after "<revisionDesc>"))
    (:keys "M-+") (:wait 0.8)
    (:shot "06-complete")
    (:type "ch") (:wait 0.6)
    (:shot "07-complete-ch")
    (:keys "RET") (:wait 0.6)
    (:type ,(shots-t 'draft)) (:wait 0.4)
    (:shot "08-change")
    ;; Envolver una selección con una tecla: persName
    (:eval (shots-region ,(shots-t 'name) ,(shots-t 'name)))
    (:wait 0.4)
    (:shot "09-select")
    (:keys "C-c C-y p") (:wait 0.6)
    (:shot "10-persname")
    (:type ,(shots-t 'ref))
    ;; Una pregunta: foreign
    (:eval (shots-region "Carmina" "modos"))
    ;; nXML avisa un momento del atributo sin cerrar: se espera a que se vaya el aviso
    (:keys "C-c C-y f") (:wait 2.5)
    (:shot "11-ask")
    (:keys "RET") (:wait 0.6)
    (:shot "12-foreign")
    ;; XPath: app
    (:eval (shots-region "venerable" "venerable"))
    (:keys "C-c C-y a") (:wait 3.0)
    (:shot "13-app")
    (:type "B") (:keys "<backtab>") (:wait 0.5)
    (:shot "14-app-back")
    (:eval (tempel-done))
    ;; Referencias a ids: una nota sobre el párrafo, y otro testigo en la lectura
    (:eval (progn (shots-new-line-after "</foreign>.</p>")
                  (insert "<note corresp=\"#")
                  (message nil)))
    (:keys "C-c C-y #") (:wait 0.8)
    (:shot "15-ids")
    (:type "p1") (:keys "RET") (:wait 0.4)
    (:eval (insert "\">"))
    (:type ,(shots-t 'note))
    (:eval (progn (insert "</note>") (message nil)))
    (:eval (progn (shots-sample) (goto-char (point-min))
                  (search-forward "wit=\"#B") (insert " ") (message nil)))
    (:keys "C-c C-y #") (:wait 0.8)
    (:shot "16-ids-wit")
    (:type "C") (:keys "RET") (:wait 0.5)
    (:eval (message nil))
    (:shot "17-ids-done")
    ;; Una plantilla propia, con campos: div
    (:eval (progn (shots-new-line-after "</foreign>.</p>") (message nil)))
    (:keys "M-*") (:wait 0.8)
    (:shot "18-insert")
    (:type "div") (:keys "RET") (:wait 0.6)
    (:shot "19-div")
    (:type ,(shots-t 'div-type)) (:keys "<tab>") (:wait 0.5)
    (:shot "20-div-next")
    (:keys "<tab>") (:wait 0.4)
    (:type ,(shots-t 'div-text)) (:wait 0.4)
    (:shot "21-div-done")
    ;; Las teclas: which-key, y la ayuda de una
    ;; Real key presses, from X: which-key does not see the second key of a
    ;; prefix that comes through `unread-command-events'
    (:xkeys "ctrl+c" "ctrl+y") (:wait 2.0)
    (:shot "22-which-key")
    (:keys "C-g") (:wait 0.4)
    (:keys "C-h k C-c C-y p") (:wait 0.8)
    (:eval (message nil))
    (:shot "23-help")
    (:eval (progn (delete-other-windows) (message nil)))
    ;; El menú Oxygen, abierto desde fuera: mientras está abierto, Emacs no corre sus timers
    (:menu "24-menu" 5))
  "What is done, in order.  Each step is one of:
\(:keys KEYS) keys, as `kbd' reads them; (:type TEXT) text typed;
\(:eval FORM); (:wait SECONDS); (:shot NAME) a screenshot;
\(:xkeys KEY...) real key presses, sent by xdotool (its key names);
\(:menu NAME RIGHTS) opens the menu bar, goes RIGHTS menus to the right
and takes a screenshot, from outside Emacs.")

(defun shots-push (events)
  "Add EVENTS to the input, as if they were typed."
  (setq unread-command-events (append unread-command-events events)))

(defun shots-capture (name)
  "Take a screenshot of the whole screen, as NAME.png in `shots-raw'."
  (redisplay t)
  (let ((file (expand-file-name (concat name ".png") shots-raw)))
    (unless (zerop (call-process "import" nil nil nil "-window" "root" file))
      (error "import failed for %s" name))))

(defun shots-menu (name rights)
  "Open the menu bar, move RIGHTS menus right and take NAME, from a shell."
  (let ((file (expand-file-name (concat name ".png") shots-raw))
        (keys (string-join (make-list rights "Right") " ")))
    ;; El menú de GTK detiene el bucle de Emacs: lo hace un proceso aparte
    (start-process "shots-menu" nil "sh" "-c"
                   (format "sleep 1.2; xdotool key %s; sleep 1.2; import -window root %s; xdotool key Escape"
                           keys (shell-quote-argument file)))
    (shots-push (listify-key-sequence (kbd "<f10>")))
    5.0))

(defun shots-xkeys (keys)
  "Press KEYS through X, with xdotool, from a process of its own."
  ;; Sin gestor de ventanas, el teclado va a la ventana bajo el puntero
  (apply #'start-process "shots-xkeys" nil "xdotool" "mousemove" "600" "400"
         (mapcan (lambda (k) (list "key" k "sleep" "0.3")) keys))
  0.5)

(defun shots-do (step)
  "Do STEP; return how long to wait before the next one."
  (pcase step
    (`(:keys ,keys) (shots-push (listify-key-sequence (kbd keys))) 0.3)
    (`(:type ,text) (shots-push (listify-key-sequence text)) 0.3)
    (`(:eval ,form) (eval form t) 0.3)
    (`(:wait ,seconds) seconds)
    (`(:shot ,name) (shots-capture name) 0.3)
    (`(:xkeys . ,keys) (shots-xkeys keys))
    (`(:menu ,name ,rights) (shots-menu name rights))
    (_ (error "Unknown step %S" step))))

(defun shots-finish (status)
  "Write STATUS to `shots-done' and leave Emacs."
  (with-temp-file shots-done (insert status))
  (kill-emacs (if (equal status "ok") 0 1)))

(defun shots-next ()
  "Do the next step, and call itself again after it."
  (let ((step (pop shots-steps)))
    (condition-case err
        (if step
            (run-with-timer (shots-do step) nil #'shots-next)
          (shots-finish "ok"))
      (error (shots-finish (format "error in %S: %s" step (error-message-string err)))))))

;; pgtk, en X, abre una ventana “Warning” (que no es Wayland): se oculta, para que
;; la pantalla quede negra alrededor del marco
(defun shots-start ()
  "Hide pgtk's warning window, and start the steps."
  (call-process "xdotool" nil nil nil "search" "--name" "^Warning$" "windowunmap")
  (shots-next))

;; Se empieza cuando el marco ya está dibujado
(add-hook 'emacs-startup-hook (lambda () (run-with-timer 1.5 nil #'shots-start)))

;;; screenshots.el ends here
