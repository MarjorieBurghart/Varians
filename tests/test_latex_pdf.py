# -*- coding: utf-8 -*-
"""Composition en PDF (latex_pdf, paquet « pdf » d'un scénario). Un faux
moteur, en Python, tient lieu de LaTeX ; le dernier test compose vraiment
l'édition prédéfinie, si un moteur est installé."""
from __future__ import annotations

import os
import shutil
import sys
from dataclasses import replace
from pathlib import Path

import pytest

import latex_pdf
from project_config import TransformScenario, load_project
from xslt_engines import run, typeset
from xslt_scenarios import predefined_scenarios, saxon_available, scenario_request

DATA = Path(__file__).resolve().parent / "data"
SHEET = """<xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform"><xsl:output method="text"/>
<xsl:template match="/">LATEX é</xsl:template></xsl:stylesheet>"""
# Trois passes changent le fichier auxiliaire, la suivante non.
STABLE = """n = int(open('edition.aux').read()) if os.path.exists('edition.aux') else 0
open('edition.aux', 'w').write(str(min(n + 1, 3)))
"""


@pytest.fixture
def engine(monkeypatch, tmp_path):
    """Un faux moteur, qui exécute *body* puis écrit le journal et le PDF."""
    def install(body="", log="", code=0):
        script = tmp_path / "moteur.py"
        script.write_text(f"import os, sys\n{body}\nopen('edition.log', 'w', encoding='utf-8').write({log!r})\n"
                          f"if not {code}:\n    open('edition.pdf', 'wb').write(b'%PDF ' + open('edition.tex', 'rb').read())\n"
                          f"sys.exit({code})\n", encoding="utf-8")
        monkeypatch.setattr(latex_pdf, "find_engine", lambda: ("xelatex", "xelatex"))
        monkeypatch.setattr(latex_pdf, "command", lambda name, path, near=None: [sys.executable, str(script)])
    return install


def test_the_engine_runs_until_nothing_changes(engine):
    engine(STABLE, "Missing character: There is no ꝯ (U+A76F) in font X\nMissing character: There is no ꝯ (U+A76F) in font X\n"
                   "Varians: police introuvable: Garamond\n")
    composed = latex_pdf.compose("texte".encode())
    assert (composed.pdf, composed.engine, composed.runs) == (b"%PDF texte", "XeLaTeX", 4)
    assert composed.glyphs == ["ꝯ"] and composed.fonts == ["Garamond"]
    engine("import random\nopen('edition.aux', 'w').write(str(random.random()))")
    endless = latex_pdf.compose(b"")
    assert endless.runs == latex_pdf.MAX_RUNS and not endless.stable


# La ligne 3 change de page à chaque passe, tant que rien n'y fixe la coupure.
SWINGING = r"""fixed = b'\\ledpbnum{3}' in open('edition.tex', 'rb').read()
last = open('edition.1').read() if os.path.exists('edition.1') else ''
page = 2 if fixed or last.endswith('[1][1]\n[x]\n') else 1
open('edition.1', 'w').write('\\@nl[1][1]\n' * 2 + '\\@nl[%d][%d]\n[x]\n' % (page, page))
"""


def test_a_note_mark_that_swings_is_given_a_little_room():
    before, after = [(b"1", b"3"), (b"2", b"3"), (b"3", b"4")], [(b"1", b"3"), (b"2", b"4"), (b"3", b"4")]
    source = rb"a\footnoteA{x} b\footnoteA{y} c\footnoteA{z}"
    fixed = latex_pdf._settle(source, (before, []), (after, []))
    assert fixed == rb"a\footnoteA{x} b\kern.2em\footnoteA{y} c\footnoteA{z}"
    assert latex_pdf._settle(fixed, (before, []), (after, [])) is None


def test_a_page_break_that_swings_is_fixed(engine):
    engine(SWINGING)
    source = b"\\beginnumbering\ntexte"
    composed = latex_pdf.compose(source)
    assert composed.stable and composed.source == b"\\beginnumbering\n\\ledpbnum{3}%\ntexte"
    unnumbered = latex_pdf.compose(b"texte")               # rien à fixer : on le dit
    assert not unnumbered.stable and unnumbered.runs < latex_pdf.MAX_RUNS


@pytest.mark.parametrize("log, code, detail", [
    ("(./edition.tex\n./edition.tex:12: Undefined control sequence.\nl.12 \\inconnue\n", "latex_failed",
     "Undefined control sequence.\nl.12 \\inconnue"),
    ("! LaTeX Error: File `reledmac.sty' not found.\n", "latex_package", "reledmac.sty"),
    ("! Emergency stop.\n", "latex_failed", "Emergency stop."),
    ("rien\n", "latex_failed", "rien"),
])
def test_the_error_of_the_log_is_given(engine, log, code, detail):
    engine(log=log, code=1)
    with pytest.raises(latex_pdf.LatexError) as caught:
        latex_pdf.compose(b"")
    assert (caught.value.code, caught.value.detail, caught.value.log) == (code, detail, log)


def test_the_engine_is_found_outside_the_path(monkeypatch, tmp_path):
    suffix = ".exe" if os.name == "nt" else ""
    for name in ("tectonic", "lualatex"):
        (tmp_path / (name + suffix)).write_bytes(b"")
        (tmp_path / (name + suffix)).chmod(0o755)
    monkeypatch.delenv(latex_pdf.ENVIRONMENT, raising=False)
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(latex_pdf, "_usual_folders", lambda: [str(tmp_path)])
    assert latex_pdf.find_engine()[0] == "lualatex"
    monkeypatch.setenv(latex_pdf.ENVIRONMENT, str(tmp_path / ("tectonic" + suffix)))
    assert latex_pdf.find_engine()[0] == "tectonic"
    monkeypatch.setenv(latex_pdf.ENVIRONMENT, str(tmp_path / "absent"))
    assert latex_pdf.find_engine() is None


@pytest.fixture
def project(tmp_path):
    shutil.copytree(DATA / "sermons", tmp_path / "sermons")
    return load_project(tmp_path / "sermons" / "project.xml")


@pytest.fixture
def scenario(project):
    if not saxon_available():
        pytest.skip("Saxon (saxonche) n'est pas installé")
    (project.root_dir / "l.xsl").write_text(SHEET, encoding="utf-8")
    return TransformScenario("L", "l.xsl", "publications/l.pdf", engine="saxon", package="pdf")


def test_a_pdf_scenario_writes_the_pdf_and_its_latex(engine, project, scenario):
    engine(log="Missing character: There is no ꝯ in font X\n")
    result = run(scenario_request(scenario, project))
    folder = project.root_dir / "publications"
    assert result.ok, result.error
    assert result.outputs == [str(folder / "l.pdf"), str(folder / "l.tex")]
    assert (folder / "l.tex").read_text(encoding="utf-8").startswith("LATEX é\n% ")
    assert (folder / "l.pdf").read_bytes() == b"%PDF " + "LATEX é".encode()
    assert ["latex", "XeLaTeX × 2"] in result.journal and ["glyph_missing", "ꝯ"] in result.journal


def test_the_latex_file_stays_when_the_pdf_fails(engine, monkeypatch, project, scenario):
    folder = project.root_dir / "publications"
    engine(log="! Emergency stop.\n", code=1)
    result = run(scenario_request(scenario, project))
    assert (result.ok, result.error_code) == (False, "latex_failed")
    assert result.error == f"Emergency stop.\n{folder / 'l.tex'}"
    assert (folder / "l.log").is_file() and not (folder / "l.pdf").exists()
    monkeypatch.setattr(latex_pdf, "find_engine", lambda: None)
    result = run(scenario_request(scenario, project))
    assert (result.error_code, result.error) == ("latex_missing", str(folder / "l.tex"))
    assert result.outputs == [str(folder / "l.tex")]


def test_a_source_of_the_project_is_never_replaced(engine, project, scenario):
    engine()
    for name in ("l.pdf", "l.tex"):
        path = project.root_dir / "publications" / name
        request = scenario_request(scenario, project)
        result = run(dict(request, protected=[*request["protected"], str(path)]))
        assert result.error_code == "write_refused" and not (path.parent / "l.pdf").exists()


@pytest.mark.skipif(latex_pdf.find_engine() is None, reason="aucun LaTeX n'est installé")
def test_the_predefined_edition_is_composed(project):
    if not saxon_available():
        pytest.skip("Saxon (saxonche) n'est pas installé")
    edition = next(s for s in predefined_scenarios() if s.name == "edition-latex")
    result = run(scenario_request(replace(edition, params=(*edition.params, ("index-noms", "true"))), project))
    if result.error_code == "latex_package":
        pytest.skip(f"module LaTeX absent : {result.error}")
    assert result.ok, result.error
    assert Path(result.outputs[0]).read_bytes().startswith(b"%PDF")


def test_tectonic_is_driven_one_run_at_a_time(tmp_path):
    line = latex_pdf.command("tectonic", "/bin/tectonic", tmp_path)
    assert line[line.index("--reruns") + 1] == "0" and f"search-path={tmp_path}" in line
    assert "-Z" not in latex_pdf.command("tectonic", "/bin/tectonic")


def test_a_modified_latex_is_recognized(tmp_path):
    path = tmp_path / "e.tex"
    assert not latex_pdf.is_modified(path)
    path.write_bytes(latex_pdf.stamp(b"\\end{document}\n"))
    assert not latex_pdf.is_modified(path)
    assert latex_pdf.stamp(path.read_bytes()) == path.read_bytes()
    path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n") + b"\n")      # un autre éditeur
    assert not latex_pdf.is_modified(path)
    path.write_bytes(b"%\n" + path.read_bytes())
    assert latex_pdf.is_modified(path)
    path.write_bytes(b"\\end{document}\n")                                    # sans la ligne de Varians
    assert latex_pdf.is_modified(path)


def test_a_modified_latex_is_kept_and_can_be_composed_alone(engine, project, scenario):
    engine()
    request = scenario_request(scenario, project)
    first = run(request)
    pdf, tex = (Path(path) for path in first.outputs[:2])
    generated = tex.read_bytes()
    assert run(request).ok and tex.read_bytes() == generated                 # intact : simplement refait
    tex.write_bytes(b"% retouche\n" + generated)
    pdf.unlink()
    alone = typeset(request)
    assert alone.ok and pdf.is_file() and tex.read_bytes().startswith(b"% retouche")
    for name in ("-modifie", "-modifie_2"):
        again = run(request)
        kept = tex.with_name(tex.stem + name + ".tex")
        assert again.ok and ["latex_kept", str(kept)] in again.journal
        assert kept.read_bytes().startswith(b"% retouche") and tex.read_bytes() == generated
        tex.write_bytes(b"% retouche\n" + generated)
