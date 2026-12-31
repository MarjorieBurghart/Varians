# -*- coding: utf-8 -*-
"""Composition en PDF du LaTeX d'un scénario (paquet ``pdf``), sans Qt.

``compose`` compose un texte LaTeX avec le premier moteur trouvé sur
l'ordinateur (``find_engine``) : XeLaTeX, LuaLaTeX, ou Tectonic, cherchés dans
le PATH puis là où TeX Live, MacTeX et MiKTeX s'installent (une application
macOS lancée depuis le Finder n'a pas le PATH du terminal). La variable
d'environnement ``VARIANS_LATEX`` impose un exécutable. À défaut de tout
LaTeX, le Tectonic que Varians a installé (``latex_install``).

Le travail se fait dans un dossier temporaire, sous un nom sans espace ni
accent. reledmac apprend les numéros de ligne d'une passe à l'autre : on
recommence tant que les fichiers auxiliaires changent (quatre passes en
général, ``MAX_RUNS`` au plus). Le moteur s'arrête à la première erreur. Les
index que makeindex n'a pas faits le sont par ``latex_index``.

Il arrive que la mise en page ne se fixe jamais, et qu'un état revienne :

- un appel de note étroit (« a ») laisse un mot en bas d'une page, où il
  devient « k », plus large, qui pousse le mot à la page suivante, où il
  redevient « a » : une espace minime devant cet appel arrête le va-et-vient ;
- une ligne change de page, donc de numéro, donc la hauteur de l'apparat
  change, donc la page de la ligne : la coupure est fixée avant cette ligne
  (``\\ledpbnum`` de reledmac).

La correction est dans le LaTeX rendu (``Composed.source``) : composé à la
main, il donne le même PDF.

``command`` écrit dans un tube : si Varians annule (le processus de
transformation est tué), le moteur s'arrête à sa prochaine écriture.
"""
from __future__ import annotations

import glob
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import latex_index
import latex_install

ENVIRONMENT = "VARIANS_LATEX"
ENGINES = {"xelatex": "XeLaTeX", "lualatex": "LuaLaTeX", "tectonic": "Tectonic"}
MAX_RUNS = 16
TIMEOUT = 30 * 60                      # par passe, en secondes
JOB = "edition"
# Ce que la passe suivante ne relit pas.
_NOT_READ = {".log", ".pdf", ".xdv", ".tex", ".ilg", ".gz"}
_ERROR = re.compile(r"^(?:! |(?:\./)?[^\s:]+\.\w+:(\d+): )(.+)$", re.M)
_NO_PACKAGE = re.compile(r"File [`']([^`']+\.(?:sty|cls|ldf|def))' not found")
_NO_GLYPH = re.compile(r"Missing character: There is no (\S+)")
_LINE = re.compile(rb"^\\@nl\[(\d+)\]", re.M)
_MARK = re.compile(rb"^\\pp@pagectr\{footnoteA\}\{(\d+)\}\{(\d+)\}", re.M)
_NOTE = b"\\footnoteA{"
_WIDER = b"\\kern.2em"
_NUMBERING = b"\\beginnumbering\n"
# Dernière ligne d'un LaTeX engendré par Varians, après \\end{document}, que
# LaTeX ne lit pas : l'empreinte de ce qui précède.
_STAMP = "% Engendré par Varians. Ne pas retirer cette ligne : elle dit si le fichier a été modifié. sha256:".encode()
_NO_FONT = re.compile(r"Varians: police introuvable: (.+)")


class LatexError(Exception):
    """Échec : ``code`` (``transform.error``) latex_missing, latex_package ou
    latex_failed ; ``log`` : le journal du moteur."""

    def __init__(self, code, detail="", log=""):
        super().__init__(detail)
        self.code = code
        self.detail = detail
        self.log = log


@dataclass
class Composed:
    pdf: bytes
    engine: str
    runs: int
    source: bytes = b""                             # le LaTeX, avec les coupures de page fixées
    stable: bool = True                             # False : des numéros de ligne peuvent être faux
    glyphs: list = field(default_factory=list)      # signes qu'aucune police n'a
    fonts: list = field(default_factory=list)       # polices introuvables


def _unstamped(data):
    """``(texte sans la dernière ligne de Varians, empreinte ou None)`` ; les
    fins de ligne et les blancs de la fin ne comptent pas."""
    text, found, digest = data.replace(b"\r\n", b"\n").rpartition(_STAMP)
    if not found:
        return digest.rstrip(), None
    return text.rstrip(), digest.strip()


def _digest(text):
    return hashlib.sha256(text).hexdigest().encode()


def stamp(data):
    """*data*, avec la ligne qui permet à ``is_modified`` de le reconnaître."""
    text, _old = _unstamped(data)
    return text + b"\n" + _STAMP + _digest(text) + b"\n"


def is_modified(path):
    """Le LaTeX *path* n'est-il plus celui que Varians a écrit ? False s'il
    n'existe pas."""
    try:
        text, digest = _unstamped(Path(path).read_bytes())
    except OSError:
        return False
    return digest != _digest(text)


def _usual_folders():
    """Dossiers des exécutables de TeX Live, MacTeX et MiKTeX, le plus récent d'abord."""
    if os.name == "nt":
        roots = [os.environ.get("SystemDrive", "C:") + r"\texlive\*\bin\win*"]
        for variable, middle in (("LOCALAPPDATA", r"Programs\MiKTeX"), ("ProgramFiles", "MiKTeX")):
            if os.environ.get(variable):
                roots.append(os.path.join(os.environ[variable], middle, r"miktex\bin\x64"))
    else:
        home = os.path.expanduser("~")
        roots = ["/Library/TeX/texbin", "/usr/local/texlive/*/bin/*", f"{home}/texlive/*/bin/*",
                 "/opt/homebrew/bin", "/usr/local/bin", f"{home}/.cargo/bin", f"{home}/.local/bin"]
    return [folder for root in roots for folder in sorted(glob.glob(root), reverse=True)]


def find_engine():
    """``(nom, chemin)`` du moteur LaTeX à employer, ou None."""
    forced = os.environ.get(ENVIRONMENT)
    if forced:
        path, name = shutil.which(forced), Path(forced).stem.lower()
        return (name, path) if path and name in ENGINES else None
    folders = _usual_folders()
    for name in ENGINES:
        for where in [None, *folders]:
            path = shutil.which(name, path=where)
            if path:
                return name, path
    own = latex_install.installed()
    return ("tectonic", str(own)) if own else None


def command(name, path, near=None):
    """Commande d'une passe ; *near* : dossier de fichiers cités, que Tectonic
    ne lit pas dans TEXINPUTS."""
    if name == "tectonic":
        where = ["-Z", f"search-path={near}"] if near is not None else []
        return [path, "-X", "compile", "--keep-logs", "--keep-intermediates", "--reruns", "0", *where, f"{JOB}.tex"]
    return [path, "-interaction=nonstopmode", "-halt-on-error", "-file-line-error", f"{JOB}.tex"]


def _state(folder):
    """Empreinte des fichiers auxiliaires du dossier."""
    digest = hashlib.sha256()
    for path in sorted(folder.rglob("*")):
        if path.is_file() and path.suffix.lower() not in _NOT_READ:
            digest.update(path.name.encode("utf-8") + b"\0" + path.read_bytes() + b"\0")
    return digest.digest()


def _pages(folder):
    """Les pages des appels de note et des lignes numérotées, d'après la dernière passe."""
    def found(pattern, suffix):
        try:
            return pattern.findall((folder / (JOB + suffix)).read_bytes())
        except OSError:
            return []
    return found(_MARK, ".aux"), found(_LINE, ".1")


def _settle(source, before, after):
    """*source* corrigé pour que la mise en page n'oscille plus entre les pages
    *before* et *after* (``_pages``), ou None si l'on n'y peut rien."""
    return _widen_mark(source, before[0], after[0]) or _fix_break(source, before[1], after[1])


def _widen_mark(source, before, after):
    """*source* avec une espace devant le premier appel de note qui change de
    page et n'en a pas encore."""
    parts = source.split(_NOTE)
    if len(parts) - 1 != len(before) or len(before) != len(after):
        return None
    for (number, page), (_number, other) in zip(before, after):
        rank = int(number)
        if page != other and 0 < rank < len(parts) and not parts[rank - 1].endswith(_WIDER):
            parts[rank - 1] += _WIDER
            return _NOTE.join(parts)
    return None


def _fix_break(source, before, after):
    """*source* où la première coupure de page qui diffère entre deux passes est
    fixée là où la page finit le plus tôt (elle y tient toujours) ; None si
    l'écart ne vient pas de là."""
    line = next((n for n, pair in enumerate(zip(before, after), 1) if pair[0] != pair[1]), None)
    command = b"\\ledpbnum{%d}%%\n" % (line or 0)
    if line is None or source.count(_NUMBERING) != 1 or command in source:
        return None
    return source.replace(_NUMBERING, _NUMBERING + command)


def failure(log):
    """L'erreur (``LatexError``) que dit le journal du moteur."""
    missing = _NO_PACKAGE.search(log)
    if missing:
        return LatexError("latex_package", missing.group(1), log)
    found = _ERROR.search(log)
    if not found:
        return LatexError("latex_failed", "\n".join(log.strip().splitlines()[-5:]), log)
    place = re.compile(r"^(l\.\d+ .*)$", re.M).search(log, found.end())
    text = found.group(2).strip()
    return LatexError("latex_failed", f"{text}\n{place.group(1).strip()}" if place else text, log)


def _run(line, folder, environment):
    try:
        done = subprocess.run(line, cwd=folder, env=environment, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, timeout=TIMEOUT, check=False,
                              creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0)
    except subprocess.TimeoutExpired as exc:
        raise LatexError("latex_failed", f"> {TIMEOUT} s") from exc
    except OSError as exc:
        raise LatexError("latex_failed", f"{line[0]}: {exc.strerror or exc}") from exc
    try:
        log = (folder / f"{JOB}.log").read_text(encoding="utf-8", errors="replace")
    except OSError:
        log = done.stdout.decode("utf-8", errors="replace")
    if done.returncode or not (folder / f"{JOB}.pdf").is_file():
        raise failure(log)
    return log


def compose(source, near=None, engine=None):
    """PDF (``Composed``) du texte LaTeX *source* (octets). *near* : dossier
    où chercher aussi les fichiers cités (images…) ; *engine* : ``(nom,
    chemin)``, sinon ``find_engine``. Lève ``LatexError``."""
    engine = engine or find_engine()
    if engine is None:
        raise LatexError("latex_missing")
    name, path = engine
    # Lignes du journal entières : par défaut, TeX les coupe à 79 octets.
    environment = dict(os.environ, max_print_line="10000", error_line="254", half_error_line="238")
    # Varians empaqueté pour Linux impose ses bibliothèques : pas au moteur.
    if getattr(sys, "frozen", False) and "LD_LIBRARY_PATH" in environment:
        environment["LD_LIBRARY_PATH"] = environment.get("LD_LIBRARY_PATH_ORIG", "")
    if near is not None:
        environment["TEXINPUTS"] = os.pathsep.join([".", str(near), environment.get("TEXINPUTS", "")])
    with tempfile.TemporaryDirectory(prefix="varians-latex-") as temp:
        folder = Path(temp).resolve()
        (folder / f"{JOB}.tex").write_bytes(source)
        runs, stable, seen, pages = 0, False, [], ([], [])
        while runs < MAX_RUNS:
            log = _run(command(name, path, near), folder, environment)
            runs += 1
            latex_index.build(folder, JOB)
            after = _state(folder)
            if after in seen[-1:]:
                stable = True
                break
            before, pages = pages, _pages(folder)
            if after in seen:                          # la mise en page oscille
                fixed = _settle(source, before, pages)
                if fixed is None:
                    break
                source, seen = fixed, []
                (folder / f"{JOB}.tex").write_bytes(source)
            else:
                seen.append(after)
        return Composed((folder / f"{JOB}.pdf").read_bytes(), ENGINES[name], runs, source, stable,
                        list(dict.fromkeys(_NO_GLYPH.findall(log))),
                        list(dict.fromkeys(font.strip() for font in _NO_FONT.findall(log))))
