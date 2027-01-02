# TEI4Print

Une TEI sans ambiguïté, pour imprimer une édition critique : ce qui est valide
s'imprime comme le montre la documentation, en PDF et pour InDesign.

- `tei4print.odd` : la source unique (documentation, schéma, règles, exemples).
  C'est le seul fichier à modifier.
- `tei4print.rng` : la grammaire, avec ses règles Schematron ; à donner à Varians
  comme RNG du projet.
- `tei4print.html` : la documentation, faite par `documentation.xsl`.

Après une modification de l'ODD :

    python packaging/tei4print.py chemin/de/p5subset.xml
    python -m pytest tests/test_tei4print.py

`p5subset.xml` vient de l'archive `tei-4.10.2.zip` de
[TEIC/TEI](https://github.com/TEIC/TEI/releases) (`xml/tei/odd/`). Le test imprime
chaque exemple de l'ODD et compare le résultat ; il vérifie aussi que chaque
exemple fautif est refusé, avec le message annoncé.

libxml2 ne sait pas charger les définitions de `listPerson` et de `listPlace` de
la TEI une fois leurs classes réduites : l'ODD leur en donne de plus simples.

Le RNG reprend des définitions de la TEI P5, © TEI Consortium, sous licence
CC BY 3.0 ou BSD à deux clauses.
