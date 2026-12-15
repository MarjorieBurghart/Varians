# -*- coding: utf-8 -*-
"""Page TEI de l'élément sous le curseur (V0.9.4.8), sans Qt.

Ctrl+? (⇧⌘D sous macOS) ouvrait le dictionnaire latin sur le mot choisi.
Quand le curseur est dans la balise ouvrante, fermante ou vide d'un élément
TEI, hors de la valeur d'un attribut, il ouvre désormais la page de cet
élément dans les Guidelines de la TEI, par exemple, dans <lb/> :
https://tei-c.org/release/doc/tei-p5-doc/en/html/ref-lb.html

``tei_reference.element_at(texte, position)`` donne le nom de l'élément, ou
None : position hors balise (texte, commentaire, instruction de traitement,
CDATA, DOCTYPE), dans une valeur d'attribut, ou élément d'un autre espace de
noms que la TEI (XSLT, XHTML…). Sans espace de noms déclaré (fragment, TEI
sans xmlns), l'élément est pris pour un élément TEI. La position est un index
Python, entre deux caractères : avant le « < » ou après le « > », on est hors
de la balise."""
from __future__ import annotations

import ast
import time
from pathlib import Path

import pytest

from tei_reference import TEI_ELEMENT_URL, element_at, element_url

ROOT = Path(__file__).resolve().parents[1]
TEI = 'xmlns="http://www.tei-c.org/ns/1.0"'


def _at(text, marker="|"):
    """(texte sans le marqueur, position du marqueur)."""
    position = text.index(marker)
    return text.replace(marker, "", 1), position


def _element(text):
    return element_at(*_at(text))


@pytest.mark.parametrize("text, name", [
    ("<p>texte <|lb/> suite</p>", "lb"),
    ("<p>texte <l|b/> suite</p>", "lb"),
    ("<p>texte <lb|/> suite</p>", "lb"),
    ("<p>texte <lb/|> suite</p>", "lb"),
    ("<p>texte</|p>", "p"),
    ("<p>texte</p|>", "p"),
    ("<|p>texte</p>", "p"),
    ('<hi re|nd="italic" xml:id="h1">x</hi>', "hi"),
    ('<hi rend=|"italic">x</hi>', "hi"),
    ('<hi rend="italic"| xml:id="h1">x</hi>', "hi"),
    ('<hi rend="italic" |xml:id="h1">x</hi>', "hi"),
    ("<hi rend='italic' |n='2'>x</hi>", "hi"),
    ('<teiHeader| type="text">', "teiHeader"),
    ("<p>a <lb", "lb"),                                   # balise en cours de frappe
])
def test_inside_a_tag_gives_the_element(text, name):
    if "|" not in text:
        text += "|"
    assert _element(text) == name


@pytest.mark.parametrize("text", [
    "<p>tex|te <lb/> suite</p>",                          # texte
    "<p>texte |<lb/> suite</p>",                          # avant le « < »
    "<p>texte <lb/>| suite</p>",                          # après le « > »
    '<hi rend="ita|lic">x</hi>',                          # valeur d'attribut
    '<hi rend="|italic">x</hi>',
    '<hi rend="italic|">x</hi>',
    "<hi rend='ita|lic'>x</hi>",
    '<hi rend="a>|b">x</hi>',                             # « > » permis dans une valeur
    "<p><!-- <l|b/> --></p>",                             # commentaire
    '<?xml-model hr|ef="tei_all.rng"?><TEI/>',            # instruction de traitement
    "<p><![CDATA[<l|b/>]]></p>",                          # CDATA
    "<!DOCTYPE T|EI><TEI/>",                              # DOCTYPE
    "",
])
def test_outside_a_tag_gives_nothing(text):
    if "|" not in text:
        text += "|"
    assert _element(text) is None


def test_after_a_value_with_a_closing_bracket_the_tag_goes_on():
    assert _element('<hi rend="a>b" |n="1">x</hi>') == "hi"
    assert _element('<hi rend="a>b">x|</hi>') is None


def test_only_tei_elements_are_given():
    xslt = ('<xsl:stylesheet xmlns:xsl="http://www.w3.org/1999/XSL/Transform" ' + TEI + '>'
            '<xsl:template match="tei:lb">{}</xsl:template></xsl:stylesheet>')
    assert _element(xslt.replace("<xsl:template", "<xsl:temp|late").format("<lb/>")) is None
    assert _element(xslt.format("<l|b/>")) == "lb"                       # élément TEI littéral
    assert _element(xslt.replace('match="tei:lb"', 'match="tei:l|b"').format("")) is None
    assert _element('<html xmlns="http://www.w3.org/1999/xhtml"><p|>x</p></html>') is None


def test_prefixes_and_scopes_are_resolved():
    tei_prefix = 'xmlns:tei="http://www.tei-c.org/ns/1.0"'
    assert _element(f"<root {tei_prefix}><tei:l|b/></root>") == "lb"
    assert _element(f"<root {tei_prefix}><tei:div><tei:|p/></tei:div></root>") == "p"
    assert _element("<root><x:l|b xmlns:x=\"urn:autre\"/></root>") is None
    # Déclaration sur l'élément lui-même, et portée qui se referme.
    assert _element(f'<l|b {TEI}/>') == "lb"
    assert _element(f'<TEI {TEI}><div xmlns="urn:autre"><p/></div><p|/></TEI>') == "p"
    assert _element(f'<TEI {TEI}><div xmlns="urn:autre"><p|/></div></TEI>') is None


def test_tei_examples_count_as_tei():
    egxml = f'<TEI {TEI}><egXML xmlns="http://www.tei-c.org/ns/Examples"><l|b/></egXML></TEI>'
    assert _element(egxml) == "lb"


def test_the_url_of_an_element():
    assert element_url("lb") == "https://tei-c.org/release/doc/tei-p5-doc/en/html/ref-lb.html"
    assert element_url("teiHeader") == TEI_ELEMENT_URL.format(name="teiHeader")


def test_a_long_document_is_read_quickly():
    body = "".join(f'<l n="{i}">Verbum <hi rend="b">{i}</hi> caro<lb/></l>\n' for i in range(40000))
    text = f"<TEI {TEI}><text><body>{body}</body></text></TEI>"
    position = text.rindex("<lb/>") + 2
    start = time.perf_counter()
    assert element_at(text, position) == "lb"
    assert time.perf_counter() - start < 1.0


def test_the_module_does_not_need_qt():
    tree = ast.parse((ROOT / "tei_reference.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [node.module or ""] if isinstance(node, ast.ImportFrom) else [a.name for a in node.names]
            assert not any(name.startswith("PySide6") for name in names)
