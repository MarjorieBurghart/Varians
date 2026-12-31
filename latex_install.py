# -*- coding: utf-8 -*-
"""Installation de Tectonic pour qui n'a pas de LaTeX, sans Qt.

Tectonic (https://tectonic-typesetting.github.io, licence MIT) est un seul
exécutable, qui télécharge lui-même ses modules au premier usage. Varians
l'installe à la demande dans le dossier de données de l'utilisateur
(``folder``) ; ``latex_pdf.find_engine`` l'y trouve, après les autres LaTeX.

La version est fixée : c'est celle avec laquelle ``edition-latex.xsl`` est
vérifiée. L'empreinte SHA-256 de chaque archive est ici (``ARCHIVES``) ; une
archive différente est refusée. Pour changer de version, changer ``VERSION``
et les empreintes, puis recomposer l'exemple.

Les erreurs sont des ``tei_stylesheets.LibraryError`` (``network``,
``invalid_archive``, ``digest_mismatch``, ``cancelled``, ``write_failed``).
"""
from __future__ import annotations

import os
import platform
import shutil
import sys
import tarfile
import tempfile
import zipfile
import zlib
from pathlib import Path

from tei_stylesheets import LibraryError, download, file_sha256

ENVIRONMENT = "VARIANS_TECTONIC"
VERSION = "0.15.0"
URL = "https://github.com/tectonic-typesetting/tectonic/releases/download/tectonic%40{version}/tectonic-{version}-"
_WINDOWS = ("x86_64-pc-windows-msvc.zip", "1d6bb76f049c8a3774f6e9d66e4b04e1a8c3dcb37527b6b41b7e894328e7bf29")
ARCHIVES = {
    ("win32", "amd64"): _WINDOWS,
    ("win32", "arm64"): _WINDOWS,                       # Windows l'émule
    ("darwin", "x86_64"): ("x86_64-apple-darwin.tar.gz",
                           "dd42576eaa4c0df58c243dd78b7b864d9deb405ffdfcdadd1b79a31faceab747"),
    ("darwin", "arm64"): ("aarch64-apple-darwin.tar.gz",
                          "24bd46566fa30d41101848405e9cbc4645edb92d8f857c9d21262174fb70cd33"),
    ("linux", "x86_64"): ("x86_64-unknown-linux-musl.tar.gz",
                          "dfb82876f2986862996e564fa507a9e576e0c1e3bee63c2c1bd677c2543e6407"),
    ("linux", "aarch64"): ("aarch64-unknown-linux-musl.tar.gz",
                           "1f59f9fb8eb65e8ba18658fc9016767e7d3e12488ded8b8fffa34254e51ce42c"),
}


def folder() -> Path:
    """Dossier de Tectonic : ``VARIANS_TECTONIC`` s'il est donné, sinon
    ``tectonic`` à côté des autres données de Varians."""
    override = os.environ.get(ENVIRONMENT, "").strip()
    if override:
        return Path(os.path.abspath(os.path.expanduser(override)))
    if os.name == "nt" and os.environ.get("LOCALAPPDATA"):
        return Path(os.environ["LOCALAPPDATA"]) / "Varians" / "tectonic"
    data = os.environ.get("XDG_DATA_HOME", "").strip()
    root = Path(data) if data and os.path.isabs(data) else Path.home() / ".local" / "share"
    return root / "varians" / "tectonic"


def archive():
    """``(fin du nom, empreinte)`` de l'archive pour cet ordinateur, ou None."""
    return ARCHIVES.get((sys.platform, platform.machine().lower()))


def _program():
    return "tectonic.exe" if sys.platform == "win32" else "tectonic"


def installed() -> Path | None:
    """L'exécutable installé par Varians, ou None."""
    path = folder() / VERSION / _program()
    return path if path.is_file() else None


def _extract(path, target):
    """Le seul fichier utile de l'archive *path*, écrit dans *target*."""
    try:
        if path.name.endswith(".zip"):
            with zipfile.ZipFile(path) as box, box.open(_program()) as source, target.open("wb") as stream:
                shutil.copyfileobj(source, stream)
        else:
            with tarfile.open(path, "r:gz") as box:
                source = box.extractfile(_program())
                if source is None:
                    raise KeyError(_program())
                with source, target.open("wb") as stream:
                    shutil.copyfileobj(source, stream)
    except (KeyError, EOFError, zlib.error, zipfile.BadZipFile, tarfile.TarError) as error:
        raise LibraryError("invalid_archive", str(error)) from error


def install(progress=None, cancel=None, *, url=URL) -> Path:
    """Télécharge et installe Tectonic ; l'exécutable n'apparaît qu'une fois
    vérifié et complet. ``progress(reçu, total)``, ``cancel()`` : voir
    ``tei_stylesheets.download``."""
    found = archive()
    if found is None:
        raise LibraryError("invalid_archive", f"{sys.platform} {platform.machine()}")
    suffix, digest = found
    base = folder()
    try:
        base.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".tmp-", dir=base) as temp:
            path = download(VERSION, temp, progress, cancel, url=url + suffix)
            path = path.rename(path.with_name(suffix))
            if file_sha256(path) != digest:
                raise LibraryError("digest_mismatch")
            program = Path(temp) / _program()
            _extract(path, program)
            program.chmod(0o755)
            target = base / VERSION / program.name
            target.parent.mkdir(exist_ok=True)
            os.replace(program, target)
            return target
    except OSError as error:
        raise LibraryError("write_failed", str(error)) from error
