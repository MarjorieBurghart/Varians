# -*- coding: utf-8 -*-
"""Recherche sans tenir compte des signes diacritiques (V0.9.4.8).

Option « Ignorer les diacritiques » (``SearchOptions.ignore_marks``), en
recherche simple : le texte et le texte cherché sont comparés sans leurs
signes diacritiques (voyelles arabes, points-voyelles hébreux, accents,
dakuten japonais…), sans le tatwil arabe, et les formes pleine chasse ou
demi-chasse valent les formes ordinaires (ＡＢＣ = ABC, ｶﾀｶﾅ = カタカナ).
L'occurrence trouvée est rendue sur le texte d'origine, avec ses signes, y
compris ceux qui suivent sa dernière lettre. Avec une expression régulière,
l'option est sans effet : l'expression décide seule."""
from __future__ import annotations

import pytest

import script_samples as samples
from text_search import SearchOptions, find_spans, match_at, replacements

MARKS = SearchOptions(ignore_marks=True)


def _found(text, query, options=MARKS):
    return [text[start:end] for start, end in find_spans(text, query, options)]


def test_arabic_vowels_are_ignored():
    assert _found(samples.ARABIC_VOCALISED, "الشيخ") == ["الشَّيْخُ"]
    assert _found(samples.ARABIC_VOCALISED, "الشيخ", SearchOptions()) == []


def test_hebrew_points_are_ignored():
    assert _found(samples.HEBREW_POINTED, "בראשית") == ["בְּרֵאשִׁית"]


def test_the_arabic_tatweel_is_ignored():
    assert _found("قال الشيـــخ", "الشيخ") == ["الشيـــخ"]


@pytest.mark.parametrize("text", ["Église", "église", "Église", "eglise"])
def test_latin_accents_are_ignored_whatever_the_form(text):
    assert _found(text, "eglise") == [text]
    assert _found(text, "Église") == [text]


def test_the_case_option_still_applies():
    assert _found("Église", "eglise", SearchOptions(case_sensitive=True, ignore_marks=True)) == []
    assert _found("église", "eglise", SearchOptions(case_sensitive=True, ignore_marks=True)) == ["église"]


def test_full_width_and_half_width_forms_match_the_ordinary_ones():
    assert _found("ＡＢＣ１２", "abc12") == ["ＡＢＣ１２"]
    assert _found("abc12", "ＡＢＣ") == ["abc"]
    assert _found("ｶﾀｶﾅ", "カタカナ") == ["ｶﾀｶﾅ"]


def test_japanese_voicing_marks_are_diacritics_too():
    # Les textes anciens omettent souvent le dakuten : « はし » trouve « ばし ».
    assert _found("やまばし", "はし") == ["ばし"]


def test_positions_are_those_of_the_original_text():
    text = samples.CHINESE + " " + samples.ARABIC_VOCALISED
    [(start, end)] = find_spans(text, "الرئيس", MARKS)
    assert text[start:end] == "الرَّئِيسُ"
    assert end == len(text)


def test_without_the_option_nothing_changes():
    assert _found("Église", "eglise", SearchOptions()) == []
    assert _found("aaa", "aa", SearchOptions()) == ["aa", "aa"]
    assert _found("aaa", "aa") == ["aa", "aa"]


def test_a_regular_expression_ignores_the_option():
    assert _found("Église", "eglise", SearchOptions(regex=True, ignore_marks=True)) == []
    assert _found("Église", "[ÉE]glise", SearchOptions(regex=True, ignore_marks=True)) == ["Église"]


def test_replacements_cover_the_marks():
    edits = replacements(samples.ARABIC_VOCALISED, "الشيخ", "X", MARKS)
    assert len(edits) == 1
    start, end, value = edits[0]
    assert samples.ARABIC_VOCALISED[start:end] == "الشَّيْخُ" and value == "X"


def test_match_at_recognises_a_found_occurrence():
    text = "Une église, une Église."
    spans = find_spans(text, "eglise", MARKS)
    assert len(spans) == 2
    for start, end in spans:
        assert match_at(text, start, end, "eglise", MARKS)
    assert not match_at(text, spans[0][0] + 1, spans[0][1], "eglise", MARKS)


def test_skipped_characters_are_invisible_to_the_search():
    # L'aperçu met un U+2060 (WORD JOINER) dans un mot coupé par une ligne.
    assert find_spans("ab⁠cd", "abcd", SearchOptions(), skip="⁠") == [(0, 5)]
    assert find_spans("ab⁠cd", "abcd", SearchOptions()) == []
