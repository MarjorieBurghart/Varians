# -*- coding: utf-8 -*-
"""L'aide explique les raccourcis du Mac (V0.9.4.8), dans les sept langues.

Sous macOS, l'aide est réécrite à l'ouverture (``shortcuts.display_html``) :
la table des raccourcis y montre directement ⌘S, ⇧⌘V, ⌘G… Une note placée
juste après la table (``shortcuts-mac``) dit pourquoi : ⌘ tient la place de
Ctrl, les touches de fonction demandent fn et ont donc un équivalent, et
les raccourcis que macOS garde pour lui sont remplacés. Cette note n'écrit
aucun raccourci que la réécriture changerait (pas même « F1 », qui
deviendrait ⌘?) : elle se lit de même sur tous les systèmes."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

import shortcuts

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = ("fr", "en", "de", "ja", "cs", "it", "ru")
# Le mot de la barre d'espace dans la table de chaque langue.
SPACE = {"fr": "Espace", "en": "Space", "de": "Leertaste", "ja": "Space", "cs": "Mezerník",
         "it": "Spazio", "ru": "Space"}


def _page(language):
    return (ROOT / "help" / f"{language}.html").read_text(encoding="utf-8")


def _note(page):
    match = re.search(r'<p id="shortcuts-mac">(.*?)</p>', page, re.S)
    assert match, "note shortcuts-mac absente"
    return match.group(1)


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_note_follows_the_shortcut_table(language):
    page = _page(language)
    table_end = page.index("</table>", page.index('<h3 id="shortcuts">')) + len("</table>")
    assert page[table_end:].lstrip().startswith('<p id="shortcuts-mac">')


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_note_names_the_mac_keys_and_their_equivalents(language):
    note = _note(_page(language))
    for symbol in ("⌘", "⌥", "⇧", "⌃", "fn"):
        assert symbol in note, symbol
    for equivalent in ("⌘G", "⇧⌘V", "⌥⌘F", "⌃⌘←", "⇧⌘Z", f"⌃ {SPACE[language]}"):
        assert equivalent in note, equivalent


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_note_reads_the_same_on_every_system(language):
    note = _note(_page(language))
    assert shortcuts.display(note, "darwin") == note


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_help_on_a_mac_shows_no_windows_shortcut(language):
    page = shortcuts.display_html(_page(language), "darwin")
    _note(page)
    text = re.sub(r"<[^>]*>", " ", page)
    left = re.findall(r"\b(?:Ctrl|Strg|Alt|Shift|Maj|Umschalt|Maiusc)\s*\+|(?<![\w-])F1?\d\b", text)
    assert not left
