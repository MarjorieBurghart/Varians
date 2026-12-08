# -*- coding: utf-8 -*-
"""Sens d'écriture d'un texte (V0.9.4.8), sans Qt.

``base_direction`` donne le sens d'un paragraphe comme ``dir="auto"`` dans
un navigateur : celui de son premier caractère « fort » au sens de
l'algorithme bidirectionnel d'Unicode, c'est-à-dire de sa première lettre.
Chiffres, ponctuation, espaces et symboles (le crayon ✎ de l'aperçu, les
repères de ligne) ne décident rien. L'aperçu s'en sert pour orienter de
droite à gauche les paragraphes en arabe, en hébreu, en syriaque…, quelle que
soit la feuille XSLT de la vue.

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
    """``"rtl"`` ou ``"ltr"`` selon la première lettre de *text* ; None s'il
    n'en contient aucune."""
    for char in text or "":
        kind = unicodedata.bidirectional(char)
        if kind in _RIGHT_TO_LEFT:
            return "rtl"
        if kind == "L":
            return "ltr"
    return None
