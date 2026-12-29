# -*- coding: utf-8 -*-
"""Politique de signature (« Code signing policy »), condition de la
signature gratuite de SignPath Foundation (https://signpath.org/terms) :
la page dit la phrase demandée par SignPath, les rôles de l'équipe et la
politique de confidentialité, et le README y renvoie sous ce titre.

Marjorie Burghart est la seule personne de l'équipe : elle tient les trois
rôles. Le compte GitHub PhiJaiC est piloté par un assistant IA : il propose
des PR, qu'elle relit et fusionne ; il n'a aucun rôle. Varians contacte seul
le réseau une fois par mois au plus (versions des TEI Stylesheets et des
modèles TEI) : la page le dit."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "docs" / "CODE_SIGNING_POLICY.md"


def _section(text, title):
    section = text[text.index(f"## {title}"):]
    return section[:section.index("\n## ", 1)] if "\n## " in section[1:] else section


def test_the_policy_has_the_sentence_required_by_signpath():
    text = POLICY.read_text(encoding="utf-8")
    assert text.startswith("# Code signing policy\n")
    assert "Free code signing provided by SignPath.io, certificate by SignPath Foundation" in text


def test_the_policy_names_the_roles_and_the_ai_account():
    text = POLICY.read_text(encoding="utf-8")
    roles = _section(text, "Team roles")
    assert "Committers and reviewers: Marjorie Burghart (@MarjorieBurghart)" in roles
    assert "Approvers: Marjorie Burghart (@MarjorieBurghart)" in roles
    assert "PhiJaiC" not in roles
    changes = _section(text, "How changes are made")
    assert "@PhiJaiC" in changes and "AI" in changes and "pull request" in changes


def test_the_policy_states_the_privacy_policy_and_the_monthly_checks():
    privacy = " ".join(_section(POLICY.read_text(encoding="utf-8"), "Privacy policy").split())
    assert ("This program will not transfer any information to other networked systems unless specifically "
            "requested by the user or the person installing or operating it") in privacy
    for words in ("once a month", "TEI Stylesheets", "TEI templates", "raw.githubusercontent.com", "IIIF"):
        assert words in privacy, words


def test_the_readme_and_the_release_procedure_name_the_policy():
    readme = (ROOT / "README.txt").read_text(encoding="utf-8")
    assert "CODE SIGNING POLICY" in readme and "docs/CODE_SIGNING_POLICY.md" in readme
    guide = (ROOT / "docs" / "DEVELOPPEMENT.md").read_text(encoding="utf-8")
    procedure = guide[guide.index("## Historique et versions"):]
    procedure = procedure[:procedure.index("\n## ", 1)]
    assert "Code signing policy" in procedure and "docs/CODE_SIGNING_POLICY.md" in procedure
