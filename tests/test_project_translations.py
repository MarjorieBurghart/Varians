# -*- coding: utf-8 -*-
"""Traductions propres à un projet (V0.9.4.8), sans Qt.

Les catalogues du dossier de traductions d'un projet (``translationsDir``,
« i18n » par défaut) passent avant ceux de Varians, clé par clé : c'est là
qu'on personnalise un texte. Jusqu'en V0.9.4.7, Varians y copiait tous ses
catalogues à la création du projet ; la copie masquait ensuite toute
correction de Varians (un projet ancien montrait « Base » et « Set as base
witness » au lieu de « Pivot » et « Set as pivot witness »).

- Un nouveau projet reçoit un dossier « i18n » vide.
- ``stale_copy`` reconnaît une ancienne copie complète (au moins 80 % des
  clés de Varians dans la langue de l'interface) qui masque au moins un
  texte de Varians ; une petite personnalisation, une copie identique, un
  dossier absent ou celui de Varians lui-même ne sont pas des copies à
  remplacer.
- ``set_aside`` renomme le dossier en « i18n-ancien-AAAAMMJJ » (rien n'est
  effacé : les personnalisations y restent) et en recrée un vide."""
from __future__ import annotations

import ast
import datetime
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

from project_translations import set_aside, stale_copy

ROOT = Path(__file__).resolve().parents[1]
INSTALLED = ROOT / "i18n"
TODAY = datetime.date(2026, 12, 15)


def _copy(folder):
    shutil.copytree(INSTALLED, folder)
    return folder


def _set(folder, language, key, value):
    path = folder / f"{language}.xml"
    tree = ET.parse(path)
    for string in tree.getroot().findall("string"):
        if string.get("key") == key:
            string.text = value
    tree.write(path, encoding="utf-8", xml_declaration=True)


def test_an_old_full_copy_that_hides_texts_is_found(tmp_path):
    folder = _copy(tmp_path / "i18n")
    _set(folder, "en", "project.witness.base", "Base")
    _set(folder, "en", "project.witness.set_base", "Set as base witness")
    found = stale_copy(folder, INSTALLED, "en")
    assert found is not None and found.hidden == 2 and found.language == "en"


def test_only_the_interface_language_counts(tmp_path):
    folder = _copy(tmp_path / "i18n")
    _set(folder, "en", "project.witness.base", "Base")
    assert stale_copy(folder, INSTALLED, "fr") is None
    assert stale_copy(folder, INSTALLED, "en").hidden == 1


def test_an_identical_copy_is_left_alone(tmp_path):
    assert stale_copy(_copy(tmp_path / "i18n"), INSTALLED, "en") is None


def test_a_small_customization_is_left_alone(tmp_path):
    folder = tmp_path / "i18n"
    folder.mkdir()
    (folder / "en.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<translations lang="en">'
        '<string key="project.witness.base">Reference</string></translations>', encoding="utf-8")
    assert stale_copy(folder, INSTALLED, "en") is None


def test_no_folder_an_empty_folder_or_varians_own_folder(tmp_path):
    assert stale_copy(tmp_path / "absent", INSTALLED, "en") is None
    (tmp_path / "vide").mkdir()
    assert stale_copy(tmp_path / "vide", INSTALLED, "en") is None
    assert stale_copy(INSTALLED, INSTALLED, "en") is None


def test_an_unreadable_catalog_is_not_a_copy(tmp_path):
    folder = tmp_path / "i18n"
    folder.mkdir()
    (folder / "en.xml").write_text("<translations", encoding="utf-8")
    assert stale_copy(folder, INSTALLED, "en") is None


def test_setting_aside_keeps_the_old_folder_and_leaves_an_empty_one(tmp_path):
    folder = _copy(tmp_path / "i18n")
    _set(folder, "en", "project.witness.base", "Base")
    kept = set_aside(folder, TODAY)
    assert kept == tmp_path / "i18n-ancien-20261215"
    assert "Base" in (kept / "en.xml").read_text(encoding="utf-8")
    assert folder.is_dir() and not any(folder.iterdir())
    again = set_aside(folder, TODAY)                       # le même jour : nom suivant
    assert again == tmp_path / "i18n-ancien-20261215-2"


def test_a_new_project_gets_an_empty_translations_folder(tmp_path):
    from project_management import create_portable_project
    edition = tmp_path / "edition.xml"
    edition.write_text('<TEI xmlns="http://www.tei-c.org/ns/1.0"><text><body><p/></body></text></TEI>',
                       encoding="utf-8")
    project = create_portable_project(tmp_path / "projet", "Essai", edition, [], "", ROOT)
    folder = project.parent / "i18n"
    assert folder.is_dir() and not list(folder.glob("*.xml"))


def test_the_module_does_not_need_qt():
    tree = ast.parse((ROOT / "project_translations.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [node.module or ""] if isinstance(node, ast.ImportFrom) else [a.name for a in node.names]
            assert not any(name.startswith("PySide6") for name in names)
