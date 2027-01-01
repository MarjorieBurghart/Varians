# -*- coding: utf-8 -*-
"""« Personnaliser… » : le formulaire de l'édition imprimée, depuis la liste
des scénarios et depuis la boîte d'un scénario."""
from __future__ import annotations

from PySide6.QtWidgets import QDialog

import latex_options as lo
from latex_dialog import LatexOptionsDialog
from project_config import TransformScenario, load_project
from project_management import update_project_transformations
from transform_ui import ScenarioDialog, ScenarioListDialog

SHEET = "${varians}/edition-latex.xsl"


def _choose(combo, value):
    combo.setCurrentIndex(combo.findData(value))


def test_the_form_opens_on_the_values_and_gives_back_the_changes(open_window, sermons_project, qtbot):
    open_window(sermons_project)
    dialog = LatexOptionsDialog((("folios", "texte"), ("format-page", "165x245"), ("autre", "x")))
    qtbot.addWidget(dialog)
    assert set(dialog.fields) == set(lo.OPTIONS)
    assert dialog.params() == (("autre", "x"), ("format-page", "165x245"), ("folios", "texte"))
    _choose(dialog.fields["references-bibliques"], "etage")
    dialog.fields["longueur-lemme"].setValue(6)
    dialog.fields["marge-haut"].setValue(22.5)
    dialog.fields["format-page"].setEditText("150 × 230 mm")
    assert dict(dialog.params()) == {"autre": "x", "format-page": "150x230", "folios": "texte", "marge-haut": "22.5",
                                     "longueur-lemme": "6", "references-bibliques": "etage"}
    dialog.reset_button.click()
    assert dialog.params() == (("autre", "x"),)


def test_a_setting_without_effect_is_greyed_and_the_sample_follows(open_window, sermons_project, qtbot):
    open_window(sermons_project)
    dialog = LatexOptionsDialog()
    qtbot.addWidget(dialog)
    assert not dialog.fields["titre-index-noms"].isEnabled()
    dialog.fields["index-noms"].setChecked(True)
    assert dialog.fields["titre-index-noms"].isEnabled()
    dialog.fields["mot-omission"].setText("deest")
    assert "deest" in dialog.sample.toPlainText()


def test_the_predefined_scenario_becomes_a_scenario_of_the_project(open_window, sermons_project, qtbot, monkeypatch):
    open_window(sermons_project)
    saved = []
    dialog = ScenarioListDialog(load_project(sermons_project), [], lambda scenarios: saved.append(scenarios) or True)
    qtbot.addWidget(dialog)
    rank = next(i for i, s in enumerate(dialog._predefined) if s.xslt == SHEET)
    dialog.tree.setCurrentItem(dialog.item_for("predefined", rank - 1))
    assert not dialog.customize_btn.isEnabled()
    dialog.tree.setCurrentItem(dialog.item_for("predefined", rank))
    assert dialog.customize_btn.isEnabled()

    def answer(form):
        _choose(form.fields["references-bibliques"], "etage")
        return QDialog.DialogCode.Accepted
    monkeypatch.setattr(LatexOptionsDialog, "exec", answer)
    dialog.customize_btn.click()
    assert saved[-1][0].xslt == SHEET
    assert saved[-1][0].params == (("temoin-de-base", "${pivot}"), ("langue", "${langue}"),
                                   ("references-bibliques", "etage"))
    # De nouveau : le même scénario est modifié, non copié.
    monkeypatch.setattr(LatexOptionsDialog, "exec",
                        lambda form: (form.reset_button.click(), QDialog.DialogCode.Accepted)[1])
    dialog.customize_btn.click()
    assert len(saved[-1]) == 1 and len(saved[-1][0].params) == 2
    # Annuler ne change rien.
    monkeypatch.setattr(LatexOptionsDialog, "exec", lambda form: QDialog.DialogCode.Rejected)
    dialog.customize_btn.click()
    assert len(saved) == 2


def test_the_button_of_the_scenario_box_fills_its_parameters(open_window, sermons_project, qtbot, monkeypatch):
    open_window(sermons_project)
    project = load_project(sermons_project)
    other = ScenarioDialog(TransformScenario("H", "${varians}/edition-critique.xsl", "h.html"), project)
    dialog = ScenarioDialog(TransformScenario("L", SHEET, "l.tex", engine="saxon"), project)
    for box in (other, dialog):
        qtbot.addWidget(box)
    assert other.customize_btn.isHidden() and not dialog.customize_btn.isHidden()
    monkeypatch.setattr(LatexOptionsDialog, "exec", lambda form: (
        form.fields["sigles-italiques"].setChecked(False), QDialog.DialogCode.Accepted)[1])
    dialog.customize_btn.click()
    assert dict(dialog.params())["sigles-italiques"] == "false"


def test_personal_commands_keep_their_lines_in_the_project(open_window, sermons_project, qtbot):
    open_window(sermons_project)
    code = "\\usepackage{microtype} % gris\n\\setlength{\\parindent}{1em}"
    dialog = LatexOptionsDialog((("folios", "texte"),))
    qtbot.addWidget(dialog)
    dialog.fields["commandes-latex"].setPlainText(code + "\n")
    dialog.reset_button.click()                                       # ne les efface pas
    assert dialog.params() == (("commandes-latex", code),)
    update_project_transformations(sermons_project, [TransformScenario("L", SHEET, "l.pdf", params=dialog.params())])
    (scenario,) = load_project(sermons_project).transformations
    assert LatexOptionsDialog(scenario.params).params() == (("commandes-latex", code),)


def test_the_form_for_indesign_takes_the_settings_of_the_pdf(open_window, sermons_project, qtbot, monkeypatch):
    update_project_transformations(sermons_project, [TransformScenario(
        "Mon PDF", SHEET, "publications/mon.pdf", engine="saxon", package="pdf",
        params=(("temoin-de-base", "${pivot}"), ("langue", "en"), ("corps", "12"), ("folios", "aucun")))])
    open_window(sermons_project)
    saved = []
    project = load_project(sermons_project)
    dialog = ScenarioListDialog(project, project.transformations, lambda scenarios: saved.append(scenarios) or True)
    qtbot.addWidget(dialog)
    rank = next(i for i, s in enumerate(dialog._predefined) if s.package == "idml")
    dialog.tree.setCurrentItem(dialog.item_for("predefined", rank))

    def answer(form):
        assert set(form.fields) == set(lo.options(True)) and form.values()["police"] == "Minion Pro"
        assert "Mon PDF" in form.pdf_button.toolTip()
        form.pdf_button.click()
        return QDialog.DialogCode.Accepted
    monkeypatch.setattr(LatexOptionsDialog, "exec", answer)
    dialog.customize_btn.click()
    assert dict(saved[-1][-1].params) == {"temoin-de-base": "${pivot}", "langue": "en", "corps": "12", "folios": "aucun"}
    assert saved[-1][-1].package == "idml"
