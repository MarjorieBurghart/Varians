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

## Du LaTeX au PDF

- **Format de résultat `pdf`** (`TransformScenario.package`, à côté de docx,
  odt, epub) : `xslt_engines._compose_pdf` écrit le `.tex`, puis
  `latex_pdf.compose` le compose dans le processus de transformation (la
  fenêtre reste libre, « Annuler » marche). Le scénario prédéfini
  `edition-latex` l'emploie : `publications/edition-imprimee.pdf` et `.tex`.
  « Un seul fichier », avec un résultat `.tex`, donne le LaTeX seul.
- **Moteur** : XeLaTeX, sinon LuaLaTeX, sinon Tectonic, dans le PATH ou dans
  les dossiers habituels ; `VARIANS_LATEX` en impose un.
- **Passes** : jusqu'à ce que les fichiers auxiliaires ne changent plus. Une
  mise en page peut osciller sans fin (appel de note qui change de largeur en
  changeant de page) : `latex_pdf._settle` la fixe dans le `.tex`. Si rien n'y
  fait, `latex_unstable` le dit : des numéros de ligne seraient faux.
- **Échecs** : `latex_missing`, `latex_package`, `latex_failed` ; le `.tex`
  reste, avec le `.log`. Signes et polices absents sont dits à l'utilisateur
  dans la fenêtre du résultat (`glyph_missing`, `font_missing`).

### Tectonic, et la hauteur des notes

- Tectonic 0.15 compose l'exemple (53 pages) et le kit (36 pages) comme XeLaTeX.
  Il télécharge ses modules au premier usage (environ 55 Mo, depuis
  `relay.fullyjustified.net`). Varians le conduit passe par passe
  (`--reruns 0`) : ses propres reprises ne vont pas jusqu'à la stabilité.
- Sans aucun LaTeX, la boîte d'erreur propose « Installer Tectonic »
  (`latex_install.py`, `latex_install_ui.py`), puis relance le scénario. La
  version et les empreintes SHA-256 sont inscrites dans `latex_install.py` :
  les changer ensemble, après avoir recomposé l'exemple. Essayé en vrai sous
  Linux x86-64 seulement ; à essayer sous Windows et macOS.
- Tectonic ne garde pas les modules dans le dossier de Varians, mais dans son
  propre cache.
- `f:etages` règle les notes dans `\AtBeginDocument` et réserve une ligne par
  étage : sans cela, reledmac sous-estimait leur hauteur, et dix pages du kit
  débordaient dans la marge du bas, jusqu'à 28 pt.

## Retoucher le LaTeX

Demande de l'autrice : pouvoir modifier le LaTeX intermédiaire, puis en faire le
PDF sans quitter Varians.

- `latex_editor.py` : une fenêtre par fichier, éditeur à gauche, PDF à droite,
  « Composer le PDF » (Ctrl+Entrée). On y vient du compte rendu d'un scénario
  (réussi ou non) et du menu « Transformer ▾ » ▸ « Modifier le LaTeX ». La
  requête `op: latex` (`xslt_engines.typeset`) compose le `.tex` tel quel.
- **Un LaTeX modifié n'est jamais remplacé.** Varians termine le sien par une
  ligne qui en porte l'empreinte (`latex_pdf.stamp`, `is_modified`). S'il a
  changé, quel que soit le logiciel, relancer le scénario demande : composer le
  LaTeX modifié, ou repartir de l'édition (`latex_choice`). Dans ce dernier cas,
  le moteur le garde sous le nom `…-modifie.tex`.
- Les retouches ne sont pas reportées dans un LaTeX refait depuis l'édition.
  Pour ce qui vaut toute l'édition, le formulaire a un onglet « Avancé »,
  « Commandes LaTeX personnelles » (`commandes-latex`), écrites telles quelles en
  fin de préambule à chaque génération. Pour changer l'arrangement des notes, que
  `f:etages` règle dans `\AtBeginDocument`, les mettre aussi dans un
  `\AtBeginDocument`. « Valeurs par défaut » ne les efface pas.
- L'affichage du PDF demande QtPdf, que `packaging/varians.spec` excluait :
  il est maintenant gardé (environ 5 Mo). **Paquets à reconstruire et à vérifier
  sur les trois systèmes.** Sans QtPdf, le PDF s'ouvre dans le lecteur du système.
- Textes en français dans `latex_editor.WORDS` (clés `latex.editor.…`).

## Les index

D'après le kit de Marjorie Burghart (« Summa Guiotina ») ; `rendering/index-bible.xsl`
et `f:index-de-citation`. Six index : bible, autres sources, exempla,
interprétations de noms, personnes, lieux.

- **Bible** : dans l'ordre de la Vulgate, trié par chapitre et verset. La
  référence est lue dans `<bibl type="Rm" subtype="15" n="31">`, `@cRef`, ou le
  texte (« Mt. 22:21, uel Mc. 12:17 », « I Cor. 4, 2 », « Prov. XIX »). Une liste
  `<item n="Gn" sortKey="01">` du `sourceDesc` remplace noms et ordre.
  Une référence illisible, ou un chapitre qui n'existe pas, est dit dans le
  journal de la transformation (en français seulement pour l'instant).
- « I Reg. » est le premier livre des Règnes (1 Samuel) ; « 1 R », « 1 Rois »,
  « 1 Kings », le troisième.
- **Une citation sans `@type` dont la source se lit comme une référence
  biblique est biblique** : elle suit le réglage « Références bibliques ».
- **Sources** : `<index corresp="#fiche" n="048@\textbf{ep.48}"/>`, un renvoi à
  une fiche de `<listBibl>`, `<author>`/`<title>`/`<biblScope>`, ou le texte
  (« Verg., Aen. 1, 1 »).
- **Exempla** : `<cit type="exemplum">` et `bibl/@n` ; **interprétations** :
  `<cit type="interp" n="Esther = abscondita">`.
- **Index libres** (TEI P5, 3.9.2), le mécanisme de TEI4Print : `<index
  indexName="themes"><term sortKey="…">vertus</term><index><term>foi</term></index></index>`
  là où mène l'entrée, et `<divGen type="themes"><head>Index…</head></divGen>` pour
  chaque index à imprimer, dans cet ordre, après les six autres. Sans `@indexName` :
  `<divGen type="index">`. Trois niveaux. `@spanTo` n'est pas lu. Le journal dit les
  noms sans `<divGen>`, l'inverse, et les entrées ignorées (dans une note ou une
  variante). Rien dans le formulaire : le fichier décide. L'édition critique HTML
  n'imprime pas d'index ; `<index>` n'y est plus du texte. `<cit type="interp">`,
  `<cit type="exemplum">` et `<term target>` restent lus, mais ne sont pas de TEI4Print.
- makeindex ne tourne pas avec Tectonic : `latex_index.py` le remplace, avec le
  même résultat (comparé par un test).

## Décisions de l'auteur de Varians

1. Lemmes et variantes en minuscules : c'est la règle du domaine.
2. Références bibliques, au choix : dans le texte entre chevrons (défaut), ou
   dans un étage de notes.
3. Lemme abrégé au-delà de 10 mots, réglable : « premier [...] dernier ».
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

- **Traductions : confiées au compte qui intègre** (décision du 31 décembre 2026).
  - Formulaire : `latex_options.texts()` donne les 347 clés (`latex.options.…`) et
    le français ; les ajouter aux sept catalogues, et à `CATALOG_SIZE`. Tant
    qu'elles manquent, le français s'affiche dans toutes les langues.
  - Fenêtre LaTeX : `latex_editor.WORDS`, clés `latex.editor.…`, même principe.
  - Messages du journal pour l'index biblique : deux `<xsl:message>` en français
    dans `edition-latex.xsl` (référence illisible, chapitre inexistant).
  - À relire, déjà dans les sept catalogues : `transform.predefined.edition-latex`,
    `transform.package.pdf`, `transform.tectonic.*`, `transform.error.latex_*`, et
    `transform.journal.` `latex`, `latex_kept`, `latex_unstable`, `glyph_missing`, `font_missing`.
- **L'aide attend** que la fonctionnalité soit stable : ne pas la rédiger encore.
- Aide en sept langues, `CODE_MAP.md`, `XSLT_SCENARIOS.md`, numéro de version.
- Pas repris de la Toolbox : traduction en regard, et les langues qui ne
  s'écrivent pas en alphabet latin, grec ou cyrillique (sens d'écriture, polices).
- Tableaux et figures : une rangée par ligne, et pas d'image.

## Tests

`tests/test_latex_options.py`, `tests/test_edition_latex_saxon.py` (composition
avec XeLaTeX s'il est installé), `tests/gui/test_gui_latex_options.py`.

## `<surplus>` : jamais barré

Décision de l'autrice : un texte barré se lit comme une cancellation du scribe,
alors que `<surplus>` est un jugement de l'éditeur. Règle commune
(`apparat-commun.xsl`), pour le LaTeX, InDesign, « Édition critique », DOCX et
ODT ; tests : `tests/test_surplus_saxon.py`.

- Dans une leçon non retenue : son texte, sans marque ni seconde entrée.
- Hors d'un apparat : ôté du texte, avec une entrée, « trois ] quatre
  delevi », sans sigle (décision de l'autrice) : la TEI ne dit pas quels témoins
  portent le mot. Le mot « delevi » est un réglage du formulaire (`mot-suppression`).
- Dans la leçon retenue : ôté du texte ; la leçon complète de ses témoins
  devient une variante de la même entrée, « rex ] rex rex A, dux B ».

`tei-to-html.xsl`, qui montre l'encodage, le barre toujours. `<del>` est
toujours barré partout : à décider avec le format TEI4Print.

## Un étage pour les références bibliques

Demande de l'autrice : des références bibliques mises en notes ont leur propre
étage, sans appel dans le texte, avec le numéro de ligne. L'ordre de la page :
apparat (série A de reledmac), références bibliques (C), autres sources (B),
notes de l'éditeur. Le choix « avec un appel de note » n'existe plus pour elles ;
un scénario qui l'avait (`references-bibliques` = `notes`) prend l'étage. Dans
InDesign, la lettre C des repères et le style « Étage biblique » ; un fichier fait
avant ce changement marche encore avec le nouveau script. Avec les notes de bas
de page d'InDesign, tout reste dans une seule série, avec des appels.

## Conjectures et `<sic>`/`<corr>`

Décisions de l'autrice, dans `rendering/apparat-commun.xsl`, pour toutes les
sorties sauf `tei-to-html.xsl` :

- `<lem resp>` sans témoin : « rex ] scripsi, res A B » si `@resp` renvoie à
  l'éditeur (nommé dans `titleStmt` ou `editionStmt` ; un renvoi sans fiche
  n'est l'éditeur que si ces éléments n'ont aucun `@xml:id`) ;
  sinon le nom de la personne. `@source` : « rex ] Migne, res A ». Le nom est le
  sigle, le titre abrégé, ou à défaut l'identifiant. Pour un `<rdg>` sans
  témoin, ce nom remplace « éd. ».
- `<choice>` avec `<sic>` et `<corr>` hors d'un `<app>` : « rex ] correxi, res »,
  sans sigle. `<corr/>` vide : « quatre delevi ».
- Dans un `<rdg>` : « res ] ress sic pro res A ».
- Dans le `<lem>` : le texte donne `<corr>`, et la leçon de ses témoins devient
  une variante, « res ] ress sic pro res A, rem B ».
- `<abbr>`/`<expan>` et `<orig>`/`<reg>` ne donnent pas d'entrée.

Réglages du PDF et d'InDesign : `mot-conjecture`, `mot-correction`, `mot-faute`.

## `<subst>` dans une leçon

Décision de l'autrice : une correction du scribe est un `<subst>` (`<del>` et
`<add>`) dans le `<rdg>`, imprimée « rex ] lex corr. ex dux B ». Si une partie
du mot est corrigée, les deux mots sont entiers : « regem corr. ex regis B ».
Dans le `<lem>`, le texte donne `<add>`, et ses témoins deviennent une variante.
Si le
premier état est illisible (`<del><gap reason="illegible"/></del>`) : « lex e
corr. B ». Réglages : `mot-correction-scribe`, `mot-correction-illisible`.

Hors d'un apparat, ni `<subst>` ni `<del>` ne paraissent dans le texte
(décision de l'autrice) : une entrée sans sigle, « rex ] corr. ex dux » ou
« trois ] quatre del. ». TEI4Print les interdira à cet endroit. Un `<del>` dans
un mot (`re<del>g</del>x`) est traité comme un `<subst>`. Dans une leçon, un
`<del>` seul : « rex ] lex dux del. B ». Réglage : `mot-rature`. Dans une note de
l'éditeur, un `<del>` reste barré.

La main (`@hand` sur `<add>`, `<subst>`, `<del>` ou la leçon) : « lex corr. ex
dux B² », réglage `forme-main` (`exposant`, `mot` : « B m. 2 »). Le numéro est
`handNote/@n`, sinon les chiffres qui finissent l'identifiant (`#m2`) ; sans
numéro, l'identifiant est imprimé. Plusieurs témoins : « B C (m. 2) ». Hors d'un
apparat, sans sigle : « rex ] corr. ex dux m. 2 ».

## `<note>` dans une leçon, et transpositions

Une `<note>` dans un `<rdg>` est imprimée telle quelle, à sa place, sans
parenthèses : « et cetera ] om. post dixit transp. B ». Si elle dit déjà
l'omission (« om. per hom. »), « om. » n'est pas répété. Une `<note>` de l'`<app>`
entier reste à la fin, entre parenthèses. Toutes sont en romain : l'éditeur met
lui-même l'italique, par `<hi rend="italic">` (décision de l'autrice).

**À reprendre** (décision de l'autrice) : les transpositions à distance
(`<app exclude>`). D'ici là, une note dans le `<rdg>`.

## `<unclear>`

Permis seulement dans un `<lem>` ou un `<rdg>` (décision de l'autrice) : « rex ]
lex (?) B ». Dans le `<lem>`, la leçon de ses témoins devient une variante,
« rex ] rex (?) A, dux B ». La mention vient une fois, à la fin du mot.
Réglage : `mot-incertain`. Hors d'un apparat, rien n'est signalé à l'impression.
Word et ODT ne changent pas (`$avec-marques`) : hors périmètre, décision de
l'autrice.
Formule « (?) » choisie par l'autrice, plutôt que « ut vid. ».

## Référence biblique dans TEI4Print

Décision de l'autrice : `<cit type="biblia">` et `<ref cRef="Rm 15:31">`, avec une
règle Schematron qui limite l'abréviation du livre aux 76 `@code` de `f:livres`
(`index-bible.xsl`). Plusieurs passages : `cRef="Mc 2:7; Lc 5:21"`. Un `<ref>`
sans texte imprime son @cRef tel quel : « ⟨Gn 45:4⟩ » (décisions de l'autrice).
La forme `<bibl type="Rm" subtype="15" n="31">` est à convertir ; les feuilles
lisent déjà les deux.

## Un mot ajouté par le copiste

`<rdg wit="#B"><add place="margin">locum</add></rdg>` : « locum ] locum add. in
marg. B » (décision de l'autrice ; la leçon est répétée même identique au lemme).
`@place` : above, below, interlinear → interl. ; margin… → in marg. ; top, bottom →
in marg. sup., in marg. inf. ; inline → rien ; une autre valeur, telle quelle.
Pas dans un `<subst>`, ni pour des lettres ajoutées dans un mot. Word et ODT ne
changent pas.

## TEI4Print : l'ODD (janvier 2027)

`resources/schemas/tei4print/` (voir son `LISEZMOI.md`) : `tei4print.odd` est la
source unique ; `packaging/tei4print.py` en tire `tei4print.rng` (règles
Schematron comprises, que Varians applique avec F8) et `tei4print.html`.
`tests/test_tei4print.py` imprime chaque exemple de l'ODD et compare : changer un
rendu dans les feuilles oblige donc à changer l'ODD. Ce que l'ODD interdit et que
les feuilles acceptent encore (`<app>` dans `<rdg>` ou `<note>`, `<p>` dans
`<item>`, `<quote>` directement dans `<div>`, lettres ajoutées dans un mot…) reste
à régler par la conversion (section suivante). Aucun module de
Varians n'est modifié : l'utilisateur choisit le RNG dans son projet.

`<sic>` seul (décision de l'autrice) : permis dans `<lem>` et `<rdg>` ;
« remanent ] reremanent sic B ». Dans un lemme, il demande @wit, et le témoin du
lemme a sa leçon : « remanent ] remanent sic A, manent B » (`f:sic-seul`).

## De la TEI courante à TEI4Print

`rendering/vers-tei4print.xsl` (scénario Saxon, paramètre `temoin-de-base`) :
importe `edition-latex.xsl` pour lire le fichier comme lui. Rien ne l'appelle
encore : ni scénario prédéfini, ni formulaire. Ce qu'elle change ou ne sait pas
régler est dit deux fois : par `xsl:message`, et dans un commentaire en tête du
résultat, qu'on lit dans Varians. Ce qu'elle ne sait pas régler reste tel quel : le
schéma le montre. `tests/test_vers_tei4print_saxon.py` prouve qu'un fichier déjà
en TEI4Print ne change pas, et qu'une édition entière s'imprime comme avant.
Hors de portée : `<listApp>`, xi:include, tableaux et théâtre (mis en
paragraphes), habitudes propres à un projet.

## Lemme répété sur sa ligne (InDesign)

« la² ] lu B » : `idml.py` écrit `<r/>` après le lemme dans le repère de fin, et
`varians-apparat.jsx` y met le numéro d'ordre, style « Exposant », quand le lemme
est plusieurs fois sur sa ligne. Sans différence de casse ; mots entiers ; les
folios et les références entre chevrons ne comptent pas ; un lemme abrégé ou
écrit par l'éditeur n'a pas de numéro. Essayé sur l'InDesign factice des tests,
pas encore dans InDesign. Le PDF ne le fait pas (reledmac a `\sameword`).
