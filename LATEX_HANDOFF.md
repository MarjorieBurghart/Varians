# Édition imprimée (LaTeX) : note de passation

Branche `claude/edition-latex`, partie de `main` (1e8bc4d). Cette note
s'adresse à qui intégrera la fonctionnalité à Varians.

## Ce qui est fait

- **TEI vers LaTeX** : `rendering/edition-latex.xsl` (XSLT 3.0, Saxon,
  reledmac). Elle inclut `apparat-commun.xsl` : leçon retenue, sigles,
  lacunes, folios et coupures de mots suivent les règles communes.
- **Formulaire** : `latex_options.py` (sans Qt : réglages, défauts, libellés,
  exemple) et `latex_dialog.py` (`LatexOptionsDialog`). Aucun nom de
  paramètre n'y est montré.
- **Accès** : scénario prédéfini `edition-latex`, bouton « Personnaliser… »
  dans la liste des scénarios (`ScenarioListDialog.customize_scenario`) et
  dans la boîte d'un scénario (`ScenarioDialog.customize`). Un scénario
  prédéfini ainsi réglé devient un scénario du projet.
- **Enregistrement** : les réglages sont les paramètres du scénario, dans
  `project.xml`. Seuls ceux qui diffèrent du défaut sont écrits.

LaTeX vers PDF n'est pas commencé : le résultat est un `.tex`, à composer avec
XeLaTeX ou LuaLaTeX, quatre fois (numéros de ligne et appels de note par page ;
trois ne suffisaient pas sur les 53 pages des sermons).

## Décisions de l'auteur de Varians

1. Lemmes et variantes en minuscules : c'est la règle du domaine.
2. Références bibliques, au choix : dans le texte entre chevrons (défaut), ou
   dans un étage de notes.
3. Lemme abrégé au-delà de 10 mots, réglable.
4. Noms propres en minuscules aussi dans l'apparat ; une case garde la majuscule
   de ceux qui sont balisés (`majuscule-noms-propres`, faux par défaut).
5. Une addition en tête de paragraphe prend pour lemme le mot suivant, avec
   « praem. » : « hodie ] tunc praem. B ».
6. Valeurs par défaut : celles de cette feuille, et non celles de la Toolbox.
7. Tout se règle dans un formulaire, sans connaître XSLT ni LaTeX.

## Le formulaire de la Toolbox

Les réglages de `print.php` (TEI Critical Apparatus Toolbox) sont tous repris,
sauf : les formats de papier rares (on peut écrire ses dimensions), les langues
ci-dessous, et deux tailles de titre courant distinctes (une seule ici). La
« seconde langue » y était seulement déclarée ; ici, c'est celle des notes de
l'éditeur. La « personnalisation avancée » (modèles XSLT) correspond à
« Ouvrir la feuille » d'un scénario du projet.

Défauts qui diffèrent de ceux de la Toolbox : corps 11 (12), marges 25 à 35 mm
(30, reliure 5), titres en italique centrés (gras), titre de l'édition en
romain (petites capitales), titres courants automatiques (vides), folios
montrés (cachés), numéro sur la première page (absent), 8 points au-dessus des
notes (18).

## Choix à faire valider

- Une note sans type dans un `<lem>` est imprimée comme note de l'éditeur.
- Les titres comptent dans la numérotation des lignes.
- `<ref>` ou `<bibl>` hors d'un `<cit>` est du texte : imprimé là où il est.

## À savoir avant de modifier la feuille

- Trois passes, décrites en tête du fichier. `\edtext` ne franchit pas un
  paragraphe : un passage plus long a des repères (`\edlabel`, `\xxref`).
- Tout texte du document passe par `f:tex`. Les minuscules sont appliquées
  avant, jamais sur du LaTeX.
- `\markright` et `\addcontentsline` sont avant `\pstart` : dans le
  paragraphe, ils décalent les numéros de ligne.
- `\makeindex` vient après reledmac, qui y définit `\edindex`.
- `RawFeature=-locl` et `\latinfont` : sans eux, certaines polices impriment
  « vt » pour « ut » dans un texte latin.
- `\signe` prend dans Junicode les signes absents de la police (ꝯ, ꝰ, MUFI).
- La feuille est une réécriture : aucun code de TEI-CAT (CC BY-NC-SA) n'est
  repris, seulement ses conventions.

## Reste à faire

- Traduire le formulaire : `latex_options.texts()` donne les clés
  (`latex.options.…`) et le français. Tant qu'elles manquent aux catalogues,
  le français s'affiche dans toutes les langues. Seul le nom du scénario
  (`transform.predefined.edition-latex`) est dans les sept catalogues, et ses
  traductions sont à relire.
- Aide en sept langues, `CODE_MAP.md`, `XSLT_SCENARIOS.md`, numéro de version.
- LaTeX vers PDF. Pistes : le LaTeX installé, sinon Tectonic.
- Pas repris de la Toolbox : traduction en regard, et les langues qui ne
  s'écrivent pas en alphabet latin, grec ou cyrillique (sens d'écriture, polices).
- Tableaux et figures : une rangée par ligne, et pas d'image.

## Tests

`tests/test_latex_options.py`, `tests/test_edition_latex_saxon.py` (composition
avec XeLaTeX s'il est installé), `tests/gui/test_gui_latex_options.py`.
