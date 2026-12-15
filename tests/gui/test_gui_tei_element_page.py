# -*- coding: utf-8 -*-
"""Ctrl+? dans la balise d'un élément TEI ouvre sa page (V0.9.4.8).

Dans le XML source (ou l'éditeur de fragment), le curseur dans <lb/>, </p>,
<hi rend="…"> hors de la valeur : Ctrl+? (« Dictionnaire de Latin », ⇧⌘D sous
macOS) ouvre la page de l'élément dans les Guidelines de la TEI. Ailleurs,
il ouvre le dictionnaire latin comme avant. Les positions de Qt sont en
unités UTF-16 : un caractère au-delà de U+FFFF avant la balise ne décale
rien."""
from __future__ import annotations

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QTextCursor

import help_dialogs
from tei_reference import element_url
from text_search import Utf16Positions


@pytest.fixture
def opened(monkeypatch):
    urls = []
    monkeypatch.setattr(help_dialogs, "_open_external", urls.append)
    return urls


def _place(editor, python_index):
    text = editor.toPlainText()
    cursor = editor.textCursor()
    cursor.setPosition(Utf16Positions(text).qt(python_index))
    editor.setTextCursor(cursor)
    editor.setFocus(Qt.FocusReason.OtherFocusReason)


def _source(window, xml):
    window.editor.setPlainText(xml)
    return window.editor


XML = ('<TEI xmlns="http://www.tei-c.org/ns/1.0"><text><body>'
       '<p n="1">𠮷 Verbum caro <hi rend="italic">factum</hi> est<lb/>et habitavit</p>'
       '</body></text></TEI>')


def test_in_a_tag_the_tei_page_of_the_element_opens(open_window, example_project, opened, qtbot):
    window = open_window(example_project)
    editor = _source(window, XML)
    for marker, name in (("<lb/>", "lb"), ('<hi rend', "hi"), ("</p>", "p"), ('<p n="1"', "p")):
        _place(editor, XML.index(marker) + 2)
        window.action_latin_dictionary.trigger()
        assert opened[-1] == element_url(name), marker


def test_elsewhere_the_latin_dictionary_opens_as_before(open_window, example_project, opened):
    window = open_window(example_project)
    editor = _source(window, XML)
    _place(editor, XML.index("Verbum") + 2)                         # texte
    window.action_latin_dictionary.trigger()
    assert opened[-1] == "https://www.vocabula.lat/?q=Verbum"
    _place(editor, XML.index("italic") + 2)                         # valeur d'attribut
    window.action_latin_dictionary.trigger()
    assert opened[-1] == "https://www.vocabula.lat/?q=italic"


def test_a_word_chosen_in_a_tag_still_gives_the_element(open_window, example_project, opened):
    window = open_window(example_project)
    editor = _source(window, XML)
    cursor = editor.textCursor()
    text = editor.toPlainText()
    positions = Utf16Positions(text)
    start = text.index("<hi") + 1
    cursor.setPosition(positions.qt(start))
    cursor.setPosition(positions.qt(start + 2), QTextCursor.MoveMode.KeepAnchor)   # « hi » choisi
    editor.setTextCursor(cursor)
    editor.setFocus(Qt.FocusReason.OtherFocusReason)
    window.action_latin_dictionary.trigger()
    assert opened[-1] == element_url("hi")


def test_the_fragment_editor_too(open_window, example_project, opened):
    window = open_window(example_project)
    fragment = window.formatted_view.fragment_editor
    fragment.setPlainText('<p>In principio<lb/>erat</p>')
    _place(fragment, fragment.toPlainText().index("<lb/>") + 1)
    window.action_latin_dictionary.trigger()
    assert opened[-1] == element_url("lb")
