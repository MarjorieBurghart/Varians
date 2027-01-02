# -*- coding: utf-8 -*-
"""Les index libres : <index indexName="…"> dans le texte, un <divGen type="…"> par index."""
from __future__ import annotations

import io
import re
import zipfile
from pathlib import Path

import pytest

import idml

ROOT = Path(__file__).resolve().parents[1]
DOCUMENT = """<TEI xmlns="http://www.tei-c.org/ns/1.0"><teiHeader><fileDesc><titleStmt><title>T</title></titleStmt>
<publicationStmt><p/></publicationStmt><sourceDesc><listWit><witness xml:id="A"/><witness xml:id="B"/></listWit>
</sourceDesc></fileDesc></teiHeader><text><body><p>%s</p></body><back>%s</back></text></TEI>"""
THEMES = '<divGen type="themes"><head>Index des <hi rend="italic">thèmes</hi> &amp; mots</head></divGen>'


def entry(terms, name="themes"):
    return (f'<index indexName="{name}">' if name else "<index>") + terms + "</index>"


@pytest.fixture(scope="module")
def render():
    saxonche = pytest.importorskip("saxonche")
    with saxonche.PySaxonProcessor(license=False) as processor:
        sheets = {}

        def run(sheet, body, back=THEMES):
            if sheet not in sheets:
                sheets[sheet] = processor.new_xslt30_processor().compile_stylesheet(
                    stylesheet_file=str(ROOT / "rendering" / sheet))
            return sheets[sheet].transform_to_string(xdm_node=processor.parse_xml(xml_text=DOCUMENT % (body, back)))
        yield run


@pytest.mark.parametrize("terms, expected", [
    ("<term>Vertu</term>", ["vertu@Vertu"]),
    ("<term>Vertu</term><index><term>foi</term></index>", [r"vertu@\textbf{Vertu}!foi@foi"]),
    ("<term>Foi</term><term>Loi</term>", ["foi@Foi", "loi@Loi"]),
    ('<term sortKey="Aardvark">Élan</term>', ["aardvark@Élan"]),
    ('<term>le <hi rend="italic">Roi</hi>\n  Lear</term>', [r"le roi lear@le \textit{Roi} Lear"]),
    ("<term>a!b</term>", ['ab@a"!b']),
    ("<term>@</term>", ['0@"@']),                                     # makeindex refuse une clé vide
    ("<term>a</term><index><term>b</term><index><term>c</term><index><term>d</term></index></index></index>",
     [r"a@\textbf{a}!b@b!c@c, d"]),                                   # trois niveaux au plus
])
def test_the_entries(render, terms, expected):
    text = render("edition-latex.xsl", f"mot{entry(terms)} suite")
    assert "mot" + "".join(rf"\edindex[libre1]{{{e}}}" for e in expected) + " suite" in text
    assert r"\makeindex[name=libre1,title={Index des thèmes \& mots}" in text
    assert text.index(r"\endnumbering") < text.index(r"\printindex[libre1]")


def test_the_indexes_follow_the_order_of_divgen(render):
    body = "mot" + entry("<term>a</term>", "zeta") + entry("<term>b</term>", "alpha") + entry("<term>c</term>", None)
    text = render("edition-latex.xsl", body, '<divGen type="alpha"/><divGen type="index" n="Générale"/><divGen type="zeta"/>')
    assert r"mot\edindex[libre3]{a@a}\edindex[libre1]{b@b}\edindex[libre2]{c@c}" in text
    assert re.findall(r"\\makeindex\[name=(\w+),title=\{([^}]*)\}", text) == [
        ("libre1", "Index"), ("libre2", "Générale"), ("libre3", "Index")]


def test_an_entry_is_never_text(render):
    body = ('un rex' + entry("<term>ENTREE</term>") + ' et <app><lem wit="#A">dux' + entry("<term>ENTREE</term>")
            + '</lem><rdg wit="#B">lex' + entry("<term>ENTREE</term>") + "</rdg></app><note>nota"
            + entry("<term>ENTREE</term>") + "</note>.")
    assert "ENTREE" not in render("edition-latex.xsl", body, "")
    html = render("edition-critique.xsl", body)
    assert "ENTREE" not in html and "thèmes" not in html
    text = render("edition-latex.xsl", body)
    assert r"\edtext{dux\edindex[libre1]{entree@ENTREE}}{\lemma{dux}\Afootnote{lex \textit{B}}}\footnoteA{nota}." in text


@pytest.mark.parametrize("body, back", [("mot" + entry("<term>a</term>"), ""), ("mot", '<divGen type="toc"/>')])
def test_an_index_needs_its_entries_and_its_divgen(render, body, back):
    text = render("edition-latex.xsl", body, back)
    assert "\nmot\n" in text and not re.search(r"\\(ed|make|print)index", text)


def test_the_index_in_indesign(render):
    document = render("edition-idml.xsl", "mot" + entry("<term>Vertu</term><index><term>foi</term></index>"))
    with zipfile.ZipFile(io.BytesIO(idml.build(document.encode("utf-8")))) as package:
        design = package.read("designmap.xml").decode("utf-8")
    assert re.findall(r'<Topic [^>]*Name="([^"]*)"', design) == ["Index des thèmes &amp; mots", "Vertu", "foi"]


def test_an_entry_stays_with_its_subentries(render):
    plain = render("edition-latex.xsl", "mot" + entry("<term>a</term>"))
    nested = render("edition-latex.xsl", "mot" + entry("<term>a</term><index><term>b</term></index>"))
    assert "options={-s varians.ist}" in plain and "options={-s varians-ref.ist}" in nested
