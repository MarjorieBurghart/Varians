# -*- coding: utf-8 -*-
"""Index d'un document LaTeX, là où makeindex n'est pas lancé, sans Qt.

XeLaTeX et LuaLaTeX lancent makeindex eux-mêmes ; Tectonic, non, ni un LaTeX à
qui l'on a interdit de lancer des programmes. ``build`` fait alors les ``.ind``
d'après les ``.idx`` écrits par ``rendering/edition-latex.xsl``, dans la même
présentation (styles ``varians.ist`` et ``varians-ref.ist``). Ce n'est pas un
makeindex complet : ni ``|see``, ni étendues ``|(`` ``|)``, que la feuille
n'écrit pas ; ce qui suit ``|`` est ignoré.
"""
from __future__ import annotations

import re
from itertools import groupby

_ENTRY = r"\indexentry"
_REFERENCES = "varians-ref.ist"
_ROMAN = {"i": 1, "v": 5, "x": 10, "l": 50, "c": 100, "d": 500, "m": 1000}


def _groups(line):
    """Les deux arguments entre accolades de ``\\indexentry{…}{…}``."""
    found, depth, start, position = [], 0, 0, len(_ENTRY)
    while position < len(line) and len(found) < 2:
        char = line[position]
        if char == "\\":
            position += 2
            continue
        if char == "{":
            depth += 1
            if depth == 1:
                start = position + 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                found.append(line[start:position])
        position += 1
    return found if len(found) == 2 else None


def _levels(entry):
    """``[(clé de tri, texte), …]`` : les niveaux de l'entrée ; ``"`` protège
    le signe qui le suit, sauf après une contre-oblique."""
    levels, parts, position = [], [""], 0
    while position < len(entry):
        char = entry[position]
        if char == "\\":
            parts[-1] += entry[position:position + 2]
            position += 2
            continue
        if char == '"':
            position += 1
            parts[-1] += entry[position:position + 1]
        elif char == "@" and len(parts) == 1:
            parts.append("")
        elif char == "!":
            levels.append((parts[0], parts[-1]))
            parts = [""]
        elif char == "|":
            break
        else:
            parts[-1] += char
        position += 1
    levels.append((parts[0], parts[-1]))
    return tuple(levels)


def _rank(level):
    """Ordre de makeindex : signes, nombres, lettres sans égard à la casse."""
    key, text = level
    if key.isdigit():
        return (1, int(key), "", key, text)
    return (2 if key[:1].isalpha() else 0, 0, key.lower(), key, text)


def _heading(level):
    key = level[0]
    return "0" if key.isdigit() else key[:1].lower() if key[:1].isalpha() else ""


def _number(text):
    if text.isdigit():
        return (1, int(text))
    if text and set(text) <= set(_ROMAN):
        values = [_ROMAN[char] for char in text] + [0]
        return (0, sum(-v if v < after else v for v, after in zip(values, values[1:])))
    return (2, 0)


def _places(places):
    """« 1.2, 4.5--4.8 » : trois numéros qui se suivent font une étendue."""
    ordered = sorted({tuple(_number(part) for part in place.split(".")): place for place in places}.items())
    runs = []
    for key, place in ordered:
        last = runs[-1][-1][0] if runs else None
        if last and last[:-1] == key[:-1] and last[-1] == (key[-1][0], key[-1][1] - 1):
            runs[-1].append((key, place))
        else:
            runs.append([(key, place)])
    return ", ".join(f"{run[0][1]}--{run[-1][1]}" if len(run) > 2 else ", ".join(place for _key, place in run)
                     for run in runs)


def index(entries, references=False):
    """Le ``.ind`` des lignes *entries* d'un ``.idx`` ; "" s'il est vide.
    *references* : l'index de passages (points de conduite, têtes espacées)."""
    places = {}
    for line in entries:
        found = _groups(line) if line.startswith(_ENTRY) else None
        if found:
            places.setdefault(_levels(found[0]), []).append(found[1])
    if not places:
        return ""
    before_places = "\\dotfill " if references else ", "
    lines, open_levels = ["\\begin{theindex}"], ()
    ordered = sorted(places, key=lambda levels: [_rank(level) for level in levels])
    for _letter, group in groupby(ordered, key=lambda levels: _heading(levels[0])):
        lines.append("" if len(lines) == 1 else "\n  \\indexspace\n")
        for levels in group:
            common = 0
            while common < min(len(levels) - 1, len(open_levels)) and levels[common] == open_levels[common]:
                common += 1
            for depth in range(common, len(levels)):
                item = "\\" + "sub" * depth + "item "
                if references and depth == 0:
                    item = "\\par\\addvspace{3pt plus 2pt}" + item
                elif references and depth > common:          # sous une tête sans lieu
                    item = "\\nopagebreak" + item
                lines.append("  " * (depth + 1) + item + levels[depth][1])
            lines[-1] += before_places + _places(places[levels])
            open_levels = levels
    return "\n".join([*lines, "", "\\end{theindex}", ""])


def build(folder, job):
    """Écrit dans *folder* le ``.ind`` de chaque ``.idx`` que makeindex n'a pas
    traité. *job* : le nom du document."""
    try:
        source = (folder / f"{job}.tex").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return
    for path in sorted(folder.glob("*.idx")):
        target = path.with_suffix(".ind")
        if target.exists() and target.stat().st_mtime_ns >= path.stat().st_mtime_ns:
            continue
        options = re.search(r"\\makeindex\[name=" + re.escape(path.stem) + r",.*", source)
        text = index(path.read_text(encoding="utf-8", errors="replace").splitlines(),
                     bool(options) and _REFERENCES in options.group())
        if text:
            target.write_text(text, encoding="utf-8", newline="\n")
        elif target.exists():
            target.unlink()
