# -*- coding: utf-8 -*-
"""Raccourcis clavier selon le système (V0.9.4.8).

Sur macOS, Qt fait de « Ctrl » la touche ⌘ (Commande) : « Ctrl+S » y est
⌘S, et c'est bien. Mais les touches F1 à F12 demandent la touche fn sur la
plupart des Mac (certains portables n'en ont pas), et quatre raccourcis y
heurtent le système : ⌘Espace ouvre Spotlight (complétion), ⌘H masque
l'application (remplacer), ⌥← recule d'un mot (retour après un saut de
référence), et l'usage pour rétablir est ⇧⌘Z. ``shortcuts.sequences``
donne donc, sous macOS, l'équivalent habituel d'abord (⌘G, ⇧⌘V…), la touche
F ensuite quand elle ne gêne pas ; ailleurs, rien ne change.

``shortcuts.display`` écrit les raccourcis d'un texte de l'interface ou de
l'aide pour le système : sous macOS, avec les symboles ⌃ ⌥ ⇧ ⌘ dans l'ordre
d'Apple et les équivalents Mac, quelle que soit la langue (« Maj+F3 »,
« Strg+Leertaste », « Ctrl+クリック »…) ; ailleurs, tel quel."""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

import shortcuts
from shortcuts import ACTIONS, display, display_html, sequences

ROOT = Path(__file__).resolve().parents[1]


def test_nothing_changes_outside_macos():
    for action, (default, _mac) in ACTIONS.items():
        assert sequences(action, "win32") == default == sequences(action, "linux"), action
    assert display("Valider (F8), Ctrl+Maj+T, Alt+←", "linux") == "Valider (F8), Ctrl+Maj+T, Alt+←"


@pytest.mark.parametrize("action, mac", [
    ("help", ("Ctrl+?", "F1")),
    ("latin_dictionary", ("Ctrl+Shift+D",)),
    ("edit_paragraph", ("Ctrl+Return", "F2")),
    ("find_next", ("Ctrl+G", "F3")),
    ("find_previous", ("Ctrl+Shift+G", "Shift+F3")),
    ("reload_images", ("Ctrl+R", "F5")),
    ("validate", ("Ctrl+Shift+V", "F8")),
    ("go_to_reference", ("Ctrl+Meta+J", "F12")),
    ("reference_back", ("Ctrl+Meta+Left",)),
    ("completion", ("Meta+Space", "Alt+Esc")),
    ("replace", ("Ctrl+Alt+F",)),
    ("fold_current", ("Ctrl+Alt+Left",)),
    ("unfold_all", ("Ctrl+Alt+Shift+Right",)),
    ("redo", ("Ctrl+Shift+Z",)),
])
def test_macos_gets_the_usual_mac_keys(action, mac):
    assert sequences(action, "darwin") == mac


def test_no_two_actions_share_a_mac_shortcut():
    seen = {}
    for action in ACTIONS:
        for sequence in sequences(action, "darwin"):
            assert sequence not in seen, (sequence, action, seen.get(sequence))
            seen[sequence] = action


@pytest.mark.parametrize("text, mac", [
    ("Ctrl+S", "⌘S"), ("Ctrl+1", "⌘1"), ("Ctrl+E…", "⌘E…"), ("Ctrl+E-Konfiguration", "⌘E-Konfiguration"),
    ("Ctrl+Maj+L", "⇧⌘L"), ("Ctrl+Shift+T", "⇧⌘T"), ("Strg+Umschalt+T", "⇧⌘T"), ("Ctrl+Maiusc+T", "⇧⌘T"),
    ("F3", "⌘G"), ("Maj+F3", "⇧⌘G"), ("Shift+F3", "⇧⌘G"), ("Umschalt+F3", "⇧⌘G"),
    ("F1", "⌘?"), ("F2", "⌘↩"), ("F5", "⌘R"), ("F8", "⇧⌘V"), ("F12", "⌃⌘J"),
    ("Ctrl+?", "⇧⌘D"), ("Ctrl+H", "⌥⌘F"), ("Ctrl+Y", "⇧⌘Z"), ("Alt+←", "⌃⌘←"),
    ("Ctrl+Alt+F", "⌥⌘←"), ("Ctrl+Alt+Maj+F", "⌥⇧⌘→"), ("Ctrl+Alt+Shift+F", "⌥⇧⌘→"),
    ("Ctrl+Espace", "⌃ Espace"), ("Ctrl+Space", "⌃ Space"), ("Strg+Leertaste", "⌃ Leertaste"),
    ("Ctrl+Spazio", "⌃ Spazio"), ("Ctrl+Mezerník", "⌃ Mezerník"),
    ("Ctrl+clic", "⌘ clic"), ("Ctrl+click", "⌘ click"), ("Strg+Klick", "⌘ Klick"),
    ("Ctrl+kliknutí", "⌘ kliknutí"), ("Ctrl+щелчок", "⌘ щелчок"), ("Ctrl+クリックするか", "⌘ クリックするか"),
    ("Ctrl+Eの", "⌘Eの"),
])
def test_each_spelling_becomes_its_mac_form(text, mac):
    assert display(text, "darwin") == mac


def test_a_sentence_keeps_its_words():
    text = "Valider le XML courant contre le schéma RELAX NG du projet (F8) ; Rechercher dans l’aide (Ctrl+F)"
    assert display(text, "darwin") == ("Valider le XML courant contre le schéma RELAX NG du projet (⇧⌘V) ; "
                                       "Rechercher dans l’aide (⌘F)")
    for plain in ("Feuille F", "f. 12r", "F80", "XF3", "Ctrl", "U+FFFF", "{path}"):
        assert display(plain, "darwin") == plain


def test_html_tags_and_attributes_are_left_alone():
    html = '<p title="F8"><kbd>F3</kbd> et <a href="#F12">Ctrl+S</a></p>'
    assert display_html(html, "darwin") == '<p title="F8"><kbd>⌘G</kbd> et <a href="#F12">⌘S</a></p>'
    assert display_html(html, "linux") == html


def test_the_platform_can_be_set_for_the_tests(monkeypatch):
    monkeypatch.setattr(shortcuts, "PLATFORM", "darwin")
    assert sequences("find_next") == ("Ctrl+G", "F3") and display("F3") == "⌘G"
    monkeypatch.setattr(shortcuts, "PLATFORM", "linux")
    assert sequences("find_next") == ("F3",) and display("F3") == "F3"


def test_the_module_does_not_need_qt():
    tree = ast.parse((ROOT / "shortcuts.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [node.module or ""] if isinstance(node, ast.ImportFrom) else [a.name for a in node.names]
            assert not any(name.startswith("PySide6") for name in names)
