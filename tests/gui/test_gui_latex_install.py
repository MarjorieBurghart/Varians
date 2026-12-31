# -*- coding: utf-8 -*-
"""Aucun LaTeX : la boîte d'erreur du scénario propose d'installer Tectonic."""
from __future__ import annotations

import threading

import pytest
from PySide6.QtWidgets import QMessageBox, QProgressDialog, QPushButton

import latex_install
import tei_stylesheets_ui
from app_context import tr
from project_config import TransformScenario
from tei_stylesheets import LibraryError
from xslt_engines import TransformResult

ROLE = QMessageBox.ButtonRole
SCENARIO = TransformScenario("Livre", "rendering/livre.xsl", "publications/livre.pdf", package="pdf")


@pytest.fixture
def without_latex(open_window, sermons_project, monkeypatch):
    """Rend ``(fenêtre, échec, relances)`` ; ``échec()`` livre « latex_missing »."""
    window, started = open_window(sermons_project), []
    monkeypatch.setattr(latex_install, "archive", lambda: ("x.zip", "0"))
    monkeypatch.setattr(window, "run_transform_scenario", lambda *args: started.append(args))

    def fail(code="latex_missing"):
        window._transform_running = (SCENARIO, False, {})
        window._transform_finished(TransformResult(False, error_code=code, error="livre.tex"))
    return window, fail, started


def _wait(qtbot):
    qtbot.waitUntil(lambda: not tei_stylesheets_ui.busy(), timeout=20_000)
    qtbot.wait(20)


def test_tectonic_is_installed_then_the_scenario_resumes(without_latex, dialogs, qtbot, monkeypatch):
    _window, fail, started = without_latex
    monkeypatch.setattr(latex_install, "install", lambda progress, cancel: progress(1, 2))
    dialogs.expect("box", ROLE.AcceptRole)
    fail()
    _wait(qtbot)
    assert started == [(SCENARIO, False)]


def test_nothing_is_downloaded_without_consent(without_latex, dialogs, monkeypatch):
    _window, fail, started = without_latex
    monkeypatch.setattr(latex_install, "install", lambda *args: pytest.fail("téléchargé"))
    dialogs.expect("box", ROLE.RejectRole)
    fail()
    dialogs.expect("box", tr("common.close"))                        # une autre erreur : rien à installer
    fail("latex_failed")
    monkeypatch.setattr(latex_install, "archive", lambda: None)      # pas de Tectonic pour cet ordinateur
    dialogs.expect("box", ROLE.RejectRole)
    fail()
    assert not tei_stylesheets_ui.busy() and started == []


@pytest.mark.parametrize("code, message", [("network", "transform.tectonic.failed"),
                                           ("digest_mismatch", "transform.tectonic.digest")])
def test_a_failed_download_is_told(without_latex, dialogs, qtbot, monkeypatch, code, message):
    def install(_progress, _cancel):
        raise LibraryError(code, "hors ligne")
    _window, fail, started = without_latex
    monkeypatch.setattr(latex_install, "install", install)
    dialogs.expect("box", ROLE.AcceptRole)
    dialogs.expect("warning")
    fail()
    _wait(qtbot)
    assert dialogs.seen[-1][2] == tr(message, detail="hors ligne") and started == []


def test_the_download_can_be_cancelled(without_latex, dialogs, qtbot, monkeypatch):
    def install(_progress, cancel):
        for _ in range(1000):
            if cancel():
                raise LibraryError("cancelled")
            pause.wait(0.01)
        raise AssertionError("jamais annulé")
    pause = threading.Event()
    window, fail, started = without_latex
    monkeypatch.setattr(latex_install, "install", install)
    dialogs.expect("box", ROLE.AcceptRole)
    fail()
    window.findChild(QProgressDialog, "tectonicProgress").findChild(QPushButton).click()
    _wait(qtbot)
    assert window.statusBar().currentMessage() == tr("transform.tectonic.cancelled") and started == []
