# -*- coding: utf-8 -*-
"""« Installer Tectonic » (``latex_install``) : le téléchargement, avec une
fenêtre de progression et Annuler. La proposition est dans la boîte d'erreur
d'un scénario (``transform_ui``), quand aucun LaTeX n'est installé."""
from __future__ import annotations

import threading

import shiboken6
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox, QProgressDialog

import latex_install
from app_context import tr as _t
from tei_stylesheets_ui import _Task

TITLE = "Tectonic"


def install(window, done):
    """Installe Tectonic, puis appelle ``done()`` si c'est fait ; un échec est dit."""
    cancel = threading.Event()
    progress = QProgressDialog(_t("transform.tectonic.downloading"), _t("common.cancel"), 0, 0, window)
    progress.setObjectName("tectonicProgress")
    progress.setWindowTitle(TITLE)
    progress.setMinimumWidth(460)
    progress.setWindowModality(Qt.WindowModality.WindowModal)
    progress.setMinimumDuration(0)
    progress.setAutoClose(False)
    progress.setAutoReset(False)
    progress.canceled.connect(cancel.set)                       # Annuler
    progress.rejected.connect(cancel.set)                       # Échap
    progress.show()

    def step(received, total):
        if shiboken6.isValid(progress) and total > 0:
            progress.setRange(0, total)
            progress.setValue(min(received, total))

    def finished(_path, error):
        if shiboken6.isValid(progress):
            progress.canceled.disconnect()
            progress.close()
            progress.deleteLater()
        if not shiboken6.isValid(window):
            return
        if error is None:
            done()
        elif error.code == "cancelled":
            window.statusBar().showMessage(_t("transform.tectonic.cancelled"), 8000)
        elif error.code == "digest_mismatch":
            QMessageBox.warning(window, TITLE, _t("transform.tectonic.digest"))
        else:
            QMessageBox.warning(window, TITLE, _t("transform.tectonic.failed", detail=error.detail or error.code))

    return _Task(lambda report: latex_install.install(report, cancel.is_set), finished, step).start()
