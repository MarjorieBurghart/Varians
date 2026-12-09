# -*- coding: utf-8 -*-
"""Sens d'écriture d'un texte (V0.9.4.8).

``text_direction.base_direction`` donne le sens d'un paragraphe d'après
l'écriture de la plupart de ses lettres (classes bidirectionnelles fortes
d'Unicode) ; à égalité, d'après la première. Les chiffres, la ponctuation,
les espaces et les symboles (le crayon ✎ de l'aperçu) ne comptent pas. Un
paragraphe arabe qui commence par un repère de page en lettres latines
(« [12r] ») reste donc de droite à gauche. Le chinois et le japonais sont,
pour Unicode, des écritures de gauche à droite (leur écriture verticale est
une mise en page, pas un sens bidirectionnel)."""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

import script_samples as samples
from text_direction import base_direction

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("text, expected", [
    (samples.ARABIC, "rtl"),
    (samples.ARABIC_VOCALISED, "rtl"),
    (samples.HEBREW, "rtl"),
    (samples.HEBREW_POINTED, "rtl"),
    (samples.CHINESE, "ltr"),
    (samples.JAPANESE, "ltr"),
    ("Incipit liber primus", "ltr"),
])
def test_the_script_of_the_letters_decides(text, expected):
    assert base_direction(text) == expected


@pytest.mark.parametrize("prefix", ["✎ ", "12. ", "« ", " \n\t", "(", "⁠"])
def test_neutral_characters_do_not_decide(prefix):
    assert base_direction(prefix + samples.ARABIC) == "rtl"
    assert base_direction(prefix + "Incipit") == "ltr"


def test_the_majority_of_letters_decides():
    assert base_direction("[12r] " + samples.ARABIC) == "rtl"
    assert base_direction("[f. 3v] " + samples.HEBREW) == "rtl"
    assert base_direction("Avicenna dixit : الشيخ.") == "ltr"
    assert base_direction(samples.ARABIC + " Avicenna") == "rtl"


def test_on_a_tie_the_first_letter_decides():
    assert base_direction("ab אב") == "ltr"
    assert base_direction("אב ab") == "rtl"


@pytest.mark.parametrize("text", ["", "   ", "12, 13.", "✎ — !"])
def test_no_letter_no_direction(text):
    assert base_direction(text) is None


def test_the_samples_hold_characters_beyond_the_basic_plane():
    for char in samples.ASTRAL:
        assert ord(char) > 0xFFFF
        assert char in samples.PARAGRAPHS


def test_the_module_does_not_need_qt():
    tree = ast.parse((ROOT / "text_direction.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [node.module or ""] if isinstance(node, ast.ImportFrom) else [a.name for a in node.names]
            assert not any(name.startswith("PySide6") for name in names)
