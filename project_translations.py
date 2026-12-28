# -*- coding: utf-8 -*-
"""Traductions propres à un projet (V0.9.4.8), sans Qt.

Les catalogues du dossier de traductions d'un projet (``translationsDir``,
« i18n » par défaut) passent avant ceux de Varians, clé par clé
(``i18n.I18nManager``) : c'est là qu'on personnalise un texte. Jusqu'en
V0.9.4.7, Varians y copiait tous ses catalogues à la création du projet ; la
copie masquait ensuite toute correction de Varians. Un nouveau projet reçoit
désormais un dossier vide.

``stale_copy`` reconnaît une telle copie dans un ancien projet : au moins
``FULL_COPY`` des clés de Varians présentes dans le catalogue de la langue de
l'interface, et au moins un texte qui diffère de celui de Varians (sinon la
copie ne masque rien, pour l'instant). ``set_aside`` met le dossier de côté
sous le nom « <dossier>-ancien-AAAAMMJJ », sans rien effacer, et en recrée un
vide. La fenêtre demande avant (``project_translations_ui``).
"""
from __future__ import annotations

import datetime
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

FULL_COPY = 0.8


@dataclass(frozen=True)
class StaleCopy:
    """Copie complète des catalogues de Varians, dans ``language``, qui
    masque ``hidden`` textes de Varians."""
    language: str
    hidden: int


def _strings(path: Path) -> dict[str, str] | None:
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError):
        return None
    if root.tag != "translations":
        return None
    return {string.get("key"): string.text or "" for string in root.findall("string") if string.get("key")}


def stale_copy(folder: str | Path, installed: str | Path, language: str) -> StaleCopy | None:
    """La copie ancienne du dossier *folder*, dans *language*, ou None
    (dossier absent, vide, de Varians lui-même, petite personnalisation,
    copie identique, catalogue illisible)."""
    folder, installed = Path(folder), Path(installed)
    try:
        if not folder.is_dir() or folder.resolve() == installed.resolve():
            return None
    except OSError:
        return None
    project = _strings(folder / f"{language}.xml")
    varians = _strings(installed / f"{language}.xml")
    if not project or not varians:
        return None
    shared = [key for key in varians if key in project]
    if len(shared) < FULL_COPY * len(varians):
        return None
    hidden = sum(1 for key in shared if project[key] != varians[key])
    return StaleCopy(language, hidden) if hidden else None


def aside_name(folder: str | Path, today: datetime.date | None = None) -> Path:
    """Le nom que ``set_aside`` donnera à *folder* : « <nom>-ancien-AAAAMMJJ »,
    avec un suffixe -2, -3… si ce nom existe déjà."""
    folder = Path(folder)
    stamp = (today or datetime.date.today()).strftime("%Y%m%d")
    target = folder.with_name(f"{folder.name}-ancien-{stamp}")
    number = 2
    while target.exists():
        target = folder.with_name(f"{folder.name}-ancien-{stamp}-{number}")
        number += 1
    return target


def set_aside(folder: str | Path, today: datetime.date | None = None) -> Path:
    """Renomme *folder* (``aside_name``) et recrée *folder* vide ; renvoie le
    nouveau nom. Rien n'est effacé."""
    folder = Path(folder)
    target = aside_name(folder, today)
    folder.rename(target)
    folder.mkdir()
    return target
