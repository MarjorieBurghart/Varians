# -*- coding: utf-8 -*-
"""Panneau des résultats de la recherche XML (V0.9.2.8).

« Tout lister » (bouton près du champ de recherche, Rechercher ▸ Lister
toutes les occurrences, Ctrl+Maj+L) liste chaque occurrence de la
recherche de la barre d'outils, avec ses options (casse, expressions
régulières) : sa ligne et son contexte, le résultat surligné et centré
(KWIC, ``text_search.kwic``). Le document affiché, ou, case « Tout le
projet » cochée, tous les documents du projet, avec une colonne Document.
Un clic mène à l'occurrence (en affichant son document). Le panneau
ouvert suit les recherches, les options et le texte du document affiché.
"""
from __future__ import annotations

import re

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QFont, QTextCursor
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QFrame, QHBoxLayout, QHeaderView, QLabel, QStyledItemDelegate, QTableWidget,
    QTableWidgetItem, QToolButton, QVBoxLayout,
)

from app_context import call_later, tr as _t
from code_editor import _search_query
from replace_bar import search_error_text
from text_search import SearchError, Utf16Positions, find_spans, kwic

# Au-delà, le panneau n'affiche que les premières occurrences.
MAX_RESULTS = 2000
_BLANKS = re.compile(r"\s+")


class _ClippedCells(QStyledItemDelegate):
    """Le texte de chaque case coupé à son bord : le style Windows 11 ne le
    coupe pas, et le contexte avant, aligné à droite, recouvrirait la case
    de la ligne."""

    def paint(self, painter, option, index):
        painter.save()
        painter.setClipRect(option.rect)
        super().paint(painter, option, index)
        painter.restore()


class SearchResultsMixin:
    """Méthodes de MainWindow : voir la docstring du module."""

    def _build_search_results_panel(self):
        panel = QFrame(self)
        panel.setFrameShape(QFrame.Shape.StyledPanel)
        root = QVBoxLayout(panel)
        root.setContentsMargins(6, 4, 6, 6)
        root.setSpacing(4)

        head = QHBoxLayout()
        self.search_results_title = QLabel(_t("results.title"), panel)
        title_font = self.search_results_title.font()
        title_font.setBold(True)
        self.search_results_title.setFont(title_font)
        self.search_results_summary = QLabel("", panel)
        self.search_results_project = QCheckBox(_t("results.all_project"), panel)
        self.search_results_project.toggled.connect(lambda _checked: self.refresh_search_results())
        self.search_results_close = QToolButton(panel)
        self.search_results_close.setText("×")
        self.search_results_close.setToolTip(_t("results.close"))
        self.search_results_close.clicked.connect(lambda: self._hide_bottom_panel(self.search_results_panel))
        head.addWidget(self.search_results_title)
        head.addWidget(self.search_results_summary, 1)
        head.addWidget(self.search_results_project)
        head.addWidget(self.search_results_close)
        root.addLayout(head)

        table = QTableWidget(0, 5, panel)
        self.search_results_table = table
        header = table.horizontalHeader()
        for column, mode in enumerate((QHeaderView.ResizeMode.ResizeToContents, QHeaderView.ResizeMode.ResizeToContents,
                                       QHeaderView.ResizeMode.Stretch, QHeaderView.ResizeMode.ResizeToContents,
                                       QHeaderView.ResizeMode.Stretch)):
            header.setSectionResizeMode(column, mode)
        table.verticalHeader().setVisible(False)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        # Le contexte avant, aligné à droite, est coupé à gauche ; le contexte
        # après, à droite : le résultat reste au centre.
        table.setTextElideMode(Qt.TextElideMode.ElideNone)
        table.setWordWrap(False)
        table.setItemDelegate(_ClippedCells(table))
        table.setColumnHidden(0, True)
        table.cellClicked.connect(self.goto_search_result)
        root.addWidget(table, 1)
        self._retranslate_search_results()

        self._search_results = []
        self._search_results_query = ""
        # (document, empreinte de son texte) de chaque document listé.
        self._search_results_listed = []
        self._search_results_timer = QTimer(self)
        self._search_results_timer.setSingleShot(True)
        self._search_results_timer.setInterval(400)
        self._search_results_timer.timeout.connect(self._search_results_text_settled)
        panel.setVisible(False)
        return panel

    def connect_search_results(self):
        """Avec la barre d'outils et l'éditeur : le panneau ouvert suit les
        options de recherche et le texte du document affiché."""
        for action in (self.action_search_case, self.action_search_regex, self.action_search_marks):
            action.toggled.connect(lambda _checked: self._refresh_visible_search_results())
        self.editor.textChanged.connect(self._search_results_text_changed)

    def _retranslate_search_results(self):
        self.search_results_title.setText(_t("results.title"))
        self.search_results_project.setText(_t("results.all_project"))
        self.search_results_close.setToolTip(_t("results.close"))
        self.search_results_table.setHorizontalHeaderLabels([
            _t("results.column.document"), _t("results.column.line"), _t("results.column.before"),
            _t("results.column.match"), _t("results.column.after"),
        ])

    def list_search_results(self):
        """« Tout lister » : ouvre le panneau avec toutes les occurrences."""
        if not self.find_box.text():
            self.find_box.setFocus()
            return
        self._show_bottom_panel(self.search_results_panel, 260)
        self.refresh_search_results()

    def _refresh_visible_search_results(self):
        if self.search_results_panel.isVisible():
            self.refresh_search_results()

    def _search_results_text_changed(self):
        if self.search_results_panel.isVisible():
            self._search_results_timer.start()

    def _search_results_text_settled(self):
        """Le texte de l'éditeur a changé : la liste est refaite, sauf s'il
        est celui qui a été listé (l'éditeur affiche un autre document)."""
        if not self.search_results_panel.isVisible():
            return
        listed = hash(self.editor.toPlainText())
        if any(session is self.document and text == listed for session, text in self._search_results_listed):
            return
        self.refresh_search_results()

    def search_results_document_changed(self):
        """Un autre document affiché : la liste du document affiché le suit."""
        if not self.search_results_project.isChecked():
            self._refresh_visible_search_results()

    def search_results_follow(self):
        """Une nouvelle recherche dans la barre d'outils : le panneau ouvert la suit."""
        if self.search_results_panel.isVisible() and self.find_box.text() != self._search_results_query:
            self.refresh_search_results()

    def refresh_search_results(self):
        """Refait la liste : la recherche de la barre d'outils, avec ses
        options, dans le document affiché ou, case « Tout le projet » cochée,
        dans tous les documents (texte en mémoire, sinon fichier ; un fichier
        illisible est sauté). Seules les ``MAX_RESULTS`` premières occurrences
        sont affichées ; le résumé donne le nombre total, ou l'erreur de
        l'expression (la liste est alors vide)."""
        self._search_results_timer.stop()
        options = self.search_options()
        query = _search_query(self.find_box.text(), options)
        self._search_results_query = self.find_box.text()
        project = self.search_results_project.isChecked()
        sessions = list(self.documents) if project else [self.document]
        results, error, documents = [], None, 0
        self._search_results_listed = []
        if query:
            for session in sessions:
                text = self._session_text(session)
                if text is None:
                    continue
                self._search_results_listed.append((session, hash(text)))
                try:
                    rows = kwic(text, find_spans(text, query, options))
                except SearchError as exc:
                    error = exc
                    results = []
                    break
                documents += bool(rows)
                results.extend((session, row) for row in rows)
        self._search_results = results
        table = self.search_results_table
        table.setColumnHidden(0, not project)
        shown = results[:MAX_RESULTS]
        table.setRowCount(len(shown))
        # Les colonnes à la taille de leur contenu sont mesurées une fois,
        # après le remplissage : mesurées à chaque cellule posée, elles
        # rendaient le remplissage quadratique (red team 2, A1).
        header = table.horizontalHeader()
        fitted = [column for column in range(table.columnCount())
                  if header.sectionResizeMode(column) == QHeaderView.ResizeMode.ResizeToContents]
        for column in fitted:
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.Interactive)
        table.setUpdatesEnabled(False)
        try:
            self._fill_search_results(table, shown)
        finally:
            for column in fitted:
                header.setSectionResizeMode(column, QHeaderView.ResizeMode.ResizeToContents)
            table.setUpdatesEnabled(True)
        if error is not None:
            summary = search_error_text(error)
        elif project:
            summary = _t("results.summary.project", count=len(results), query=query, documents=documents)
        else:
            summary = _t("results.summary", count=len(results), query=query)
        if len(results) > len(shown):
            summary += " — " + _t("results.truncated", shown=len(shown))
        self.search_results_summary.setText(summary)

    def _fill_search_results(self, table, shown):
        """Une ligne de *table* par résultat de *shown* (``(document, ligne
        KWIC)``)."""
        mono = QFont(self.editor.font())
        bold = QFont(mono)
        bold.setBold(True)
        for index, (session, row) in enumerate(shown):
            cells = (
                (self._document_tab_name(session), None, Qt.AlignmentFlag.AlignLeft),
                (str(row.line), None, Qt.AlignmentFlag.AlignRight),
                (row.before, mono, Qt.AlignmentFlag.AlignRight),
                (row.match, bold, Qt.AlignmentFlag.AlignCenter),
                (row.after, mono, Qt.AlignmentFlag.AlignLeft),
            )
            for column, (text, font, alignment) in enumerate(cells):
                item = QTableWidgetItem(text)
                item.setTextAlignment(alignment | Qt.AlignmentFlag.AlignVCenter)
                if font is not None:
                    item.setFont(font)
                if column == 3:
                    item.setBackground(QColor("#fff000"))
                    item.setForeground(QColor("#17120b"))
                table.setItem(index, column, item)

    def goto_search_result(self, row, _column=0):
        """Clic sur la ligne ``row`` : affiche son document (et son onglet,
        même masqué) dans l'onglet « XML source », place le curseur à la fin
        de l'occurrence, surlignée, au milieu de l'éditeur. Si le texte a
        changé depuis, rien n'est atteint : la liste est refaite."""
        if not 0 <= row < len(self._search_results):
            return
        session, result = self._search_results[row]
        if session is not self.document and not self.show_document(session):
            return
        # Un document masqué retrouve son onglet, comme avec les références.
        self.show_document_tab(session)
        self.left_tabs.setCurrentIndex(0)
        text = self.editor.toPlainText()
        if _BLANKS.sub(" ", text[result.start:result.end]) != result.match:
            # Le texte a changé depuis : la liste est refaite, hors du clic.
            call_later(0, self, self.refresh_search_results)
            return
        positions = Utf16Positions(text)
        start, end = positions.qt(result.start), positions.qt(result.end)
        query = self.find_box.text()

        def show(shown=session):
            if self.document is not shown:
                return
            cursor = QTextCursor(self.editor.document())
            cursor.setPosition(end)
            self.editor.setTextCursor(cursor)
            self.editor.centerCursor()
            self.editor.setSearchMatch(start, end, query)

        show()
        # Le défilement du document affiché est restauré juste après.
        call_later(0, self, show)
