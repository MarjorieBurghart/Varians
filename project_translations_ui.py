# -*- coding: utf-8 -*-
"""Ancienne copie des traductions dans un projet : la question (V0.9.4.8).

À l'ouverture d'un projet dont le dossier de traductions garde une copie
complète des catalogues d'une version antérieure de Varians, qui masque des
textes corrigés depuis (``project_translations.stale_copy``), Varians demande,
une fois par projet :

- « Utiliser les traductions de Varians » : le dossier est mis de côté
  (``set_aside`` : renommé « i18n-ancien-AAAAMMJJ », rien n'est effacé), un
  dossier vide le remplace, les catalogues sont relus et l'interface est
  retraduite ; la barre d'état dit où est l'ancienne copie ;
- « Garder la copie du projet » : rien ne change, et le choix est retenu sur
  cet ordinateur pour ce projet (réglage ``projectTranslations/kept/…``).
"""
from __future__ import annotations

import hashlib

from PySide6.QtWidgets import QMessageBox

from app_context import HERE, _settings, current_i18n, error_message, tr as _t
from error_log import logger
from project_translations import aside_name, set_aside, stale_copy

INSTALLED_I18N = HERE / "i18n"


def _kept_key(project_path) -> str:
    digest = hashlib.sha1(str(project_path).encode("utf-8")).hexdigest()
    return f"projectTranslations/kept/{digest}"


def offer_update(window, today=None):
    """Pose la question si le projet de *window* garde une ancienne copie
    (voir le module) ; renvoie le dossier mis de côté, ou None."""
    project = getattr(window, "project", None)
    if project is None:
        return None
    i18n = current_i18n()
    folder = project.translations_dir
    found = stale_copy(folder, INSTALLED_I18N, i18n.language)
    settings = _settings()
    if found is None or settings.value(_kept_key(project.path), False, type=bool):
        return None
    kept_name = aside_name(folder, today).name
    box = QMessageBox(window)
    box.setIcon(QMessageBox.Icon.Question)
    box.setWindowTitle(_t("project.translations.stale.title"))
    box.setText(_t("project.translations.stale.text", count=found.hidden))
    box.setInformativeText(_t("project.translations.stale.question", folder=folder.name, kept=kept_name))
    update = box.addButton(_t("project.translations.update"), QMessageBox.ButtonRole.AcceptRole)
    box.addButton(_t("project.translations.keep"), QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(update)
    box.exec()
    if box.clickedButton() is not update:
        settings.setValue(_kept_key(project.path), True)
        return None
    try:
        kept = set_aside(folder, today)
    except OSError as exc:
        logger("interface").warning("Dossier des traductions non mis de côté : %s", folder, exc_info=True)
        QMessageBox.warning(window, _t("project.translations.stale.title"),
                            _t("project.translations.error", error=error_message(exc)))
        return None
    i18n.reload()
    retranslate = getattr(window, "retranslate_ui", None)
    if callable(retranslate):
        retranslate()
    window.statusBar().showMessage(_t("project.translations.updated", kept=kept.name), 15000)
    return kept
