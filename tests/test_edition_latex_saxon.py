# -*- coding: utf-8 -*-
"""Feuille « Édition imprimée (LaTeX) » : rendering/edition-latex.xsl. Un test
par règle de l'apparat ou du texte ; le dernier compose le résultat avec
XeLaTeX, s'il est installé. Tests ignorés sans Saxon."""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest

import latex_options as lo
from project_config import TransformScenario, load_project
from xslt_engines import run
from xslt_scenarios import VARIANS_PREFIX, included_stylesheets, saxon_available, scenario_request, VARIANS_STYLESHEETS

TESTS = Path(__file__).resolve().parent / "data"
pytestmark = pytest.mark.skipif(not saxon_available(), reason="Saxon (saxonche) n'est pas installé")
HEADER = """<teiHeader><fileDesc><titleStmt><title>Titre &amp; 50%_</title></titleStmt><publicationStmt><p/>
</publicationStmt><sourceDesc><listWit><witness xml:id="A"><idno type="siglum">α</idno> Premier</witness>
<witness xml:id="B">Second</witness><witness xml:id="C">Troisième</witness></listWit>
<listPerson><person xml:id="p1"><persName>Éloi</persName></person></listPerson></sourceDesc></fileDesc></teiHeader>"""


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "sermons"
    shutil.copytree(TESTS / "sermons", root)
    return load_project(root / "project.xml")


@pytest.fixture
def latex(project):
    """Le LaTeX du corps *body* : (préambule, texte numéroté)."""
    def transform(body, params=()):
        (project.root_dir / "xml" / "cas.xml").write_text(
            f'<TEI xmlns="http://www.tei-c.org/ns/1.0">{HEADER}<text xml:lang="la"><body>{body}</body></text></TEI>',
            encoding="utf-8")
        scenario = TransformScenario("L", VARIANS_PREFIX + lo.STYLESHEET, "publications/l.tex", source="file",
                                     file="xml/cas.xml", engine="saxon", params=tuple(params))
        result = run(scenario_request(scenario, project))
        assert result.ok, result.error
        text = (project.root_dir / "publications" / "l.tex").read_text(encoding="utf-8")
        head, _mark, rest = text.partition("\\beginnumbering")
        return head, rest
    return transform


def _app(lem, *readings, note=""):
    lemma = "" if lem is None else f'<lem wit="#A">{lem}</lem>'
    return f"<app>{lemma}" + "".join(f'<rdg wit="#{w}">{t}</rdg>' for w, t in readings) + f"{note}</app>"


@pytest.mark.parametrize("body, expected", [
    # Le lemme sans ponctuation, l'apparat en minuscules, le texte tel quel.
    ("<p>" + _app("Rex, magnus.", ("B", "Dux")) + "</p>",
     r"\edtext{Rex, magnus.}{\lemma{rex magnus}\Afootnote{dux \textit{B}}}"),
    # Un nom propre balisé aussi, par défaut.
    ("<p>" + _app("<persName>Petrus</persName> Magnus", ("B", "<persName>Paulus</persName>")) + "</p>",
     r"\lemma{petrus magnus}\Afootnote{paulus \textit{B}}"),
    ("<p>a " + _app("b", ("B", "")) + "</p>", r"\lemma{b}\Afootnote{\textit{om.} \textit{B}}"),
    # Une addition prend le mot qui précède, ou celui qui suit en tête de paragraphe.
    ("<p>ille, inquit, " + _app("", ("B", "mecum")) + " hodie</p>",
     r"\edtext{}{\lemma{inquit}\Afootnote{mecum \textit{add.} \textit{B}}}"),
    ("<p>" + _app("", ("B", "tunc")) + "Hodie fuit</p>", r"\lemma{hodie}\Afootnote{tunc \textit{praem.} \textit{B}}"),
    # Sans <lem> : le texte du témoin de base est imprimé.
    ("<p>" + _app(None, ("A", "ambulat"), ("B", "currit")) + "</p>",
     r"\edtext{ambulat}{\lemma{ambulat}\Afootnote{currit \textit{B}}}"),
    # Lemme imposé par l'éditeur, tel qu'il l'a écrit.
    ("<p>" + _app("textus", ("B", "alius"), note='<note type="altLem">Lemma Meum</note>') + "</p>",
     r"\edtext{textus}{\lemma{Lemma Meum}\Afootnote{alius \textit{B}}}"),
    # Deux variantes, séparées par une virgule.
    ("<p>" + _app("a", ("B", "b"), ("C", "c")) + "</p>", r"\Afootnote{b \textit{B}, c \textit{C}}"),
    # reledmac prendrait « plus » en tête de note pour un mot de TeX.
    ("<p>" + _app("a", ("B", "plus")) + "</p>", r"\Afootnote{{}plus \textit{B}}"),
    # La forme écartée d'un choix est dans l'apparat ; une lacune reste signalée.
    ("<p>x <choice><sic>eror</sic><corr>error</corr></choice> y</p>", r"x \edtext{error}{\lemma{error}\Afootnote{\textit{correxi}, eror}} y"),
    ("<p>" + _app("a", ("B", "<gap/>")) + "</p>", r"\textit{{[}lacune{]}}"),
    # Un mot coupé en fin de ligne du manuscrit reste un mot.
    ('<p><hi rend="italic">egesta<lb break="no"/>te</hi></p>', r"\textit{egestate}"),
    # Aucune commande LaTeX ne vient du document.
    ("<p>\\input{a} $x$ #1 ~ ^ _ % &amp; -- ''</p>",
     r"\textbackslash{}input\{a\} \$x\$ \#1 \textasciitilde{} \textasciicircum{} \_ \% \& -- ''"),
])
def test_a_case_of_the_text_or_the_apparatus(latex, body, expected):
    assert expected in latex(body)[1]


def test_a_tagged_name_can_keep_its_capital(latex):
    body = "<p>" + _app("<persName>Petrus</persName> Magnus", ("B", "<persName>Paulus</persName>")) + "</p>"
    assert r"\lemma{Petrus magnus}\Afootnote{Paulus" in latex(body, [("majuscule-noms-propres", "true")])[1]


LONG = "unus duo tres quattuor quinque sex septem octo nouem decem"


def test_a_lemma_of_more_than_ten_words_is_shortened(latex):
    assert rf"\lemma{{{LONG}}}" in latex("<p>" + _app(LONG, ("B", "x")) + "</p>")[1]
    body = "<p>" + _app(LONG + " undecim", ("B", "x")) + "</p>"
    assert r"\lemma{unus duo tres \ldots{} nouem decem undecim}" in latex(body)[1]
    assert rf"\lemma{{{LONG} undecim}}" in latex(body, [("longueur-lemme", "0")])[1]
    assert r"\lemma{unus \ldots{} tres}" in latex("<p>" + _app("unus duo tres", ("B", "x")) + "</p>",
                                                  [("longueur-lemme", "2")])[1]


CITE = '<p>in <cit type="bible"><quote>principio</quote><ref>Gn 1, 1</ref></cit> et ' \
       '<cit><quote>arma</quote><bibl>Verg.</bibl></cit> fin.</p>'


def test_biblical_references_are_in_the_text_or_in_a_layer_of_notes(latex):
    text = latex(CITE)[1]
    assert r"principio \ensuremath{\langle}Gn 1, 1\ensuremath{\rangle} et" in text
    assert r"\edtext{arma}{\lemma{}\Bfootnote[nosep]{Verg.}} fin." in text
    text = latex(CITE, [("references-bibliques", "etage"), ("autres-references", "notes")])[1]
    assert r"\edtext{principio}{\lemma{}\Cfootnote[nosep]{Gn 1, 1}}" in text and r"arma\footnoteA{Verg.}" in text


@pytest.mark.parametrize("place", ["etage", "notes"])
def test_biblical_references_have_their_own_layer_without_a_call(latex, place):
    """« notes » : un scénario réglé avant que ce choix disparaisse."""
    head, text = latex(CITE, [("references-bibliques", place)])
    assert r"\edtext{principio}{\lemma{}\Cfootnote[nosep]{Gn 1, 1}}" in text
    assert r"\edtext{arma}{\lemma{}\Bfootnote[nosep]{Verg.}}" in text and r"\footnoteA{" not in text
    assert "series={A,C,B}" in head and r"\Xbeforenotes[C]" in head


def test_the_sources_are_printed_even_without_the_notes_of_the_editor(latex):
    text = latex(CITE + "<p>a<note>b</note></p>", [("autres-references", "notes"), ("notes-editeur", "false")])[1]
    assert r"\footnoteA{Verg.}" in text and "{b}" not in text


def test_a_passage_across_paragraphs_or_verses_uses_labels(latex):
    text = latex(_app("<p>Primus.</p><p>Secundus.</p>", ("B", "")))[1]
    first, second = re.findall(r"\\pstart\n(.*?)\n\\pend", text, re.S)
    label = re.match(r"\\edlabel\{(\w+)-d\}Primus\.$", first).group(1)
    assert second.startswith(rf"Secundus.\edtext{{\edlabel{{{label}-f}}}}{{\xxref{{{label}-d}}{{{label}-f}}\lemma{{")
    text = latex("<lg><l>a,</l>" + _app("<l>b</l><l>c</l>", ("B", "")) + "</lg>")[1]
    assert text.count("\\stanza") == 1 and text.count("&\n") == 2


def test_a_quotation_cut_in_two_has_one_source(latex):
    text = latex('<p><cit xml:id="a" next="#b"><quote>una</quote></cit> inquit '
                 '<cit xml:id="b" prev="#a"><quote>altera</quote><bibl>Aug.</bibl></cit></p>')[1]
    assert text.count(r"\Bfootnote") == 1 and r"\xxref" in text


def test_the_source_of_quoted_verses_ends_the_last_verse(latex):
    body = "<p>canit <cit><quote><l>arma</l><l>Troiae</l></quote><bibl>Verg.</bibl></cit> et pergit.</p>"
    assert r"Troiae\footnoteA{Verg.}\&" in latex(body, [("autres-references", "notes")])[1]
    assert r"Troiae \ensuremath{\langle}Verg." in latex(body, [("autres-references", "texte")])[1]


def test_the_indexes(latex):
    body = '<p><persName ref="#p1">Eligius</persName> <placeName key="Roma">Romam</placeName></p>'
    assert "index" not in latex(body)[1]
    text = latex(body, [("index-noms", "true"), ("index-lieux", "true"), ("renvois-index", "page")])[1]
    assert r"Eligius\index[noms]{eloi@Éloi} Romam\index[lieux]{roma@Roma}" in text


def _bible(latex, *citations, params=()):
    """Les entrées de l'index biblique : [(livre, passage)]."""
    body = "<p>" + " ".join(citations) + "</p>"
    text = latex(body, [("index-bible", "true"), ("renvois-index", "page"), *params])[1]
    return re.findall(r"\\index\[bible\]\{[^@]*@\\textbf\{([^}]*)\}(?:![^@]*@([^}]*))?\}", text)


def _cit(reference, kind=' type="bible"'):
    return f"<cit{kind}><quote>x</quote>{reference}</cit>"


@pytest.mark.parametrize("reference, expected", [
    ("Mt. 22:21, uel Mc. 12:17", [("Matthaeus", "22, 21"), ("Marcus", "12, 17")]),
    ("1 Mcc. 1:5-6", [("Machabaeorum I", "1, 5-6")]), ("I Cor. 4, 2.", [("Ad Corinthios I", "4, 2")]),
    ("Prov. XIX, 3", [("Proverbia", "19, 3")]), ("Ps. XLIX", [("Psalmi", "49")]),
    ("Mt. 4:3 et 6", [("Matthaeus", "4, 3"), ("Matthaeus", "4, 6")]),
    ("Ps. 84, 2 ; 94, 7", [("Psalmi", "84, 2"), ("Psalmi", "94, 7")]), ("Iudic. 2:12", [("Iudicum", "2, 12")]),
    ("Gn 1, 26-2, 3", [("Genesis", "1, 26-2, 3")]), ("Jude 3", [("Iudae", "1, 3")]), ("in Psalmos", [("Psalmi", "")]),
    ("Is. 5, 3 (PL 207, col. 145)", [("Isaias", "5, 3")]),
])
def test_a_biblical_reference_is_read_in_its_text(latex, reference, expected):
    assert _bible(latex, _cit(f"<ref>{reference}</ref>")) == expected


def test_a_biblical_reference_is_read_in_its_attributes(latex):
    cit = _cit('<bibl type="Rm" subtype="15" n="31">Rom.</bibl>', ' type="biblia"')
    assert _bible(latex, cit, params=[("noms-des-livres", "fr")]) == [("Romains", "15, 31")]
    assert _bible(latex, _cit('<ref cRef="Lc_2:7">infra</ref>')) == [("Lucas", "2, 7")]


def test_a_citation_without_type_is_biblical_when_its_source_reads_so(latex):
    for reference, biblical in (("Cf. Os. 4:8", True), ("Aug., Ep. 5, 3", False), ("Hugo, Is. 5, 3", False),
                                ("Mt. 99, 1", False), ("Verg., Aen. 1, 1", False)):
        text = latex(f"<p>{_cit(f'<ref>{reference}</ref>', '')}</p>")[1]
        assert (r"\langle" in text) == biblical, reference


def test_the_books_follow_the_bible_and_the_chapters_their_number(latex):
    text = latex("<p>" + "".join(_cit(f"<ref>{r}</ref>") for r in ("Apc 1, 1", "Gn 10, 2", "Gn 2, 11", "Gn 2, 9")) + "</p>",
                 [("index-bible", "true")])[1]
    keys = re.findall(r"\\edindex\[bible\]\{([^@]*)@[^!]*!([^@]*)@([^}]*)\}", text)
    assert [passage for _book, _key, passage in sorted(keys)] == ["2, 9", "2, 11", "10, 2", "1, 1"]


def test_the_index_of_the_other_sources(latex):
    def entries(source, kind=""):
        text = latex(f"<p>{_cit(source, kind)}</p>", [("index-sources", "true"), ("renvois-index", "page")])[1]
        return [re.sub(r"[^!@{}]*@|\\\\text\\w+", "", e) for e in re.findall(r"\\index\[sources\]\{(.*?)\}(?= |x|\\|$)", text)]
    assert entries("<bibl>Cf. Verg., Aen. I, 12.</bibl>") == [r"\textbf{Verg.}!\textit{Aen.}!I, 12"]
    assert entries("<bibl><author>Verg.</author> <title>Aen.</title> <biblScope>1, 1</biblScope></bibl>") == [
        r"\textbf{Verg.}!\textit{Aen.}!1, 1"]
    assert entries("<ref>Gn 1, 1</ref>") == []


def test_a_source_record_without_a_title_is_not_repeated(latex):
    body = ('<listBibl><bibl xml:id="thiel"><author>Thiel</author></bibl></listBibl><p>'
            + _cit('<bibl corresp="#thiel">Thiel, <citedRange>p. 338</citedRange></bibl>', "") + "</p>")
    text = latex(body, [("index-sources", "true"), ("renvois-index", "page")])[1]
    assert re.findall(r"\\index\[sources\]\{(.*?)\}(?= |x|\\|$)", text) == [r"thiel@\textbf{Thiel}!pp. 0338@p. 338"]


def test_the_exempla_and_the_interpretations(latex):
    body = ('<p><cit type="exemplum"><quote>x</quote><bibl n="12">T.</bibl></cit> '
            '<cit type="interp" n="Esther = abscondita"><quote>y</quote><bibl>Thiel</bibl></cit></p>')
    text = latex(body, [("index-exempla", "true"), ("index-interpretations", "true"), ("renvois-index", "page")])[1]
    assert r"\index[exempla]{x0012@Ex. 12}" in text
    assert r"\index[interpretations]{esther@\textbf{Esther}!abscondita@abscondita}" in text


FOLIOS = ('<p><pb edRef="#A" n="1r"/>a <pb ed="#B" n="7v"/>b <app><lem wit="#A">c</lem>'
          '<rdg wit="#B"><pb edRef="#B" n="8r"/>d</rdg></app></p>')


@pytest.mark.parametrize("params, shown", [
    ((), ["1r"]), ((("folios-temoin", "B"),), ["7v", "8r"]),
    ((("folios-temoin", "tous"),), ["α 1r", "B 7v", "B 8r"]),
    ((("folios-temoin", "B"), ("folios-sigle", "true")), ["B 7v", "B 8r"]), ((("folios", "aucun"),), [])])
def test_the_folios_are_those_of_the_chosen_witness(latex, params, shown):
    assert re.findall(r"ledsidenote\{\\footnotesize ([^}]*)\}", latex(FOLIOS, params)[1]) == shown


def test_the_notes_have_their_own_language(latex):
    body = "<p>a<note>Une note.</note></p>"
    assert r"\footnoteA{Une note.}" in latex(body)[1]
    head, text = latex(body, [("langue-notes", "fr")])
    assert r"\footnoteA{\textfrench{Une note.}}" in text
    assert r"\setmainlanguage{latin}" in head and "]{french}" in head


def test_the_headers_and_the_page_numbers(latex):
    head = latex("<p>a</p>")[0]
    assert r"\fancyhead[LE]{\normalsize \numeropage{\thepage}}" in head
    assert r"\fancyhead[CE]{\small \textsc{Titre" in head and r"\fancyhead[CO]{\small \textsc{\rightmark}}" in head
    # Le titre courant cède la place au numéro de page.
    head = latex("<p>a</p>", [("position-titres-courants", "exterieur")])[0]
    assert r"\fancyhead[CE]{\small" in head and r"\fancyhead[LE]{\small" not in head
    head = latex("<p>a</p>", [("place-pagination", "bas"), ("contenu-courant-gauche", "aucun"),
                              ("contenu-courant-droite", "texte"), ("titre-courant-droite", "A & B")])[0]
    assert r"\fancyfoot[RO]" in head and r"\fancyhead[CO]{\small \textsc{A \& B}}" in head
    assert r"\fancyhead[CE]" not in head


def test_the_separator_and_the_quotation_marks_can_be_chosen(latex):
    head, text = latex(CITE, [("separateur-lemme", "%"), ("guillemets-citations", "chevrons-inverses"),
                              ("espace-guillemets", "true")])
    assert r"\Xlemmaseparator{\%}" in head and "»~arma~«" in text


def test_the_layers_of_notes_are_set_once_the_page_is_known(latex):
    """Avant \\begin{document}, reledmac sous-estime leur hauteur : la page déborde."""
    whole = "".join(latex(CITE))
    places = [whole.index(part) for part in ("\\AtBeginDocument{%", "\\Xarrangement[A]", "\\lignedenote",
                                             "\\begin{document}")]
    assert places == sorted(places) and whole.count("\\Xarrangement[A]") == 1


def test_personal_commands_come_last_and_as_they_are(latex):
    assert "Commandes personnelles" not in "".join(latex(CITE))
    code = "\\usepackage{microtype} % 100 %\r\n\\AtBeginDocument{\\Xarrangement[A]{normal}}"
    whole = "".join(latex(CITE, [("commandes-latex", code)]))
    place = whole.index(code.replace("\r\n", "\n") + "\n")
    assert whole.index("\\Xarrangement[A]{paragraph}") < place < whole.index("\\begin{document}")


def test_the_included_stylesheet_follows_a_copy():
    assert included_stylesheets(VARIANS_STYLESHEETS / lo.STYLESHEET) == ["apparat-commun.xsl", "index-bible.xsl"]


def test_every_choice_of_the_form_is_known_to_the_stylesheet(latex):
    """Une valeur sans correspondance laisserait une commande vide."""
    empty = re.compile(r"\\(?:lineation|linenummargin|sidenotemargin|Xarrangement\[A\]|Xlemmaseparator|Xbeforenotes\[A\])\{\}")
    menus = [option for option in lo.OPTIONS.values() if option.kind in ("choice", "editable")]
    for rank in range(max(len(option.choices) for option in menus)):
        head, text = latex(CITE, [(o.name, o.choices[rank % len(o.choices)][0]) for o in menus])
        assert not empty.search(head), rank
        assert "arma" in text


@pytest.mark.skipif(shutil.which("xelatex") is None, reason="XeLaTeX n'est pas installé")
@pytest.mark.parametrize("params", [(), (("index-noms", "true"), ("index-bible", "true"), ("index-sources", "true"), ("table-matieres", "true"), ("recto-verso", "false"),
                                         ("disposition-apparat", "deux-colonnes"), ("references-bibliques", "etage"),
                                         ("style-pagination", "romain"), ("prologue-index-noms", "Voici 100 %"),
                                         ("langue-notes", "fr"), ("style-titre", "capitales"))])
def test_xelatex_composes_the_edition(latex, project, params):
    latex('<div><head>De ' + _app("uirtute", ("B", "uitio")) + "</head>" + CITE
          + _app("<p>Primus.</p><p>Secundus.</p>", ("B", ""))
          + '<lg><l>uersus</l><l>alter</l></lg><p><persName ref="#p1">Eligius</persName></p></div>', params)
    folder = project.root_dir / "publications"
    for _turn in range(2):
        done = subprocess.run(["xelatex", "-interaction=nonstopmode", "l.tex"], cwd=folder, capture_output=True,
                              timeout=120, encoding="utf-8", errors="replace")
    missing = re.search(r"File `([^']+)' not found", done.stdout)
    if missing:
        pytest.skip(f"paquet LaTeX absent : {missing.group(1)}")
    assert done.returncode == 0, done.stdout[-2000:]
    assert (folder / "l.pdf").stat().st_size > 1000


def test_a_heading_moves_to_the_next_page_only_for_want_of_room(latex):
    r"""``\needspace`` coupait la page dès le premier tiers ; ``\Needspace``, non."""
    _head, text = latex("<div><head>De arte</head>" + CITE + "</div>")
    assert r"\Needspace{" in text and r"\needspace{" not in text
