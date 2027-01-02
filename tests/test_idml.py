# -*- coding: utf-8 -*-
"""L'édition pour InDesign (essai) : lecture du LaTeX intermédiaire, et
cohérence interne de l'archive. Aucun test n'ouvre InDesign."""
from __future__ import annotations

import io
import zipfile
from pathlib import Path

import pytest
from lxml import etree

import idml

ROOT = Path(__file__).resolve().parents[1]
REFERENCES = ("ParentStory", "NextTextFrame", "PreviousTextFrame", "AppliedMaster", "ReferencedTopic", "AppliedParagraphStyle",
              "AppliedCharacterStyle", "AssociatedTextVariable", "PageStart", "ItemLayer", "NextStyle", "PrimaryTextFrame")


def test_the_intermediate_latex_becomes_styled_text():
    assert idml.runs(r"\textit{a \textbf{b}} 5\,\% \signe{ꝯ} \ensuremath{\langle}{[}x{]}~\ldots{}") == [
        ("a ", ("it",)), ("b", ("it", "gras")), (" 5\u202f% ꝯ \u27e8[x]\u00a0…", ())]


@pytest.mark.parametrize("tex", [r"\section{x}", r"\textit{x", "x}"])
def test_an_unknown_command_is_never_printed(tex):
    with pytest.raises(ValueError):
        idml.runs(tex)


@pytest.fixture(scope="module")
def package():
    saxonche = pytest.importorskip("saxonche")
    with saxonche.PySaxonProcessor(license=False) as processor:
        sheet = processor.new_xslt30_processor().compile_stylesheet(stylesheet_file=str(ROOT / "rendering" / "edition-idml.xsl"))
        for name, value in (("index-bible", "true"), ("format-page", "170x240")):
            sheet.set_parameter(name, processor.make_atomic_value("untypedAtomic", value))
        document = sheet.transform_to_string(source_file=str(ROOT / "tests" / "data" / "exemple" / "xml" / "edition.xml"))
    return zipfile.ZipFile(io.BytesIO(idml.build(document.encode("utf-8"), lines=False)))


def test_every_reference_of_the_package_exists(package):
    first = package.infolist()[0]
    assert first.filename == "mimetype" and first.compress_type == zipfile.ZIP_STORED
    parts = {name: etree.fromstring(package.read(name)) for name in package.namelist() if name.endswith(".xml")}
    elements = [e for root in parts.values() for e in root.iter(etree.Element)]
    identifiers = [e.get("Self") for e in elements if e.get("Self")]
    assert len(identifiers) == len(set(identifiers))
    wanted = {e.get(name) for e in elements for name in REFERENCES} - {None, "n"}
    assert wanted <= set(identifiers)
    sources = {e.get("src") for e in parts["designmap.xml"] if e.get("src")}
    assert sources == set(parts) - {"designmap.xml", "META-INF/container.xml"}


def test_the_text_has_no_glyph_missing_from_common_fonts(package):
    story = package.read("Stories/Story_vartext.xml").decode("utf-8")
    assert "\u2039" in story and "\u27e8" not in story and "\u27e9" not in story
    assert {e.getparent().get("AppliedCharacterStyle") for e in etree.fromstring(story.encode("utf-8")).iter("Content")
            if "\u2039" in (e.text or "") or "\u203a" in (e.text or "")} == {"CharacterStyle/Chevron"}
    assert idml._tagged(r"\ensuremath{\langle}a\ensuremath{\rangle}") == "<g>\u2039</g>a<g>\u203a</g>"
    assert all("  " not in (e.text or "") for e in etree.fromstring(story.encode("utf-8")).iter("Content"))


def test_the_scenario_writes_the_file_and_its_script(tmp_path):
    """Par le moteur de transformation, comme depuis Varians."""
    pytest.importorskip("saxonche")
    import xslt_engines
    from xslt_scenarios import predefined_scenarios
    scenario = next(s for s in predefined_scenarios() if s.name == "edition-idml")
    request = {"engine": scenario.engine, "package": scenario.package, "xslt": str(ROOT / "rendering" / "edition-idml.xsl"),
               "source": str(ROOT / "tests" / "data" / "exemple" / "xml" / "edition.xml"),
               "output": str(tmp_path / "edition.idml"), "params": []}
    result = xslt_engines.run(request)
    script = tmp_path / idml.SCRIPT.name
    assert result.ok and result.outputs == [request["output"], str(script)], result.error
    assert ["indesign_script", str(script)] in result.journal and script.read_bytes() == idml.SCRIPT.read_bytes()
    story = zipfile.ZipFile(request["output"]).read("Stories/Story_vartext.xml").decode("utf-8")
    assert "v|A|1|D" in story and "quod&lt;r/&gt;\u00a0] quia" in story

    script.unlink()
    result = xslt_engines.run({**request, "params": [["apparat-indesign", "notes"]]})
    assert result.ok and result.outputs == [request["output"]] and not script.exists()
    assert "v|A|" not in zipfile.ZipFile(request["output"]).read("Stories/Story_vartext.xml").decode("utf-8")


def test_a_colon_never_begins_a_line():
    assert "Ro. XV\u00a0: ut «\u00a0x\u00a0» y" in idml._text("Ro. XV : ut « x » y")


def test_what_the_first_trial_in_indesign_showed(package):
    """Minion Pro sans « Bold » ; « 3, 17, 4 » ne séparait pas la référence de la page."""
    styles = etree.fromstring(package.read("Resources/Styles.xml"))
    assert {e.get("FontStyle") for e in styles.iter("CharacterStyle")} >= {"Semibold", "Semibold Italic"}
    assert "Bold" not in {e.get("FontStyle") for e in styles.iter()}
    options = etree.fromstring(package.read("Resources/Preferences.xml")).find(".//IndexOptions")
    assert options.get("FollowingTopicSeparator") == "^t" and options.get("TitleStyle").endswith("/Titre")
    levels = [e for e in styles.iter("ParagraphStyle") if e.get("Name").startswith("Index, niveau")]
    assert len(levels) == 3 and all(e.findtext(".//Alignment") == "RightAlign" for e in levels)
    assert idml._bold("EB Garamond") == "Bold"


def test_an_entry_of_the_apparatus_is_a_footnote(package):
    story = etree.fromstring(package.read("Stories/Story_vartext.xml"))
    notes = ["".join(note.itertext()) for note in story.iter("Footnote")]
    assert "\u2002quod\u00a0] quia T2" in notes and "\u2002seruos\u00a0] suos add. T2" in notes
    assert all(len(note) == 1 and not note.findall(".//Footnote") for note in story.iter("Footnote"))
    assert story.findall(".//PageReference")
