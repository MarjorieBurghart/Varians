# -*- coding: utf-8 -*-
"""L'aide décrit le dossier de traductions d'un projet (V0.9.4.8), sept langues.

Le paragraphe ``project-translations`` remplace l'ancien conseil (« remplacez
ses fichiers par ceux de Varians ») : le dossier i18n/ d'un projet sert aux
personnalisations et naît vide ; une copie complète faite par une version
antérieure masquait les corrections de Varians, qui propose une fois de la
mettre de côté (i18n-ancien-AAAAMMJJ)."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = ("fr", "en", "de", "it", "cs", "ru", "ja")


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_translations_folder_is_explained(language):
    page = (ROOT / "help" / f"{language}.html").read_text(encoding="utf-8")
    match = re.search(r'<p id="project-translations">(.*?)</p>', page, re.S)
    assert match, language
    paragraph = match.group(1)
    assert "<code>i18n/</code>" in paragraph and "<code>i18n-ancien-" in paragraph
    assert page.count("<code>i18n/</code>") == page.count("<code>i18n/</code>", match.start(), match.end())
