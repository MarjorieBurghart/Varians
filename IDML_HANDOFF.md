# Édition pour InDesign

Branche `claude/edition-idml`, issue de `claude/edition-latex`.

## Dans Varians

- Scénario prédéfini `edition-idml`, « Édition pour InDesign (IDML) » :
  `publications/edition-indesign.idml`, et `varians-apparat.jsx` à côté. Format
  de résultat `idml` (`xslt_engines._build_idml`, `idml.export`). Le compte rendu
  dit de lancer le script.
- « Personnaliser… » ouvre le formulaire de l'édition imprimée, sans ce qui se
  règle dans InDesign (`latex_options.groups(True)`) : en-têtes, pagination,
  table des matières, colonnes. Un réglage en plus, « Renvois de l'apparat »
  (`apparat-indesign`). « Reprendre les réglages du PDF » copie ceux du scénario
  PDF du projet, sauf la police. Les deux scénarios restent ensuite indépendants.
- À traduire avec le reste du formulaire : les clés nouvelles de
  `latex_options.texts()`. Les trois messages de la fenêtre des scénarios sont
  dans les sept catalogues, à relire. Les noms des styles du fichier et les
  messages du script sont en français seulement.

## Comment c'est fait

- `rendering/edition-idml.xsl` importe `edition-latex.xsl` et s'arrête avant
  l'écriture du LaTeX : mêmes réglages, un XML intermédiaire.
- `idml.py` : `build(document, pages=0, lines=None)` en fait l'archive IDML.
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
- Les notes de l'éditeur, natives, sont toujours au-dessus de l'apparat.

## Ce qui manque

Traduction en regard, images, vrais tableaux, folios en marge, aide.
