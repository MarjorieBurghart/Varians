# -*- coding: utf-8 -*-
"""Réglages de l'édition imprimée (latex_options) : les mêmes paramètres et
les mêmes valeurs par défaut que rendering/edition-latex.xsl."""
from __future__ import annotations

import re
from pathlib import Path

import pytest
from lxml import etree

import latex_options as lo

ROOT = Path(__file__).resolve().parents[1]
XSL = "{http://www.w3.org/1999/XSL/Transform}"
KINDS = {"xs:boolean": ("bool",), "xs:integer": ("int", "choice"), "xs:decimal": ("decimal",),
         "xs:string": ("choice", "editable", "witness", "text", "code")}


def _sheet_params():
    root = etree.parse(str(ROOT / "rendering" / lo.STYLESHEET)).getroot()
    return {p.get("name"): (p.get("as"), re.sub(r"^'(.*)'$|\(\)$", r"\1", p.get("select")))
            for p in root.findall(f"{XSL}param")}


def test_the_form_and_the_stylesheet_have_the_same_parameters_and_defaults():
    sheet = _sheet_params()
    assert list(sheet) and set(sheet) == set(lo.OPTIONS)
    for name, option in lo.OPTIONS.items():
        kind, default = sheet[name]
        assert option.default == default, name
        assert option.kind in KINDS[kind], name


def test_every_default_is_valid_and_every_dependency_exists():
    for option in lo.OPTIONS.values():
        assert lo.valid(option, option.default), option.name
        if option.needs:
            other, wanted = option.needs
            assert all(lo.valid(lo.OPTIONS[other], value) for value in wanted), option.name


def test_only_the_choices_that_differ_from_the_defaults_are_kept():
    chosen = lo.values(())
    before = (("temoin-de-base", "${pivot}"), ("folios", "texte"), ("inconnu", "x"))
    assert lo.to_params(chosen, before) == (("temoin-de-base", "${pivot}"), ("inconnu", "x"))
    chosen["references-bibliques"] = "etage"
    params = lo.to_params(chosen, before)
    assert params[-1] == ("references-bibliques", "etage")
    assert lo.values(params) == chosen


@pytest.mark.parametrize("name, value", [("corps", "13"), ("folios", "ailleurs"), ("interligne", "x"),
                                         ("marge-haut", "-3"), ("format-page", "grand"), ("recto-verso", "oui")])
def test_a_value_the_stylesheet_cannot_read_is_the_default(name, value):
    assert lo.values(((name, value),))[name] == lo.OPTIONS[name].default


@pytest.mark.parametrize("text, value", [("165 × 245 mm", "165x245"), ("16,5x24", "16.5x24"), ("a4", "a4")])
def test_a_paper_format_is_read_as_people_write_it(text, value):
    assert lo.page_format(text) == value


def test_the_texts_have_one_key_each_and_no_jargon():
    texts = lo.texts()
    assert len(texts) > len(lo.OPTIONS)
    for key, text in texts.items():
        assert text.strip(), key
        if key.startswith(lo.KEY + "commandes-latex"):               # pour qui connaît LaTeX
            continue
        assert not re.search(r"XSLT|LaTeX|reledmac|\\[a-z]", text), key


def test_the_sample_follows_the_choices():
    chosen = lo.values(())
    sample = lo.sample_html(chosen)
    assert "petrus&nbsp;] paulus <i>C</i>" in sample and "dixit&nbsp;]" in sample
    assert "et cum esset … nimis et docebat" in sample and "⟨Gn 1, 1⟩" in sample
    chosen.update({"majuscule-noms-propres": "true", "longueur-lemme": "0", "references-bibliques": "etage",
                   "mot-omission": "<deest>"})
    sample = lo.sample_html(chosen)
    assert "Petrus&nbsp;] Paulus" in sample and "…" not in sample and "⟨" not in sample
    assert "&lt;deest&gt;" in sample


def test_the_sample_accepts_every_choice():
    for option in lo.OPTIONS.values():
        choices = ("true", "false") if option.kind == "bool" else tuple(value for value, _label in option.choices)
        for value in choices or ("0", "7") if option.kind not in ("text", "code") else ("", "x"):
            assert lo.sample_html({**lo.values(()), option.name: value})


def test_the_form_is_offered_for_the_print_edition_only():
    assert lo.uses_options("${varians}/edition-latex.xsl") and lo.uses_options("xslt/edition-latex.xsl")
    assert not lo.uses_options("${varians}/edition-critique.xsl") and not lo.uses_options("")
