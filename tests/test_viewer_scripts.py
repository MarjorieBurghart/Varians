# -*- coding: utf-8 -*-
"""Écritures non latines dans le viewer web (V0.9.4.8), pilotées dans
Chromium (ignorées sans Playwright ni Chromium, comme sur GitHub).

Chaque bloc du texte de lecture (paragraphe, titre, vers, élément de liste,
cellule, note, didascalie, résultat de recherche) porte ``dir="auto"`` : le
navigateur l'oriente d'après sa première lettre, comme l'aperçu de Varians
(``text_direction``). Un paragraphe arabe ou hébreu commence donc à droite ;
le numéro d'un vers arabe se place à sa droite, dans la marge ; les listes
et les didascalies ont leur retrait du côté où commence le texte."""
from __future__ import annotations

import os

import pytest

import script_samples as samples
from corpus_data import copy_example
from web_viewer.generator import generate

STANZA = f'<lg><l n="1">{samples.ARABIC}</l><l n="2">{samples.HEBREW}</l></lg>'
LIST = f'<list><item>{samples.ARABIC}</item><item>{samples.HEBREW}</item></list>'
POINTED = f'<p>{samples.HEBREW_POINTED}</p>'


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
    project = copy_example(tmp_path_factory.mktemp("ecritures") / "exemple")
    edition = project.parent / "xml" / "edition.xml"
    text = samples.with_samples(edition.read_text(encoding="utf-8"))
    text = text.replace(samples.PARAGRAPHS, samples.PARAGRAPHS + STANZA + LIST + POINTED, 1)
    edition.write_text(text, encoding="utf-8")
    output, _unaligned, _data = generate(project)
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.route("http://**", lambda route: route.abort())
    page.route("https://**", lambda route: route.abort())
    page.goto(output.as_uri())
    yield page
    assert not errors, errors
    page.close()


def _direction(page, selector, word):
    return page.eval_on_selector_all(
        selector, "(els, word) => els.filter(e => e.textContent.includes(word))"
                  ".map(e => getComputedStyle(e).direction)", word)


@pytest.mark.parametrize("word, expected", [
    (samples.ARABIC, "rtl"), (samples.HEBREW, "rtl"), (samples.CHINESE, "ltr"), (samples.JAPANESE, "ltr")])
def test_each_paragraph_takes_the_direction_of_its_first_letter(viewer, word, expected):
    assert _direction(viewer, "#document .tei-p", word) == [expected]


def test_a_latin_paragraph_stays_left_to_right(viewer):
    assert set(_direction(viewer, "#document .tei-p", "In q")) == {"ltr"}


def test_a_right_to_left_paragraph_starts_on_the_right(viewer):
    gap = viewer.eval_on_selector_all(
        "#document .tei-p", """(els, word) => els.filter(e => e.textContent.includes(word)).map(e => {
            const range = document.createRange(); range.selectNodeContents(e);
            return e.getBoundingClientRect().right - range.getBoundingClientRect().right })""", samples.HEBREW)
    assert len(gap) == 1 and abs(gap[0]) < 4


def test_verses_and_list_items_take_their_own_direction(viewer):
    assert _direction(viewer, "#document .tei-l", samples.ARABIC) == ["rtl"]
    assert _direction(viewer, "#document .tei-list li", samples.HEBREW) == ["rtl"]
    # Le numéro d'un vers arabe est à droite du vers, dans la marge.
    side = viewer.eval_on_selector_all(
        "#document .tei-l", """(els, word) => els.filter(e => e.textContent.includes(word)).map(e =>
            e.querySelector('.verse-n').getBoundingClientRect().left - e.getBoundingClientRect().right)""",
        samples.ARABIC)
    assert len(side) == 1 and side[0] >= 0


def test_search_results_take_the_direction_of_their_text(viewer):
    viewer.fill("#search", "الشيخ")
    viewer.click("#searchButton")
    # La recherche différée de la frappe (180 ms) redessine la liste : la
    # lecture se fait en une seule évaluation, sur les résultats affichés,
    # jamais sur des éléments déjà retirés (direction vide).
    viewer.wait_for_function("""() => {
        const results = [...document.querySelectorAll('.search-result')];
        return results.length > 0 && results.every(e => getComputedStyle(e).direction === 'rtl');
    }""", timeout=5000)


def test_the_search_can_ignore_the_hebrew_points(viewer):
    def results():
        viewer.fill("#search", "בראשית")
        viewer.click("#searchButton")
        viewer.wait_for_selector(".search-result")
        return viewer.locator(".search-result").count()
    plain = results()
    viewer.check("#searchMarks")
    try:
        assert results() == plain + 1
    finally:
        viewer.uncheck("#searchMarks")
