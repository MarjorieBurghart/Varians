# -*- coding: utf-8 -*-
"""<subst>, <del> et <note> dans une leçon. Ceux du scribe : dans l'apparat, jamais dans le texte établi."""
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

        def run(sheet, body, word=None, name="mot-correction-scribe"):
            key = (sheet, name, word)
            if key not in sheets:
                sheets[key] = compiler.compile_stylesheet(stylesheet_file=str(ROOT / "rendering" / sheet))
                if word is not None:
                    sheets[key].set_parameter(name, processor.make_string_value(word))
            return sheets[key].transform_to_string(xdm_node=processor.parse_xml(xml_text=DOCUMENT % body))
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


def by(hand, body):
    return body.replace("<add>", f'<add hand="{hand}">')


HANDS = [
    (by("#m2", CASES[0][0]), "lex corr. ex dux B²", "lex corr. ex dux B m. 2"),
    (by("#m12", CASES[2][0]), "rex corr. ex dux A¹², lex B", "rex corr. ex dux A m. 12, lex B"),
    (by("#corrector", CASES[0][0]), "lex corr. ex dux B corrector", "lex corr. ex dux B corrector"),
    (by("#m2", CASES[0][0]).replace('wit="#B"', 'wit="#B #C"'), "lex corr. ex dux B C (m. 2)", "lex corr. ex dux B C (m. 2)"),
    (app("rex", ("B", '<del hand="#m2">rex</del>')), "rex del. B²", "rex del. B m. 2"),
    (by("#m2", subst("dux", "rex")), "corr. ex dux m. 2", "corr. ex dux m. 2"),
    ('rex <del hand="#m2">dux</del>', "dux del. m. 2", "dux del. m. 2"),
]


@pytest.mark.parametrize("body, raised, words", HANDS)
def test_the_hand_of_a_correction(render, body, raised, words):
    for form, entry in (("exposant", raised), ("mot", words)):
        latex = re.sub(r"\\textit\{([^{}]*)\}", r"\1", render("edition-latex.xsl", body, form, "forme-main"))
        assert rf"\Afootnote{{{entry}}}" in latex
    for sheet in ("edition-critique.xsl", "apparat-en-notes.xsl"):
        assert raised.replace(", ", " ; ") in re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", render(sheet, body)))


def test_the_number_of_a_hand_is_read_in_its_description(render, monkeypatch):
    described = DOCUMENT.replace("</fileDesc>", '</fileDesc><profileDesc><handNotes><handNote xml:id="corrector" n="2"/>'
                                 "</handNotes></profileDesc>")
    monkeypatch.setitem(globals(), "DOCUMENT", described)
    assert r"\textit{B²}" in render("edition-latex.xsl", by("#corrector", CASES[0][0]))


def test_a_raised_digit_missing_from_the_font_has_a_fallback(render):
    assert r"\else\textsuperscript{4}\fi}" in render("edition-latex.xsl", by("#m4", CASES[0][0]))
    assert r"\textsuperscript{4}" not in render("edition-latex.xsl", CASES[0][0])


@pytest.mark.parametrize("reading, entry", [
    ("<note>post dixit transp.</note>", "om. post dixit transp. B"),
    ("<note>om. per hom.</note>", "om. per hom. B"),                       # « om. » n'est pas répété
    ("lex <note>in marg.</note> dux", "lex in marg. dux B"),
    ("lex<note>in marg.</note>", "lex in marg. B"),
])
def test_a_note_in_a_reading_is_printed_as_it_is_before_the_siglum(render, reading, entry):
    body = app("rex", ("B", reading))
    latex = re.sub(r"\\textit\{([^{}]*)\}", r"\1", render("edition-latex.xsl", body))
    assert rf"\Afootnote{{{entry}}}" in latex
    for sheet in ("edition-critique.xsl", "apparat-en-notes.xsl"):
        assert f"rex ] {entry}" in re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", render(sheet, body)))


def test_a_note_on_the_whole_entry_keeps_its_parentheses(render):
    body = app("rex", ("B", "lex")).replace("</app>", "<note>sic Migne</note></app>")
    assert r"lex \textit{B} (sic Migne)" in render("edition-latex.xsl", body)


def test_a_note_of_the_apparatus_is_in_italics_only_where_the_editor_says_so(render):
    body = app("rex", ("B", '<note>post <hi rend="italic">dixit</hi> transp.</note>'))
    assert r"\textit{om.} post \textit{dixit} transp. \textit{B}" in render("edition-latex.xsl", body)
    html = render("edition-critique.xsl", body)
    assert re.search(r'commentaire"> post <i[^>]*>dixit</i> transp\.', html)
    assert ".commentaire {color" in html
    assert ' post <hi rend="italic">dixit</hi> transp.' in render("apparat-en-notes.xsl", body)
    whole = app("rex", ("B", "lex")).replace("</app>", '<note>sic <hi rend="italic">Migne</hi></note></app>')
    assert r"(sic \textit{Migne})" in render("edition-latex.xsl", whole)


@pytest.mark.parametrize("body, entry", [
    (app("rex", ("B", "<unclear>lex</unclear>")), "lex (?) B"),
    (app("rex", ("B", "l<unclear>e</unclear>x bona")), "lex (?) bona B"),
    (app("rex", ("B", "r<unclear>e</unclear>g<unclear>e</unclear>m")), "regem (?) B"),
    (app("<unclear>rex</unclear>", ("B", "dux")), "rex (?) A, dux B"),
    (app("rex", ("B", subst("<unclear>dux</unclear>", "lex"))), "lex corr. ex dux (?) B"),
])
def test_an_uncertain_reading(render, body, entry):
    latex = re.sub(r"\\textit\{([^{}]*)\}", r"\1", render("edition-latex.xsl", body))
    assert rf"un \edtext{{rex}}{{\lemma{{rex}}\Afootnote{{{entry}}}}}, fin." in latex
    html = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", render("edition-critique.xsl", body)))
    assert f"rex ] {entry.replace(', ', ' ; ')}" in html
    assert "(?)" not in render("apparat-en-notes.xsl", body)           # DOCX et ODT : hors périmètre


def test_an_uncertain_lemma_changes_nothing_in_docx_and_odt(render):
    notes = re.sub(r"<[^>]+>", "", render("apparat-en-notes.xsl", app("<unclear>rex</unclear>", ("B", "dux"))))
    assert "rex ] dux B" in notes


@pytest.mark.parametrize("reading, entry", [
    ("<del>debet</del>", "debet del. B"),                 # le mot barré n'est pas une addition
    ("<del>debet</del> bis", "debet del. bis add. B"),
])
def test_a_word_struck_by_the_scribe_is_not_an_addition(render, reading, entry):
    body = '<p>un <app><lem/><rdg wit="#B">' + reading + "</rdg></app>, fin.</p>"
    latex = re.sub(r"\\textit\{([^{}]*)\}", r"\1", render("edition-latex.xsl", body))
    assert rf"\Afootnote{{{entry}}}" in latex
    assert entry in re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", render("edition-critique.xsl", body)))


@pytest.mark.parametrize("lemma, reading, entry", [
    ("rex", "<add>rex</add>", "rex add. B"),
    ("rex", '<add place="above">rex</add>', "rex add. interl. B"),
    ("rex", '<add place="margin">rex</add>', "rex add. in marg. B"),
    ("rex", '<add place="margin-left">rex</add>', "rex add. in marg. B"),
    ("rex", '<add place="bottom">rex</add>', "rex add. in marg. inf. B"),
    ("rex", '<add place="inline">rex</add>', "rex add. B"),
    ("rex", '<add hand="#m2" place="margin">rex</add>', "rex add. in marg. B²"),
    ("rex", "re<add>ge</add>m", "regem B"),                                # des lettres, non le mot
    ("rex", 'rex <add place="margin">bonus</add>', "rex bonus add. in marg. B"),
    ('<add place="above">rex</add>', "dux", "rex add. interl. A, dux B"),
    ("", '<add place="margin">bis</add>', "bis add. in marg. B"),          # « add. » une seule fois
])
def test_a_word_added_by_the_scribe(render, lemma, reading, entry):
    body = app(lemma, ("B", reading))
    latex = re.sub(r"\\textit\{([^{}]*)\}", r"\1", render("edition-latex.xsl", body))
    assert rf"\Afootnote{{{entry}}}" in latex
    html = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", render("edition-critique.xsl", body)))
    assert entry.replace(", ", " ; ") in html
    assert "marg." not in render("apparat-en-notes.xsl", body)             # DOCX et ODT : hors périmètre
