# -*- coding: utf-8 -*-
"""« Ignorer les diacritiques » dans la vraie fenêtre (V0.9.4.8).

Troisième option cochable du menu Rechercher, après « Respecter la casse »
et « Expressions régulières », reprise par le bouton « à=a » de la barre
d'outils, de la barre de recherche du fragment et de celle de l'aperçu ;
retenue d'une session à l'autre ; décochée au départ. Elle vaut pour la
recherche simple dans le XML, le fragment, l'aperçu, le remplacement et la
liste des résultats (``text_search``, ``ignore_marks``)."""
from __future__ import annotations

from PySide6.QtWidgets import QToolButton

import script_samples as samples
from text_search import Utf16Positions


def _tr(key, **values):
    from app_context import tr
    return tr(key, **values)


def _open(open_window, example_project):
    edition = example_project.parent / "xml" / "edition.xml"
    text = edition.read_text(encoding="utf-8").replace(
        "<body>", f"<body>\n<p>{samples.ARABIC_VOCALISED}</p>\n<p>{samples.HEBREW_POINTED}</p>\n"
                  "<p>Une Mégistós, une mégistós.</p>\n", 1)
    edition.write_text(text, encoding="utf-8")
    return open_window(example_project)


def test_the_option_is_in_the_menu_and_the_three_search_bars(open_window, example_project):
    window = open_window(example_project)
    marks = window.action_search_marks
    entries = [action for action in window.search_menu.actions() if not action.isSeparator()]
    assert entries.index(marks) == entries.index(window.action_search_regex) + 1
    assert marks.isCheckable() and not marks.isChecked()
    assert marks.text() == _tr("search.marks") and marks.toolTip() == _tr("search.marks.tip")
    assert window.main_toolbar.widgetForAction(marks).text() == "à=a"
    view = window.formatted_view
    for bar in (view.fragment_find_bar, view.preview_find_bar):
        assert marks in {button.defaultAction() for button in bar.findChildren(QToolButton)}


def test_the_xml_search_follows_the_option(open_window, example_project):
    window = _open(open_window, example_project)
    source = window.editor.toPlainText()
    window.find_box.setText("الشيخ")
    window.find_source_next()
    assert window.editor._search_last is None
    window.action_search_marks.trigger()
    window.find_source_next()
    start, end, _query = window.editor._search_last
    positions = Utf16Positions(source)
    assert source[positions.python(start):positions.python(end)] == "الشَّيْخُ"
    window.find_box.setText("megistos")
    window.find_source_next()
    message = window.statusBar().currentMessage()
    assert message == _tr("status.search.xml.found", n=1, total=2, query="megistos")


def test_the_preview_search_follows_the_option(open_window, example_project, qtbot):
    window = _open(open_window, example_project)
    view = window.formatted_view
    window.left_tabs.setCurrentIndex(1)
    qtbot.waitUntil(lambda: samples.HEBREW_POINTED in view.preview.toPlainText(), timeout=30000)
    view.preview_find_box.setText("בראשית")
    view.find_preview_next()
    assert view.preview_find_status.text() == "0/0"
    window.action_search_marks.trigger()
    view.find_preview_next()
    assert view.preview_find_status.text() == "1/1"
    start, end = view.preview._search_match[:2]
    text = view.preview.toPlainText()
    positions = Utf16Positions(text)
    assert text[positions.python(start):positions.python(end)] == "בְּרֵאשִׁית"


def test_replace_all_follows_the_option(open_window, example_project):
    from code_editor import replace_all_in_plain_editor
    window = _open(open_window, example_project)
    window.action_search_marks.trigger()
    assert replace_all_in_plain_editor(window.editor, "megistos", "maximus", window.search_options()) == 2
    assert "Une maximus, une maximus." in window.editor.toPlainText()


def test_the_option_is_remembered(open_window, example_project):
    window = open_window(example_project)
    window.action_search_marks.trigger()
    other = open_window(example_project)
    assert other.action_search_marks.isChecked()
    assert other.search_options().ignore_marks
