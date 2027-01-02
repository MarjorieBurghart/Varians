# -*- coding: utf-8 -*-
"""Conjectures (@resp, @source) et <sic>/<corr>, dans chaque feuille d'apparat."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CHOICE = "<choice><sic>ress</sic><corr>res</corr></choice>"
DOCUMENT = """<TEI xmlns="http://www.tei-c.org/ns/1.0"><teiHeader><fileDesc><titleStmt><title>T</title>
<editor xml:id="MB">M</editor></titleStmt><publicationStmt><p/></publicationStmt><sourceDesc>
<listBibl><bibl xml:id="Mg"><idno type="siglum">Mig.</idno></bibl></listBibl>
<listWit><witness xml:id="A"/><witness xml:id="B"/></listWit></sourceDesc></fileDesc></teiHeader>
<text><body><p>un %s, fin.</p></body></text></TEI>"""


@pytest.fixture(scope="module")
def render():
    saxonche = pytest.importorskip("saxonche")
    with saxonche.PySaxonProcessor(license=False) as processor:
        compiler = processor.new_xslt30_processor()
        sheets = {}

        def run(sheet, body, **params):
            key = (sheet, *params.items())
            if key not in sheets:
                sheets[key] = compiler.compile_stylesheet(stylesheet_file=str(ROOT / "rendering" / sheet))
                for name, value in params.items():
                    sheets[key].set_parameter(name.replace("_", "-"), processor.make_string_value(value))
            return sheets[key].transform_to_string(xdm_node=processor.parse_xml(xml_text=DOCUMENT % body))
        yield run


def plain(markup):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", markup))


CASES = [
    (CHOICE, "res", "res", r"\textit{correxi}, ress", "res ] correxi ; ress"),
    (f'<app><lem wit="#B">res</lem><rdg wit="#A">{CHOICE}</rdg></app>', "res", "res",
     r"ress \textit{sic pro} res \textit{A}", "res ] ress sic pro res A"),
    (f'<app><lem wit="#A">{CHOICE}</lem><rdg wit="#B">rem</rdg></app>', "res", "res",
     r"ress \textit{sic pro} res \textit{A}, rem \textit{B}", "res ] ress sic pro res A ; rem B"),
    ('<app><lem resp="#MB">rex</lem><rdg wit="#A #B">res</rdg></app>', "rex", "rex",
     r"\textit{scripsi}, res \textit{A B}", "rex ] scripsi ; res A B"),
    ('<app><lem source="#Mg">rex</lem><rdg wit="#A">res</rdg></app>', "rex", "rex",
     r"\textit{Mig.}, res \textit{A}", "rex ] Mig. ; res A"),
    ('<app><lem wit="#A">rex</lem><rdg resp="#Migne">res</rdg></app>', "rex", "rex",
     r"res \textit{Migne}", "rex ] res Migne"),
    # Avec un témoin, @resp dit qui a choisi la leçon : rien à ajouter.
    ('<app><lem wit="#A" resp="#MB">rex</lem><rdg wit="#B">res</rdg></app>', "rex", "rex",
     r"res \textit{B}", "rex ] res B"),
]


@pytest.mark.parametrize("body, text, lemma, entry, words", CASES)
def test_the_entry_in_every_stylesheet(render, body, text, lemma, entry, words):
    assert rf"un \edtext{{{text}}}{{\lemma{{{lemma}}}\Afootnote{{{entry}}}}}, fin." in render("edition-latex.xsl", body)
    assert f'lemme="{lemma}" tex="{entry}"' in render("edition-idml.xsl", body)
    assert words in plain(render("edition-critique.xsl", body))
    assert words in plain(render("apparat-en-notes.xsl", body))


def test_the_words_are_settings(render):
    settings = {"mot_conjecture": "conieci", "mot_correction": "emendavi", "mot_faute": "pro"}
    assert r"\Afootnote{\textit{emendavi}, ress}" in render("edition-latex.xsl", CHOICE, **settings)
    assert r"\Afootnote{\textit{conieci}, res \textit{A B}}" in render("edition-latex.xsl", CASES[3][0], **settings)
    assert r"ress \textit{pro} res" in render("edition-latex.xsl", CASES[1][0], **settings)
    assert r"\lemma{res}\Afootnote{ress}" in render("edition-latex.xsl", CHOICE, mot_correction="")


def test_an_empty_correction_is_a_deletion(render):
    text = render("edition-latex.xsl", "<choice><sic>bis</sic><corr/></choice>")
    assert r"\lemma{un}\Afootnote{bis \textit{delevi}}" in text


@pytest.mark.parametrize("body", ["<choice><abbr>dns</abbr><expan>dominus</expan></choice>",
                                  "<choice><orig>vt</orig><reg>ut</reg></choice>", f"<note>{CHOICE}</note>"])
def test_what_is_not_a_correction_of_the_text_gives_no_entry(render, body):
    assert r"\Afootnote{" not in render("edition-latex.xsl", body)
    assert " ] " not in plain(render("edition-critique.xsl", body)) + plain(render("apparat-en-notes.xsl", body))


@pytest.mark.parametrize("identifier, mention", [(' xml:id="MB"', "Migne"), ("", "scripsi")])
def test_an_undeclared_person_is_not_taken_for_the_editor(render, identifier, mention, monkeypatch):
    monkeypatch.setitem(globals(), "DOCUMENT", DOCUMENT.replace(' xml:id="MB"', identifier))
    body = '<app><lem resp="#Migne">rex</lem><rdg wit="#A">res</rdg></app>'
    assert rf"\lemma{{rex}}\Afootnote{{\textit{{{mention}}}, res" in render("edition-latex.xsl", body)


@pytest.mark.parametrize("resp, mention", [("#MB", "correxi"), ("#Migne", "Migne")])
def test_who_made_the_correction(render, resp, mention):
    body = f'<choice><sic>res</sic><corr resp="{resp}">rex</corr></choice>'
    assert rf"\Afootnote{{\textit{{{mention}}}, res}}" in render("edition-latex.xsl", body)
