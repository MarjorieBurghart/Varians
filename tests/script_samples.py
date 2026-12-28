# -*- coding: utf-8 -*-
"""Échantillons de textes en écritures non latines (V0.9.4.8), pour les tests.

Arabe et hébreu s'écrivent de droite à gauche ; chinois et japonais, de
gauche à droite à l'horizontale, ou en colonnes verticales lues de droite à
gauche. Le chinois et le japonais contiennent chacun un caractère au-delà de
U+FFFF (𠀀 U+20000, 𠮷 U+20BB7) : Qt les compte pour deux positions, Python
pour une (``text_search.Utf16Positions``).
"""
from __future__ import annotations

ARABIC = "قال الشيخ الرئيس"
ARABIC_VOCALISED = "قَالَ الشَّيْخُ الرَّئِيسُ"
HEBREW = "בראשית ברא אלהים"
HEBREW_POINTED = "בְּרֵאשִׁית בָּרָא אֱלֹהִים"
CHINESE = "子曰學而時習之𠀀不亦說乎"
JAPANESE = "𠮷野家の春はあけぼの"

ASTRAL = ("𠀀", "𠮷")

# Un paragraphe par langue, à placer dans le <body> d'une édition de test.
PARAGRAPHS = (
    f'<p xml:lang="ar">{ARABIC} <hi rend="b">والحمد</hi> لله.</p>\n'
    f'<p xml:lang="he">{HEBREW} את <hi rend="b">השמים</hi>.</p>\n'
    f'<p xml:lang="zh">{CHINESE} <hi rend="b">有朋</hi>自遠方來</p>\n'
    f'<p xml:lang="ja">{JAPANESE}、<hi rend="b">やうやう</hi>白くなりゆく</p>\n'
)


def with_samples(edition_text: str) -> str:
    """L'édition, avec les quatre paragraphes au début de son ``<body>``."""
    return edition_text.replace("<body>", "<body>\n" + PARAGRAPHS, 1)
