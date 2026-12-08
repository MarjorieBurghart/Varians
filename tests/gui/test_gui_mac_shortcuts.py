# -*- coding: utf-8 -*-
"""Raccourcis de macOS dans la vraie fenêtre (V0.9.4.8).

``shortcuts.PLATFORM`` est mis à « darwin » avant d'ouvrir la fenêtre : les
actions reçoivent alors les séquences de macOS (``shortcuts.sequences`` :
l'équivalent habituel d'abord, la touche F ensuite), et les textes de
l'interface et de l'aide écrivent leurs raccourcis à la manière du Mac
(⌘G, ⇧⌘V, ⌃ Espace…). Les séquences sont au format portable de Qt, le même
sur tous les systèmes : « Ctrl » y est la touche ⌘ sous macOS. Ailleurs
(les autres tests, sous Linux et Windows), rien ne change."""
from __future__ import annotations

import pytest
from PySide6.QtGui import QKeySequence

import shortcuts


def _portable(action):
    return tuple(sequence.toString(QKeySequence.SequenceFormat.PortableText) for sequence in action.shortcuts())


@pytest.fixture
def mac(monkeypatch):
    monkeypatch.setattr(shortcuts, "PLATFORM", "darwin")


def test_the_actions_take_the_mac_keys(mac, open_window, example_project):
    window = open_window(example_project)
    for action, name in ((window.action_find_next, "find_next"), (window.action_find_prev, "find_previous"),
                         (window.action_replace, "replace"), (window.action_validate_rng, "validate"),
                         (window.action_reload_images, "reload_images"), (window.action_software_help, "help"),
                         (window.action_latin_dictionary, "latin_dictionary"), (window.action_redo, "redo"),
                         (window.source_completion_action, "completion"),
                         (window.formatted_view.fragment_completion_action, "completion"),
                         (window.formatted_view.edit_paragraph_action, "edit_paragraph"),
                         (window.action_go_to_reference, "go_to_reference"),
                         (window.action_reference_back, "reference_back")):
        expected = tuple(QKeySequence(s).toString(QKeySequence.SequenceFormat.PortableText)
                         for s in shortcuts.sequences(name))
        assert _portable(action) == expected, name


def test_the_texts_name_the_mac_keys(mac, open_window, example_project):
    from app_context import tr
    window = open_window(example_project)
    assert "(⇧⌘V)" in tr("toolbar.validate_rng.tip") and "F8" not in tr("toolbar.validate_rng.tip")
    assert window.find_box.placeholderText() == "⌘F"
    assert "⌃⌘←" in tr("references.jumped", file="a.xml", line=3)


def test_the_help_names_the_mac_keys(mac, qtbot, editor_module):
    from help_dialogs import SoftwareHelpDialog
    dialog = SoftwareHelpDialog()
    qtbot.addWidget(dialog)
    text = dialog.browser.toPlainText()
    assert "⌘G" in text and "⇧⌘V" in text and "⌘S" in text
    assert "Ctrl+S" not in text and "F8" not in text


def test_nothing_changes_elsewhere(open_window, example_project):
    """Sous Windows et Linux (et dans les autres tests : ``conftest``)."""
    from app_context import tr
    assert shortcuts.PLATFORM == "linux"
    window = open_window(example_project)
    assert _portable(window.action_find_next) == ("F3",)
    assert "(F8)" in tr("toolbar.validate_rng.tip") and window.find_box.placeholderText() == "Ctrl+F"


# Raccourcis que macOS garde pour lui, au format portable de Qt (« Ctrl » = ⌘,
# « Meta » = ⌃, « Alt » = ⌥) : Spotlight et sa fenêtre, visualiseur de
# caractères, masquer, masquer les autres, placer dans le Dock, passer d'une
# app ou d'une fenêtre à l'autre, captures d'écran, verrouiller, forcer à
# quitter, masquer le Dock ; ⌥← ⌥→ (mot par mot) ; ⌃ + flèches (Mission
# Control, bureaux).
MAC_RESERVED = {"Ctrl+Space", "Ctrl+Alt+Space", "Ctrl+Meta+Space", "Ctrl+H", "Ctrl+Alt+H", "Ctrl+M",
                "Ctrl+Tab", "Ctrl+`", "Ctrl+Shift+3", "Ctrl+Shift+4", "Ctrl+Shift+5", "Ctrl+Meta+Q",
                "Ctrl+Alt+Esc", "Ctrl+Alt+D", "Alt+Left", "Alt+Right",
                "Meta+Left", "Meta+Right", "Meta+Up", "Meta+Down"}


def _window_shortcuts(window):
    """(séquence, périmètre) de chaque raccourci de la fenêtre : un raccourci
    attaché à un widget (contexte Widget ou WidgetWithChildren) ne vaut que
    pour lui ; les autres valent pour toute la fenêtre."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QAction, QShortcut
    local = (Qt.ShortcutContext.WidgetShortcut, Qt.ShortcutContext.WidgetWithChildrenShortcut)
    found = []
    for action in window.findChildren(QAction):
        scope = id(action.parent()) if action.shortcutContext() in local else "window"
        found += [(_text(sequence), scope, action.text()) for sequence in action.shortcuts()]
    for shortcut in window.findChildren(QShortcut):
        scope = id(shortcut.parent()) if shortcut.context() in local else "window"
        found += [(_text(sequence), scope, shortcut.objectName()) for sequence in shortcut.keys()]
    return found


def _text(sequence):
    return sequence.toString(QKeySequence.SequenceFormat.PortableText)


def test_no_mac_shortcut_is_taken_twice_or_by_macos(mac, open_window, example_project):
    window = open_window(example_project)
    found = _window_shortcuts(window)
    seen = {}
    for sequence, scope, name in found:
        assert (sequence, scope) not in seen, f"{sequence} : {seen[(sequence, scope)]} et {name}"
        seen[(sequence, scope)] = name
    assert not {sequence for sequence, _, _ in found} & MAC_RESERVED
