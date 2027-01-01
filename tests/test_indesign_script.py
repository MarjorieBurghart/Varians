# -*- coding: utf-8 -*-
"""varians-apparat.jsx, le script d'InDesign, sur un InDesign factice (Node).

Il prouve la logique du script (lignes, pages, convergence), non que le vrai
InDesign se conduit ainsi."""
from __future__ import annotations

import io
import json
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest
from lxml import etree

import idml

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "rendering" / "varians-apparat.jsx"
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="Node absent")


def fake_document(package, pages=None):
    """Ce que l'InDesign factice lit, d'après l'archive IDML."""
    archive = zipfile.ZipFile(io.BytesIO(package))
    story = etree.fromstring(archive.read("Stories/Story_vartext.xml"))[0]
    paragraphs = []
    for paragraph in story.iterchildren("ParagraphStyleRange"):
        pieces = []
        for child in paragraph.iterfind("CharacterStyleRange/*"):
            if child.tag == "Content":
                pieces.append({"t": child.text})
            elif child.tag == "Note":
                pieces.append({"repere": "".join(child.itertext())})
            elif child.tag == "Footnote":
                pieces.append({"note": 1})
        paragraphs.append({"style": paragraph.get("AppliedParagraphStyle").split("/")[-1], "morceaux": pieces})
    design = etree.fromstring(archive.read("designmap.xml"))
    label = design.find("Properties/Label/KeyValuePair").get("Value")
    return {"paragraphes": paragraphs, "reglages": label, "largeur": 482, "hauteur": 680, "marges": [71, 71, 85, 99],
            "corps": 11, "interligne": 14.5, "pages": pages or len([n for n in archive.namelist() if n.startswith("Spreads/")])}


def run(tmp_path, document):
    path = tmp_path / "document.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    done = subprocess.run([shutil.which("node"), str(ROOT / "tests" / "indesign_factice.js"), str(SCRIPT), str(path)],
                          capture_output=True, text=True, encoding="utf-8", timeout=100)
    assert done.returncode == 0, done.stderr[-2000:]
    return json.loads(done.stdout)


def edition(**params):
    saxonche = pytest.importorskip("saxonche")
    with saxonche.PySaxonProcessor(license=False) as processor:
        sheet = processor.new_xslt30_processor().compile_stylesheet(stylesheet_file=str(ROOT / "rendering" / "edition-idml.xsl"))
        for name, value in params.items():
            sheet.set_parameter(name.replace("_", "-"), processor.make_atomic_value("untypedAtomic", value))
        source = ROOT / "tests" / "data" / "exemple" / "xml" / "edition.xml"
        return idml.build(sheet.transform_to_string(source_file=str(source)).encode("utf-8"), lines=True)


OUTSIDE = {"Titre de l'édition", "Auteur", "Titre des sigles", "Sigles"}


@pytest.mark.parametrize("pages", [3, 40])
def test_the_apparatus_follows_the_lines_of_each_page(tmp_path, pages):
    """Trop peu de pages : le script en ajoute ; trop : il les ôte."""
    document = fake_document(edition(), pages)
    wanted = {m.group(1): m.group(2) for p in document["paragraphes"] for piece in p["morceaux"]
              if (m := re.match(r"v\|[AB]\|(\d+)\|F\|(.*)", piece.get("repere", ""), re.S))}
    result = run(tmp_path, document)
    first, second = result["passes"]
    assert first == second and not result["reste"]
    assert result["messages"][0].startswith(f"Apparat terminé : {len(wanted)} entrées.") and len(result["messages"][0].splitlines()) == 1
    assert all(page["lignes"] for page in first)
    everything = " ".join(page["apparat"] for page in first)
    for text in wanted.values():
        assert re.sub(r"<[^>]*>", "", text).replace("&amp;", "&") in everything
    # Pas de grand blanc entre le texte et l'apparat.
    assert all(page["libre"] < 3.2 * 14.5 for page in first[:-1]), [round(page["libre"]) for page in first]
    checked = 0
    for page in first:
        assert not page["deborde"] and (page["haut"] is None or page["haut"] >= page["bas"])
        numbered = [line for line, style in zip(page["lignes"], page["styles"]) if style not in OUTSIDE]
        assert page["numeros"] == [str(n) for n in range(5, len(numbered) + 1, 5)]
        # « 12 petrus ] … » : le mot est bien à la ligne 12 de cette page.
        for number, word in re.findall(r"(?:^|\u2003|\r)(\d+)\u00a0(\w+)\u00a0\]", page["apparat"]):
            assert word.lower() in numbered[int(number) - 1].lower(), (page["page"], number, word)
            checked += 1
    assert checked > 50


def test_the_script_is_readable_by_extendscript():
    """La marque d'ordre, pour les accents ; rien de postérieur à ES3."""
    source = SCRIPT.read_bytes()
    assert source.startswith(b"\xef\xbb\xbf#target indesign")
    assert not re.search(r"\b(let|const)\s|=>|`|\.(trim|forEach|map|filter)\(|JSON|,\s*[}\]]", source.decode("utf-8").split("*/", 1)[1])


def test_an_addition_takes_the_line_of_the_word_before(tmp_path):
    """Le passage vide tombe après l'espace, au début de la ligne suivante."""
    document = {"paragraphes": [{"style": "Texte", "morceaux": [
        {"t": "a" * 60 + " "}, {"repere": "v|A|1|D"}, {"repere": "v|A|1|F|mecum <i>add.</i>"}, {"t": "b" * 30}]}],
        "reglages": "", "largeur": 482, "hauteur": 400, "marges": [71, 71, 85, 99], "corps": 11, "interligne": 14.5, "pages": 1}
    page = run(tmp_path, document)["passes"][0][0]
    assert len(page["lignes"]) == 2 and page["apparat"] == "1\u00a0mecum add."


def test_the_settings_of_the_form_reach_the_script(tmp_path):
    result = run(tmp_path, fake_document(edition(numerotation_lignes="continue", pas_lignes="10", numero_ligne_unique="false")))
    numbers = [int(n) for page in result["passes"][0] for n in page["numeros"]]
    assert numbers == list(range(10, 10 * len(numbers) + 1, 10)) and len(numbers) > 20


def test_a_passage_over_two_pages_and_the_two_levels(tmp_path):
    line = "mot " * 400
    marks = lambda *texts: [{"repere": text} for text in texts]
    document = {"paragraphes": [{"style": "Texte", "morceaux": [
        {"t": "initium "}, *marks("v|A|1|D"), *marks("v|B|2|D"), {"t": line + "finis"},
        *marks("v|B|2|F|Verg., <i>Aen.</i> &lt;1&gt;"), *marks("v|A|1|F|mot … finis ] <i>om.</i> B"), {"t": " " + line}]}],
        "reglages": "numerotation=page\npas=5", "largeur": 482, "hauteur": 400, "marges": [71, 71, 85, 99], "corps": 11,
        "interligne": 14.5, "pages": 1}
    result = run(tmp_path, document)
    page = result["passes"][0][0]
    assert page["etages"] == ["Apparat", "Étage des sources"]
    apparatus, sources = page["apparat"].split("\r")
    assert re.fullmatch(r"1–[23]\.\d+\u00a0mot … finis \] om\. B", apparatus)
    assert sources.endswith("\u00a0Verg., Aen. <1>")


def test_biblical_references_have_their_own_layer_between_the_apparatus_and_the_sources(tmp_path):
    result = run(tmp_path, fake_document(edition(references_bibliques="etage")))
    layers = [page["etages"] for page in result["passes"][0]]
    order = ["Apparat", "Étage biblique", "Étage des sources"]
    assert any("Étage biblique" in page for page in layers)
    assert all(page == [name for name in order if name in page] for page in layers)
