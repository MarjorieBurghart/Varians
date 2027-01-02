# -*- coding: utf-8 -*-
"""Refait tei4print.rng et tei4print.html d'après tei4print.odd.

    python packaging/tei4print.py chemin/de/p5subset.xml

``p5subset.xml`` est la source de la TEI P5 (archive ``tei-X.Y.Z.zip`` du TEI-C,
``xml/tei/odd/p5subset.xml``). Les feuilles sont celles de
``resources/tei-stylesheets``. Sans argument, seule la page HTML est refaite."""
from __future__ import annotations

import sys
import tempfile
import zipfile
from pathlib import Path

from saxonche import PySaxonProcessor

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "resources" / "schemas" / "tei4print"
ODD = FOLDER / "tei4print.odd"


def main(p5=None):
    with tempfile.TemporaryDirectory() as temporary, PySaxonProcessor(license=False) as processor:
        def transform(sheet, source, output, **parameters):
            executable = processor.new_xslt30_processor().compile_stylesheet(stylesheet_file=str(sheet))
            for name, value in parameters.items():
                executable.set_parameter(name, processor.make_string_value(value))
            executable.transform_to_file(source_file=str(source), output_file=str(output))

        transform(FOLDER / "documentation.xsl", ODD, FOLDER / "tei4print.html")
        if p5:
            archive = next((ROOT / "resources" / "tei-stylesheets").glob("tei-xsl-*.zip"))
            with zipfile.ZipFile(archive) as content:
                content.extractall(temporary)
            sheets = Path(temporary) / "xml" / "tei" / "stylesheet" / "odds"
            compiled = Path(temporary) / "tei4print.odd"
            transform(sheets / "odd2odd.xsl", ODD, compiled, defaultSource=Path(p5).resolve().as_uri())
            # odd2relax.xsl écrit lui-même tei4print.rng dans outputDir ; sa sortie principale est vide.
            transform(sheets / "odd2relax.xsl", compiled, Path(temporary) / "vide.xml", lang="fr", doclang="fr", outputDir=temporary)
            (FOLDER / "tei4print.rng").write_bytes((Path(temporary) / "tei4print.rng").read_bytes())


if __name__ == "__main__":
    main(*sys.argv[1:2])
