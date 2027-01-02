# -*- coding: utf-8 -*-
"""TEI4Print : chaque exemple de l'ODD est valide et imprimé comme il le dit, ou refusé avec son message.

Un exemple est suivi, dans l'ODD, de son rendu (<list type="rendu">) ou, s'il
est valid="false", de la <note> qui dit pourquoi il est refusé."""
from __future__ import annotations

import re
from pathlib import Path

import pytest
from lxml import etree

import idml
import schematron

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "resources" / "schemas" / "tei4print"
TEI = "{http://www.tei-c.org/ns/1.0}"
EXAMPLES = "{http://www.tei-c.org/ns/Examples}"
SCHEMA = FOLDER / "tei4print.rng"


def _tei(node):
    """La copie d'un exemple, dans l'espace de noms de la TEI."""
    copy = etree.Element(TEI + etree.QName(node).localname, dict(node.attrib), nsmap={None: TEI[1:-1]})
    copy.text, copy.tail = node.text, node.tail
    copy.extend(_tei(child) for child in node.iterchildren(etree.Element))
    return copy


def _examples():
    odd = etree.parse(FOLDER / "tei4print.odd", etree.XMLParser(remove_comments=True))
    model, found = None, []
    for example in odd.iter(EXAMPLES + "egXML"):
        case = next(a for a in example.iterancestors(TEI + "div")).get("{http://www.w3.org/XML/1998/namespace}id")
        content = _tei(example)
        first = content[0].tag if not (content.text or "").strip() else ""
        if first == TEI + "TEI":
            document = model = content[0]
        else:
            document = _tei(model)
            text = document.find(TEI + "text")
            if first == TEI + "text":
                document.replace(text, content[0])
            else:
                text[0].clear()
                block = first in {TEI + n for n in ("div", "p", "list", "lg")}
                content.tag = TEI + ("div" if block else "p")
                content.attrib.clear()
                if block and first == TEI + "div":
                    content.tag = TEI + "body"
                    text.replace(text[0], content)
                else:
                    text[0].append(content)
                content.tail = None
        found.append(pytest.param(etree.tostring(document), example.getnext(), example.get("valid") != "false",
                                  id=f"{case}-{sum(p.id.startswith(case + '-') for p in found) + 1}"))
    return found


CASES = _examples()
GOOD = [p for p in CASES if p.values[2]]
BAD = [p for p in CASES if not p.values[2]]


@pytest.fixture(scope="module")
def grammar():
    return etree.RelaxNG(etree.parse(SCHEMA))


def _rules(tree):
    report = schematron.validate(tree, [SCHEMA])
    assert report.rules and not report.errors and not report.error, report      # des règles fausses ne diraient rien
    return [(issue.level, issue.message) for issue in report.issues]


def _marked(runs):
    """Le texte, avec l'italique entre astérisques."""
    text = "".join(f"*{t}*" if "it" in styles else t for t, styles in runs)
    return re.sub(r"\s+", " ", re.sub(r"\*(\s*)\*", r"\1", text)).strip()


def _expected(items):
    return [(i.get("n"), _marked([(i.text or "", ())] + [r for h in i for r in ((h.text or "", ("it",)), (h.tail or "", ()))]))
            for i in items]


@pytest.fixture(scope="module")
def printed():
    saxonche = pytest.importorskip("saxonche")
    with saxonche.PySaxonProcessor(license=False) as processor:
        sheet = processor.new_xslt30_processor().compile_stylesheet(stylesheet_file=str(ROOT / "rendering" / "edition-idml.xsl"))
        for name in ("bible", "noms", "lieux"):
            sheet.set_parameter(f"index-{name}", processor.make_boolean_value(True))

        def run(source):
            output = sheet.transform_to_string(xdm_node=processor.parse_xml(xml_text=source.decode("utf-8")))
            rows, name = [], lambda e: etree.QName(e).localname
            for block in etree.fromstring(output.encode("utf-8")).iter("{*}bloc"):
                text, others = [], []
                for e in block:
                    if name(e) == "t":
                        text.append((e.text or "", ("it",) if "it" in e.get("s", "").split() else ()))
                    elif name(e) == "x":
                        text += idml.runs(e.get("tex"))
                    elif name(e) == "o":
                        others.append(("folio", e.text))
                    elif name(e) == "i":
                        entry = [re.sub(r"^.*?@|\\text\w+", "", level).strip("{}") for level in (e.get("tex") or e.text).split("!")]
                        others.append(("index", ", ".join(entry)))
                    elif name(e) == "note":
                        head = [*idml.runs(e.get("lemme")), (" ] ", ())] if e.get("genre") == "apparat" else []
                        others.append(({"apparat": "apparat", "source": "source"}.get(e.get("genre"), "note"),
                                       _marked(head + idml.runs(e.get("tex")))))
                rows += [("texte", _marked(text)), *others]
            return rows
        yield run


@pytest.mark.parametrize("source, expected, valid", GOOD)
def test_a_good_example_is_valid_and_printed_as_told(grammar, printed, source, expected, valid):
    assert expected.get("type") == "rendu"
    tree = etree.fromstring(source).getroottree()
    assert grammar.validate(tree), grammar.error_log
    assert _rules(tree) == []
    assert printed(source) == _expected(expected)


@pytest.mark.parametrize("source, expected, valid", BAD)
def test_a_bad_example_is_refused_with_its_message(grammar, source, expected, valid):
    kind, tree = expected.get("type"), etree.fromstring(source).getroottree()
    assert grammar.validate(tree) == (kind != "schema"), grammar.error_log
    if kind != "schema":
        messages = _rules(tree)
        assert [m for level, m in messages if m.startswith("".join(expected.itertext()))], messages
        assert {str(level).lower() for level, _m in messages} <= ({"warning"} if kind == "alerte" else {"error"})


def test_the_books_are_those_of_the_biblical_index():
    sheet = (ROOT / "rendering" / "index-bible.xsl").read_text(encoding="utf-8")
    books = re.findall(r'code="([^"]+)"', re.search(r'<xsl:variable name="f:livres".*?</xsl:variable>', sheet, re.S)[0])
    assert len(books) == 76
    for name in ("tei4print.odd", "tei4print.rng"):
        assert f"tokenize('{' '.join(books)}', ' ')" in (FOLDER / name).read_text(encoding="utf-8")


def test_every_book_is_indexed_whole_by_chapter_and_by_verses(printed):
    books = re.findall(r'code="([^"]+)"', (ROOT / "rendering" / "index-bible.xsl").read_text(encoding="utf-8"))
    books = list(dict.fromkeys(books))
    assert len(books) == 76
    for shape, ending in (("{}", ""), ("{} 2", ", 2"), ("{} 2:7-9", ", 2, 7-9")):
        cits = " ".join(f'<cit type="biblia"><quote>x</quote><ref cRef="{shape.format(b)}"/></cit>' for b in books)
        rows = printed(f'<TEI xmlns="{TEI[1:-1]}"><teiHeader/><text><body><p>{cits}</p></body></text></TEI>'.encode())
        entries = [text for kind, text in rows if kind == "index"]
        assert rows[0][1] == " ".join(f"x ⟨{shape.format(b)}⟩" for b in books)
        assert len(entries) == 76 and len(set(entries)) == 76 and all(re.sub(r"(, 2|, 2, 7-9)$", "", e) + ending == e for e in entries)
