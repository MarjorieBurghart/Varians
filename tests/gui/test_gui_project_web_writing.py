# -*- coding: utf-8 -*-
"""« Écriture du texte (viewer web) » dans les paramètres du projet (V0.9.4.8).

Horizontale par défaut ; verticale, en colonnes de droite à gauche, pour le
chinois et le japonais. Le choix est enregistré dans project.xml
(``<webViewer writingMode="vertical">``) et relu à la réouverture de la
boîte. L'aperçu de Varians, lui, reste horizontal (Qt ne sait pas afficher
l'écriture verticale) : l'infobulle le dit."""
from __future__ import annotations

from project_config import load_project
from project_management import write_project_xml

LANGUAGES = [("fr", "Français")]


def _tr():
    from app_context import tr
    return tr


def test_horizontal_by_default_then_vertical_saved(qtbot, editor_module, example_project):
    from project_dialogs import ProjectSettingsDialog
    tr = _tr()
    dialog = ProjectSettingsDialog(tr, load_project(example_project), LANGUAGES)
    qtbot.addWidget(dialog)
    combo = dialog.web_writing
    assert [combo.itemData(i) for i in range(combo.count())] == ["horizontal", "vertical"]
    assert combo.currentData() == "horizontal" and combo.toolTip() == tr("project.web_writing.tip")
    assert dialog._current_draft().web_vertical is False
    combo.setCurrentIndex(combo.findData("vertical"))
    write_project_xml(example_project, dialog._current_draft())
    reopened = ProjectSettingsDialog(tr, load_project(example_project), LANGUAGES)
    qtbot.addWidget(reopened)
    assert reopened.web_writing.currentData() == "vertical"
