# Édition pour InDesign (essai)

Branche `claude/edition-idml`, issue de `claude/edition-latex`. Rien n'est
relié à l'interface, ni ajouté à `_LOCAL_MODULE_NAMES`.

- `rendering/edition-idml.xsl` importe `edition-latex.xsl` et s'arrête avant
  l'écriture du LaTeX : mêmes réglages, un XML intermédiaire.
- `idml.py` : `build(document, pages=0, lines=False)` en fait l'archive IDML.
  - `lines=False` : chaque entrée est une note de bas de page d'InDesign, tous
    étages mêlés (InDesign n'a qu'une série de notes).
  - `lines=True` : le texte porte des repères invisibles, et les réglages sont
    dans une étiquette du document.
- `rendering/varians-apparat.jsx`, lancé par l'utilisateur dans InDesign, lit
  ces repères et écrit l'apparat et les sources par numéros de ligne au bas des
  pages, puis les numéros en marge. À relancer après chaque changement. Garder
  la marque d'ordre (BOM) du fichier : ExtendScript en a besoin pour les accents.

## Ce qui est vérifié

- InDesign ouvre l'IDML en notes de bas de page et génère l'index (essai de
  l'utilisateur).
- `tests/test_indesign_script.py` fait tourner le script sur un InDesign
  factice (`tests/indesign_factice.js`, Node ; ignoré si Node manque) : numéros
  justes, rien ne déborde, même résultat si on le relance.
- Le script et l'index marchent dans le vrai InDesign : PDF de 35 pages envoyé
  par l'utilisateur, lemmes de l'apparat trouvés à la ligne annoncée, étages
  séparés, numéros en marge extérieure, titre courant « Indices ».

## Défauts connus

- Une page blanche peut rester après l'index, et une avant lui.
- Une espace simple avant « : » laisse ce signe passer au début d'une ligne.
- Les notes de l'éditeur, natives, sont toujours au-dessus de l'apparat.

## Ce qui manque

Traduction en regard, images, vrais tableaux, folios en marge, interface.
