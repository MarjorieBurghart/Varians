# -*- coding: utf-8 -*-
"""Écritures non latines dans la vraie fenêtre (V0.9.4.8).

Dans l'aperçu, Qt oriente tous les paragraphes de gauche à droite dès qu'on
lui donne une page HTML complète, même en arabe ou en hébreu, et ignore
``dir="auto"``. Après chaque chargement, l'aperçu oriente donc de droite à
gauche chaque paragraphe dont la plupart des lettres s'écrivent dans ce sens
(``text_direction.base_direction``) : le texte commence à droite, le point
final est à sa place. Les autres paragraphes ne changent pas. Le texte et
ses positions non plus : la recherche et le passage de la sélection entre
le XML source et l'aperçu marchent comme avant, y compris avec des
caractères au-delà de U+FFFF."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QTextCursor

import script_samples as samples
from text_search import Utf16Positions


def _open_with_samples(open_window, example_project, qtbot):
    edition = example_project.parent / "xml" / "edition.xml"
    edition.write_text(samples.with_samples(edition.read_text(encoding="utf-8")), encoding="utf-8")
    window = open_window(example_project)
    window.left_tabs.setCurrentIndex(1)
    qtbot.waitUntil(lambda: samples.JAPANESE in window.formatted_view.preview.toPlainText(), timeout=30000)
    return window


def _block_of(preview, word):
    text = preview.toPlainText()
    return preview.document().findBlock(Utf16Positions(text).qt(text.index(word)))


def test_right_to_left_paragraphs_read_from_the_right(open_window, example_project, qtbot):
    window = _open_with_samples(open_window, example_project, qtbot)
    preview = window.formatted_view.preview
    for word in (samples.ARABIC, samples.HEBREW):
        block = _block_of(preview, word)
        assert block.blockFormat().layoutDirection() == Qt.LayoutDirection.RightToLeft, word
        assert block.textDirection() == Qt.LayoutDirection.RightToLeft, word
        # La première ligne commence à droite.
        line = block.layout().lineAt(0)
        assert line.naturalTextRect().right() > 0.8 * line.width(), word
    for word in (samples.CHINESE, samples.JAPANESE):
        block = _block_of(preview, word)
        assert block.textDirection() == Qt.LayoutDirection.LeftToRight, word
    first = preview.document().begin()
    while first.isValid() and not first.text().strip():
        first = first.next()
    assert first.textDirection() == Qt.LayoutDirection.LeftToRight


def test_the_selection_still_crosses_between_source_and_preview(open_window, example_project, qtbot):
    window = _open_with_samples(open_window, example_project, qtbot)
    preview = window.formatted_view.preview
    # Aperçu -> XML source, sur un mot hébreu puis sur un mot japonais placé
    # après un caractère au-delà de U+FFFF.
    for word in ("השמים", "やうやう"):
        window.left_tabs.setCurrentIndex(1)
        qtbot.wait(100)
        text = preview.toPlainText()
        positions = Utf16Positions(text)
        start = text.index(word)
        cursor = preview.textCursor()
        cursor.setPosition(positions.qt(start))
        cursor.setPosition(positions.qt(start + len(word)), QTextCursor.MoveMode.KeepAnchor)
        preview.setTextCursor(cursor)
        window.left_tabs.setCurrentIndex(0)
        qtbot.waitUntil(lambda w=word: window.editor.textCursor().selectedText() == w, timeout=10000)
    # XML source -> aperçu, sur un mot arabe.
    source = window.editor.toPlainText()
    positions = Utf16Positions(source)
    start = source.index("والحمد")
    cursor = QTextCursor(window.editor.document())
    cursor.setPosition(positions.qt(start))
    cursor.setPosition(positions.qt(start + len("والحمد")), QTextCursor.MoveMode.KeepAnchor)
    window.editor.setTextCursor(cursor)
    window.left_tabs.setCurrentIndex(1)
    qtbot.waitUntil(lambda: preview.textCursor().selectedText() == "والحمد", timeout=10000)
