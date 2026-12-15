# -*- coding: utf-8 -*-
"""Ordre des pages d'un témoin (V0.9.4.8).

Réglage par témoin, dans project.xml : ``<witness … pageOrder="rtl"/>``
pour un livre qui se lit de droite à gauche (arabe, hébreu, japonais,
chinois…). Une image en double page y donne d'abord sa partie droite : les
flèches du panneau en mode page, la liste des pages et le viewer web suivent
cet ordre. Les images elles-mêmes gardent l'ordre de leur source. Absent (ou
toute autre valeur) : de gauche à droite, comme avant. Un attribut
facultatif ajouté, que les versions précédentes ignorent : le numéro de
format de project.xml ne change pas (DEVELOPER_HANDOFF, chapitre 4)."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from folio_navigation import folios_for_witness, page_folios, split_surface_into_folios
from project_config import load_project
from project_management import ProjectDraft, WitnessDraft, write_project_xml

XML = '''<TEI xmlns="http://www.tei-c.org/ns/1.0"><facsimile>
<surface xml:id="L-p0008" n="008"><graphic url="spread.jpg"/></surface>
<surface xml:id="L-p0009" n="009"><graphic url="single.jpg"/></surface>
</facsimile><text><body><p>texte</p></body></text></TEI>'''
SPREAD, _IDS = split_surface_into_folios(XML, "L-p0008", "p. 12", "p. 13", 3924, 2704, split_pixel=1973)


def _pages(order):
    return [f.ref for f in page_folios(folios_for_witness(SPREAD, "L", ["L-p0008", "L-p0009"], page_order=order))]


def test_left_to_right_by_default():
    assert _pages("ltr") == ["L-p0008-left", "L-p0008-right", "L-p0009"]
    assert [f.ref for f in page_folios(folios_for_witness(SPREAD, "L", ["L-p0008", "L-p0009"]))] == _pages("ltr")


def test_a_right_to_left_book_shows_the_right_page_first():
    assert _pages("rtl") == ["L-p0008-right", "L-p0008-left", "L-p0009"]
    # L'image entière reste avant ses deux parties.
    assert [f.ref for f in folios_for_witness(SPREAD, "L", ["L-p0008"], page_order="rtl")] == [
        "L-p0008", "L-p0008-right", "L-p0008-left"]


def _draft(root: Path, witnesses) -> ProjectDraft:
    (root / "xml").mkdir(parents=True, exist_ok=True)
    edition = root / "xml" / "edition.xml"
    edition.write_text("<TEI/>", encoding="utf-8")
    return ProjectDraft(
        "Essai", edition, "fr", "en", root / "i18n",
        root / "rendering" / "tei-to-html.xsl", root / "rendering" / "tei.css",
        root / "rendering" / "custom-elements.xml", root / "web_output", "viewer.html",
        witnesses, "A", xslt_mode="builtin", schema_mode="none",
    )


def test_the_order_is_written_only_for_a_right_to_left_book(tmp_path):
    draft = _draft(tmp_path, [WitnessDraft("A", "A"), WitnessDraft("B", "B", page_order="rtl")])
    path = write_project_xml(tmp_path / "project.xml", draft)
    root = ET.parse(path).getroot()
    assert root.get("version") == "1"
    assert {w.get("id"): w.get("pageOrder") for w in root.iter("witness")} == {"A": None, "B": "rtl"}
    project = load_project(path)
    assert [(w.id, w.page_order) for w in project.witnesses] == [("A", "ltr"), ("B", "rtl")]


@pytest.mark.parametrize("value, expected", [(None, "ltr"), ("rtl", "rtl"), ("RTL", "rtl"), ("ltr", "ltr"),
                                             ("sideways", "ltr")])
def test_reading_the_attribute(tmp_path, value, expected):
    attribute = f' pageOrder="{value}"' if value is not None else ""
    (tmp_path / "xml").mkdir()
    (tmp_path / "xml" / "edition.xml").write_text("<TEI/>", encoding="utf-8")
    path = tmp_path / "project.xml"
    path.write_text('<teiManuscriptProject version="1"><title>Essai</title><edition file="xml/edition.xml"/>'
                    f'<witnesses base="A"><witness id="A" label="A"{attribute}/></witnesses>'
                    '</teiManuscriptProject>', encoding="utf-8")
    assert load_project(path).witnesses[0].page_order == expected


def test_the_web_viewer_follows_the_order():
    from web_viewer.generator import _folio_objects
    pages = [{"tei_surface_id": "L-p0008"}, {"tei_surface_id": "L-p0009"}]
    assert [f.ref for f in page_folios(_folio_objects(SPREAD, "L", pages, page_order="rtl"))] == _pages("rtl")
    assert [f.ref for f in page_folios(_folio_objects(SPREAD, "L", pages))] == _pages("ltr")


def test_the_window_gives_each_witness_the_order_of_its_book(tmp_path):
    """``MainWindow._refresh_folio_navigation`` lit l'ordre de chaque témoin
    dans la configuration du projet (sans réglage : de gauche à droite)."""
    import textwrap
    from types import SimpleNamespace

    import folio_navigation as F
    import image_sources
    from test_folio_refresh_performance import Document, Panel
    from varians_source import method_source
    namespace = {"folios_for_witness": folios_for_witness, "facsimile_markup": F.facsimile_markup,
                 "facsimile_surfaces": F.facsimile_surfaces,
                 "surface_labels": lambda panel, root: image_sources.surface_labels(panel, root)}
    exec(textwrap.dedent(method_source("MainWindow", "_refresh_folio_navigation")), namespace)
    session = SimpleNamespace(text_document=Document(SPREAD))
    witnesses = (SimpleNamespace(id="L", page_order="rtl"), SimpleNamespace(id="M", page_order="ltr"))
    window = SimpleNamespace(edition_session=session, document=session,
                             project=SimpleNamespace(root_dir=tmp_path, witnesses=witnesses),
                             panels={"L": Panel(["L-p0008"]), "M": Panel(["L-p0008"]), "N": Panel(["L-p0008"])})
    namespace["_refresh_folio_navigation"](window, None, True)
    assert [f.ref for f in page_folios(window.panels["L"].folios)] == ["L-p0008-right", "L-p0008-left"]
    for unchanged in ("M", "N"):
        assert [f.ref for f in page_folios(window.panels[unchanged].folios)] == ["L-p0008-left", "L-p0008-right"]
