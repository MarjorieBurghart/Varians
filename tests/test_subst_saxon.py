# -*- coding: utf-8 -*-
"""<subst> et <del> du scribe : dans l'apparat, jamais dans le texte établi."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DOCUMENT = """<TEI xmlns="http://www.tei-c.org/ns/1.0"><teiHeader><fileDesc><titleStmt><title>T</title></titleStmt>
<publicationStmt><p/></publicationStmt><sourceDesc><listWit><witness xml:id="A"/><witness xml:id="B"/>
<witness xml:id="C"/></listWit></sourceDesc></fileDesc></teiHeader><text><body><p>un %s, fin.</p></body></text></TEI>"""


def subst(before, after):
    return f"<subst>\n  <del>{before}</del>\n  <add>{after}</add>\n</subst>"


def app(lemma, *readings):
    return f'<app><lem wit="#A">{lemma}</lem>' + "".join(f'<rdg wit="#{w}">{r}</rdg>' for w, r in readings) + "</app>"


@pytest.fixture(scope="module")
def render():
    saxonche = pytest.importorskip("saxonche")
    with saxonche.PySaxonProcessor(license=False) as processor:
        compiler = processor.new_xslt30_processor()
        sheets = {}

        def run(sheet, body, word=None):
            if (sheet, word) not in sheets:
                sheets[sheet, word] = compiler.compile_stylesheet(stylesheet_file=str(ROOT / "rendering" / sheet))
                if word is not None:
                    sheets[sheet, word].set_parameter("mot-correction-scribe", processor.make_string_value(word))
            return sheets[sheet, word].transform_to_string(xdm_node=processor.parse_xml(xml_text=DOCUMENT % body))
        yield run


CASES = [
    (app("rex", ("B", subst("dux", "lex"))), "rex", "lex corr. ex dux B"),
    (app("rex", ("B", subst("dux", "rex"))), "rex", "rex corr. ex dux B"),
    # Dans le lemme : le texte donne la correction, et son témoin est une variante.
    (app(subst("dux", "rex"), ("B", "lex"), ("C", "rex")), "rex", "rex corr. ex dux A, lex B"),
    # Une partie du mot : le mot entier, avant et après la correction.
    (app("regem", ("B", "reg" + subst("is", "em"))), "regem", "regem corr. ex regis B"),
    (app("regem bonum", ("B", "r" + subst("o", "e") + "gem bonum")), "regem bonum", "regem corr. ex rogem bonum B"),
    (app("re" + subst("g", "c") + "tus", ("B", "regis")), "rectus", "rectus corr. ex regtus A, regis B"),
    # Le premier état est illisible : rien à citer, et ce n'est pas une lacune.
    (app("rex", ("B", subst('<gap reason="illegible"/>', "lex"))), "rex", "lex e corr. B"),
    (app("regem", ("B", "re" + subst("<gap/>", "g") + "es")), "regem", "reges e corr. B"),
    (app(subst("<gap/>", "rex"), ("B", "lex")), "rex", "rex e corr. A, lex B"),
]


@pytest.mark.parametrize("body, text, entry", CASES)
def test_the_entry_in_every_stylesheet(render, body, text, entry):
    latex = re.sub(r"\\textit\{([^{}]*)\}", r"\1", render("edition-latex.xsl", body))
    assert rf"un \edtext{{{text}}}{{\lemma{{{text}}}\Afootnote{{{entry}}}}}, fin." in latex
    idml = re.sub(r"\\textit\{([^{}]*)\}", r"\1", render("edition-idml.xsl", body))
    assert f'lemme="{text}" tex="{entry}"' in idml
    for sheet in ("edition-critique.xsl", "apparat-en-notes.xsl"):
        words = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", render(sheet, body)))
        assert f"{text} ] {entry.replace(', ', ' ; ')}" in words
        assert re.search(rf"un {text}\W?(1|{text} \])", words)           # le texte établi, puis l'appel ou la note


def test_the_words_are_a_setting_and_the_correction_is_in_italics(render):
    assert r"lex \textit{corr. ex} dux \textit{B}" in render("edition-latex.xsl", CASES[0][0])
    assert r"lex \textit{ex} dux \textit{B}" in render("edition-latex.xsl", CASES[0][0], "ex")


GAP = '<gap reason="illegible"/>'
ALONE = [
    # corps, texte établi, entrée du PDF
    (subst("dux", "rex"), "un rex, fin.", r"rex ] corr. ex dux"),
    ("reg" + subst("is", "em"), "un regem, fin.", "regem ] corr. ex regis"),
    ("r" + subst("o", "e") + "gem", "un regem, fin.", "regem ] corr. ex rogem"),
    (subst(GAP, "rex"), "un rex, fin.", "rex ] e corr."),
    ("rex <del>dux</del>", "un rex, fin.", "rex ] dux del."),
    ("re<del>g</del>x", "un rex, fin.", "rex ] corr. ex regx"),
]
IN_READINGS = [
    (app("rex", ("B", "lex <del>dux</del>")), "un rex, fin.", "rex ] lex dux del. B"),
    (app("rex", ("B", "<del>rex</del>")), "un rex, fin.", "rex ] rex del. B"),
    (app("rex <del>dux</del>", ("B", "lex")), "un rex, fin.", "rex ] rex dux del. A, lex B"),
]


@pytest.mark.parametrize("body, text, entry", ALONE + IN_READINGS)
def test_a_deletion_is_in_the_apparatus_and_never_in_the_text(render, body, text, entry):
    lemma, variants = entry.split(" ] ")
    latex = re.sub(r"\\textit\{([^{}]*)\}", r"\1", render("edition-latex.xsl", body))
    assert rf"\lemma{{{lemma}}}\Afootnote{{{variants}}}" in latex and r"\sout" not in latex
    assert text in re.sub(r"\\edtext\{([^{}]*)\}\{\\lemma\{[^{}]*\}\\Afootnote\{[^{}]*\}\}", r"\1", latex)
    idml = render("edition-idml.xsl", body)
    assert text in re.sub(r"<[^>]+>", "", idml) and 'class="rature"' not in idml and 's="rature"' not in idml
    html = render("edition-critique.xsl", body)
    assert 'class="rature"' not in html.split("</style>")[-1]
    assert variants.replace(", ", " ; ") in re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html))
    assert text in re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", re.sub(r"<sup.*?</sup>", "", html, flags=re.S)))
    notes = render("apparat-en-notes.xsl", body)
    assert variants.replace(", ", " ; ") in re.sub(r"<[^>]+>", "", notes)
    assert text in re.sub(r"<[^>]+>", "", re.sub(r"<note.*?</note>", "", notes, flags=re.S))


def test_a_deletion_in_an_editor_s_note_stays_in_the_note(render):
    text = render("edition-latex.xsl", "rex <note>ita <del>dux</del></note>")
    assert r"\sout{dux}" in text and r"\Afootnote{" not in text
