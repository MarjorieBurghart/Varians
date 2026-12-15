# -*- coding: utf-8 -*-
"""L'aide explique Ctrl+? dans une balise TEI (V0.9.4.8), dans les sept langues.

Juste après le paragraphe du dictionnaire latin, un paragraphe
``tei-element-page`` dit que, le curseur dans la balise d'un élément TEI
(exemple : <lb/>), hors de la valeur d'un attribut, Ctrl+? ouvre la page de
l'élément dans les Guidelines de la TEI ; la ligne Ctrl+? de la table des
raccourcis le dit aussi."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = ("fr", "en", "de", "it", "cs", "ru", "ja")


def _page(language):
    return (ROOT / "help" / f"{language}.html").read_text(encoding="utf-8")


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_paragraph_follows_the_dictionary(language):
    page = _page(language)
    dictionary = re.search(r"<p><strong>[^<]+</strong> <kbd>Ctrl\+\?</kbd>.*?</p>", page)
    assert dictionary, language
    following = page[dictionary.end():].lstrip()
    assert following.startswith('<p id="tei-element-page">'), language
    paragraph = following[:following.index("</p>")]
    assert "<kbd>Ctrl+?</kbd>" in paragraph and "<code>&lt;lb/&gt;</code>" in paragraph
    assert "TEI" in paragraph


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_shortcut_table_mentions_the_tei_page(language):
    row = re.search(r"<tr><td>Ctrl\+\?</td><td>(.*?)</td></tr>", _page(language))
    assert row and "TEI" in row.group(1), language
