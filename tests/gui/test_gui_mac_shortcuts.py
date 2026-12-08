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
