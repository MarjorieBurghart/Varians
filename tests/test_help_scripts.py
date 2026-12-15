# -*- coding: utf-8 -*-
"""L'aide explique les écritures non latines (V0.9.4.8), dans les sept langues.

Section « scripts » du chapitre « Éditer le XML », avant la recherche XPath :
sens des paragraphes dans l'aperçu et le viewer, XML source orienté de
gauche à droite, recherche sans diacritiques, ordre des pages d'un témoin,
écriture verticale du viewer web (l'aperçu restant horizontal), polices. La
liste « Rechercher et remplacer » présente l'option « à=a » (``search-marks``).
Les noms des réglages sont ceux de l'interface, dans chaque langue."""
from __future__ import annotations

import html as htmlmod
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = ("fr", "en", "de", "ja", "cs", "it", "ru")


def _page(language):
    return (ROOT / "help" / f"{language}.html").read_text(encoding="utf-8")


def _catalog(language):
    root = ET.parse(ROOT / "i18n" / f"{language}.xml").getroot()
    return {string.get("key"): htmlmod.escape(string.text or "", quote=False) for string in root.findall("string")}


def _section(page, anchor):
    start = page.index(f'<section id="{anchor}">')
    return page[start:page.index("</section>", start)]


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_section_comes_before_the_xpath_search(language):
    page = _page(language)
    assert page.index('<section id="search-replace">') < page.index('<section id="scripts">') \
        < page.index('<section id="xpath-search">')


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_settings_are_named_as_in_the_interface(language):
    section = _section(_page(language), "scripts")
    catalog = _catalog(language)
    for key in ("search.marks", "project.witness.page_order", "project.web_writing", "viewer.vertical"):
        assert catalog[key] in section, (language, key)
    assert "à=a" in section and "U+FFFF" in section and 'href="#search-replace"' in section


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_search_option_is_listed_with_the_others(language):
    section = _section(_page(language), "search-replace")
    item = re.search(r'<li id="search-marks">(.*?)</li>', section, re.S)
    assert item, language
    assert _catalog(language)["search.marks"] in item.group(1) and "à=a" in item.group(1)
    assert 'href="#scripts"' in item.group(1)
