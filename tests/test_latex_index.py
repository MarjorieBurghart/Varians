# -*- coding: utf-8 -*-
"""``latex_index`` : les index là où makeindex n'est pas lancé."""
import os
import shutil
import subprocess

import pytest

import latex_index

REFERENCES = r"""\indexentry{l0055@\textbf{ad Romanos}!c0015v0031@15, 31}{1.2}
\indexentry{l0001@\textbf{Genesis}!c0024v0013@24, 13}{2.9}
\indexentry{l0001@\textbf{Genesis}!c0003v0017@3, 17}{29.15}
\indexentry{l0001@\textbf{Genesis}!c0003v0017@3, 17}{i.4}
\indexentry{l0001@\textbf{Genesis}!c0003v0017@3, 17}{4.28}
\indexentry{l0001@\textbf{Genesis}!c0003v0017@3, 17}{4.28}
\indexentry{l0055@\textbf{ad Romanos}!c0016v0001@16, 1}{7.1}
\indexentry{l0055@\textbf{ad Romanos}!c0016v0001@16, 1}{7.2}
\indexentry{l0055@\textbf{ad Romanos}!c0016v0001@16, 1}{7.3}
"""
NAMES = r"""\indexentry{zeno@Zeno}{3.1}
\indexentry{aaron@\textit{Aaron}}{12.1}
\indexentry{aaron@\textit{Aaron}}{2.1}
\indexentry{abel@Abel "! "@ \"o \{x}{2.1}
\indexentry{0012@12}{2.1}
"""


def flat(text):
    return " ".join(text.split())


def test_references_are_sorted_and_grouped_under_their_book():
    text = flat(latex_index.index(REFERENCES.splitlines(), references=True))
    assert text.index("Genesis") < text.index("3, 17") < text.index("24, 13") < text.index("ad Romanos")
    assert text.count("Genesis") == 1
    assert r"3, 17\dotfill i.4, 4.28, 29.15" in text                # romaines d'abord, sans doublon
    assert r"16, 1\dotfill 7.1--7.3" in text


def test_names_are_plain():
    text = flat(latex_index.index(NAMES.splitlines()))
    assert r"\item 12, 2.1 \indexspace \item \textit{Aaron}, 2.1, 12.1 \item Abel ! @ \"o \{x, 2.1 \indexspace" in text


def test_an_empty_index_is_not_written(tmp_path):
    (tmp_path / "edition.tex").write_text("", encoding="utf-8")
    (tmp_path / "loci.idx").write_text("", encoding="utf-8")
    latex_index.build(tmp_path, "edition")
    assert not (tmp_path / "loci.ind").exists()


def test_the_work_of_makeindex_is_kept(tmp_path):
    (tmp_path / "edition.tex").write_text("\\makeindex[name=loci,options={-s varians-ref.ist}]\n", encoding="utf-8")
    idx, ind = tmp_path / "loci.idx", tmp_path / "loci.ind"
    idx.write_text(REFERENCES, encoding="utf-8")
    ind.write_text("makeindex", encoding="utf-8")
    latex_index.build(tmp_path, "edition")
    assert ind.read_text(encoding="utf-8") == "makeindex"
    os.utime(ind, (1, 1))                                           # resté d'une passe d'avant
    latex_index.build(tmp_path, "edition")
    assert "\\dotfill" in ind.read_text(encoding="utf-8")


@pytest.mark.skipif(not shutil.which("makeindex"), reason="makeindex absent")
@pytest.mark.parametrize("entries, references", [(REFERENCES, True), (NAMES, False)])
def test_the_index_is_that_of_makeindex(tmp_path, entries, references):
    style = 'page_compositor "."\n'
    if references:
        style += 'item_0 "\\n \\\\par\\\\addvspace{3pt plus 2pt}\\\\item "\n' + "".join(
            f'delim_{n} "\\\\dotfill "\n' for n in range(3))
    (tmp_path / "s.ist").write_text(style, encoding="utf-8")
    (tmp_path / "x.idx").write_text(entries, encoding="utf-8")
    subprocess.run(["makeindex", "-s", "s.ist", "x.idx"], cwd=tmp_path, check=True, capture_output=True)
    mine = latex_index.index(entries.splitlines(), references).replace("\\nopagebreak", "")
    assert flat(mine) == flat((tmp_path / "x.ind").read_text(encoding="utf-8"))
