# -*- coding: utf-8 -*-
"""Recherche et remplacement dans le XML et le fragment (V0.9.2.8), sans Qt.

La recherche est littérale ou par expression régulière (``re`` de Python),
casse respectée ou non :

- littérale, elle garde les occurrences qui se chevauchent (« aa » deux
  fois dans « aaa »), comme avant la 0.9.2.8 ;
- par expression régulière, ``^`` et ``$`` valent pour chaque ligne et une
  correspondance vide n'est pas une occurrence.

Les remplacements ne se chevauchent pas. Un texte de remplacement est mis
tel quel en recherche littérale ; avec une expression régulière, il peut
reprendre ses groupes (``\\1``, ``\\g<nom>``) et écrire ``\\n``.

Option « Ignorer les diacritiques » (V0.9.4.8, ``ignore_marks``), en
recherche simple : le texte et le texte cherché sont comparés repliés
(``fold``) : décomposés (NFKD, qui ramène aussi les formes pleine chasse et
demi-chasse aux formes ordinaires), sans leurs signes diacritiques (voyelles
arabes, points-voyelles hébreux, accents, dakuten japonais…) ni le tatwil
arabe. L'occurrence est rendue sur le texte d'origine, avec les signes qui
suivent sa dernière lettre. Avec une expression régulière, l'option est sans
effet : l'expression décide seule (et ses groupes restent ceux du texte).

Les positions sont celles de Python (une par caractère). Qt compte en
UTF-16 : un caractère au-delà de U+FFFF y occupe deux positions
(``Utf16Positions`` passe des unes aux autres).
"""
from __future__ import annotations

import re
import unicodedata
from bisect import bisect_left, bisect_right
from dataclasses import dataclass

# Les caractères au-delà de U+FFFF : deux positions dans Qt.
_ASTRAL = re.compile("[\U00010000-\U0010FFFF]")


@dataclass(frozen=True)
class SearchOptions:
    """Options d'une recherche : « Respecter la casse », « Expressions
    régulières » et « Ignorer les diacritiques » (V0.9.4.8 ; recherche
    simple seulement)."""
    case_sensitive: bool = False
    regex: bool = False
    ignore_marks: bool = False


# Effacé aussi quand on ignore les diacritiques : le tatwil (allongement arabe).
_ERASED = frozenset("\u0640")


def _vanishes(char: str) -> bool:
    """Vrai si *char* disparaît du texte replié (diacritique, tatwil)."""
    return char in _ERASED or all(unicodedata.category(part) == "Mn"
                                  for part in unicodedata.normalize("NFKD", char))


def fold(text: str, marks: bool = True, skip: str = "") -> tuple[str, list[int]]:
    """``(texte replié, origine)`` : *text* sans les caractères de *skip* et,
    avec *marks*, décomposé (NFKD) sans ses diacritiques ni le tatwil ;
    ``origine[i]`` est la position, dans *text*, du caractère qui a donné le
    i-ème caractère replié."""
    out, origin = [], []
    for index, char in enumerate(text):
        if char in skip:
            continue
        if not marks:
            out.append(char)
            origin.append(index)
            continue
        if char in _ERASED:
            continue
        for part in unicodedata.normalize("NFKD", char):
            if unicodedata.category(part) != "Mn":
                out.append(part)
                origin.append(index)
    return "".join(out), origin


class SearchError(ValueError):
    """Expression (``pattern_invalid``) ou texte de remplacement
    (``template_invalid``) incorrect ; *detail* est le message de ``re``."""

    def __init__(self, code: str, detail: str):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail


def compile_search(query: str, options: SearchOptions) -> re.Pattern:
    """Motif de *query* : le texte échappé en recherche littérale, sinon
    l'expression avec ``re.MULTILINE`` ; ``re.IGNORECASE`` si la casse n'est
    pas respectée. Une expression incorrecte lève ``SearchError``
    (``pattern_invalid``)."""
    flags = 0 if options.case_sensitive else re.IGNORECASE
    if not options.regex:
        return re.compile(re.escape(query), flags)
    try:
        return re.compile(query, flags | re.MULTILINE)
    except re.error as exc:
        raise SearchError("pattern_invalid", str(exc)) from exc


def find_spans(text: str, query: str, options: SearchOptions = SearchOptions(), *,
               skip: str = "") -> list[tuple[int, int]]:
    """Les occurrences ``(début, fin)`` de *query* dans *text*. Les
    caractères de *skip* sont invisibles à la recherche (l'aperçu y met le
    U+2060 des mots coupés par une ligne)."""
    if not query:
        return []
    marks = options.ignore_marks and not options.regex
    if marks or skip:
        return _folded_spans(text, query, options, marks, skip)
    pattern = compile_search(query, options)
    if options.regex:
        return [match.span() for match in pattern.finditer(text) if match.end() > match.start()]
    spans = []
    match = pattern.search(text)
    while match is not None:
        spans.append(match.span())
        match = pattern.search(text, match.start() + 1)
    return spans


def _folded_spans(text, query, options, marks, skip):
    """``find_spans`` sur les textes repliés (``fold``), rendue sur *text* :
    une occurrence s'étend aux diacritiques qui suivent sa dernière lettre."""
    folded, origin = fold(text, marks, skip)
    wanted, _origin = fold(query, marks, skip)
    if not wanted:
        return []
    plain = SearchOptions(case_sensitive=options.case_sensitive, regex=options.regex)
    spans = []
    for start, end in find_spans(folded, wanted, plain):
        first, last = origin[start], origin[end - 1] + 1
        while marks and last < len(text) and _vanishes(text[last]) and text[last] not in skip:
            last += 1
        if not spans or spans[-1] != (first, last):
            spans.append((first, last))
    return spans


def match_at(text: str, start: int, end: int, query: str, options: SearchOptions):
    """La correspondance de *query* qui occupe exactement ``text[start:end]``,
    ou None (l'occurrence surlignée a changé, ou n'est plus à sa place).
    Sans diacritiques (recherche simple) : True plutôt qu'une correspondance."""
    if not query or not 0 <= start < end <= len(text):
        return None
    if options.ignore_marks and not options.regex:
        return True if (0, end - start) in find_spans(text[start:end], query, options) else None
    # Dans tout le texte : ^, $ et \b voient ce qui entoure l'occurrence.
    match = compile_search(query, options).match(text, start)
    return match if match is not None and match.end() == end else None


def replacement_for(match: re.Match, template: str, options: SearchOptions) -> str:
    """Texte qui remplace *match* : *template* tel quel en recherche
    littérale, sinon développé avec les groupes de l'expression (``\\1``,
    ``\\g<nom>``) ; un groupe absent ou mal écrit lève ``SearchError``
    (``template_invalid``)."""
    if not options.regex:
        return template
    try:
        return match.expand(template)
    except (re.error, IndexError) as exc:
        raise SearchError("template_invalid", str(exc)) from exc


def replacements(text: str, query: str, template: str,
                 options: SearchOptions = SearchOptions()) -> list[tuple[int, int, str]]:
    """Les remplacements ``(début, fin, texte)``, sans chevauchement, dans
    l'ordre du texte."""
    if not query:
        return []
    if options.ignore_marks and not options.regex:
        edits, last = [], 0
        for start, end in find_spans(text, query, options):
            if start >= last:
                edits.append((start, end, template))
                last = end
        return edits
    pattern = compile_search(query, options)
    return [(match.start(), match.end(), replacement_for(match, template, options))
            for match in pattern.finditer(text) if match.end() > match.start()]


_BLANKS = re.compile(r"\s+")


@dataclass(frozen=True)
class Kwic:
    """Une occurrence ``text[start:end]`` en contexte (keyword in context) :
    sa ligne (à partir de 1) et, sur une seule ligne, le texte avant, le
    résultat et le texte après."""
    start: int
    end: int
    line: int
    before: str
    match: str
    after: str


def kwic(text: str, spans, width: int = 40) -> list[Kwic]:
    """Les occurrences *spans* de *text* en contexte : au plus *width*
    caractères avant et après ; les blancs, sauts de ligne compris,
    deviennent une espace."""
    newlines = [match.start() for match in re.finditer("\n", text)]
    rows = []
    for start, end in spans:
        before = _BLANKS.sub(" ", text[max(0, start - 4 * width):start])[-width:] if width else ""
        after = _BLANKS.sub(" ", text[end:end + 4 * width])[:width]
        rows.append(Kwic(start, end, bisect_left(newlines, start) + 1, before,
                         _BLANKS.sub(" ", text[start:end]), after))
    return rows


class Utf16Positions:
    """Positions Python ↔ positions Qt (UTF-16) dans *text*."""

    def __init__(self, text: str):
        self._astral = [match.start() for match in _ASTRAL.finditer(text)]
        # Position Qt qui suit chaque caractère au-delà de U+FFFF.
        self._after = [index + rank + 2 for rank, index in enumerate(self._astral)]

    def qt(self, index: int) -> int:
        """Position Qt (UTF-16) de l'indice Python *index*."""
        return index + bisect_left(self._astral, index)

    def python(self, position: int) -> int:
        """Indice Python de la position Qt (UTF-16) *position*."""
        return position - bisect_right(self._after, position)
