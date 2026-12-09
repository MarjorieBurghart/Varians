# -*- coding: utf-8 -*-
"""Raccourcis clavier selon le système (V0.9.4.8), sans Qt.

Sur macOS, Qt fait de « Ctrl » la touche ⌘ (Commande) : « Ctrl+S » y est ⌘S.
Restent deux difficultés, que ce module règle :

- les touches F1 à F12 demandent la touche fn sur la plupart des Mac, et
  certains portables n'en ont pas ;
- quatre raccourcis heurtent macOS : ⌘Espace ouvre Spotlight (complétion,
  « Ctrl+Space »), ⌘H masque l'application (remplacer, « Ctrl+H »), ⌥←
  recule d'un mot dans le texte (retour après un saut de référence,
  « Alt+Left ») ; et l'usage pour rétablir est ⇧⌘Z (« Ctrl+Y »).

``sequences(action)`` donne les séquences d'une action, au format portable
de ``QKeySequence`` (« Ctrl » = ⌘ sous macOS, « Meta » = ⌃) : sous macOS,
l'équivalent habituel d'abord (⌘G, ⇧⌘V…), la touche F ensuite quand elle ne
gêne pas ; ailleurs, celles d'avant. ``display(texte)`` et
``display_html(html)`` écrivent les raccourcis d'un texte de l'interface ou
de l'aide pour le système : sous macOS, avec les symboles ⌃ ⌥ ⇧ ⌘ dans
l'ordre d'Apple et les équivalents Mac, quelle que soit la langue (« Maj+F3 »,
« Strg+Leertaste », « Ctrl+クリック »…) ; ailleurs, tels quels.
"""
from __future__ import annotations

import re
import sys

# Système visé ; les tests le changent pour vérifier les règles de macOS.
PLATFORM = sys.platform

# Action : (séquences ailleurs, séquences sous macOS).
ACTIONS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "help": (("F1",), ("Ctrl+?", "F1")),
    "latin_dictionary": (("Ctrl+?",), ("Ctrl+Shift+D",)),
    "edit_paragraph": (("F2",), ("Ctrl+Return", "F2")),
    "find_next": (("F3",), ("Ctrl+G", "F3")),
    "find_previous": (("Shift+F3",), ("Ctrl+Shift+G", "Shift+F3")),
    "reload_images": (("F5",), ("Ctrl+R", "F5")),
    "validate": (("F8",), ("Ctrl+Shift+V", "F8")),
    "go_to_reference": (("F12",), ("Ctrl+Meta+J", "F12")),
    "reference_back": (("Alt+Left",), ("Ctrl+Meta+Left",)),
    "completion": (("Ctrl+Space",), ("Meta+Space", "Alt+Esc")),
    "replace": (("Ctrl+H",), ("Ctrl+Alt+F",)),
    "fold_current": (("Ctrl+Alt+F",), ("Ctrl+Alt+Left",)),
    "unfold_all": (("Ctrl+Alt+Shift+F",), ("Ctrl+Alt+Shift+Right",)),
    "redo": (("Ctrl+Y",), ("Ctrl+Shift+Z",)),
}


def is_mac(platform: str | None = None) -> bool:
    return (platform or PLATFORM) == "darwin"


def sequences(action: str, platform: str | None = None) -> tuple[str, ...]:
    """Les séquences de *action* (``ACTIONS``) pour le système."""
    default, mac = ACTIONS[action]
    return mac if is_mac(platform) else default


# --- Raccourcis écrits dans les textes ---------------------------------------------

# Sous macOS, l'équivalent écrit d'un raccourci d'ailleurs : la première
# séquence Mac de chaque action dont le raccourci change.
_MAC_EQUIVALENT = {default[0]: mac[0] for default, mac in ACTIONS.values() if default[0] != mac[0]}

_MODIFIERS = {"Ctrl": "Ctrl", "Strg": "Ctrl", "Shift": "Shift", "Maj": "Shift", "Umschalt": "Shift",
              "Maiusc": "Shift", "Alt": "Alt"}
_ARROWS = {"←": "Left", "→": "Right", "↑": "Up", "↓": "Down"}
_SPACE = ("Espace", "Space", "Leertaste", "Spazio", "Mezerník", "Пробел")
_CLICK = ("clic", "click", "Klick", "kliknutí", "щелчок", "クリック")
_KEY = (r"F1[0-2](?!\d)|F[1-9](?!\d)|" + "|".join(_SPACE + _CLICK)
        + r"|[A-Z0-9?←→↑↓](?![A-Za-z0-9])")
_SHORTCUT = re.compile(
    r"(?<![\w+])(?:(?P<mods>(?:(?:" + "|".join(_MODIFIERS) + r")\s*\+\s*)+)(?P<key>" + _KEY + r")"
    r"|(?P<fkey>F1[0-2]|F[1-9])(?![\w]))")
# Ordre d'Apple : Contrôle, Option, Maj, Commande.
_SYMBOLS = (("Meta", "⌃"), ("Alt", "⌥"), ("Shift", "⇧"), ("Ctrl", "⌘"))
_KEY_SYMBOLS = {"Left": "←", "Right": "→", "Up": "↑", "Down": "↓", "Return": "↩"}


def _canonical(mods: str, key: str) -> tuple[str, str]:
    """``("Ctrl+Shift+F", mot)`` : la séquence portable d'un raccourci écrit,
    et le mot de la touche quand c'en est un (« Espace », « clic »…)."""
    names = {_MODIFIERS[m.strip()] for m in mods.split("+") if m.strip()}
    word = key if key in _SPACE or key in _CLICK else ""
    if key in _SPACE:
        key = "Space"
    elif key in _CLICK:
        key = "Click"
    key = _ARROWS.get(key, key)
    order = [name for name in ("Ctrl", "Alt", "Shift") if name in names]
    return "+".join(order + [key]), word


def _mac_text(sequence: str, word: str) -> str:
    parts = sequence.split("+")
    key = parts[-1] if not sequence.endswith("++") else "+"
    mods = set(parts[:-1])
    symbols = "".join(symbol for name, symbol in _SYMBOLS if name in mods)
    if word:
        return f"{symbols} {word}"
    return symbols + _KEY_SYMBOLS.get(key, key)


def _replace(match: re.Match) -> str:
    if match.group("fkey"):
        sequence, word = match.group("fkey"), ""
    else:
        sequence, word = _canonical(match.group("mods"), match.group("key"))
    return _mac_text(_MAC_EQUIVALENT.get(sequence, sequence), word)


def display(text: str, platform: str | None = None) -> str:
    """*text* avec ses raccourcis écrits pour le système (voir le module)."""
    if not text or not is_mac(platform):
        return text
    return _SHORTCUT.sub(_replace, text)


_TAG = re.compile(r"(<[^>]*>)")


def display_html(html: str, platform: str | None = None) -> str:
    """``display`` sur le texte d'une page HTML, hors des balises et de leurs
    attributs."""
    if not html or not is_mac(platform):
        return html
    return "".join(part if part.startswith("<") else display(part, platform) for part in _TAG.split(html))
