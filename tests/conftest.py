# -*- coding: utf-8 -*-
"""Réglages communs aux tests.

Les TEI Stylesheets (V0.9.2.2) s'installent au premier usage dans le dossier
de données de l'utilisateur : pendant les tests, ce dossier est remplacé par
un dossier temporaire commun à la session (``VARIANS_TEI_STYLESHEETS``), où
l'archive livrée n'est extraite qu'une fois. Les tests de l'interface
(tests/gui/conftest.py) font de même. Les squelettes TEI téléchargés
(tei_templates) vont de même dans un dossier temporaire, vide : les
squelettes livrés servent, sauf dans les tests qui en installent.
"""
from __future__ import annotations

import os

import pytest


@pytest.fixture(autouse=True, scope="session")
def tei_stylesheets_library(tmp_path_factory):
    folder = tmp_path_factory.mktemp("tei-stylesheets")
    previous = os.environ.get("VARIANS_TEI_STYLESHEETS")
    os.environ["VARIANS_TEI_STYLESHEETS"] = str(folder)
    yield folder
    if previous is None:
        os.environ.pop("VARIANS_TEI_STYLESHEETS", None)
    else:
        os.environ["VARIANS_TEI_STYLESHEETS"] = previous


@pytest.fixture(autouse=True, scope="session")
def tei_templates_library(tmp_path_factory):
    folder = tmp_path_factory.mktemp("tei-templates")
    previous = os.environ.get("VARIANS_TEI_TEMPLATES")
    os.environ["VARIANS_TEI_TEMPLATES"] = str(folder)
    yield folder
    if previous is None:
        os.environ.pop("VARIANS_TEI_TEMPLATES", None)
    else:
        os.environ["VARIANS_TEI_TEMPLATES"] = previous


@pytest.fixture(autouse=True)
def shortcuts_of_windows_and_linux(monkeypatch):
    """V0.9.4.8 : les tests attendent les raccourcis de Windows et de Linux
    (F3, Ctrl+H…), même dans la CI sous macOS ; les règles de macOS ont leurs
    propres tests, qui mettent ``shortcuts.PLATFORM`` à « darwin »."""
    import shortcuts
    monkeypatch.setattr(shortcuts, "PLATFORM", "linux")
