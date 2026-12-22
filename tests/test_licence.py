# -*- coding: utf-8 -*-
"""Licence de Varians : la GNU GPL, version 3 ou toute version ultérieure
(choix de l'utilisatrice, décembre 2026 : une licence approuvée par l'OSI,
pour la signature gratuite de SignPath, et autorisée pour le code des
administrations françaises).

Le texte est à la racine du dépôt (``LICENSE``, que GitHub reconnaît), et la
licence est dite dans README.txt, dans les sept LISEZMOI des archives et dans
l'aide (fin de la présentation), dans les sept langues. Les composants livrés
gardent leur propre licence (``packaging/licences``)."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = ["fr", "en", "de", "it", "cs", "ru", "ja"]
READMES = ["LISEZMOI.txt", "README.txt", "LIESMICH.txt", "LEGGIMI.txt", "README-cs.txt", "README-ru.txt",
           "README-ja.txt"]


def test_the_licence_text_is_at_the_root_of_the_repository():
    licence = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert licence.lstrip().startswith("GNU GENERAL PUBLIC LICENSE")
    assert "Version 3, 29 June 2007" in licence[:200]
    # Le même texte que celui joint aux archives.
    assert licence == (ROOT / "packaging" / "licences" / "GPL-3.0.txt").read_text(encoding="utf-8")


def test_the_readme_states_the_licence():
    readme = (ROOT / "README.txt").read_text(encoding="utf-8")
    section = readme[readme.index("\nLICENCE\n-------"):]
    section = section[:section.index("\n\n\n") if "\n\n\n" in section else None]
    assert "GNU GPL" in section and "version 3" in section and "LICENSE" in section


@pytest.mark.parametrize("name", READMES)
def test_each_readme_of_the_archives_states_the_licence(name):
    text = (ROOT / "packaging" / "readme" / name).read_text(encoding="utf-8")
    # « GNU GPL » : la licence de Varians, non la LGPL de Qt.
    assert "GNU GPL" in text and "licences/GPL-3.0.txt" in text


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_help_states_the_licence(language):
    text = (ROOT / "help" / f"{language}.html").read_text(encoding="utf-8")
    presentation = text[text.index('id="presentation"'):text.index('id="quickstart"')]
    assert re.search(r'<h3 id="licence">[^<]+</h3>\s*<p>[^<]*GNU GPL', presentation), language
