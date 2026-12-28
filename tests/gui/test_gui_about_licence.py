# -*- coding: utf-8 -*-
"""Boîte « À propos… » : la licence de Varians sous la carte (signalement
n° 63)."""
from __future__ import annotations

from PySide6.QtWidgets import QLabel


def test_the_about_box_names_the_licence(open_window, example_project, qtbot):
    window = open_window(example_project)
    from app_context import tr
    from help_dialogs import AboutDialog
    dialog = AboutDialog(window)
    qtbot.addWidget(dialog)
    texts = [label.text() for label in dialog.findChildren(QLabel)]
    assert tr("about.licence") in texts
    assert "GNU GPL" in tr("about.licence")
