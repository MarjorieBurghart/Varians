# -*- coding: utf-8 -*-
"""Fenêtre LaTeX : retoucher le LaTeX d'un scénario ``pdf`` et le composer.

Le ``.tex`` d'une édition imprimée est à côté de son PDF. Cette fenêtre le
montre à gauche, avec le PDF à droite ; « Composer le PDF » (Ctrl+Entrée)
enregistre et recompose (requête ``op: latex`` de ``xslt_engines.typeset``)
sans repasser par l'édition XML. Une erreur de LaTeX est dite en bas, et sa
ligne est montrée. Un LaTeX modifié n'est jamais perdu : voir
``xslt_engines._keep_modified_latex`` et ``LatexWindowsMixin.latex_choice``.

Le PDF est lu en mémoire : le fichier n'est pas verrouillé (sous Windows, un
lecteur qui l'ouvre empêche de le recomposer). Sans le module QtPdf, le PDF
s'ouvre dans le lecteur de l'ordinateur.

Les textes sont ici en français (``WORDS``), lus par ``tr(clé, default=…)`` :
il suffit d'ajouter les clés ``latex.editor.…`` aux catalogues.
"""
from __future__ import annotations

import re
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QEvent, QIODevice, QRegularExpression, Qt, QTimer, QUrl
from PySide6.QtGui import (QAction, QColor, QDesktopServices, QFont, QKeySequence, QSyntaxHighlighter, QTextCharFormat,
                           QTextCursor)
from PySide6.QtWidgets import (QLabel, QLineEdit, QMainWindow, QMessageBox, QPlainTextEdit, QPushButton, QSplitter,
                               QToolBar, QVBoxLayout, QWidget)

import latex_install
import latex_install_ui
import latex_pdf
from app_context import tr as _t
from code_editor import (HIGHLIGHT_LIMIT, CodeEditor, TextDocument, find_in_plain_editor, replace_all_in_plain_editor,
                         replace_in_plain_editor)
from save_io import atomic_write_text_with_backup
from transform_runner import TransformRunner
from xml_assembly import path_key
from xslt_scenarios import resolve_path

try:
    from PySide6.QtPdf import QPdfDocument
    from PySide6.QtPdfWidgets import QPdfView
except ImportError:
    QPdfDocument = QPdfView = None

KEY = "latex.editor."
WORDS = {
    "title": "LaTeX : {name}",
    "menu": "Modifier le LaTeX",
    "open": "Modifier le LaTeX",
    "save": "Enregistrer",
    "compose": "Composer le PDF",
    "compose.tip": "Enregistre le LaTeX et refait le PDF, sans repasser par l’édition XML ({keys})",
    "stop": "Arrêter",
    "folder": "Ouvrir le dossier",
    "pdf": "Ouvrir le PDF",
    "find": "Rechercher",
    "replace": "Remplacer par",
    "replace.one": "Remplacer",
    "replace.all": "Tout remplacer",
    "replaced": "{count} remplacement(s)",
    "found": "{number} sur {total}",
    "not_found": "Introuvable",
    "no_pdf": "Pas encore de PDF : « Composer le PDF » le fait.",
    "composing": "Composition du PDF…",
    "composed": "PDF composé en {seconds} s.",
    "stopped": "Composition arrêtée.",
    "saved": "Enregistré : {path}",
    "unreadable": "Ce fichier n’est pas lisible en UTF-8 : {detail}",
    "save_failed": "Enregistrement impossible : {detail}",
    "unsaved": "Enregistrer les modifications du LaTeX « {name} » ?",
    "changed": "« {name} » a été modifié hors de cette fenêtre, qui contient aussi des modifications non enregistrées. "
               "Relire le fichier, et perdre celles de la fenêtre ?",
    "overwrite": "« {name} » a été modifié hors de cette fenêtre. Le remplacer par le texte de la fenêtre ?",
    "choice": "Le LaTeX de « {name} » a été modifié depuis que Varians l’a écrit :\n{path}",
    "choice.detail": "« Composer le LaTeX modifié » garde vos retouches, mais ne tient pas compte de ce qui a changé "
                     "depuis dans l’édition ou dans les réglages.\n\n« Repartir de l’édition » refait le LaTeX ; "
                     "le vôtre est gardé à côté, sous un autre nom.",
    "choice.keep": "Composer le LaTeX modifié",
    "choice.again": "Repartir de l’édition",
}
_LINE = re.compile(r"^l\.(\d+) ", re.M)


def word(key, **values):
    """Un texte de la fenêtre, traduit s'il l'est."""
    return _t(KEY + key, default=WORDS[key], **values)


def scenario_latex(scenario, project):
    """Le ``.tex`` d'un scénario ``pdf``, ou None pour un autre scénario."""
    output = resolve_path(project, scenario.output) if scenario.package == "pdf" else None
    return output.with_suffix(".tex") if output is not None else None


class LatexHighlighter(QSyntaxHighlighter):
    """Commandes, accolades et commentaires."""
    _TOKEN = re.compile(r"(?P<command>\\(?:[A-Za-z@]+\*?|.))|(?P<brace>[{}\[\]])|(?P<comment>%.*)")

    def __init__(self, document):
        super().__init__(document)
        self._formats = {}
        for name, color in (("command", "#1f5fa8"), ("brace", "#9a5b00"), ("comment", "#6b7280")):
            self._formats[name] = QTextCharFormat()
            self._formats[name].setForeground(QColor(color))
        self._formats["comment"].setFontItalic(True)

    def highlightBlock(self, text):
        for match in self._TOKEN.finditer(text[:HIGHLIGHT_LIMIT]):
            self.setFormat(match.start(), match.end() - match.start(), self._formats[match.lastgroup])


class LatexEditor(CodeEditor):
    """L'éditeur de Varians (numéros de ligne, recherche), sans ce qui est
    propre au XML : repliage, complétion, paires de balises."""

    def _fold_regions(self):
        self._fold_headers = frozenset()
        return ()

    def _update_fold_headers(self, *_change):
        self._fold_headers = frozenset()

    def show_closing_tag_completion(self, *_args, **_kwargs):
        pass

    def _pair_document_contents_changed(self, *_change):
        pass


class LatexWindow(QMainWindow):
    """Le LaTeX *path* et son PDF. *busy* : fonction, une transformation de
    la fenêtre principale est-elle en cours ?"""

    def __init__(self, path, parent=None, busy=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.path, self.pdf = Path(path), Path(path).with_suffix(".pdf")
        self._busy = busy or (lambda: False)
        self._disk = b""
        self.runner = TransformRunner(None, self)
        self.runner.finished.connect(self._composed)
        self.editor = LatexEditor(self)
        document = TextDocument(self.editor)
        self.editor.set_text_document(document)
        self.editor.set_visual_wrap(True)
        self.highlighter = LatexHighlighter(document)
        document.modificationChanged.connect(self._update_title)

        self.message = QLabel(self)
        self.message.setWordWrap(True)
        self.message.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.message.setContentsMargins(8, 4, 8, 4)
        self.log = QPlainTextEdit(self)
        self.log.setReadOnly(True)
        font = QFont("Consolas", 9)
        font.setStyleHint(QFont.StyleHint.Monospace)
        self.log.setFont(font)
        self.log.setMaximumHeight(150)
        self.log.hide()

        self._buffer = None
        self.view = self.document = None
        splitter = QSplitter(Qt.Orientation.Horizontal, self)
        splitter.addWidget(self.editor)
        if QPdfView is not None:
            self.document = QPdfDocument(self)
            self.view = QPdfView(self)
            self.view.setPageMode(QPdfView.PageMode.MultiPage)
            self.view.setZoomMode(QPdfView.ZoomMode.FitToWidth)
            self.view.setDocument(self.document)
            splitter.addWidget(self.view)
            splitter.setSizes([600, 600])
        center = QWidget(self)
        layout = QVBoxLayout(center)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(splitter, 1)
        layout.addWidget(self.message)
        layout.addWidget(self.log)
        self.setCentralWidget(center)
        self._build_toolbars()
        self.resize(1250, 850)
        self.load_pdf()

    # --- Construction ---------------------------------------------------------------

    def _build_toolbars(self):
        def action(bar, key, slot, shortcut=None):
            made = QAction(word(key), self)
            made.triggered.connect(slot)
            if shortcut:
                made.setShortcut(shortcut)
            bar.addAction(made)
            return made

        bar = QToolBar(self)
        bar.setMovable(False)
        self.addToolBar(bar)
        self.compose_action = action(bar, "compose", self.compose_or_stop, QKeySequence("Ctrl+Return"))
        keys = self.compose_action.shortcut().toString(QKeySequence.SequenceFormat.NativeText)
        self.compose_action.setToolTip(word("compose.tip", keys=keys))
        self.save_action = action(bar, "save", self.save, QKeySequence(QKeySequence.StandardKey.Save))
        bar.addSeparator()
        self.pdf_action = action(bar, "pdf", lambda: self._open(self.pdf))
        action(bar, "folder", lambda: self._open(self.path.parent))

        self.addToolBarBreak()
        bar = QToolBar(self)
        bar.setMovable(False)
        self.addToolBar(bar)
        self.find_box, self.replace_box = QLineEdit(self), QLineEdit(self)
        for box, key in ((self.find_box, "find"), (self.replace_box, "replace")):
            box.setPlaceholderText(word(key))
            box.setClearButtonEnabled(True)
            box.setMaximumWidth(260)
        self.find_box.returnPressed.connect(self.find_next)
        self.replace_box.returnPressed.connect(self.replace_next)
        previous, following = QPushButton("◀", self), QPushButton("▶", self)
        previous.clicked.connect(lambda: self.find_next(backwards=True))
        following.clicked.connect(lambda: self.find_next())
        self.replace_button = QPushButton(word("replace.one"), self)
        self.replace_button.clicked.connect(self.replace_next)
        self.replace_all_button = QPushButton(word("replace.all"), self)
        self.replace_all_button.clicked.connect(self.replace_all)
        self.find_status = QLabel(self)
        for widget in (self.find_box, previous, following, self.replace_box, self.replace_button,
                       self.replace_all_button, self.find_status):
            bar.addWidget(widget)
        focus = QAction(self)
        focus.setShortcut(QKeySequence(QKeySequence.StandardKey.Find))
        focus.triggered.connect(lambda: (self.find_box.setFocus(), self.find_box.selectAll()))
        self.addAction(focus)

    def _update_title(self, *_args):
        self.setWindowTitle(word("title", name=self.path.name) + "[*]")
        self.setWindowModified(self.modified())

    @staticmethod
    def _open(path):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    # --- Fichier --------------------------------------------------------------------

    def modified(self):
        return self.editor.document().isModified()

    def load(self):
        """Lit le ``.tex`` ; False, avec un message, s'il est illisible."""
        try:
            data = self.path.read_bytes()
            text = data.decode("utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            QMessageBox.warning(self, self.path.name, word("unreadable", detail=exc))
            return False
        self._disk = data
        place, scroll = self.editor.textCursor().position(), self.editor.verticalScrollBar().value()
        self.editor.setPlainText(text.replace("\r\n", "\n"))
        self.editor.document().setModified(False)
        cursor = self.editor.textCursor()
        cursor.setPosition(min(place, self.editor.document().characterCount() - 1))
        self.editor.setTextCursor(cursor)
        self.editor.verticalScrollBar().setValue(scroll)
        self._update_title()
        return True

    def _changed_on_disk(self):
        try:
            data = self.path.read_bytes()
        except OSError:
            return False                                    # effacé : la fenêtre a encore le texte
        return data != self._disk

    def refresh(self):
        """Relit le ``.tex`` (modifié par un autre logiciel, ou refait par
        Varians) et le PDF ; demande s'il y a des modifications à perdre."""
        if self._changed_on_disk():
            yes = QMessageBox.StandardButton.Yes
            if not self.modified() or QMessageBox.question(self, self.path.name, word(
                    "changed", name=self.path.name)) == yes:
                self.load()
            else:
                self._disk = self.path.read_bytes()         # ne plus le demander
        self.load_pdf()

    def save(self):
        """Enregistre ; True si le fichier contient le texte de la fenêtre."""
        if self._changed_on_disk() and QMessageBox.question(self, self.path.name, word(
                "overwrite", name=self.path.name)) != QMessageBox.StandardButton.Yes:
            return False
        try:
            atomic_write_text_with_backup(self.path, self.editor.toPlainText())
            self._disk = self.path.read_bytes()
        except OSError as exc:
            QMessageBox.critical(self, self.path.name, word("save_failed", detail=exc.strerror or exc))
            return False
        self.editor.document().setModified(False)
        self.statusBar().showMessage(word("saved", path=self.path), 5000)
        return True

    def maybe_save(self):
        """Avant de fermer ou de refaire le LaTeX : True si l'on peut continuer."""
        if not self.modified():
            return True
        button = QMessageBox.StandardButton
        answer = QMessageBox.question(self, _t("file.unsaved.title"), word("unsaved", name=self.path.name),
                                      button.Save | button.Discard | button.Cancel, button.Save)
        if answer == button.Save:
            return self.save()
        return answer == button.Discard

    def closeEvent(self, event):
        if not self.maybe_save():
            event.ignore()
            return
        self.editor.document().setModified(False)
        self.runner.cancel()
        event.accept()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.ActivationChange and self.isActiveWindow() and not self.runner.running():
            QTimer.singleShot(0, self, self._refresh_if_changed)

    def _refresh_if_changed(self):
        if self._changed_on_disk() and self.isActiveWindow():
            self.refresh()

    # --- PDF ------------------------------------------------------------------------

    def load_pdf(self):
        """Montre le PDF du disque, à la même place qu'avant."""
        exists = self.pdf.is_file()
        self.pdf_action.setEnabled(exists)
        if self.document is None:
            return
        if not exists:
            self.document.close()
            self._say(word("no_pdf"))
            return
        try:
            data = self.pdf.read_bytes()
        except OSError:
            return
        bar = self.view.verticalScrollBar()
        place = bar.value()
        buffer = QBuffer(self)
        buffer.setData(QByteArray(data))
        buffer.open(QIODevice.OpenModeFlag.ReadOnly)
        self.document.load(buffer)
        old, self._buffer = self._buffer, buffer            # lu tant que le PDF est montré
        if old is not None:
            old.deleteLater()
        QTimer.singleShot(0, self, lambda: bar.setValue(place))

    def _say(self, text, error=False):
        self.message.setText(text)
        self.message.setStyleSheet("background:#fdecea; color:#7a1c12;" if error else "")

    def compose_or_stop(self):
        """« Composer le PDF », ou « Arrêter » pendant la composition."""
        if self.runner.running():
            self.runner.cancel()
        else:
            self.compose()

    def compose(self):
        """Enregistre et compose. True si la composition a commencé."""
        if self.runner.running():
            return False
        if self._busy():
            self._say(_t("transform.busy"), error=True)
            return False
        if self.modified() and not self.save():
            return False
        self.log.hide()
        self._say(word("composing"))
        self.compose_action.setText(word("stop"))
        self.runner.start({"op": "latex", "output": str(self.pdf), "protected": [str(self.path)]})
        return True

    def _composed(self, result):
        self.compose_action.setText(word("compose"))
        if result.error_code == "cancelled":
            self._say(word("stopped"))
            return
        if not result.ok:
            self._failed(result)
            return
        notes = [_t(f"transform.journal.{code}", detail=detail) for code, detail in result.journal
                 if code in ("latex_unstable", "glyph_missing", "font_missing")]
        self._say("\n".join([word("composed", seconds=f"{result.seconds:.0f}"), *notes]))
        self.load_pdf()
        if self.document is None:
            self._open(self.pdf)

    def _failed(self, result):
        self._say(_t(f"transform.error.{result.error_code}", detail=result.error), error=True)
        if result.error_code == "latex_missing" and latex_install.archive():
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Icon.Warning)
            box.setWindowTitle(self.path.name)
            box.setText(self.message.text())
            box.setInformativeText(_t("transform.tectonic.offer"))
            install = box.addButton(_t("transform.tectonic.install"), QMessageBox.ButtonRole.AcceptRole)
            box.addButton(_t("common.close"), QMessageBox.ButtonRole.RejectRole)
            box.exec()
            if box.clickedButton() is install:
                latex_install_ui.install(self, self.compose)
            return
        line = _LINE.search(result.error)
        if line:
            self.go_to_line(int(line.group(1)))
        try:
            text = self.path.with_suffix(".log").read_text(encoding="utf-8", errors="replace")
        except OSError:
            return
        if result.error_code != "latex_missing":
            self.log.setPlainText(text)
            self.log.show()
            error = self.log.document().find(QRegularExpression(r"^(! |\S+\.tex:\d+: )"))
            if not error.isNull():
                self.log.setTextCursor(error)

    # --- Recherche ------------------------------------------------------------------

    def go_to_line(self, number):
        """Met le curseur au début de la ligne *number* (à partir de 1)."""
        block = self.editor.document().findBlockByNumber(number - 1)
        if block.isValid():
            self.editor.setTextCursor(QTextCursor(block))
            self.editor.centerCursor()
            self.editor.setFocus()

    def _tell_found(self, found, number, total):
        self.find_status.setText(word("found", number=number, total=total) if found else word("not_found"))

    def find_next(self, backwards=False):
        if self.find_box.text():
            self._tell_found(*find_in_plain_editor(self.editor, self.find_box.text(), backwards))

    def replace_next(self):
        if self.find_box.text():
            _done, found = replace_in_plain_editor(self.editor, self.find_box.text(), self.replace_box.text())
            self._tell_found(*found)

    def replace_all(self):
        if self.find_box.text():
            count = replace_all_in_plain_editor(self.editor, self.find_box.text(), self.replace_box.text())
            self.find_status.setText(word("replaced", count=count))


class LatexWindowsMixin:
    """Méthodes de MainWindow : ses fenêtres LaTeX, une par fichier."""

    def latex_windows(self):
        """Les fenêtres LaTeX ouvertes, par chemin (``path_key``)."""
        if not hasattr(self, "_latex_windows"):
            self._latex_windows = {}
        return self._latex_windows

    def open_latex(self, path):
        """Ouvre le LaTeX *path*, ou remet sa fenêtre au premier plan."""
        windows, key = self.latex_windows(), path_key(path)
        window = windows.get(key)
        if window is None:
            window = LatexWindow(path, self, busy=lambda: self.transform_runner().running())
            if not window.load():
                window.deleteLater()
                return None
            windows[key] = window
            window.destroyed.connect(lambda *_: windows.pop(key, None))
        window.show()
        window.raise_()
        window.activateWindow()
        return window

    def close_latex_windows(self):
        """Avant de fermer le projet : False si l'utilisateur l'annule."""
        return all(window.close() for window in list(self.latex_windows().values()))

    def refresh_latex_windows(self):
        """Après une transformation : le LaTeX ou le PDF a pu changer."""
        for window in list(self.latex_windows().values()):
            window.refresh()

    def fill_latex_menu(self, menu, scenarios):
        """Ajoute à *menu* le sous-menu des LaTeX déjà écrits par *scenarios*."""
        found = {}
        for scenario in scenarios:
            path = scenario_latex(scenario, self.project)
            if path is not None and path.is_file():
                found.setdefault(path_key(path), (scenario.name, path))
        if found:
            submenu = menu.addMenu(word("menu"))
            for name, path in found.values():
                submenu.addAction(name).triggered.connect(lambda _checked=False, p=path: self.open_latex(p))

    def latex_choice(self, scenario):
        """Avant un scénario ``pdf`` dont le LaTeX a été modifié : « generate »
        (repartir de l'édition), « compose » (composer le LaTeX modifié), ou
        None (annuler)."""
        path = scenario_latex(scenario, self.project)
        if path is None:
            return "generate"
        window = self.latex_windows().get(path_key(path))
        if window is not None and window.runner.running():
            QMessageBox.information(self, _t("transform.title"), _t("transform.busy"))
            return None
        if window is not None and not window.maybe_save():
            return None
        if window is not None and window.modified():        # « Ne pas enregistrer »
            window.load()
        if not latex_pdf.is_modified(path):
            return "generate"
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Question)
        box.setWindowTitle(_t("transform.title"))
        box.setText(word("choice", name=scenario.name, path=path))
        box.setInformativeText(word("choice.detail"))
        keep = box.addButton(word("choice.keep"), QMessageBox.ButtonRole.AcceptRole)
        again = box.addButton(word("choice.again"), QMessageBox.ButtonRole.ActionRole)
        cancel = box.addButton(_t("common.cancel"), QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(keep)
        box.setEscapeButton(cancel)
        box.exec()
        return {keep: "compose", again: "generate"}.get(box.clickedButton())
