# -*- coding: utf-8 -*-
"""Informations de version de l'exécutable Windows (ressource VERSIONINFO).

SignPath, qui signera la version prête à l'emploi (docs/CODE_SIGNING_POLICY.md),
exige que le nom du produit et son numéro de version soient inscrits dans tout
exécutable signé, et les contrôle à chaque signature. PyInstaller les inscrit
d'après un fichier texte, qu'il évalue avec ses classes
(``PyInstaller.utils.win32.versioninfo``) : la recette (``varians.spec``)
l'écrit avec ``write_version_file`` dans son dossier de travail, et
``build.py`` vérifie, sous Windows, l'exécutable construit
(``windows_version_problems``). Sans dépendance : ce module ne fait qu'écrire
du texte."""
from __future__ import annotations

import re
from pathlib import Path

LICENCE = "Licence GNU GPL, version 3 ou ultérieure (GPL-3.0-or-later)"


def version_tuple(version: str) -> tuple:
    """``"0.9.4.8"`` → ``(0, 9, 4, 8)`` : quatre nombres, complétés par des 0."""
    numbers = [int(part) for part in re.findall(r"\d+", version)][:4]
    return tuple(numbers + [0] * (4 - len(numbers)))


def version_info_text(name: str, version: str) -> str:
    """Texte de la ressource de version, au format que lit PyInstaller."""
    numbers = version_tuple(version)
    strings = [("FileDescription", name), ("FileVersion", version), ("InternalName", name),
               ("LegalCopyright", LICENCE), ("OriginalFilename", f"{name}.exe"),
               ("ProductName", name), ("ProductVersion", version)]
    table = ",\n          ".join(f"StringStruct({key!r}, {value!r})" for key, value in strings)
    return f"""VSVersionInfo(
  ffi=FixedFileInfo(
    filevers={numbers!r},
    prodvers={numbers!r},
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)),
  kids=[
    StringFileInfo([
      StringTable(
        '040904B0',
        [{table}])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])])
"""


def write_version_file(path, name: str, version: str) -> str:
    """Écrit le fichier (dossiers compris) et rend son chemin, pour
    ``EXE(version=…)``."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(version_info_text(name, version), encoding="utf-8")
    return str(path)
