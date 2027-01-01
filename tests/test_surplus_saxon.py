# -*- coding: utf-8 -*-
"""<surplus>, un texte que l'éditeur juge superflu (décision de l'autrice) :
jamais barré, le lecteur croirait à une cancellation du scribe. Même règle
dans les quatre sorties : LaTeX, InDesign, « Édition critique », DOCX et ODT.
Tests ignorés sans Saxon."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from xslt_scenarios import VARIANS_STYLESHEETS, saxon_available

pytestmark = pytest.mark.skipif(not saxon_available(), reason="Saxon (saxonche) n'est pas installé")
HEADER = ('<teiHeader><fileDesc><titleStmt><title>T</title></titleStmt><publicationStmt><p/></publicationStmt><sourceDesc>'
          '<listWit><witness xml:id="A"/><witness xml:id="B"/><witness xml:id="C"/></listWit></sourceDesc></fileDesc></teiHeader>')
IN_READING = ('<p>Christus odit peccatum <app><lem wit="#A #C"/><rdg wit="#B"><surplus>peccatum</surplus></rdg></app> et.</p>')
ALONE = '<p>unus trois <surplus>quatre</surplus>, cinq.</p>'
IN_LEMMA = '<p>dixit <app><lem wit="#A">rex <surplus>rex</surplus></lem><rdg wit="#B">dux</rdg></app>.</p>'


@pytest.fixture
def render(tmp_path):
    from saxonche import PySaxonProcessor

    def transform(sheet, body, witness=""):
        source = tmp_path / "cas.xml"
        source.write_text(f'<TEI xmlns="http://www.tei-c.org/ns/1.0">{HEADER}<text><body><div>{body}</div></body></text></TEI>',
                          encoding="utf-8")
        with PySaxonProcessor(license=False) as processor:
            executable = processor.new_xslt30_processor().compile_stylesheet(
                stylesheet_file=str(Path(VARIANS_STYLESHEETS) / sheet))
            if witness:
                executable.set_parameter("temoin-de-base", processor.make_string_value(witness))
            return executable.transform_to_string(source_file=str(source))
    return transform


@pytest.mark.parametrize("body, expected", [
    # Dans une leçon non retenue : son texte, sans seconde entrée.
    (IN_READING, r"peccatum \edtext{}{\lemma{peccatum}\Afootnote{peccatum \textit{add.} \textit{B}}}et."),
    # Hors d'un apparat : une entrée, et pas d'espace devant la virgule.
    (ALONE, r"trois\edtext{}{\lemma{trois}\Afootnote{quatre \textit{delevi}}}, cinq."),
    ('<p><surplus>Tunc</surplus> hodie.</p>', r"\lemma{hodie}\Afootnote{tunc \textit{delevi}}"),
    # Dans la leçon retenue : ses témoins deviennent une variante de la même entrée.
    (IN_LEMMA, r"dixit \edtext{rex}{\lemma{rex}\Afootnote{rex rex \textit{A}, dux \textit{B}}}."),
    (IN_LEMMA.replace(' wit="#A"', ""), r"\lemma{rex}\Afootnote{rex rex \textit{delevi}, dux \textit{B}}"),
    # Une leçon égale au texte établi n'est plus une variante.
    (IN_LEMMA.replace("dux", "rex"), r"\edtext{rex}{\lemma{rex}\Afootnote{rex rex \textit{A}}}."),
    ('<p>dixit <app><lem wit="#A"><surplus>rex</surplus></lem><rdg wit="#B"/></app> hic.</p>',
     r"\edtext{}{\lemma{dixit}\Afootnote{rex \textit{add.} \textit{A}}}"),
    # Sans <lem>, la leçon du témoin de base suit la même règle.
    (IN_LEMMA.replace("lem", "rdg"), r"\edtext{rex}{\lemma{rex}\Afootnote{rex rex \textit{A}, dux \textit{B}}}"),
    # Un folio n'est pas perdu avec le texte ôté.
    ('<p>a <surplus>b <pb edRef="#A" n="2r"/>c</surplus> d</p>', r"\ledsidenote{\footnotesize 2r}"),
    # Dans une note, c'est du texte.
    ('<p>a<note>uide <surplus>bis</surplus></note></p>', r"\footnoteA{uide bis}"),
])
def test_latex(render, body, expected):
    text = render("edition-latex.xsl", body).partition("\\beginnumbering")[2]
    assert expected in text
    assert "\\sout" not in text


@pytest.mark.parametrize("witness", ["", "B", "aucun"])
def test_no_siglum_is_invented(render, witness):
    """Hors d'un apparat, rien ne dit quels témoins portent le mot."""
    assert r"\Afootnote{quatre \textit{delevi}}" in render("edition-latex.xsl", ALONE, witness)


def test_indesign(render):
    text = render("edition-idml.xsl", ALONE)
    assert r'lemme="trois" tex="quatre \textit{delevi}"' in text
    assert '<t s="">unus trois</t>' in text


@pytest.mark.parametrize("body, established, entry", [
    (IN_READING, "Christus odit peccatum [1] et.", "peccatum add. B"),
    (ALONE, "unus trois[1], cinq.", "quatre delevi"),
    (IN_LEMMA, "dixit rex[1].", "rex ] rex rex A ; dux B"),
])
def test_html_and_word(render, body, established, entry):
    def plain(text):
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", text)).strip()

    html = render("edition-critique.xsl", body)
    assert 'class="rature"' not in html
    paragraph = re.search(r"<p>.*?</p>", html[html.index("<main"):], re.S)[0]
    assert plain(re.sub(r"<sup.*?</sup>", "[1]", paragraph, flags=re.S)) == established
    assert entry in plain(re.search(r'<ol class="apparat">.*?</ol>', html, re.S)[0])
    notes = render("apparat-en-notes.xsl", body)
    body_text = notes[notes.index("<body"):]
    assert "surplus" not in body_text
    assert entry in plain(re.search(r"<note.*?</note>", body_text, re.S)[0])
    assert plain(re.sub(r"<note.*?</note>", "[1]", body_text, flags=re.S)) == established.replace(" [1]", "[1]")
