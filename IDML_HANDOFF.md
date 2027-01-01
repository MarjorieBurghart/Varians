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
- Le script marche dans le vrai InDesign (essai de l'utilisateur, sans détail
  sur ce qui a été regardé).
- **Pas encore confirmé dans InDesign** : les corrections de l'index (pages au
  bout de la ligne, titre courant « Indices »).

## Ce qui manque

Traduction en regard, images, vrais tableaux, folios en marge, interface.
