# -*- coding: utf-8 -*-
"""Écriture verticale dans le viewer web (V0.9.4.8), pour le chinois et le
japonais : colonnes lues de haut en bas et de droite à gauche.

Réglage du projet (Projet ▸ Paramètres…, « Écriture du texte dans le viewer
web ») : ``<webViewer … writingMode="vertical"/>``, écrit seulement pour
l'écriture verticale ; absent : horizontale, comme avant (attribut
facultatif : le numéro de format reste 1). Le viewer met alors le texte de
lecture en colonnes (``writing-mode: vertical-rl``), qu'on fait défiler de
droite à gauche ; le titre, le sommaire et l'interface restent horizontaux.
Le lecteur peut repasser à l'horizontale par une case de l'en-tête. Les
tests dans Chromium sont ignorés sans Playwright ni Chromium."""
from __future__ import annotations

import os
import xml.etree.ElementTree as ET

import pytest

import script_samples as samples
from corpus_data import copy_example
from project_config import load_project
from web_viewer.generator import generate

LANGUAGES = ("fr", "en", "de", "ja", "cs", "it", "ru")


def _vertical_project(root):
    project = copy_example(root)
    text = project.read_text(encoding="utf-8")
    assert text.count("<webViewer ") == 1
    project.write_text(text.replace("<webViewer ", '<webViewer writingMode="vertical" '), encoding="utf-8")
    edition = project.parent / "xml" / "edition.xml"
    edition.write_text(samples.with_samples(edition.read_text(encoding="utf-8")), encoding="utf-8")
    return project


def test_reading_the_attribute(tmp_path):
    plain = copy_example(tmp_path / "simple")
    assert load_project(plain).web_vertical is False
    assert load_project(_vertical_project(tmp_path / "vertical")).web_vertical is True


def test_the_attribute_is_written_only_for_vertical_writing(tmp_path):
    from dataclasses import replace

    from project_management import ProjectDraft, WitnessDraft, write_project_xml
    (tmp_path / "xml").mkdir()
    edition = tmp_path / "xml" / "edition.xml"
    edition.write_text("<TEI/>", encoding="utf-8")
    draft = ProjectDraft("Essai", edition, "ja", "en", tmp_path / "i18n", tmp_path / "rendering" / "tei-to-html.xsl",
                         tmp_path / "rendering" / "tei.css", tmp_path / "rendering" / "custom-elements.xml",
                         tmp_path / "web_output", "viewer.html", [WitnessDraft("A", "A")], "A",
                         xslt_mode="builtin", schema_mode="none")
    path = write_project_xml(tmp_path / "project.xml", draft)
    assert ET.parse(path).getroot().find("webViewer").get("writingMode") is None
    path = write_project_xml(tmp_path / "project.xml", replace(draft, web_vertical=True))
    root = ET.parse(path).getroot()
    assert root.get("version") == "1" and root.find("webViewer").get("writingMode") == "vertical"
    assert load_project(path).web_vertical is True


def test_the_viewer_data_say_so(tmp_path):
    _output, _unaligned, data = generate(_vertical_project(tmp_path / "exemple"))
    assert data["meta"]["vertical"] is True
    # Un projet ordinaire : rien de plus dans les données (leur empreinte ne change pas).
    _output, _unaligned, data = generate(copy_example(tmp_path / "simple"))
    assert "vertical" not in data["meta"]


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_texts_exist_in_every_language(language):
    catalog = ET.parse(f"i18n/{language}.xml").getroot()
    keys = {string.get("key") for string in catalog.iter("string")}
    assert {"project.web_writing", "project.web_writing.horizontal", "project.web_writing.vertical",
            "project.web_writing.tip", "viewer.vertical"} <= keys


@pytest.fixture(scope="module")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as playwright:
        try:
            launched = playwright.chromium.launch(headless=True, executable_path=os.environ.get("CHROMIUM") or None,
                                                  args=["--no-sandbox"])
        except Exception as exc:          # Chromium absent
            pytest.skip(f"Chromium indisponible : {exc}")
        yield launched
        launched.close()


@pytest.fixture(scope="module")
def viewer(browser, tmp_path_factory):
    output, _unaligned, _data = generate(_vertical_project(tmp_path_factory.mktemp("vertical") / "exemple"))
    page = browser.new_page(viewport={"width": 1400, "height": 900})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.route("http://**", lambda route: route.abort())
    page.route("https://**", lambda route: route.abort())
    page.goto(output.as_uri())
    yield page
    assert not errors, errors
    page.close()


def _style(page, selector, prop):
    return page.eval_on_selector(selector, f"e=>getComputedStyle(e).{prop}")


def test_the_reading_text_is_in_columns(viewer):
    assert _style(viewer, "#document", "writingMode") == "vertical-rl"
    for selector in ("#docTitle", "header"):
        assert _style(viewer, selector, "writingMode") == "horizontal-tb"
    assert viewer.is_visible("#verticalOption") and viewer.is_checked("#vertical")


def test_the_text_starts_on_the_right_and_scrolls_to_the_left(viewer):
    box = viewer.eval_on_selector("#document", "e=>[e.scrollWidth,e.clientWidth]")
    assert box[0] > box[1]                       # plus de colonnes que la largeur
    # Au départ, on voit le début du texte : la première colonne est à droite.
    first = viewer.eval_on_selector("#document .tei-p", "e=>e.getBoundingClientRect().right")
    frame = viewer.eval_on_selector("#document", "e=>e.getBoundingClientRect().right")
    assert frame - 80 < first <= frame + 1


def test_the_reader_can_switch_back_to_horizontal(viewer):
    viewer.uncheck("#vertical")
    try:
        assert _style(viewer, "#document", "writingMode") == "horizontal-tb"
    finally:
        viewer.check("#vertical")
    assert _style(viewer, "#document", "writingMode") == "vertical-rl"


def test_a_horizontal_project_has_no_switch(browser, tmp_path):
    output, _unaligned, _data = generate(copy_example(tmp_path / "simple"))
    page = browser.new_page()
    page.route("http://**", lambda route: route.abort())
    page.route("https://**", lambda route: route.abort())
    page.goto(output.as_uri())
    assert page.eval_on_selector("#document", "e=>getComputedStyle(e).writingMode") == "horizontal-tb"
    assert not page.is_visible("#verticalOption")
    page.close()
