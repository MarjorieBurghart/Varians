# -*- coding: utf-8 -*-
"""Sens de lecture des pages d'un témoin dans la boîte du témoin (V0.9.4.8).

Une liste « Ordre des pages » : de gauche à droite (par défaut) ou de
droite à gauche ; une image en double page donne alors d'abord sa partie
droite. Le choix passe par le tableau des témoins des paramètres du projet
sans se perdre."""
from __future__ import annotations

import pytest

from project_management import WitnessDraft


@pytest.fixture
def tr(editor_module):
    from app_context import tr as translate
    return translate


def _dialog(qtbot, tr, witness=None):
    from witness_edit_dialog import WitnessEditDialog
    dialog = WitnessEditDialog(tr, witness)
    qtbot.addWidget(dialog)
    return dialog


def test_left_to_right_by_default(qtbot, tr):
    dialog = _dialog(qtbot, tr)
    assert [dialog.page_order.itemData(i) for i in range(dialog.page_order.count())] == ["ltr", "rtl"]
    assert [dialog.page_order.itemText(i) for i in range(2)] == [tr("project.witness.page_order.ltr"),
                                                                 tr("project.witness.page_order.rtl")]
    assert dialog.page_order.currentData() == "ltr"
    assert dialog.page_order.toolTip() == tr("project.witness.page_order.tip")
    dialog.id_edit.setText("A")
    dialog._accept()
    assert dialog.witness().page_order == "ltr"


def test_the_choice_is_kept(qtbot, tr):
    dialog = _dialog(qtbot, tr, WitnessDraft("B", "Témoin B", page_order="rtl"))
    assert dialog.page_order.currentData() == "rtl"
    dialog.page_order.setCurrentIndex(dialog.page_order.findData("ltr"))
    dialog._accept()
    assert dialog.witness().page_order == "ltr"


def test_the_witness_table_keeps_the_order(qtbot, tr):
    from witness_table import WitnessTable
    table = WitnessTable(tr, [WitnessDraft("A", "A", role="base"), WitnessDraft("B", "B", page_order="rtl")], "A")
    qtbot.addWidget(table)
    assert [w.page_order for w in table.witnesses()] == ["ltr", "rtl"]
