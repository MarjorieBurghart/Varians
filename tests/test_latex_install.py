# -*- coding: utf-8 -*-
"""``latex_install`` : Tectonic installé par Varians."""
import hashlib
import io
import platform
import sys
import tarfile
import zipfile

import pytest

import latex_install
import latex_pdf
from tei_stylesheets import LibraryError

PROGRAM = b"\x7fELF tectonic"


@pytest.fixture
def published(monkeypatch, tmp_path):
    """Publie une archive dans un dossier ; rend l'adresse à donner à ``install``."""
    monkeypatch.setenv(latex_install.ENVIRONMENT, str(tmp_path / "tectonic"))
    monkeypatch.setattr(platform, "machine", lambda: "x86_64")

    def publish(system="linux", name=None, digest=None):
        monkeypatch.setattr(sys, "platform", system)
        suffix = "x.zip" if system == "win32" else "x.tar.gz"
        name = name or latex_install._program()
        path = tmp_path / f"tectonic-{latex_install.VERSION}-{suffix}"
        if system == "win32":
            with zipfile.ZipFile(path, "w") as box:
                box.writestr(name, PROGRAM)
        else:
            with tarfile.open(path, "w:gz") as box:
                member = tarfile.TarInfo(name)
                member.size = len(PROGRAM)
                box.addfile(member, io.BytesIO(PROGRAM))
        monkeypatch.setattr(latex_install, "ARCHIVES", {
            (system, "x86_64"): (suffix, digest or hashlib.sha256(path.read_bytes()).hexdigest())})
        return tmp_path.as_uri() + "/tectonic-{version}-"
    return publish


@pytest.mark.parametrize("system", ["linux", "darwin", "win32"])
def test_tectonic_is_installed_and_found_last(published, monkeypatch, tmp_path, system):
    url, steps = published(system), []
    assert latex_install.installed() is None
    path = latex_install.install(lambda *step: steps.append(step), url=url)
    assert path == latex_install.installed() and path.read_bytes() == PROGRAM and steps[-1][0] == steps[-1][1] > 0
    assert [child.name for child in (tmp_path / "tectonic").iterdir()] == [latex_install.VERSION]
    monkeypatch.delenv(latex_pdf.ENVIRONMENT, raising=False)
    monkeypatch.setattr(latex_pdf, "_usual_folders", lambda: [])
    monkeypatch.setattr(latex_pdf.shutil, "which", lambda name, path=None: None)
    assert latex_pdf.find_engine() == ("tectonic", str(path))
    monkeypatch.setattr(latex_pdf.shutil, "which", lambda name, path=None: "/bin/" + name)
    assert latex_pdf.find_engine() == ("xelatex", "/bin/xelatex")


@pytest.mark.parametrize("wrong, code", [({"digest": "0" * 64}, "digest_mismatch"), ({"name": "autre"}, "invalid_archive")])
def test_a_wrong_archive_changes_nothing(published, tmp_path, wrong, code):
    url = published(**wrong)
    with pytest.raises(LibraryError) as caught:
        latex_install.install(url=url)
    assert caught.value.code == code and latex_install.installed() is None
    assert list((tmp_path / "tectonic").iterdir()) == []


def test_the_download_can_be_cancelled(published):
    url = published()
    with pytest.raises(LibraryError) as caught:
        latex_install.install(cancel=lambda: True, url=url)
    assert caught.value.code == "cancelled" and latex_install.installed() is None


def test_every_archive_has_a_digest():
    assert all(len(digest) == 64 and suffix.endswith((".zip", ".tar.gz"))
               for suffix, digest in latex_install.ARCHIVES.values())
