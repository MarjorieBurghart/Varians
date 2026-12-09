# -*- coding: utf-8 -*-
"""Sens d'écriture d'un texte (V0.9.4.8), sans Qt.

``base_direction`` donne le sens d'un paragraphe d'après l'écriture de la
plupart de ses lettres (classes bidirectionnelles fortes d'Unicode : L de
gauche à droite, R et AL de droite à gauche) ; à égalité, d'après la
première. Chiffres, ponctuation, espaces et symboles (le crayon ✎ de
l'aperçu) ne comptent pas. La majorité plutôt que la première lettre (règle
de ``dir="auto"``) : un paragraphe arabe qui commence par un repère de page
en lettres latines (« [12r] ») reste de droite à gauche. L'aperçu s'en sert
pour orienter les paragraphes en arabe, en hébreu, en syriaque…, quelle que
soit la feuille XSLT de la vue ; la visionneuse web aussi, pour chaque bloc
du texte de lecture.

Le chinois et le japonais sont, pour Unicode, des écritures de gauche à
droite : leur écriture en colonnes verticales est une mise en page (la
visionneuse web la propose), pas un sens bidirectionnel.
"""
from __future__ import annotations

import unicodedata

# Classes bidirectionnelles fortes : L (gauche à droite), R et AL (droite à
# gauche ; AL : lettres arabes).
_RIGHT_TO_LEFT = frozenset(("R", "AL"))


def base_direction(text: str) -> str | None:
    """``"rtl"`` ou ``"ltr"`` selon l'écriture de la plupart des lettres de
    *text* (à égalité, de la première) ; None s'il n'en contient aucune."""
    first = None
    balance = 0
    for char in text or "":
        kind = unicodedata.bidirectional(char)
        if kind in _RIGHT_TO_LEFT:
            balance += 1
            first = first or "rtl"
        elif kind == "L":
            balance -= 1
            first = first or "ltr"
    if balance > 0:
        return "rtl"
    if balance < 0:
        return "ltr"
    return first
