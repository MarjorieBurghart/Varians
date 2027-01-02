# -*- coding: utf-8 -*-
"""vers-tei4print.xsl : de la TEI courante à TEI4Print.

Trois preuves : un exemple de l'ODD s'imprime de même une fois converti ; un
encodage courant devient ce qu'on attend, et valide ; une édition entière
s'imprime comme avant."""
from __future__ import annotations

import re

import pytest
from lxml import etree

import schematron
import test_tei4print as odd

saxonche = pytest.importorskip("saxonche")
N = "{http://www.tei-c.org/ns/1.0}"
HEADER = """<teiHeader><fileDesc><titleStmt><title>T</title></titleStmt><publicationStmt><p/></publicationStmt><sourceDesc>
<listWit><witness xml:id="A"/><witness xml:id="B"/><witness xml:id="C"/></listWit>
<listBibl><bibl xml:id="verg-aen"><author>Vergilius</author><title>Aeneis</title></bibl></listBibl></sourceDesc></fileDesc>
<profileDesc><handNotes><handNote xml:id="m2" n="2"/></handNotes></profileDesc></teiHeader>"""


@pytest.fixture(scope="module")
def sheets():
    with saxonche.PySaxonProcessor(license=False) as processor:
        engine = processor.new_xslt30_processor()
        names = ("vers-tei4print", "edition-idml")
        ready = {name: engine.compile_stylesheet(stylesheet_file=str(odd.ROOT / "rendering" / f"{name}.xsl")) for name in names}

        def run(name, source):
            return ready[name].transform_to_string(xdm_node=processor.parse_xml(xml_text=source))
        yield run


def _problems(text):
    tree = etree.ElementTree(etree.fromstring(text.encode("utf-8")))
    grammar = etree.RelaxNG(etree.parse(odd.SCHEMA))
    grammar.validate(tree)
    report = schematron.validate(tree, [odd.SCHEMA])
    assert report.rules and not report.errors and not report.error
    return [e.message for e in grammar.error_log] + [i.message for i in report.issues]


def _printed(output):
    """Les mots et les notes de l'édition imprimée, sans les identifiants."""
    rows = []
    for e in etree.fromstring(output.encode("utf-8")).iter(etree.Element):
        if e.tag in ("t", "debut"):
            rows += re.findall(r"\w+|[^\w\s]", e.text or "")
        else:
            rows.append((e.tag, sorted((k, " ".join(v.split())) for k, v in e.attrib.items() if k not in ("n", "groupe"))))
    return rows


@pytest.mark.parametrize("source, expected, valid", odd.GOOD)
def test_tei4print_stays_as_it_is(sheets, source, expected, valid):
    source = source.decode("utf-8")
    converted = sheets("vers-tei4print", source)
    assert _problems(converted) == [] and "À vérifier" not in converted
    assert _printed(sheets("edition-idml", converted)) == _printed(sheets("edition-idml", source))


# L'encodage, ce qu'il devient, et un morceau du message s'il y en a un.
CASES = [
    ('<app><rdg wit="#A">rex</rdg><rdgGrp><rdg wit="#B #C">dux</rdg></rdgGrp></app>',
     '<app><lem wit="#A">rex</lem><rdg wit="#B #C">dux</rdg></app>', ""),
    ('<app><lem wit="#A">rex</lem><note>sic omnes</note></app>', 'rex<note>sic omnes</note>', "<app> sans variante"),
    ('<app><lem wit="#A">magnus rex</lem><rdg wit="#B #C">magnus <app><lem wit="#B">dux</lem><rdg wit="#C">lex</rdg></app></rdg></app>',
     '<app><lem wit="#A">magnus rex</lem><rdg wit="#B">magnus dux</rdg><rdg wit="#C">magnus lex</rdg></app>', ""),
    ('<app><lem wit="#A">rex</lem><rdg wit="#B" type="antecorr">res</rdg><rdg wit="#B" type="postcorr">lex</rdg></app>',
     '<app><lem wit="#A">rex</lem><rdg wit="#B"><subst><del>res</del><add>lex</add></subst></rdg></app>', "avant correction"),
    ('<app><lem wit="#A #B">rex</lem><rdg wit="#B" type="antecorr"/></app>',
     '<app><lem wit="#A">rex</lem><rdg wit="#B"><add>rex</add></rdg></app>', "avant correction"),
    ('<app><lem wit="#A #B">rex</lem><rdg wit="#B" hand="#m2">dux</rdg></app>',
     '<app><lem wit="#A">rex</lem><rdg wit="#B"><subst><del>rex</del><add hand="#m2">dux</add></subst></rdg></app>', ""),
    ('<app><lem wit="#A">rex <surplus>rex</surplus> magnus</lem><rdg wit="#B">dux</rdg></app>',
     '<app><lem>rex magnus</lem><rdg wit="#A">rex rex magnus</rdg><rdg wit="#B">dux</rdg></app>', ""),
    ('<app><lem>remanent</lem><rdg wit="#B"><sic>reremanent</sic></rdg></app>',
     '<app><lem>remanent</lem><rdg wit="#B"><sic>reremanent</sic></rdg></app>', ""),
    ('r<subst><del>e</del><add>u</add></subst>x', '<app><lem>rux</lem><rdg wit="#A">r<subst><del>e</del><add>u</add></subst>x</rdg></app>',
     "entrée créée pour le témoin A"),
    ('<unclear>rex</unclear> <abbr>et</abbr> <choice><abbr>dns</abbr><expan>dominus</expan></choice>', "rex et dominus", "<unclear> hors"),
    ('<hi rend="italics">a</hi>, <emph>b</emph>, <hi rend="font-weight:bold">c</hi>',
     '<hi rend="italic">a</hi>, <hi rend="italic">b</hi>, <hi rend="bold">c</hi>', ""),
    ('a<note place="foot"><p>Un.</p><p>Deux.</p></note>', "a<note>Un. Deux.</note>", ""),
    ('fu<lb edRef="#A" break="no"/>\n  it <pb ed="A" n="2v"/>et', 'fuit <pb edRef="#A" n="2v"/>et', ""),
    ('<gap reason="illegible" quantity="2" unit="words"/>', '<gap reason="illegible" extent="2 mots"/>', ""),
    ('<cit><quote>x</quote><bibl type="Mt" subtype="22" n="21">Mt 22, 21</bibl></cit>',
     '<cit type="biblia"><quote>x</quote><ref cRef="Mt 22:21">Mt 22, 21</ref></cit>', ""),
    ('<cit type="bible"><quote>x</quote><bibl type="Gn" subtype="45" n="4"/></cit>',
     '<cit type="biblia"><quote>x</quote><ref cRef="Gn 45:4"/></cit>', "imprimée d’après @cRef"),
    ('<cit><quote>arma</quote><ref target="#verg-aen">Verg., Aen. 1, 1</ref></cit>',
     '<cit><quote>arma</quote><bibl corresp="#verg-aen">Verg., Aen. <citedRange>1, 1</citedRange></bibl></cit>', ""),
    ('<persName key="Cesar">Cesar</persName>', '<persName ref="#pers-cesar-1015">Cesar</persName>', ""),
]


@pytest.mark.parametrize("source, expected, message", CASES, ids=[str(n) for n in range(1, len(CASES) + 1)])
def test_common_encodings(sheets, source, expected, message):
    converted = sheets("vers-tei4print", f'<TEI xmlns="{N[1:-1]}">{HEADER}<text><body><p>in {source} cd</p></body></text></TEI>')
    assert f"<p>in {expected} cd</p>" in converted.replace("  ", " ")
    assert _problems(converted) == []
    assert message in converted and ("À vérifier" in converted) == bool(message)


def test_divisions_are_put_in_order(sheets):
    source = ('<div1><p>a</p><head>Milieu</head><ab>b</ab><quote>c</quote><l>un</l> <l>deux</l><divGen type="res"/></div1>'
              '<p>fin <index indexName="res"><term>x</term></index></p>')
    converted = sheets("vers-tei4print", f'<TEI xmlns="{N[1:-1]}">{HEADER}<text><body>{source}</body></text></TEI>')
    body = re.sub(r">\s+<", "><", converted[converted.index("<body>"):])
    assert body.startswith('<body><div><p>a</p><div><head>Milieu</head><p>b</p><p><quote>c</quote></p>'
                           '<lg><l>un</l><l>deux</l></lg></div></div><div><p>fin ')
    assert '<back><divGen type="res"><head>Index</head></divGen></back>' in body and _problems(converted) == []


def test_what_cannot_be_settled_is_said(sheets):
    source = '<listApp><app from="#a"><rdg wit="#A">y</rdg></app></listApp><p><cit type="bible"><quote>x</quote><ref>Mt 4:3; Mc 5:6</ref></cit></p>'
    converted = sheets("vers-tei4print", f'<TEI xmlns="{N[1:-1]}">{HEADER}<text><body>{source}</body></text></TEI>')
    assert "Apparat séparé du texte (<listApp>)" in converted
    assert 'cRef="Mt 4:3; Mc 5:6"' in converted and _problems(converted) == []


def test_a_whole_edition_is_printed_as_before(sheets):
    source = (odd.ROOT / "tests" / "data" / "exemple" / "xml" / "edition.xml").read_text(encoding="utf-8")
    converted = sheets("vers-tei4print", source)
    assert _problems(converted) == []
    before, after = (_printed(sheets("edition-idml", text)) for text in (source, converted))
    differ = [k for k, (a, b) in enumerate(zip(before, after)) if a != b]
    first = differ[0]
    # Une seule : un apparat sans leçon pour le témoin de base, « lecture… non disponible » devient « lacune ».
    assert before[first:first + 5] == ["lecture", "du", "témoin", "non", "disponible"] and after[first] == "lacune"
    rest = [x for x in before[first + 5:] if "lecture du témoin" not in str(x)], [x for x in after[first + 1:] if "lacune" not in str(x)]
    assert rest[0] == rest[1]
