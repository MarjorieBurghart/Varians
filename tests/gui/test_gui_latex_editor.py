# -*- coding: utf-8 -*-
"""Fenêtre LaTeX : retoucher le LaTeX d'une édition imprimée et le composer."""
from __future__ import annotations

import pytest

from PySide6.QtGui import QDesktopServices, QTextDocument
from PySide6.QtPrintSupport import QPrinter
from PySide6.QtWidgets import QMenu, QMessageBox

import latex_pdf
from latex_editor import LatexWindow, word
from project_config import TransformScenario
from project_management import update_project_transformations
from xslt_engines import TransformResult

ROLE, BUTTON = QMessageBox.ButtonRole, QMessageBox.StandardButton
SCENARIO = TransformScenario("Livre", "rendering/livre.xsl", "publications/livre.pdf", engine="saxon", package="pdf")
SOURCE = "\\documentclass{article}\n\\begin{document}\nArma\u00a0uirumque % note\n\\end{document}"


@pytest.fixture
def project(sermons_project):
    """Un projet dont le scénario « Livre » a déjà écrit son LaTeX."""
    folder = sermons_project.parent
    (folder / "rendering" / "livre.xsl").write_text(
        '<xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform">'
        '<xsl:template match="/">x</xsl:template></xsl:stylesheet>', encoding="utf-8")
    update_project_transformations(sermons_project, [SCENARIO])
    (folder / "publications").mkdir(exist_ok=True)
    (folder / "publications" / "livre.tex").write_bytes(latex_pdf.stamp(SOURCE.encode()))
    return sermons_project


@pytest.fixture
def tex(project):
    return project.parent / "publications" / "livre.tex"


@pytest.fixture
def requests(monkeypatch):
    """Les requêtes de composition, sans les lancer."""
    from transform_runner import TransformRunner
    sent = []
    monkeypatch.setattr(TransformRunner, "start", lambda self, request: sent.append(request))
    return sent


def _pdf(path):
    printer = QPrinter()
    printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
    printer.setOutputFileName(str(path))
    document = QTextDocument("Arma")
    document.print_(printer)


def test_the_latex_is_edited_saved_and_composed(open_window, project, tex, dialogs, requests, qtbot):
    window = open_window(project).open_latex(tex)
    assert window.editor.toPlainText().startswith(SOURCE) and not window.modified()
    window.find_box.setText("arma")
    window.replace_box.setText("Cano")
    window.replace_all()
    assert window.modified() and not latex_pdf.is_modified(tex)
    window.compose()
    assert requests == [{"op": "latex", "output": str(tex.with_suffix(".pdf")), "protected": [str(tex)]}]
    assert "Cano\u00a0uirumque" in tex.read_text(encoding="utf-8") and latex_pdf.is_modified(tex)
    _pdf(tex.with_suffix(".pdf"))
    window._composed(TransformResult(True, seconds=3, journal=[["glyph_missing", "ꝯ"]]))
    assert word("composed", seconds="3") in window.message.text() and "ꝯ" in window.message.text()
    assert window.document.pageCount() == 1
    tex.with_suffix(".pdf").unlink()                                 # pas verrouillé


def test_an_error_shows_its_line(open_window, project, tex, dialogs, requests):
    window = open_window(project).open_latex(tex)
    tex.with_suffix(".log").write_text("rien\n./edition.tex:3: Undefined control sequence.\n", encoding="utf-8")
    window._composed(TransformResult(False, error_code="latex_failed", error=f"Undefined control sequence.\nl.3 \\cano\n{tex}"))
    assert window.editor.textCursor().blockNumber() == 2 and "Undefined" in window.message.text()
    assert window.log.isVisibleTo(window) and window.log.textCursor().blockNumber() == 1
    window.compose()
    assert not window.log.isVisibleTo(window)


def test_unsaved_changes_are_not_lost(open_window, project, tex, dialogs, requests):
    main = open_window(project)
    window = main.open_latex(tex)
    window.editor.insertPlainText("%")
    dialogs.expect("question", BUTTON.Cancel)
    assert not main.close_latex_windows() and window.isVisible()
    tex.write_text("autre", encoding="utf-8")                        # par un autre logiciel
    dialogs.expect("question", BUTTON.No)                            # remplacer ?
    assert not window.save() and tex.read_text(encoding="utf-8") == "autre"
    dialogs.expect("question", BUTTON.Yes)                           # relire ?
    window.refresh()
    assert window.editor.toPlainText() == "autre" and not window.modified()
    tex.write_text("encore", encoding="utf-8")
    window.refresh()                                                 # rien à perdre : relu sans question
    assert window.editor.toPlainText() == "encore"
    assert main.close_latex_windows()


def test_a_scenario_does_not_replace_a_modified_latex_unasked(open_window, project, tex, dialogs, requests, monkeypatch):
    monkeypatch.setattr("transform_ui.scenario_problems", lambda *args: [])
    window = open_window(project)
    monkeypatch.setattr(window, "_show_transform_progress", lambda scenario: None)
    assert window.run_transform_scenario(SCENARIO) and "op" not in requests[-1]      # intact : aucune question
    tex.write_bytes(b"% retouche\n" + tex.read_bytes())
    dialogs.expect("box", ROLE.RejectRole)
    assert not window.run_transform_scenario(SCENARIO) and len(requests) == 1
    dialogs.expect("box", word("choice.keep"))
    assert window.run_transform_scenario(SCENARIO) and requests[-1]["op"] == "latex"
    dialogs.expect("box", word("choice.again"))
    assert window.run_transform_scenario(SCENARIO) and "op" not in requests[-1]


def test_the_report_and_the_menu_open_the_latex(open_window, project, tex, dialogs, monkeypatch):
    monkeypatch.setattr(QDesktopServices, "openUrl", staticmethod(lambda url: None))
    window = open_window(project)
    for result in (TransformResult(True, outputs=[str(tex.with_suffix(".pdf")), str(tex)]),
                   TransformResult(False, error_code="latex_failed", error="x")):
        window._transform_running = (SCENARIO, False, {})
        dialogs.expect("box", word("open"))
        window._transform_finished(result)
        (opened,) = window.latex_windows().values()
        assert isinstance(opened, LatexWindow) and opened.path == tex
    menu = QMenu()
    window.fill_latex_menu(menu, [SCENARIO])
    assert [action.text() for action in menu.actions()[0].menu().actions()] == ["Livre"]
    tex.unlink()
    menu.clear()
    window.fill_latex_menu(menu, [SCENARIO])
    assert menu.isEmpty()
