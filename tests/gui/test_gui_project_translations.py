# -*- coding: utf-8 -*-
"""Ancienne copie des traductions dans un projet : question à l'ouverture (V0.9.4.8).

Jusqu'en V0.9.4.7, Varians copiait tous ses catalogues dans le dossier de
traductions de chaque nouveau projet ; cette copie, prioritaire, masquait ses
corrections (« Base » au lieu de « Pivot »). À l'ouverture d'un tel projet,
Varians demande, une fois par projet :
- « Utiliser les traductions de Varians » : le dossier est renommé
  « i18n-ancien-AAAAMMJJ » (rien n'est effacé), un dossier vide le remplace,
  l'interface est retraduite, la barre d'état le dit ;
- « Garder la copie du projet » : rien ne change, et la question n'est plus
  posée pour ce projet.
Une copie identique aux catalogues de Varians ne masque rien : pas de
question."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from PySide6.QtWidgets import QMessageBox

from app_context import tr

INSTALLED = Path(__file__).resolve().parents[2] / "i18n"


def _value(language, key):
    root = ET.parse(INSTALLED / f"{language}.xml").getroot()
    return next(s.text for s in root.findall("string") if s.get("key") == key)


def _make_old(project_xml):
    """Le catalogue français du projet tel qu'une ancienne version l'a copié."""
    path = Path(project_xml).parent / "i18n" / "fr.xml"
    tree = ET.parse(path)
    for string in tree.getroot().findall("string"):
        if string.get("key") == "project.witness.base":
            string.text = "Base"
        elif string.get("key") == "project.witness.set_base":
            string.text = "Définir comme témoin de base"
    tree.write(path, encoding="utf-8", xml_declaration=True)
    return path.parent


def _question(qtbot, dialogs):
    qtbot.waitUntil(lambda: any(kind == "box" for kind, *_ in dialogs.seen), timeout=5000)
    return next(item for item in dialogs.seen if item[0] == "box")


def test_the_varians_translations_can_replace_an_old_copy(open_window, example_project, dialogs, qtbot):
    folder = _make_old(example_project)
    dialogs.expect("box", QMessageBox.ButtonRole.AcceptRole)
    window = open_window(example_project)
    _, title, text = _question(qtbot, dialogs)
    assert title == tr("project.translations.stale.title") and "2" in text
    kept = [p for p in folder.parent.iterdir() if p.name.startswith("i18n-ancien-")]
    assert len(kept) == 1 and "Base" in (kept[0] / "fr.xml").read_text(encoding="utf-8")
    assert folder.is_dir() and not any(folder.iterdir())
    assert tr("project.witness.base") == _value("fr", "project.witness.base") == "Pivot"
    assert kept[0].name in window.statusBar().currentMessage()


def test_keeping_the_copy_is_remembered(open_window, example_project, dialogs, qtbot):
    folder = _make_old(example_project)
    dialogs.expect("box", QMessageBox.ButtonRole.RejectRole)
    open_window(example_project)
    _question(qtbot, dialogs)
    assert tr("project.witness.base") == "Base"                   # la copie du projet reste prioritaire
    assert not [p for p in folder.parent.iterdir() if p.name.startswith("i18n-ancien-")]
    open_window(example_project)                                  # rouverte : plus de question
    qtbot.wait(1500)
    assert sum(1 for kind, *_ in dialogs.seen if kind == "box") == 1


def test_an_identical_copy_asks_nothing(open_window, example_project, dialogs, qtbot):
    open_window(example_project)
    qtbot.wait(1500)
    assert not dialogs.seen
