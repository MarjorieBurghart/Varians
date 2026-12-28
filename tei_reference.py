# -*- coding: utf-8 -*-
"""Page TEI de l'élément sous le curseur (V0.9.4.8), sans Qt.

Ctrl+? (⇧⌘D sous macOS) ouvre le dictionnaire latin sur le mot choisi ;
quand le curseur est dans la balise ouvrante, fermante ou vide d'un élément
TEI, hors de la valeur d'un attribut, il ouvre la page de l'élément dans les
Guidelines de la TEI (``element_url``).

``element_at(texte, position)`` lit le XML du début jusqu'au curseur :
commentaires, instructions de traitement, CDATA et DOCTYPE ne sont pas des
balises ; une valeur d'attribut peut contenir « > » ; les déclarations
d'espaces de noms des éléments ouverts sont suivies, pour ne donner que des
éléments TEI (pas ``xsl:template`` dans une feuille XSLT, ni un élément
XHTML). Sans déclaration (fragment, TEI sans xmlns), l'élément est pris pour
un élément TEI, comme le préfixe ``tei:`` non déclaré. Le texte n'a pas
besoin d'être bien formé : une balise en cours de frappe compte.
"""
from __future__ import annotations

import re

TEI_ELEMENT_URL = "https://tei-c.org/release/doc/tei-p5-doc/en/html/ref-{name}.html"
TEI_NAMESPACES = frozenset({"http://www.tei-c.org/ns/1.0", "http://www.tei-c.org/ns/Examples"})

_TOKEN = re.compile(r"""
      (?P<comment> <!--.*?(?:-->|\Z) )
    | (?P<cdata>   <!\[CDATA\[.*?(?:\]\]>|\Z) )
    | (?P<pi>      <\?.*?(?:\?>|\Z) )
    | (?P<doctype> <!(?:[^\[>]|\[.*?(?:\]|\Z))*>? )
    | (?P<tag>     <(?P<close>/)?(?P<name>[^\s/<>!?"'=]+)
                   (?P<body>(?:[^<>"']|"[^"<]*"|'[^'<]*')*)(?P<end>>)? )
    """, re.S | re.X)
_VALUE = re.compile(r""""[^"<]*"|'[^'<]*'""")
_XMLNS = re.compile(r"""xmlns(?::([^\s=/>]+))?\s*=\s*(?:"([^"<]*)"|'([^'<]*)')""")


def element_url(name: str) -> str:
    """Page de l'élément *name* dans les Guidelines de la TEI."""
    return TEI_ELEMENT_URL.format(name=name)


def _declarations(body: str) -> dict[str, str]:
    """Espaces de noms déclarés dans une balise : préfixe (« » pour le défaut) → URI."""
    return {(m.group(1) or ""): (m.group(2) if m.group(2) is not None else m.group(3))
            for m in _XMLNS.finditer(body)}


def _is_tei(qname: str, scopes: list[dict[str, str]]) -> bool:
    prefix = qname.split(":", 1)[0] if ":" in qname else ""
    for declarations in reversed(scopes):
        if prefix in declarations:
            return declarations[prefix] in TEI_NAMESPACES
    return prefix in ("", "tei")


def element_at(text: str, position: int) -> str | None:
    """Nom local de l'élément TEI dont la balise contient *position* (index
    Python, entre deux caractères), ou None (voir le module)."""
    stack: list[tuple[str, dict[str, str]]] = []
    for match in _TOKEN.finditer(text or ""):
        start, end = match.span()
        if start >= position:
            return None
        if match.group("tag") is None:
            if position < end or (position == end and not match.group(0).endswith(">")):
                return None                       # commentaire, PI, CDATA, DOCTYPE
            continue
        qname, body = match.group("name"), match.group("body")
        declarations = _declarations(body)
        closed = match.group("end") is not None
        if position < end or (position == end and not closed):
            body_start = match.start("body")
            for value in _VALUE.finditer(body):
                if body_start + value.start() < position < body_start + value.end():
                    return None                   # dans une valeur d'attribut
            scopes = [declarations_ for _, declarations_ in stack] + [declarations]
            if not _is_tei(qname, scopes):
                return None
            return qname.split(":", 1)[-1]
        if match.group("close"):
            for index in range(len(stack) - 1, -1, -1):
                if stack[index][0] == qname:
                    del stack[index:]
                    break
        elif not body.rstrip().endswith("/"):
            stack.append((qname, declarations))
    return None
