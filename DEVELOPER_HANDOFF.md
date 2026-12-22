# Varians — dossier de transmission développeur

**Version de référence : 0.9.4.8**

Ce dossier s'est enrichi version après version : les chapitres 1 à 21 décrivent les principes, les contrats et l'architecture ; les sections qui suivent, par fonction et par version, complètent ou précisent ces chapitres (la plus récente fait foi). Repères rapides : `CODE_MAP.md` (carte du code), `docs/DEVELOPPEMENT.md` (installer, tester, construire, publier) et « Historique des versions » ci-dessous.

Ce document est destiné à un développeur qui reprend Varians sans avoir suivi son historique. Il décrit la philosophie du logiciel, les contrats de données, l'architecture du code, les invariants de sûreté éditoriale, les principaux workflows et la manière recommandée d'étendre ou de corriger le projet.

Varians est un éditeur XML TEI desktop spécialisé dans l'édition critique et la transcription savante. Il combine édition XML, validation RELAX NG, aperçu XSLT/CSS, gestion de témoins et d'images, ressources ALTO, synchronisation entre témoins et génération d'un viewer web autonome.

L'objectif central n'est pas de cacher la TEI à l'utilisateur, mais de **l'assister sans jamais prendre le contrôle de son texte éditorial**. Les automatismes doivent donc être conservateurs, explicables, réversibles et compatibles avec des documents TEI enrichis manuellement.

---

## 1. Principes de conception

### 1.1. La TEI est la source éditoriale

Le fichier TEI (`xml/edition.xml` dans les projets récents) est le document scientifique. Les fichiers de projet, les caches ALTO, les JSON de synchronisation et les préférences d'interface servent à l'exploiter, mais ne doivent pas réécrire arbitrairement son contenu.

Règle de maintenance : **si un automatisme n'est pas certain de préserver une intention éditoriale, il doit s'abstenir**.

Exemples déjà appliqués :

- un `<facsimile>` existant n'est jamais reconstruit en bloc ; les surfaces manquantes sont ajoutées incrémentalement ;
- une surface TEI déjà enrichie de `<zone>` ou d'autres métadonnées n'est pas remplacée ;
- « Marquer la page » refuse d'agir si le curseur est à l'intérieur d'une balise ;
- le formateur XML n'ajoute jamais de blancs autour de `<lb/>` et respecte `xml:space="preserve"` ;
- les suggestions de `custom-elements.xml` améliorent la saisie mais ne changent jamais la validité RELAX NG.

### 1.2. Ressources indépendantes et progressives

Un témoin peut être créé sans aucune ressource puis être enrichi progressivement. Les couches sont indépendantes :

1. témoin déclaré dans `project.xml` ;
2. images : aucune, locales ou IIIF ;
3. lien page ↔ transcription : `<facsimile>` + `<pb n edRef facs>` ;
4. ALTO : géométrie et texte des lignes physiques ;
5. synchronisation ligne à ligne : JSON avec lignes de référence et `base_keys`.

Ne jamais confondre **ALTO présent** et **synchronisation présente**. Un ALTO peut décrire 200 lignes sans qu'aucune de ces lignes ne soit encore reliée aux `<lb>` de la TEI.

### 1.3. Mode page et mode ligne

Le comportement d'affichage dépend de la ressource réellement exploitable :

- **mode page** : images présentes, avec ou sans ALTO, mais aucune synchronisation ligne utilisable ; afficher la page entière ;
- **mode ligne** : synchronisation ligne à ligne réellement exploitable ; il devient possible de centrer/cadrer une ligne ou un groupe de lignes.

Depuis 0.8.4, la simple présence d'un fichier JSON ne suffit plus. `resource_state.py` décide si la synchronisation est effective en analysant le JSON brut avant superposition d'un ALTO indépendant.

### 1.4. Compatibilité ascendante

Varians a été développé par incréments et accepte plusieurs formes historiques :

- ancien `edition.xml` à la racine ; nouveau `xml/edition.xml` ;
- anciennes images IIIF stockées dans les JSON d'alignement ; nouvelles sources déclarées dans `project.xml` ;
- ancien champ `keys816` lu comme repli ; les nouveaux producteurs doivent écrire `base_keys` ;
- absence historique de `<images>` = mode `auto`, afin de continuer à exploiter les données contenues dans les anciens caches.

Lors d'une évolution de format, préférer **lecture tolérante + écriture dans le format moderne** plutôt qu'une migration destructive à l'ouverture.

### 1.5. Séparer validité et ergonomie

RELAX NG reste l'autorité pour la validité. `custom-elements.xml` fournit seulement des aides de saisie et de formatage propres au projet.

Exemple : une liste `valuesMode="replace"` peut remplacer les valeurs proposées dans l'interface, mais ne rend pas les autres valeurs invalides si le RNG les autorise.

---

## 2. Dépendances, lancement et environnement

Dépendances Python : `requirements.txt` (PySide6, lxml, saxonche) ; pour construire la version prête à l'emploi, en plus, `packaging/requirements.txt` (PyInstaller, Pillow, certifi). Pour développer : `requirements-dev.txt` (pytest, pytest-qt, ruff) ; versions testées dans `constraints.txt`. Vérification du code : `python -m ruff check .`, règles minimales dans `ruff.toml` (voir `docs/DEVELOPPEMENT.md`), lancée par le workflow Tests (V0.9.4.7).

Sous Windows, les scripts fournis sont :

- `lancer_editeur.bat` : lancement de Varians ;
- `installer_pyside6.bat` : aide à l'installation de PySide6 ;
- `installer_lxml_optionnel.bat` : installation de lxml ;
- `generer_viewer_web.bat` : génération directe du viewer d'un projet (déposer son `project.xml` sur le fichier).

Point d'entrée principal :

```text
editeur_tei.py
```

Point d'entrée du viewer web :

```text
web_viewer/generator.py
```

Le logiciel vise Windows en priorité, mais le code utilise autant que possible `pathlib`, Qt et Python standard pour rester portable.

**macOS (V0.9.4.6).** La suite des tests passe sous macOS (workflow Tests : Ubuntu, Windows, macOS ; voir `docs/DEVELOPPEMENT.md`). Quatre particularités de macOS y sont traitées :

- Qt n'affiche pas le titre d'une boîte de message (`QMessageBox.setWindowTitle` n'y fait rien, et les fonctions toutes faites `question`, `warning`, `information`, `critical` le perdent aussi). `mac_message_boxes.install()`, appelé au démarrage par `editeur_tei.py`, fait sous macOS seulement du titre le message principal (en gras) et passe le texte en dessous (texte informatif), comme une alerte du Mac. Le titre est gardé dans une propriété de la boîte (`mac_message_boxes.title_of`), que lit aussi le script des boîtes des tests (`tests/gui/conftest.py`).
- Entrée dans la liste d'une `QListWidget` n'y émet pas `itemActivated` : `completion_ui.CompletionDialog.eventFilter` insère l'entrée sélectionnée sur Entrée dans la liste (Ctrl+E et Ctrl+Espace).
- Qt y apprend la fin d'un `QProcess` par le signal SIGCHLD. Saxon (Java), chargé dans Varians quand Varians valide lui-même des règles Schematron (processus de validation indisponible), remet ce signal à son état par défaut : la fin des QProcess n'est plus annoncée. Varians n'emploie donc pas QProcess : les processus séparés (validation, transformation, aperçu Saxon) sont lancés par `subprocess` et attendus par des fils, qui rendent leurs résultats dans le fil principal par des signaux Qt.
- Raccourcis (V0.9.4.8) : les touches de fonction demandent fn sur la plupart des Mac, et ⌘Espace, ⌘H, ⌥← sont pris par le système. Les actions prennent leurs séquences dans `shortcuts.sequences` (équivalent du Mac d'abord, touche de fonction ensuite), et les textes comme l'aide écrivent les raccourcis à la manière du Mac (`shortcuts.display`, appelé par `i18n.tr`). Un nouveau raccourci qui heurte macOS ou qui est une touche de fonction s'ajoute à `shortcuts.ACTIONS` ; voir `CODE_MAP.md`, « V0.9.4.8 — raccourcis du Mac ».

---

## 3. Arborescence d'un projet Varians

Projet récent typique :

```text
project.xml
xml/
  edition.xml
images/
  <witness>/...
alto/
  <witness>/...
alignments/
  <witness>.json
iiif/
  <witness>.manifest.json
rendering/
  custom-elements.xml
  tei.css
  [tei-to-html.xsl si XSLT locale]
i18n/
  fr.xml
  en.xml
  de.xml
  ja.xml
  cs.xml
  it.xml
  ru.xml
web_output/
  viewer.html
  images/...
[modeles/]
  [<modèle>.xml]
```

`modeles/` (facultatif, jamais créé par Varians) : les modèles de document du projet, proposés par « Nouveau document XML… » sous « Modèles du projet » et copiés tels quels (`document_templates.project_templates`).

`project.xml` contient la configuration du projet, pas les préférences personnelles d'interface. Les témoins affichés et les hauteurs de panneaux sont stockés dans `QSettings`, indexés par le chemin du projet.

---

## 4. Contrat de `project.xml`

Le parseur est `project_config.load_project()`.

Exemple simplifié :

```xml
<teiManuscriptProject version="1">
  <title>Mon édition</title>
  <edition file="xml/edition.xml"/>
  <interface translationsDir="i18n" language="fr" fallbackLanguage="en"/>
  <rendering xsltMode="builtin" css="rendering/tei.css"
             customElements="rendering/custom-elements.xml"/>
  <witnesses base="A1">
    <witness id="A1" role="base" label="Assisi, Sacro convento, 541">
      <images type="files">
        <image file="images/A1/0001.jpg" label="1r" surface="A1-p0001"/>
      </images>
      <alto type="files">
        <file file="alto/A1/0001.xml" label="1r"/>
      </alto>
    </witness>
  </witnesses>
</teiManuscriptProject>
```

Vues nommées de la Vue XSLT / CSS (V0.9.4.4) : `<view name="…" xslt="…" css="…" units="…"/>` sous `<edition>` (vues de l'édition, en plus de celle du projet, définie par `<rendering>`) ou sous un `<document>` de `<documents>`. `xslt` et `css` s'écrivent comme les chemins des scénarios (relatifs au projet, ou `${varians}/…`) ; `css` absent : la CSS du projet s'ajoute selon `projectCss` (absent : sauf si la feuille produit son propre `<style>` ; `always` ; `never`) ; `units` : noms d'éléments modifiables séparés par des blancs, comptés partout dans le document (`fragment_units.ChosenUnits`) ; sans `units`, la règle de l'édition. La vue choisie pour chaque document est une préférence locale (`projectView/<empreinte>/previewViews`), pas une donnée du projet. Voir `CODE_MAP.md`, « V0.9.4.4 — vues nommées ». Une feuille de vue en XSLT 2.0 ou 3.0 est confiée à Saxon, dans le processus d'aperçu `saxon_preview` (Varians relancé avec `--preview-worker`, comme `--relaxng-worker` et `--transform-worker`), jamais dans le fil de la fenêtre ; voir « V0.9.4.4 — vues en XSLT 2.0 et 3.0 ». La synchronisation avec les témoins associe le n-ième repère `tei-line://base/INDEX` de l'aperçu à la n-ième ligne du pivot : une feuille doit les écrire tous, une seule fois chacun, dans l'ordre du document (l'aperçu signale un écart). L'aperçu est un `QTextBrowser` (texte riche de Qt), pas un navigateur : un HTML 4 et une CSS 2 simplifiés, sans JavaScript. Ce qu'il comprend ou non, vérifié dans Qt 6.12, est décrit dans l'aide, « Ce que l'aperçu sait afficher » (`#view-html`) : mise en page par tableaux, largeurs par attribut HTML, ni flex ni grid, ni `padding` ni `border` sur un `<div>`, `display: none` sans effet, balises HTML 5 non reconnues comme blocs, image à adresse relative non trouvée (l'aperçu n'a ni `setSearchPaths` ni adresse de base). À revérifier si Qt change de version.

Numéro de format (V0.9.4.7) : `write_project_xml` écrit `<teiManuscriptProject version="1">`. Ce numéro ne change que si le format change vraiment : un élément ou un attribut renommé, déplacé, ou dont le sens change, de sorte qu'une ancienne version de Varians lirait mal un nouveau projet, ou que Varians lirait mal un ancien. Un élément ou un attribut facultatif ajouté, que les versions précédentes ignorent sans dommage, ne le change pas. Varians ne lit pas encore ce numéro (`load_project` accepte aussi l'ancienne racine `<project>`). Varians-Synchro, lui, fonde dessus sa compatibilité avec Varians, au lieu d'un numéro de version de Varians : il écrit `project.xml` en version 1, et sa CI, qui ouvre chaque semaine l'export avec la dernière release de Varians, vérifie que Varians écrit toujours ce numéro. Pour changer de format : monter le numéro, garder la lecture de l'ancien format, le dire dans l'historique des versions et prévenir Varians-Synchro. Même règle pour les synchronisations (chapitre 6). `tests/test_format_versions.py` vérifie que le numéro écrit ici est celui qu'écrit le code.

Écritures non latines (V0.9.4.8) : `<witness … pageOrder="rtl"/>` pour un livre qui se lit de droite à gauche (arabe, hébreu, japonais, chinois…) : dans une image en double page, la partie droite vient d'abord (`folios_for_witness(page_order)`, panneau, liste des folios, viewer web) ; écrit seulement pour `rtl`, toute autre valeur vaut `ltr`. `<webViewer … writingMode="vertical"/>` met le texte de lecture du viewer web en colonnes (`vertical-rl`) ; l'aperçu reste horizontal. Deux attributs facultatifs que les versions précédentes ignorent : le numéro de format reste 1. Voir `CODE_MAP.md`, « V0.9.4.8 — écritures non latines ».

### Sources d'images

`<images type="...">` accepte :

- `none` : aucune image, explicitement ;
- `files` : images locales ;
- `iiif` : Manifest IIIF ;
- `auto` : compatibilité historique, chercher éventuellement dans le JSON de synchronisation.

Chaque image locale peut porter :

- `file` : chemin ;
- `label` : folio/page utilisé notamment dans `surface/@n` et `pb/@n` ;
- `surface` : `xml:id` stable de la surface TEI ;
- largeur/hauteur facultatives.

### ALTO

`<alto type="files">` déclare une série de fichiers ALTO indépendants de la synchronisation. L'absence de `<alto>` ou `type="auto"` permet d'utiliser les anciennes lignes présentes dans le JSON d'alignement.

### Synchronisation

Le chemin du JSON reste porté par l'attribut historique `witness/@alignment`. Il est facultatif. Un fichier existant peut néanmoins être vide ou provisoire : utiliser `resource_state.py` avant d'activer le mode ligne.

---

## 5. Modèle TEI utilisé par Varians

### 5.1. Liste des témoins

Les nouveaux projets créés depuis zéro produisent un `listWit` structuré :

```xml
<sourceDesc>
  <listWit>
    <witness xml:id="A1">Assisi, Sacro convento, 541</witness>
  </listWit>
</sourceDesc>
```

Ne pas synchroniser aveuglément ce bloc avec `project.xml` après coup : l'utilisateur peut enrichir les descriptions TEI.

### 5.2. Pages et fac-similé

Le lien page ↔ image est TEI natif :

```xml
<facsimile>
  <surface xml:id="A1-p0001" n="1r">
    <graphic url="../images/A1/0001.jpg"/>
  </surface>
</facsimile>
```

Et dans le texte :

```xml
<pb n="1r" edRef="#A1" facs="#A1-p0001"/>
```

Le `xml:id` de `surface` doit rester stable. Le libellé `@n` peut changer sans casser `@facs`.

Le module `tei_facsimile.py` contient les fonctions de création/fusion et les garde-fous.

### 5.3. Linéation

Les lignes éditoriales de référence sont typiquement :

```xml
<lb edRef="#A1"/>
```

Elles deviennent les ancres canoniques de la synchronisation ligne à ligne. L'ALTO n'est pas, à lui seul, la preuve qu'un `<lb>` donné correspond à une ligne physique donnée.

---

## 6. Contrat JSON de synchronisation

Format de métadonnées moderne :

```json
{
  "meta": {
    "format": "tei-manuscript-alignment",
    "format_version": 1,
    "witness": "B1",
    "role": "secondary"
  },
  "pages": []
}
```

Une ligne secondaire peut contenir :

```json
{
  "id": "B1-p0001-l0023",
  "line": 23,
  "text": "...",
  "bbox": [100, 200, 800, 80],
  "base_keys": [
    "A1-p0001::line17",
    "A1-p0001::line18"
  ],
  "score": 0.91
}
```

Règles :

- `base_keys` peut être vide, contenir une ou plusieurs clés ;
- `keys816` est accepté en lecture uniquement pour compatibilité ;
- `meta.format_version` ne change que si le format change, selon la même règle que le numéro de format de `project.xml` (chapitre 4) ; Varians-Synchro écrit la version 1 ;
- les nouveaux outils doivent écrire `base_keys` ;
- une synchronisation peut représenter 1↔1, 1↔n, n↔1 ou absence ;
- l'alignement est une correspondance textuelle/spatiale, **pas** un relevé de variantes critiques.

Voir `ALIGNMENT_FORMAT.md` et `SYNCHRONIZATION.md`.

---

## 7. Cartographie des modules Python

### `editeur_tei.py`

Fichier principal Qt. Il contient encore beaucoup de logique d'interface historique. Il orchestre :

- fenêtre principale et écran d'accueil ;
- barre d'outils/menus ;
- éditeur XML avec numéros de ligne et coloration ;
- aperçu XSLT/CSS et éditeur de fragment ;
- panneaux manuscrits ;
- recherche XML et XPath ;
- validation RNG ;
- complétion ;
- gestion des paires de balises ;
- dialogue d'aide et À propos ;
- préférences de témoins visibles.

**Conseil de maintenance :** éviter d'y ajouter de nouveaux algorithmes lourds. Les extraire dans des modules sans Qt lorsque possible, puis ne garder ici que l'orchestration et les adaptations à `QTextCursor`/widgets.

### `project_config.py`

Lecture immuable du `project.xml` vers des dataclasses (`ProjectConfig`, `WitnessConfig`, etc.). C'est la source de vérité en lecture pour la configuration du projet.

### `project_management.py`

Création et sérialisation des projets :

- génération de TEI minimale ;
- écriture de `project.xml` ;
- copie de ressources ;
- préparation des images, ALTO et alignements ;
- création d'un projet portable.

### `project_dialogs.py` et la fiche des témoins

Dialogues Qt de création/modification de projet (`project_dialogs.py` : « Nouveau projet », « Paramètres du projet », préparation du pivot) et de témoins : table des témoins (`witness_table.py`), fiche d'un témoin (`witness_edit_dialog.py`, où l'ordre des images/ALTO est éditable), choix des pages IIIF (`iiif_canvas_picker.py`), ligne de chemin `PathRow` (`project_widgets.py`). Un seul module jusqu'à la V0.9.4.7.

### `image_sources.py`

Abstraction de la source image d'une page. Il faut passer par ce module plutôt que supposer qu'une page possède toujours IIIF ou toujours un fichier local.

Responsabilités :

- normaliser une source en `PageImageSource` ;
- produire les requêtes/cibles d'affichage ;
- superposer la politique d'images du témoin à un cache existant ;
- construire les pages autonomes lorsqu'il n'y a pas de synchronisation.

### `iiif_manifest.py`

Lecture IIIF Presentation API 2 et 3. Le Manifest est importé puis mis en cache dans le projet. L'ouverture ultérieure ne doit pas dépendre d'un nouveau téléchargement des métadonnées.

### `alto_import.py`

Parse ALTO, construit un cache normalisé, associe les ALTO aux pages et superpose les lignes à des pages existantes. L'import ALTO ne doit jamais supprimer la couche image ou inventer une synchronisation.

### `resource_state.py`

Petit module critique introduit en 0.8.4. Il distingue :

- ressource de synchronisation présente ;
- synchronisation effectivement exploitable.

Toujours examiner le JSON **brut** avant d'ajouter des lignes provenant d'un ALTO indépendant.

### `tei_facsimile.py`

Gestion TEI native des pages :

- identifiants de surface ;
- génération/fusion incrémentale du `<facsimile>` ;
- insertion prudente de `<pb>` ;
- détection de la page active à une position du curseur.

C'est un module à traiter avec une prudence éditoriale élevée.

### `relaxng_validation.py`

Validation complète RELAX NG via lxml, avec cache de schéma compilé et invalidation quand le schéma principal ou ses dépendances changent.

**Schémas sur lesquels libxml2 tournait sans fin (V0.9.4.4).** Les déclinaisons TEI P5 4.12.0 `tei_ms`, `tei_corpus`, `tei_speech` et `tei_enrich` (modèles « Manuscript description », « Corpus », « Speech », « ENRICH ») faisaient tourner libxml2 sans fin, à mémoire et profondeur de pile constantes (constaté en 2.14.6, celle de lxml 6.1.3, et en 2.9.14, `xmllint` du système) ; `tei_all` n'est pas touché. Cause, trouvée en suivant dans le processus bloqué la liste parcourue (gdb, structures de `relaxng.c`) : `xmlRelaxNGSimplify` traite l'élément `state` (ou `trait`), dont le contenu est un `<group>` à un seul enfant contenant `oneOrMore(ref state)` ; il retombe par cette référence sur `state` pendant qu'il le traite, et la passe imbriquée déroule le groupe et déplace les références d'attributs (`att.global.attributes`…) vers la liste `attrs` ; la première passe reprend avec des pointeurs périmés et les déplace de nouveau : la liste devient circulaire et `xmlRelaxNGSimplify` la parcourt sans fin. Dans `tei_all`, le module *certainty* ajoute `zeroOrMore(precision)` en tête de ce groupe, qui a alors deux enfants et n'est pas déroulé. Correctif : `single_patterns_unwrapped` déroule d'avance, dans l'arbre lu (le fichier n'est pas modifié), chaque `<group>`, `<interleave>` ou `<choice>` à un seul motif enfant — même langage, et libxml2 n'a plus rien à dérouler. Le plus petit schéma qui reproduit la boucle est dans `tests/test_relaxng_libxml2_loop.py`. Vérifié : mêmes verdicts et mêmes erreurs avec `tei_all` (seuls des messages venus d'alternatives abandonnées changent de libellé), les 21 modèles TEI validés contre leur schéma. Fausses pistes écartées : désactiver les automates (contenu rendu « non compilable ») fait rendre de fausses erreurs à l'algorithme général de libxml2 ; réécrire `oneOrMore(X)`, développer les classes ou réordonner `<start>` ne débloque rien. Le filet de `validation_worker` reste pour un schéma inconnu : compilation abandonnée au bout de `COMPILE_LIMIT_SEC` (60 s), « RNG : validation abandonnée ».

### `schema_resolution.py`

Détecte les instructions `<?xml-model?>`, résout les schémas locaux/distants, met en cache les RNG distants et leurs dépendances.

Depuis la V0.9.2.3, elle donne aussi les sources des règles Schematron (`schematron_sources` : le RNG employé, puis les déclarations Schematron, sans doublon ; V0.9.2.4 : des `SchematronSource(path, phase)`, la phase venant de l'attribut `phase` d'une déclaration) ; le module `schematron.py` les applique (SchXslt2 et Saxon). Voir `RELAXNG_VALIDATION.md`.

### `rng_completion.py`

Moteur de complétion RELAX NG positionnelle. Il connaît les constructions `group`, `choice`, `optional`, répétitions, `interleave`, références et valeurs finies. Il contient aussi un cache de contexte XML incrémental.

Ne pas remplacer ce moteur par une simple liste de descendants du parent : cela ferait régresser la complétion contextuelle.

### `custom_completion.py`

Lecture de `custom-elements.xml` et fusion avec les suggestions RNG. Gère les valeurs dynamiques, notamment la source `witnesses` pour `@wit`.

### `xml_tag_pairs.py`

Moteur lexical de paires XML utilisable même pendant une phase momentanément non bien formée. Ignore commentaires, CDATA, instructions et déclarations. Sert à :

- surligner la fermeture correspondante ;
- supprimer une enveloppe ;
- renommer ouverture/fermeture de façon couplée ;
- déterminer l'étendue complète d'un résultat XPath.

### `tei_formatter.py`

Formateur TEI conservateur. Il ne cherche pas à produire un joli XML à tout prix : il ne modifie que les espaces structurels considérés sûrs.

Protections prioritaires :

- `xml:space="preserve"` ;
- aucun blanc nouveau autour de `<lb/>` ;
- contenu mixte ;
- incertitude = ne rien modifier.

`custom-elements.xml` peut déclarer `formatting="inline|block|preserve"`, mais une déclaration `block` ne doit jamais contourner les protections absolues.

### `xpath_search.py`

XPath 1.0 avec lxml. Renvoie des `XPathMatch` qui comportent désormais début **et fin** de l'élément source afin qu'un clic sélectionne l'élément complet. Gère un repli automatique pour les expressions simples dans le namespace TEI.

### `selection_quote.py` et `selection_sync.py`

Report d'une sélection entre la source, l'aperçu XSLT / CSS et l'éditeur de fragment (V0.9.4.5), sans Qt. Une sélection est décrite par sa citation exacte et son contexte (`quote` : `exact`, `prefix`, `suffix`, comme le TextQuoteSelector des annotations du web), dans un texte visible réduit à ses caractères sans blancs : `xml_compact` pour un XML (toutes les balises retirées, entités décodées, commentaires, instructions de traitement et DOCTYPE écartés, CDATA gardé ; chaque caractère garde sa place dans le XML), `plain_compact` pour l'aperçu (sans crayons ✎ ni WORD JOINER). `resolve` choisit, parmi les occurrences, celle dont l'entourage ressemble le plus au contexte : trigrammes pondérés par leur proximité de la sélection, accord exact au plus près en appoint ; l'élément modifiable (portée), le repère de ligne ou la place relative ne font que départager. On ne compte plus les occurrences : une feuille qui déplace une note, rend un `<choice>` ou ajoute un appel de note fausserait le décompte. Le texte visible de la source est gardé tant que le texte de l'éditeur ne change pas (`MainWindow._source_compact`), celui de l'aperçu jusqu'au rendu suivant (`ClickablePreview._compact`). Une sélection introuvable est signalée (`selection.not_found.source`, `selection.not_found.preview`). Allers-retours sans changement : source → aperçu → source (`_preview_round_trip`) et aperçu → source → aperçu (`_source_round_trip`, `ClickablePreview.restore_selection`) rendent la sélection de départ, utile quand une feuille affiche plusieurs fois le même texte de la source (index, résumé). Les éléments modifiables de la source sont relevés une fois par texte (`MainWindow._source_unit_spans`). `selection_sync.containing_span_index` dit seulement quel élément modifiable contient une position.

### `save_io.py`

Écriture atomique avec `.bak`. À réutiliser pour toute ressource éditoriale dont une réécriture partielle pourrait être dommageable.

### `error_log.py` et `error_log_ui.py`

Journal des erreurs (V0.9.4.6). `error_log` (sans Qt) : fichier `varians.log` dans `log_dir()` (`VARIANS_LOG_DIR`, sinon `%LOCALAPPDATA%\Varians\logs` sous Windows, `~/Library/Logs/Varians` sous macOS, `$XDG_STATE_HOME` ou `~/.local/state` `/varians/logs` ailleurs), au plus `MAX_BYTES` (1 Mo) plus `BACKUPS` (2) fichiers plus anciens (`RotatingFileHandler`). `install(en-tête)` l'ouvre une fois et y note les exceptions non rattrapées : `sys.excepthook` (PySide6 l'appelle aussi pour une exception dans un slot) et `threading.excepthook`, puis le crochet précédent ; un journal qui ne peut pas être écrit ne change rien (`install` rend None). Seul le processus de la fenêtre y écrit : les processus séparés ont leur sortie d'erreur, dont leur client note la fin quand ils échouent. `error_log_ui.install_for_application` (appelé par `editeur_tei.main`) l'ouvre avec les versions de Varians, PySide6 et Qt, et ajoute un auditeur (`add_listener`) qui écrit `error_log.unexpected` dans la barre d'état ; `open_log_folder` est l'entrée Aide → Journal des erreurs (fenêtre d'un projet et fenêtre d'accueil). Y écrivent aussi, par `error_log.logger(nom)` (`varians.<nom>`) : `app_context.error_message` (`interface`, erreur montrée, avec sa pile si elle a été levée), `validation_worker` (`validation` : repli dans Varians avec la fin de la sortie d'erreur du processus, compilation abandonnée), `transform_runner` (`transformation` : `worker_failed`), `saxon_preview` (`preview` : processus en échec ou hors délai), `save_io` (`files` : fichier temporaire non effacé) et `editeur_tei` (`window` : places du curseur non gardées). Le journal contient des noms de fichiers et des messages d'erreur, jamais le texte des documents. **Règle** : un nouveau `except Exception` qui avale une erreur inattendue la note (`logger(...).warning(..., exc_info=True)`) ; seules les erreurs attendues et sans conséquence restent muettes.

### `i18n.py`

Charge les catalogues XML `i18n/*.xml`. Les fichiers du projet surchargent les fichiers installés clé par clé. Un nouveau projet a un dossier `i18n/` vide (V0.9.4.8) ; une copie complète laissée par une version antérieure, qui masque des corrections, est proposée à la mise de côté à l'ouverture (`project_translations`, `project_translations_ui`, voir `I18N_FORMAT.md`). Une clé manquante retombe sur la langue de secours, puis sur la clé elle-même.

Les variables utilisent `str.format`. Lors de l'ajout d'une clé traduite, conserver exactement les mêmes placeholders (`{count}`, `{path}`, etc.) dans tous les catalogues.

### `web_viewer/generator.py`

Générateur moderne, piloté par `project.xml`. Il :

- charge la TEI et les ressources ;
- décide mode page/mode ligne ;
- normalise les sources image ;
- emballe les images locales dans `web_output/images/` ;
- sérialise les traductions ;
- produit un HTML autonome.

### `web_viewer/legacy_v11_core.py`

Extracteurs TEI de l'export web : `extract_corrected_pages` (lignes du pivot pour les fac-similés) et `extract_reading_document` (texte de lecture en blocs : divisions, titres, paragraphes, vers, entrées de liste, cellules, légendes, notes ; V0.9.3.0). Le code propre au prototype de Troyes en a été retiré en V0.9.3.0.

**À ne pas faire :** compter les positions du texte de lecture ailleurs qu'à partir de `RENDERED_BLOCKS` : le rendu (`renderDocument`), la recherche, la synchronisation et `segment_views` doivent rester d'accord (`test_v0916_sync_model.py`).

---

## 8. Chaîne de chargement des ressources d'un témoin

Dans le desktop comme dans le viewer web, raisonner dans cet ordre :

1. charger le JSON de synchronisation brut s'il existe ;
2. déterminer l'état de synchronisation effective à partir du JSON brut ;
3. superposer l'ALTO indépendant ;
4. superposer/appliquer la source image ;
5. choisir mode page ou ligne à partir de l'état calculé en 2.

L'étape 2 avant l'étape 3 est essentielle. Sinon les lignes d'un ALTO indépendant pourraient être prises à tort pour une synchronisation.

---

## 9. Viewer desktop : règles d'affichage

### Aucun témoin avec image

Masquer entièrement la zone manuscrits pour libérer l'espace à l'éditeur.

### Plusieurs témoins

Les panneaux sont dans un `QSplitter` vertical. La liste des témoins visibles et les proportions sont des préférences locales par projet.

Un témoin coché mais sans image affichable ne doit pas produire un panneau vide.

### Mode page

Afficher la page complète. Un ALTO peut fournir des cadres facultatifs, mais aucune ligne ne doit être privilégiée sans synchronisation.

La page active est déterminée par le dernier `<pb>` pertinent avant le curseur, en tenant compte de `@edRef` et de `@facs`.

### Mode ligne

Seulement si `resource_state` confirme une synchronisation effective.

---

## 10. Viewer web : parité avec le desktop

Le viewer web doit refléter les mêmes concepts :

- projet sans images : aucune colonne vide ;
- mode page : boutons `← page` et `page →` ;
- mode ligne : boutons `← ligne` et `ligne →` ;
- clic dans le texte : calcul de la page courante indépendamment pour chaque témoin à partir des `<pb edRef>` précédents ;
- images locales copiées dans le paquet d'export ;
- traductions exportées dans le dataset JSON.

Lors de toute correction du desktop portant sur la distinction page/ligne, vérifier explicitement si le viewer web a besoin du même correctif.

---

## 11. Édition XML assistée : invariants

### Paires de balises

- la position immédiatement après `>` n'est pas « dans » la balise ;
- la position immédiatement avant `<` n'est pas « dans » la balise suivante ;
- les balises autofermantes n'ont pas de paire ;
- les éléments imbriqués de même nom doivent être appariés correctement ;
- en cas de structure croisée/ambiguë, ne pas inventer une paire.

### « Marquer la page »

- autorisé dans le texte ou entre deux balises ;
- interdit à l'intérieur de **toute** balise, y compris `<pb>` ;
- ne sert jamais à réaffecter silencieusement un `<pb>` existant ;
- le `<pb>` créé doit contenir `@n`, `@edRef` et `@facs`.

### XPath

Un clic sur un résultat élémentaire doit sélectionner tout l'élément dans le source, ouverture et fermeture comprises. Pour un élément autofermant, sélectionner toute la balise.

### Formateur

Ne jamais introduire de blancs textuels nouveaux autour de `<lb/>`, même sans `break="no"`.

---

## 12. Internationalisation

Depuis 0.8.4.2, l'interface fournie comporte :

- français (`fr`) ;
- anglais (`en`) ;
- allemand (`de`) ;
- japonais (`ja`) ;
- tchèque (`cs`) ;
- italien (`it`) ;
- russe (`ru`).

Format :

```xml
<translations lang="de" label="Deutsch">
  <string key="menu.file">Datei</string>
</translations>
```

Le label est volontairement écrit dans la langue concernée afin que le sélecteur de langue reste compréhensible quelle que soit la langue active.

### Ajout d'une clé

1. ajouter la clé au catalogue anglais et français ;
2. ajouter la même clé aux autres catalogues ;
3. conserver les placeholders exactement ;
4. ajouter/adapter le test de parité des catalogues ;
5. si le libellé est visible dans une fenêtre déjà ouverte, vérifier `retranslate_ui()` (`tests/gui/test_gui_language_switch.py` cherche, après un changement de langue, tout texte resté dans l'ancienne).

### Nombres : formes plurielles (0.9.3.4)

Un nombre qui compte des choses prend la forme de chaque langue, en syntaxe ICU : `{count, plural, one {# ligne} other {# lignes}}`. `#` est le nombre, `=0 {…}` une valeur exacte ; une catégorie absente retombe sur `other`. Catégories (CLDR, nombres entiers) : `fr` one pour 0 et 1 ; `en`, `de`, `it` one pour 1 ; `cs` one, few (2–4), other ; `ru` one (1, 21, 101…), few (2–4, 22…), many (0, 5–20, 11–14…) ; `ja` other seul. L'éditeur (`i18n.plural_category`, `expand_plurals`, `format_message`) et le viewer (`web_viewer/plurals.js`, appelé par `t()`) suivent les mêmes règles ; `tr` emploie la langue où le texte a été trouvé (celle de secours comprise). Jamais « (s) », « /i », « (en) » : `tests/test_i18n_plurals.py` les refuse, comme un nom compté hors pluriel (« {count} lignes »). Les feuilles livrées (`f:libelle`) ne remplacent que `{nom}` : leurs textes n'ont pas de pluriel. Les intitulés « Замен : {count} » n'en ont pas besoin.

### Messages d'un module sans interface (0.9.3.4)

Un module sans Qt (`tei_facsimile`, `tei_pivot_scaffold`, `iiif_page_selection`…) rend un `i18n.Message(clé, **valeurs)` : il vaut le texte français du catalogue (journaux, tests) et garde sa clé et ses valeurs ; l'interface l'affiche par `message_text(message, _t)`. Une erreur porte son message (`tei_pivot_scaffold.ScaffoldError.message`). Les paramètres de `tr`, `format_message` et `Message` sont positionnels : une variable peut s'appeler `text`, `language` ou `key`.

Les textes TEI/XML, noms de standards (TEI, ALTO, IIIF, XPath, RELAX NG, Schematron, XSLT, CSS) ne doivent pas être « traduits » en termes locaux inventés.

---

## 13. Préférences utilisateur vs données projet

À stocker dans `project.xml` :

- ressources scientifiques et chemins du projet ;
- langue de projet/interface choisie ;
- témoins, rôles, sources image, ALTO, synchronisation ;
- politiques XSLT/RNG.

À stocker dans `QSettings` :

- témoins actuellement visibles ;
- proportions du splitter ;
- maximisation temporaire ;
- retour visuel à la ligne ;
- préférences purement ergonomiques.

Ne pas introduire dans `project.xml` des états de fenêtre propres à une machine ou à un utilisateur.

---

## 14. Validation, schémas et complétion

Trois politiques de schéma :

- `auto` : suivre `<?xml-model?>` ;
- `file` : schéma RNG explicite du projet ;
- `none` : validation RNG désactivée.

La vérification de bien-formé est automatique et asynchrone. F8 lance la validation complète RELAX NG et reste l'autorité.

Le cache de schéma compilé doit être invalidé si le RNG principal **ou une dépendance `include`/`externalRef`** change.

Schematron (V0.9.2.3) : les règles du RNG employé et des déclarations Schematron sont appliquées dans le même passage que le RNG ; une erreur Schematron compte comme une erreur RNG, un avertissement non. Une règle incorrecte (V0.9.2.4 : `ValidationIssue` du domaine `SCHEMATRON_RULES`) a sa ligne dans le panneau sans rendre le document invalide. Un fichier `.sch` affiché est vérifié à la place (`schematron_check_ui`, opération `check_schematron`). Voir `RELAXNG_VALIDATION.md`.

---

## 15. Performances

Les fichiers TEI peuvent être volumineux. Plusieurs optimisations historiques doivent être préservées :

- analyse de bien-formé hors du thread UI après debounce ;
- mise à jour incrémentale des positions `<lb>` quand une modification ne touche pas la structure des balises ;
- cache de contexte pour la complétion ;
- cache des RNG compilés ;
- réutilisation de résultats d'analyse de la même révision ;
- ne pas parser tout le document à chaque déplacement de curseur pour les paires de balises.

Avant d'ajouter un parse complet dans un slot `cursorPositionChanged` ou `contentsChange`, chercher une solution locale/incrémentale.

---

## 16. Écritures et sauvegardes

Pour le TEI et les ressources sensibles, préférer :

1. écrire dans un fichier temporaire dans le même dossier ;
2. conserver/faire tourner un `.bak` lorsque prévu ;
3. remplacer atomiquement la cible.

Ne jamais faire une longue transformation destructive directement dans le fichier source.

`save_io.atomic_write_text_with_backup()` est l'utilitaire standard pour le texte.

---

## 17. Tests

Les tests se trouvent dans `tests/` et sont volontairement nombreux sans dépendre systématiquement de Qt. La philosophie est de tester les algorithmes séparément de l'interface graphique.

Commande :

```bash
python -m pytest -q
```

À chaque version :

- tous les tests existants doivent passer ;
- compiler tous les `.py` avec `py_compile` ;
- vérifier la parité des catalogues i18n et des placeholders ;
- vérifier le viewer de démonstration ;
- si du JavaScript a changé, lancer `node --check` lorsque Node est disponible ;
- tester l'archive avec `unzip -t`.

PySide6 peut être absent de l'environnement CI/de construction. Dans ce cas, ajouter des tests statiques ou des fonctions sans Qt, puis indiquer clairement que le ressenti graphique doit être validé sous Windows.

### Matrice de ressources minimale

Conserver des tests couvrant au moins :

| Images | ALTO | facsimile/pb | JSON sync | Attendu |
|---|---|---|---|---|
| non | non | non | non | TEI seule |
| locales | non | oui | non | mode page |
| IIIF | non | oui | non | mode page |
| oui | oui | oui | non | page entière + ALTO facultatif |
| oui | oui | oui | JSON vide | mode page |
| oui | oui | oui | sync réelle | mode ligne |
| base sync | secondaire sans `base_keys` | oui | JSON secondaire | secondaire en mode page |

---

## 18. Procédure recommandée pour une modification

1. reproduire le problème avec le plus petit jeu de données possible ;
2. décider si la règle appartient au modèle (module sans Qt) ou seulement à l'UI ;
3. écrire d'abord le test du cas qui échoue ;
4. corriger sans casser les formats historiques ;
5. vérifier desktop **et** viewer web si la notion affectée est partagée ;
6. mettre à jour la documentation spécialisée ;
7. exécuter la suite complète.

Pour un changement de format projet ou JSON : documenter explicitement la lecture ancienne et l'écriture nouvelle.

---

## 19. Zones à risque / dette technique

### Modules volumineux

Un gros module se découpe par extraction testée, jamais par réécriture : le code est déplacé tel quel ; les méthodes d'une grande classe Qt passent dans des classes « mixin » dont elle hérite (un module par responsabilité) ; les tests de l'interface (`tests/gui/`) passent avant et après chaque étape, et un test de structure vérifie où vit chaque partie. Une méthode déplacée cherche ses noms dans son nouveau module : un test qui remplace un nom d'un module (`monkeypatch.setattr(module, "nom", …)`) doit viser le module où ce nom est employé. Un slot Qt (`@Slot`) qui reçoit un signal émis dans un autre fil reste défini dans la classe Qt elle-même, jamais dans un mixin : PySide ne lie la connexion à l'objet (et ne l'oublie à sa destruction) que pour un slot de sa propre classe ; défini dans un mixin, un résultat arrivé pendant la destruction de la fenêtre lui est livré après, sur des widgets détruits (vu en V0.9.4.7 avec `_async_xml_health_finished`, `tests/gui/test_gui_xml_health_teardown.py`).

- `editeur_tei.py` : découpé en V0.8.6.0 (7 900 → environ 1 900 lignes), mixins de `MainWindow` dans `main_menus`, `validation_panel`, `document_tabs`, `witness_workspace`… (carte : `docs/DEVELOPPEMENT.md`).
- `formatted_view.py` : découpé en V0.9.4.7 (2 489 → 1 040 lignes) : `preview_css` (sans Qt), `preview_browser`, `formatted_views`, `fragment_editor`, `preview_find`, `element_wrap` (`tests/test_formatted_view_modules.py`). La transformation XSLT et la chaîne de l'aperçu restent dans `formatted_view` : les tests y remplacent `transform_with_xslt`.
- `project_dialogs.py` : découpé en V0.9.4.7 (1 558 → 413 lignes) : `witness_table`, `witness_edit_dialog`, `iiif_canvas_picker`, `project_widgets` (`tests/test_project_dialogs_modules.py`) ; les dépendances vont dans un seul sens.
- `witness_rename.py` : découpé en V0.9.4.7 (1 525 lignes en deux modules sans Qt) : `witness_rename_plan` (le plan et la lecture du journal, 1 100 lignes environ ; il n'importe pas l'application), `witness_rename` (application, journal, reprise, réglages, 450 lignes environ) (`tests/test_witness_rename_modules.py`). Les tests qui simulent une panne remplacent toujours `witness_rename._rename` et `_verify`, restés avec l'application.
- `MainWindow` : de nouveau découpée en V0.9.4.7 (`editeur_tei.py` : 1 916 → 1 036 lignes), en commençant par ce qui changeait le plus : `source_selection` (passage de la source à l'aperçu et retour), `pivot_line_index` (repères de ligne du pivot, état de structure), `xml_health` (contrôle de bonne formation ; le slot `_async_xml_health_finished`, qui en reçoit le résultat, reste dans `MainWindow`), `find_commands` (Ctrl+F, F3), `window_setup` (étapes du constructeur : chaque méthode est un bloc de l'ancien `__init__` recopié tel quel, appelé à la même place ; un test vérifie l'ordre des appels) (`tests/test_main_window_modules.py`). Les nouveaux mixins passent en tête des bases de `MainWindow`, et aucun autre mixin ne définit leurs méthodes : l'ordre des bases ne change rien. Restent dans `MainWindow` : chargement du projet, langue, état initial, minuteries, ouverture de l'édition, fermeture, mise en forme du XML (`format_xml_source`), éditeur de custom-elements.xml.

**Quand découper.** Un module se découpe parce qu'il change souvent, non parce qu'il est long. Le découpage n'apporte rien à l'utilisateur : il rend plus faciles à lire et à relire les modifications à venir, et il a un coût (plus de fichiers, carte des modules à tenir, historique de `git blame` moins direct, risque de régression). Mesure : `git log --format=%h -- <fichier> | wc -l`, en écartant les commits qui ne font qu'ajouter un module à `_LOCAL_MODULE_NAMES` ou changer le numéro de version d'`editeur_tei.py`. Au 14 novembre 2026, sur l'historique du dépôt (depuis le 15 octobre 2026) : `editeur_tei.py` 154 commits, dont 66 de cette sorte ; `formatted_view.py` 43 ; `legacy_v11_core.py` 24 ; `rng_completion.py` 6 ; `witness_rename_plan.py` 1. Un gros module peu modifié reste tel quel ; au besoin, il est découpé juste avant une modification qui le touche, dans un commit à part.

- Laissés tels quels, faute de modifications : `rng_completion.py` (1 308 lignes) ; `_Planner` de `witness_rename_plan` (630 lignes), qui pourrait être réparti par cible (project.xml, documents XML, JSON, fichiers).
- `web_viewer/legacy_v11_core.extract_reading_document`, une fonction de 913 lignes : à ne découper qu'avant une modification qui la touche, et après des tests de caractérisation du viewer web.

### `legacy_v11_core.py`

Ne contient plus, depuis la V0.9.3.0, que les extracteurs de l'export web et leurs règles communes ; le nom est historique.

### Schematron

Appliqué depuis la V0.9.2.3 (`schematron.py`, SchXslt2 livré dans `resources/schxslt2/`, Saxon). L'interface distingue bien-formé, validité RNG et règles Schematron (colonne Origine, étiquette Schematron de la barre d'état). Depuis la V0.9.2.4 : phase choisie par l'attribut `phase` d'une déclaration ; fichiers `.sch` ajoutés, créés, vérifiés (F8) et complétés dans Varians (`schematron_check`, `schematron_check_ui`, `schematron_completion`, schéma ISO livré dans `resources/schemas/schematron/`). Depuis la V0.9.2.5 : texte non enregistré d'un fichier de règles ouvert appliqué au document ; boîte « Règles Schematron du document… » (`schematron_rules_dialog`, `xml_model_edit`) pour la phase et les déclarations ; nouveautés 2020/2025 dans le schéma livré ; règles d'un XSD et de ses `xs:include`/`xs:import`. Depuis la V0.9.2.6 : fichiers inclus (`sch:include`, `sch:extends/@href`, inclusions RELAX NG et XSD) lus dans leur texte non enregistré, pour la validation comme pour la vérification d'un `.sch` (`schematron.rules_files`, copies temporaires). Restent hors champ : Schematron 1.5, validation par un XSD, corrections rapides (SQF).

### Transformations

Scénarios XSLT depuis la V0.9.2.0 (`xslt_scenarios`, `xslt_engines`, processus `transform_worker`, client `transform_runner` — processus attendu par un fil depuis la V0.9.4.6, sans QProcess —, interface `transform_ui`), TEI Stylesheets depuis la V0.9.2.2 (`tei_stylesheets`) ; squelettes de document TEI depuis la V0.9.4.4 (`tei_templates`, `tei_templates_ui` : même mécanisme de mise à jour, mais seuls les squelettes sont lus dans l'archive de TEI P5, par requêtes partielles « Range »). Depuis la V0.9.2.7 : formats en plusieurs fichiers (`xslt_packages` : pages HTML, DOCX, ODT, EPUB, archive faite par Varians), pré-passage TEI → TEI (`TransformScenario.prepare`), paramètres sans type pour Saxon, `${pivot}`, sous-groupe « TEI Stylesheets », scénario « Édition critique (HTML) » (`rendering/edition-critique.xsl`, règles communes avec le pré-passage DOCX/ODT dans `rendering/apparat-commun.xsl`). Restent hors champ : PDF, images des pages HTML, notes de l'éditeur appelées par des lettres dans Word et LibreOffice (chiffres romains, i, ii…, comme ces logiciels numérotent les notes de fin), textes de l'édition critique dans d'autres langues que le français. Depuis la V0.9.4.6, une version téléchargée des TEI Stylesheets est comparée, avant installation, à l'empreinte SHA-256 que GitHub publie pour son archive (`tei_stylesheets.check_digest`) : différente, elle est refusée ; sans empreinte publiée ou sans réponse de GitHub, elle est installée et le journal des erreurs le note. Les squelettes TEI, lus par morceaux dans l'archive de TEI P5, n'ont que le contrôle CRC-32 de chaque fichier lu.

### Recherche et remplacement

Depuis la V0.9.2.8 : menus « Éditer » et « Rechercher » (`main_menus`), moteur sans Qt `text_search` (casse, expressions régulières de Python, remplacements, positions UTF-16), remplacement dans l'éditeur sous la garde des paires de balises (`code_editor`), barre de remplacement du XML (`replace_bar`) et ligne « Remplacer par » du fragment (`formatted_view`), recherche dans l'aide (`help_search`, `help_dialogs.SoftwareHelpDialog`), panneau « Tout lister » des occurrences en contexte (`text_search.kwic`, `search_results`), flèche ▾ de la rangée d'onglets (`document_tabs`). Depuis la V0.9.2.8.1 : bouton au livre des viewers (`manuscript_panel.lead_btn` ; enfoncé, les flèches mènent l'édition ; par défaut, le pivot seul ; réglage local par projet), recherche des `<app>` sans `<lem>` (`apparatus_xpath`), choix explicite dans la liste de Ctrl+E (`completion_ui`). Depuis la V0.9.2.8.2 : sigle d'un témoin distinct de son identifiant XML (`witness_ids`, attribut `siglum` de `project.xml`, `<idno type="siglum">`, affichage par `witness_siglum`), crayon ✎ qui garde la sélection et F2 dans la vue XSLT / CSS (`formatted_view`), témoin ajouté déclaré dans la `<listWit>` existante (`tei_listwit`), identifiants XML de toute écriture pour « Marquer la page » (`tei_facsimile.valid_xml_id`), projet de test dans `tests/data/exemple`, exclu des publications avec tout `tests/`. Depuis la V0.9.2.9 : le crayon ✎ de la vue XSLT / CSS ouvre tout élément modifiable (`fragment_units` : `model.divPart`, `model.inter`, `<head>`, `<figure>`, `<note>`, classes lues dans le schéma du projet), placé par une feuille enveloppe quelle que soit la XSLT de la vue ; la feuille livrée affiche vers, titres, listes et figures. Depuis la V0.9.3.0 : texte de lecture du viewer web structuré (`legacy_v11_core.extract_reading_document` : tous les textes, blocs `div` titrés par `<head>` ou `@n`, `RENDERED_BLOCKS` comptés de la même façon par `renderDocument`, `sync_model.js`, `fulltext_search.js` et `segment_views`), phénomènes éditoriaux comme « Édition critique », `<rdgGrp>`, tableaux dans les feuilles livrées ; code du corpus de Troyes retiré. Restent hors champ : expressions régulières dans la recherche de la vue XSLT / CSS et dans le viewer web, remplacement dans plusieurs documents à la fois.

### Changer le sigle d'un témoin (0.9.4.0)

Bouton « Changer le sigle… » de Fichier ▸ Paramètres du projet… (`WitnessTable.rename_btn`, affiché seulement quand la table reçoit `saved_ids`, donc pas dans « Nouveau projet »). `ProjectSettingsDialog` se ferme avec le code `RENAME` (`rename_witness_id`) si aucun autre réglage n'a changé (`_initial_draft`), et `project_actions.project_settings_dialog` appelle `witness_rename_ui.run_witness_rename` : `maybe_save`, boîte `WitnessRenameDialog` (« Aperçu » → `plan_witness_rename` ; « Appliquer » seulement après un aperçu sans refus du sigle affiché), arrêt des téléchargements IIIF, `apply_witness_rename`, `_carry_view_settings` (position des fenêtres détachées écrite d'abord ; une fenêtre détachée du témoin prend le nouvel identifiant, pour que sa fermeture n'écrive pas l'ancien ; `migrate_view_settings`), compte rendu, rechargement. Le champ « Sigle » d'un témoin enregistré est en lecture seule dans `WitnessEditDialog` (`siglum_locked`). Le module `witness_rename` est sans Qt : plan lexical (remplacements à leur place, `_Edits`), refus et notes en `i18n.Message`, application tout ou rien (`RenameError`). Journal `.varians/witness-rename.json` écrit avant toute modification ; `MainWindow.__init__` appelle `witness_rename_ui.recover_interrupted_rename` avant `load_project` : journal non valable écarté (`witness_rename.journal_state`, `_journal_entries` : chemins relatifs, dans le projet, renommages dans un même dossier), changement achevé gardé, changement interrompu défait si l'utilisateur l'accepte. Entrée lance l'aperçu, jamais l'application ; l'aperçu relit project.xml. Règles détaillées : `PROJECT_MANAGEMENT.md`, « Changer le sigle d'un témoin ».

### Version prête à l'emploi (0.9.4.0)

Archives sans Python pour Windows, macOS (Apple Silicon, Intel) et Linux, construites par PyInstaller (`packaging/`, mode d'emploi dans `packaging/LISEZMOI.md`) et jointes à chaque release publiée par le workflow `.github/workflows/binaries.yml`. `packaging/build.py` construit d'après `packaging/varians.spec`, place le dossier sous `Varians-<version>/`, ajoute le LISEZMOI ×7 (`packaging/readme/`) et les textes des licences (`packaging/licences/`, plus ceux de lxml, des TEI Stylesheets et de SchXslt2 lus à la construction), vérifie l'exécutable construit puis zippe. La vérification est `Varians --self-test RAPPORT.json` (`self_test.py`) : catalogues, aide, ressources, projet créé, processus de validation et de transformation (lxml, Saxon) lancés comme d'ordinaire, projet ouvert dans `MainWindow` ; dans le workflow, avec le module d'affichage du système (windows, cocoa, xcb sous Xvfb). Les données sont lues à côté des modules (`Path(__file__).parent`) : la recette les met dans `_internal/` sous le même nom ; tout nouveau dossier de données doit être ajouté à `DATA_FOLDERS` (`test_packaging.py` le vérifie). Les processus relancent l'exécutable (`--relaxng-worker`, `--transform-worker`) ; le crochet d'exécution de PySide6 y charge QtCore (`qt_loaded` vrai dans une version construite), jamais QtGui ni QtWidgets (`gui_loaded`). Icône : `resources/icons/varians.png` (logo sur carré blanc arrondi, `packaging/make_icon.py`), icône de l'exécutable et des fenêtres (`app_context.apply_application_icon` ; sous Windows en mode source, identifiant d'application propre pour que la barre des tâches ne montre pas l'icône de Python). Certificats HTTPS : `packaging/rthook_certificates.py` (certifi si ceux du système manquent). Greffons Qt inutiles retirés par la recette (`UNUSED_QT`, `UNUSED_LINUX`) ; `build.py` refuse une archive avec un lien symbolique cassé ou un fichier laissé par la vérification.

### Outil tiers d'alignement

Varians exploite les synchronisations mais ne doit pas devenir l'atelier complet qui les construit. Un outil compagnon est prévu pour :

- lire le projet Varians ;
- extraire les lignes TEI du témoin de base ;
- lire les ALTO secondaires ;
- proposer/corriger des correspondances 1↔1, 1↔n, n↔1, absence ;
- produire les JSON `tei-manuscript-alignment` avec `base_keys`.

Préserver cette séparation des responsabilités.

---

## 20. Philosophie d'interface

Varians s'adresse à des éditeurs scientifiques qui doivent pouvoir comprendre ce qui est fait à leur texte.

Principes :

- montrer le XML réel ;
- automatiser les opérations répétitives, pas les décisions philologiques ;
- expliquer les erreurs sans bloquer inutilement la sauvegarde ;
- permettre de commencer avec très peu de ressources puis d'en ajouter ;
- masquer les zones d'interface inutiles lorsqu'une ressource manque ;
- garder une terminologie cohérente entre desktop, viewer web et documentation ;
- préférer un refus explicite à une modification automatique ambiguë.

Le logiciel doit être accueillant pour un nouvel utilisateur sans devenir opaque pour un spécialiste TEI.

---

## 21. Checklist de transmission

Avant de remettre Varians à un nouveau mainteneur, vérifier qu'il a :

- le ZIP complet de la dernière version ;
- ce document ;
- `README.txt` ;
- tous les documents spécialisés `*.md` ;
- les tests ;
- au moins un projet de démonstration fonctionnel ;
- si possible un petit projet réel avec images locales + ALTO + synchronisation pour tests manuels.

Le point de départ conseillé pour comprendre le code est :

1. `project_config.py` ;
2. `resource_state.py` ;
3. `image_sources.py` + `alto_import.py` + `tei_facsimile.py` ;
4. `rng_completion.py` + `relaxng_validation.py` ;
5. `web_viewer/generator.py` ;
6. seulement ensuite `editeur_tei.py`.

Cette progression permet de comprendre le modèle avant l'orchestration Qt.


## Extension Varians 0.8.5 — PAGE XML et copies IIIF

Voir **PAGE_IIIF_LOCAL.md** pour les procédures, les formats ALTO/PAGE mixtes, les copies locales IIIF, les deux cases indépendantes par témoin (éditeur / export), les chemins, le protocole de cache et les limites. Les anciens projets restent lisibles sans migration.


## Note de maintenance V0.8.5.1 — passage ALTO ↔ PAGE PERO OCR

Régression identifiée sur une paire de fichiers ALTO/PAGE produits par PERO
pour la même image manuscrite : les identifiants de ligne diffèrent
(`line_<UUID>` / `id_<UUID>`) alors que leurs suffixes UUID, textes et boîtes
englobantes sont identiques. L'ancien `overlay_alto()` conservait les
synchronisations par **rang**, faute d'égalité littérale des IDs. Une
permutation de deux lignes entraînait un rattachement silencieux erroné.

Dans `alto_import.py`, `_line_uuid()` extrait uniquement un UUID canonique
lorsque l'identifiant complet respecte le motif reconnu. `_merge_lines()`
réserve d'abord les correspondances uniques par ID exact puis UUID, et n'utilise
le repli par rang que pour les autres lignes, sans réutiliser les lignes déjà
réservées et sans relier des UUID manifestement différents. Les anciennes
lignes non reconnues sont conservées pour diagnostic. Ne pas supprimer cette
logique de priorité. Les tests correspondants sont dans
`tests/test_v0851_pero_uuid_migration.py`.

Validation automatisée : **181 tests réussis**. Le contrôle des 39 lignes
ALTO/PAGE sur les exemples réels a été effectué pendant le développement ;
les fichiers de manuscrit sont volontairement **absents** de l'archive.

## Passage de relais V0.8.5.2 — téléchargements IIIF sélectifs et asynchrones

Se reporter à `PAGE_IIIF_LOCAL.md` § 6 pour le contrat de `downloadScope`,
la sélection PAGE/ALTO, le thread Qt, l'atomicité de `index.json` et les tests.
Modules nouveaux : `iiif_selection.py` (rapprochement local conservateur)
et `iiif_download_manager.py` (présentation Qt). Le module `iiif_local.py`
reste le seul point d'accès au téléchargement des images. Le modèle
`WitnessDraft` / `WitnessConfig` stocke `iiif_download_scope` en dernier champ
avec valeur par défaut `all`, pour conserver les constructeurs historiques.
La création du projet ne télécharge plus d'images dans le thread principal.
Après sauvegarde des paramètres, l'éditeur ouvre automatiquement le gestionnaire
et met les images localement récupérées à disposition des panneaux sans
réinitialiser le document TEI.

Conserver **absolument** ces invariants lors de futurs correctifs :
absence d'ALTO/PAGE en mode `ocr` => sélection vide, aucun fallback à `all` ;
aucun rapprochement par simple position ordinale ; pas de réécriture des fichiers
ALTO, PAGE, du TEI ni du manifeste IIIF ; images complètes présentes réutilisées ;
`localCopy` et `webLocalCopy` demeurent indépendantes ; diagnostics explicites pour
les pages sans correspondance ; nettoyage sûr lors du changement de projet.


> **Varians 0.8.5.3** : la sélection explicite des canvases IIIF et leur association aux OCR indépendamment du nom de fichier sont documentées en détail dans [IIIF_CANVAS_SELECTION.md](IIIF_CANVAS_SELECTION.md). Les projets antérieurs conservent le mode implicite `all`. Ne pas confondre le manifeste (catalogue) avec les pages sélectionnées de l’édition.


### 0.8.5.4 — Suggestion automatique IIIF ↔ OCR

Le module `iiif_page_selection.propose_exact_ocr_links()` est indépendant de Qt.
Il utilise exclusivement les noms de base exacts (les extensions et la casse
ne comptent pas) issus des URL/labels IIIF et des métadonnées de PAGE/ALTO,
puis du nom du fichier XML. Il rejette les ambiguïtés et honore les associations
manuelles existantes. `IIIFCanvasPicker` préremplit les liens sûrs sur les
nouvelles sélections et propose une commande pour compléter les champs vides.
Ne jamais remplacer ce contrôle par un appariement ordinal ou approximatif.
Les tests ciblés se trouvent dans `tests/test_v0854_iiif_exact_autolink.py`.


## 0.8.5.5 — Association JSON synchronisé ↔ IIIF

Voir [IIIF_SYNC_RESOLUTION.md](IIIF_SYNC_RESOLUTION.md). Le moteur commun `iiif_resolution.py` associe les identifiants de pages des JSON Varians-Synchro à des Canvas IIIF v2/v3 sans appariement positionnel, en conservant les `base_keys`, les copies de travail et les choix éditoriaux. Les associations manuelles `pageLink` sont sauvegardées dans `project.xml`.


## 0.8.5.6 — Initialisation TEI depuis le témoin pivot

Module `tei_pivot_scaffold.py` (indépendant de Qt) : identification stable des pages éditoriales depuis `project_facsimile_pages`, association sans indice positional aux ALTO/PAGE/JSON, décompte des lignes et génération non destructive des jalons `<pb edRef facs>` et `<lb edRef>` sans zones.

Les dialogues `NewProjectDialog` et `ProjectSettingsDialog` présentent une case de préparation volontaire, la case `<lb/>` activée lorsque la préparation est choisie, et un aperçu avec confirmation et sauvegarde datée. `editeur_tei.py` intervient après la création/sauvegarde des surfaces existantes. Aucune donnée de synchronisation n'est modifiée. Pour des invariants et scénarios détaillés, consulter `TEI_PIVOT_SCAFFOLD.md` et `tests/test_v0856_pivot_scaffold.py`.


## 0.8.5.7 — Affichage des commandes de préparation du pivot

**Correctif purement GUI**, construit sur l'archive complète 0.8.5.6.
Dans `project_dialogs.py`, les choix `pivot_prepare` / `pivot_lines` sont
désormais dans un `QGroupBox` en haut de la création (sous le mode) et
avant la liste des témoins dans les paramètres. `QScrollArea` protège
contre l'écrêtage vertical ; les boutons de validation restent hors de
la zone défilante. Les champs et le modèle de projet ne changent pas.
Le titre visible des dialogues porte le numéro 0.8.5.7 pour faciliter
les diagnostics lorsque Spyder conserve des modules d'une ancienne version.
Pas de modification du moteur `tei_pivot_scaffold.py`.


## Correctif 0.8.5.8 — JSON de pages partielles

Dans `tei_pivot_scaffold.py`, `_synced_line_count()` dénombre les éléments
physiques documentés par `pages[].lines` ; l’intervalle `line=41..68` donne
28 balises `<lb edRef="#Mu"/>` et non 0. Une lacune est signalée, mais ne
provoque jamais la création des numéros absents. Numéros invalides ou doublons
=> aucun `<lb/>` issu du JSON. Les `<lb/>` générés sont sans `@n` et sans
`@facs`; l’association à la page reste portée par `<pb facs="#surface">`.

Les pages du JSON sans ligne ne sont pas exclues si leur `<surface>` appartient
aux images sélectionnées ; si aucune surface ne correspond, avertissement dans
l’aperçu, sans ajout de page fantôme. Les identifiants `base_keys`,
les données JSON et les transcriptions existantes restent intacts.

Tests : `tests/test_v0858_partial_sync_scaffold.py`, plus les tests existants.
Essai graphique sous Windows / PySide6 encore nécessaire.


## V0.8.5.9 — Diagnostic de cadrage aux changements de colonne

Source du correctif : `image_sources.py`, fonctions `_same_physical_page`,
`_adjacent_line_continuity`, `display_window_indices`. L'affichage Qt reste
piloté par `ManuscriptPanel.reload()` puis `crop_for_items()` dans
`editeur_tei.py`. Ne pas remplacer ce garde-fou par une simple fenêtre
`range(center-1, center+2)` : aux changements de colonne, les lignes successives
sur le plan éditorial ne sont pas voisines sur le plan spatial. Les indices JSON
et les synchronisations demeurent intacts. Le correctif fonctionne avec les
rectangles dérivés des polygones PAGE aussi bien qu'avec les rectangles ALTO.

Dans l'attente des essais graphiques sous Windows, vérifier que l'affichage
`16r, ligne 28` ne saute plus au bord de la colonne précédente et que la ligne
ciblée reste correctement encadrée en mode « Cadres ».


### V0.8.5.10 — Cadres et sélection de la ligne réellement synchronisée

Voir `DISPLAY_NAVIGATION.md` pour les invariants et les fonctions pures.
Les modifications de l'affichage sont confinées à `editeur_tei.ManuscriptPanel`
et `image_sources.py`. Les boutons Cadres sont **par témoin**. Orange = vrai
appariement JSON ; bleu = navigation manuelle sur une ligne non appariée.
Le modèle du document et les fichiers de synchronisation ne sont jamais mutés.
La sortie Web affiche actuellement les surlignages comme rectangles, même
si la vue PySide6 prend en charge les polygones PAGE.


## Passation V0.8.5.11 — Navigation mixte pages et lignes
Ne jamais revenir au `if base_alignment_available: ... else: ...` exclusif dans `sync_panels_to_cursor()`. Le suivi page doit être appliqué aux seuls témoins `sync_enabled=False` même en présence d'un pivot synchronisé. Un `pb` d'un témoin ne doit pas déplacer les autres, et aucun `@n` ambigu ne doit provoquer de substitution. Voir `MIXED_NAVIGATION.md` et `tests/test_v08511_mixed_page_line.py`.


## V0.8.5.12 — Navigation par couple de folio, panneaux défilables et vocabulaire

- La colonne des témoins utilise une `QScrollArea` contenant le splitter de
  témoins, sans remplacer les panneaux ni leurs connexions. Le calcul de son
  étendue minimale est dans `witness_layout.py` ; `_update_witness_scroll_extent`
  gère la visibilité des témoins et le mode « agrandir ».
- Les indices de folio restent **locaux à leur témoin** : `@edRef` sélectionne
  l'espace de noms, `@n` identifie la page dans cet espace. `@facs` est
  prioritaire et obligatoire si les libellés d'un même témoin sont ambigus.
  Cette logique existait en V0.8.5.11 ; la présente version la documente et
  la protège par des tests reproduisant plusieurs `@n="3r"` identiques.
- « Manuscrit pivot » indique uniquement l'ancre de synchronisation : il n'est
  pas le « manuscrit de base » au sens philologique. La nouvelle terminologie
  a été appliquée aux chaînes visibles et aux sept aides (`fr/en/de/ja/cs/it/ru`),
  avec une infobulle d'explication dans la sélection du témoin.
- Les champs techniques historiques (`project.base_witness`, `role=base`,
  `base_keys`, `base_alignment_available`) sont volontairement **inchangés**,
  pour éviter toute migration destructrice des sessions et JSON Varians-Synchro.

Tests : `tests/test_v08512_scroll_pivot_name.py` + suite historique ; GUI non
exécutée en l'absence de PySide6 dans l'environnement de validation.

### V0.8.5.13 — Saisie des balises fermantes

L'éditeur source et l'éditeur de fragment héritent de `CodeEditor`.
`xml_tag_pairs.closing_tag_suggestion(text, pos)` calcule, sans Qt, la
fermeture sûre du QName ouvert le plus proche lorsque le texte avant le
curseur finit par `</` suivi d'un éventuel préfixe. Aucun RNG n'est requis.
`QCompleter` affiche le QName suivi de `>` ; `activated[str]` réévalue
systématiquement le contexte avant toute modification pour empêcher une
suggestion périmée. L'éditeur insère le résultat comme une modification
annulable. Les commentaires, CDATA, attributs incomplets et structures
croisées sont volontairement exclus. Ctrl+Espace dans `</...` prend ce chemin
avant celui de RELAX NG. Tests : `tests/test_v08513_xml_closing_completion.py`.


## V0.8.5.14 — ALTO/PAGE indépendant et conservation des images IIIF

Cas corrigé : un témoin L sans JSON s'affichait via le manifeste IIIF et ses
copies locales. Après ajout de fichiers ALTO/PAGE, le cache OCR nouvellement
peuplé prenait implicitement la place du catalogue d'images ; faute de
correspondance sûre entre ses noms et les Canvas, la couche IIIF pouvait
attribuer `image.type=none` à toutes les pages et ne plus afficher les images.

Pour les caches de type `varians-layout-cache` (sans alignement éditorial),
`iiif_resolution._layout_only_manifest_pages()` garde désormais la sélection
IIIF comme source canonique et y superpose seulement la géométrie résolue :
  - `@id` de Canvas, service et image IIIF ;
  - `ocrLink` explicite ;
  - libellé de folio exact et unique ;
  - nom exact du fichier image téléchargé, vérifié par l'index local IIIF.
L'index local est lu une seule fois ; tous les contrôles sont hors ligne.
Les identifiants de page et de surface issus du manifeste restent stables.
Les identifiants de page répétés dans plusieurs ALTO/PAGE ne sont jamais une
preuve de correspondance ; des identifiants temporaires ne servent qu'à rendre
l'analyse du contexte non ambiguë.

Les ressources non identifiées sont conservées en mémoire dans
`cache['unassociated_layout_pages']` et dénombrées dans
`cache['meta']['iiif_unassociated_layout_count']`. Elles ne deviennent pas des
pseudo-pages vides et ne remplacent jamais une image IIIF. Une infobulle
multilingue dans l'en-tête du panneau informe l'utilisateur qu'il faut
associer les fichiers OCR aux Canvas dans les paramètres du témoin.
Cette distinction ne touche pas au traitement des synchronisations JSON
`tei-manuscript-alignment`, dont les `base_keys` et identifiants demeurent
strictement protégés. L'éditeur et le viewer web utilisent le même correctif.

Tests : `tests/test_v08514_iiif_alto_independence.py` (manifeste complet ou
sélection, import ALTO avant/après, copies locales avec/sans association,
liens OCR manuels, conflits, IDs ALTO répétés, export web, intégrité des JSON).

## V0.8.5.15 — Cadres et image IIIF réduite ; diagnostic des JSON secondaires

Une image IIIF peut être représentée par une ressource de dimensions inférieures
à celles du Canvas (ex. aperçu 490 px pour un Canvas de 3924 px). Avant 0.8.5.15,
le mode page utilisait les dimensions de ce bitmap comme coordonnées physiques
pour dessiner les contours ALTO/PAGE calculés dans les dimensions du Canvas.
Les contours pouvaient alors étendre les bornes de la scène et rendre le zoom
« 100 % » anormalement petit. `image_scene_reference_crop` dans
`image_sources.py` restitue le repère d'origine à `ManuscriptPanel._redraw_scene` ;
les coordonnées source et les fichiers sont conservés. Pour les demandes IIIF
sans crop, l'URL de service Image API pleine résolution est prioritaire,
avec le champ `image` du manifest en repli.

Un JSON configuré sans `base_keys` demeure volontairement en mode page. Une
alerte localisée dans `ManuscriptPanel.sync_issue` l'explique ; une autre alerte
signale des liens ne correspondant à aucune clé du pivot. Les cadres ALTO
sont indépendants de ce diagnostic. Sans le fichier de synchronisation L.json
réel, on ne doit pas affirmer que ses liens sont présents ou corrects.


### V0.8.5.16 — visibilité et ordre indépendants des panneaux

Voir `DISPLAY_NAVIGATION.md` et `tests/test_v08516_witness_order.py`.
L'ordre du `QSplitter` est une propriété d'interface `witnessOrder` stockée
par projet dans `QSettings`. Il ne faut jamais réordonner `project.witnesses`
ni changer `base_id` pour répondre à une demande d'ordre visuel. Les tailles
sont attachées à chaque sigle et non à son rang ; ne pas recréer les panneaux
lors des mouvements (les états et les signaux seraient perdus).


## V0.8.5.17 — Diagnostic / actualisation

Voir `WITNESS_DIAGNOSTICS.md`. Le module `witness_resource_refresh.py` centralise le rapport indépendant de Qt et la préparation transactionnelle des ressources. L’éditeur conserve sa TEI, sa pile d’annulation et ses panneaux ; il ne commet le rechargement qu’après validation. La synchronisation n’est jamais déduite des seules données ALTO/PAGE.


Varians V0.8.5.18 — Navigation par folios et images doubles
Voir FOLIO_NAVIGATION.md. Une surface peut contenir deux zones de folio ; aucun changement des JSON/ALTO ou des images source.


## Varians V0.8.5.20 — Navigation en image double, ergonomie et sécurité TEI

Consulter `DOUBLE_PAGE_PARTS.md`. `editeur_tei.py` intègre `SplitImagePreview` (QWidget), `SplitPreviewLoader` (QObject slot GUI), les données pixellaires de séparation et l’utilisation de la géométrie des lignes dans « Marquer la page ». `folio_navigation.py` expose `markable_part_for_line`, `inspect_surface_part_split` et `configure_surface_parts`. On refuse tout écrasement des zones TEI non créées par Varians et tout changement de libellé d’une zone déjà référencée par <pb/>. Le séparateur en pixels exacts est un paramètre optionnel, et l’ancienne API split_percent reste disponible. Vérifier l’affichage réel sous Windows/PySide6 (non installé en CI).

## Varians V0.8.5.20 — Correction du dialogue « Double page… »

Correctif du dialogue double-page : ne jamais conditionner la capacité à décrire le fac-similé au mode de synchronisation du témoin. Ne pas réinitialiser `center_index`/`base_keys` après création des zones sur un témoin synchronisé. Tests de vraie méthode Qt extraits par AST : `tests/test_v08519_split_dialog.py`.


## Extension 0.8.5.21 : dispositions de travail

Voir [`WORKSPACE_LAYOUT.md`](WORKSPACE_LAYOUT.md). Les vues verticale, horizontale, grille, les fenêtres individuelles et le mode « Toujours au premier plan » ne changent que les préférences d’affichage `QSettings`. Le même `ManuscriptPanel` est transféré entre parents Qt ; `workspace_layout.py` ne contient pas de logique de synchronisation. Le ratio XML/manuscrits est librement redimensionnable, y compris vers 20 % XML.

## V0.8.5.22 — Repliage XML

Nouveau module pur `xml_folding.py` ; prise en charge Qt dans `CodeEditor`, chevrons en marge, trois actions dans le menu Affichage ; refus des balises sur des lignes partagées. Voir `XML_FOLDING.md`.

## V0.8.5.23 — Surlignage bidirectionnel des paires XML

La nouvelle fonction `pair_at_context` est strictement destinée au surlignage et ne change pas les outils de renommage, suppression synchronisée et repliage. Le côté fermeture exige une analyse du préfixe à l’aide d’une pile de QName ; un mismatch entraîne un résultat nul. `CodeEditor.highlightCurrentLine` place deux sélections purement visuelles de même couleur, sans modifier les offsets ni l’historique. Cf. `XML_TAG_HIGHLIGHT.md`. Le moteur de génération d'apparat critique envisagé antérieurement est retiré de la feuille de route.

## Addendum V0.8.5.24 (14 octobre 2026)
Reprendre désormais V0.8.5.24. Géométrie et fenêtre de contexte web : `web_viewer/geometry.js`, embarqué par `web_viewer/generator.py`. Polygones PAGE et bbox de recadrage unifiées avec les scènes du bureau ; limites de colonnes/pages calées sur `display_window_indices`. Tests croisés Python/Node et essai Chromium sans erreur JS ; non testé sur Windows PySide6. Prochains chantiers : IIIF haute résolution et erreurs serveur V0.8.5.25, personnalisation web V0.8.5.26 à discuter, audit V0.8.6. Modèles d’apparat critique explicitement exclus.

## Passation V0.8.5.26
Lire `PASSATION_V0_8_5_26.md`, `WEB_VIEWER_FULLTEXT_SEARCH.md` et `ROADMAP_EN_REDEFINITION.md`. La roadmap 2026-10 précédente est conservée uniquement comme archive historique. Base de travail : 0.8.5.26 ; tous les tests non-Qt doivent passer avant évolution.

## Addendum — V0.8.5.26.2 : diagnostics RELAX NG périmés

Le panneau RNG ne doit jamais afficher le tableau correspondant à une ancienne révision du `QTextDocument`. Les signaux `QPlainTextEdit.textChanged` et `QTextDocument.contentsChanged` aboutissent à `_text_changed`, qui déduplique les événements par numéro de révision Qt, invalide le cache de résultat et efface les lignes du tableau. Dès la première activation du panneau, le contrôle différé fonctionne même si le panneau est masqué. La réouverture vérifie la dernière révision. Le validateur compare les révisions avant publication, y compris après résolution du schéma, qui peut être lente ; il rejette les résultats tardifs. La validation F8 reste explicite et aucun texte XML n'est réécrit. La suite de tests est exécutable hors Qt, mais un essai PySide6 réel sur Windows reste impératif.

## Historique des versions

Cet historique était tenu dans `README.txt` jusqu’à la version 0.9.3.0, de la plus récente à la plus ancienne ; `README.txt` ne présente plus que le logiciel, son installation et son lancement.

```text
VARIANS V0.9.4.8 — ÉCRITURES NON LATINES, MACOS, TERMINOLOGIE DU PIVOT

• Écritures non latines. Dans l'aperçu de la vue XSLT / CSS et dans le
  viewer web, un paragraphe arabe ou hébreu est orienté de droite à
  gauche, d'après l'écriture de la plupart de ses lettres (un repère de
  page latin comme « [12r] » ne décide pas). Option de recherche « à=a »
  (barre d'outils, menu Rechercher, fragment, aperçu, viewer web) : elle
  ignore les accents, les voyelles arabes et hébraïques, le tatwil et les
  formes de pleine et demi-chasse. Ordre des pages par témoin
  (pageOrder="rtl") pour les livres qui se lisent de droite à gauche :
  dans une double page, la partie droite vient d'abord. Écriture
  verticale du texte de lecture du viewer web (chinois, japonais),
  réglée dans les paramètres du projet. Le format de project.xml ne
  change pas : les deux attributs sont facultatifs.
• macOS : les touches de fonction, qui y demandent fn, ont chacune un
  équivalent (⌘? pour l'aide, ⌘↩ pour le fragment, ⌘G et ⇧⌘G…), et les
  raccourcis que macOS garde pour lui sont remplacés (⌃ Espace pour
  compléter, ⌥⌘F pour chercher et remplacer…). L'interface et l'aide
  écrivent les raccourcis à la manière du Mac, dans les sept langues.
  Sous Windows et Linux, rien ne change.
• Terminologie : le témoin qui sert à synchroniser les autres s'appelle
  « pivot » dans les sept langues ; le tchèque parlait encore de
  « lignes de base » dans trois messages. Un test le vérifie.
• Ctrl+? dans la balise d'un élément TEI (par exemple <lb/>), hors de la
  valeur d'un attribut, ouvre la page de cet élément dans les Guidelines
  de la TEI ; ailleurs, le dictionnaire latin s'ouvre comme avant.
• Traductions propres au projet : un nouveau projet reçoit un dossier
  i18n vide, réservé aux traductions personnalisées. Jusque-là, Varians y
  copiait tous ses catalogues, ce qui masquait toute correction ultérieure
  (un ancien projet affichait « Base » au lieu de « Pivot »). À
  l'ouverture d'un projet qui contient une telle copie, Varians propose
  une fois de la mettre de côté (dossier renommé
  i18n-ancien-AAAAMMJJ, rien n'est effacé) ou de la garder.
• Licence : Varians est un logiciel libre, distribué sous la licence
  GNU GPL, version 3 ou toute version ultérieure (SPDX : GPL-3.0-or-later ;
  fichier LICENSE à la racine, licences/GPL-3.0.txt dans les archives ;
  README, LISEZMOI ×7, aide ×7 et boîte « À propos… » le disent). Le
  README dit ce qu'elle couvre : les ressources de tiers (TEI Stylesheets,
  modèles TEI, SchXslt2, schémas ISO et W3C) gardent leur licence, les
  logos des institutions ne sont pas sous licence libre (signalement
  n° 63). Licence approuvée par l'OSI, ce qui permet de demander la
  signature gratuite de SignPath Foundation, et autorisée pour le code des
  administrations françaises.

VARIANS V0.9.4.7 — CODE RÉORGANISÉ ET VÉRIFIÉ

• Aucun changement visible : cette version ne modifie ni l'interface ni
  le comportement de Varians. Elle rend le code plus facile à lire et à
  modifier, et le vérifie davantage.
• Vérification du code par ruff avant chaque passe des tests : imports et
  variables inutilisés, noms non définis, erreurs de syntaxe, deux pièges
  courants (argument par défaut modifiable, fonction créée dans une
  boucle). Les restes d'anciennes versions qu'il relevait sont retirés.
• Gros modules découpés, sans changement du code déplacé, en commençant
  par ce qui change le plus souvent : la vue XSLT / CSS
  (formatted_view.py : 2 489 → 1 040 lignes), les boîtes du projet
  (project_dialogs.py : 1 560 → 407 lignes), le changement de sigle d'un
  témoin (witness_rename.py : le plan et l'application dans deux
  modules), la fenêtre principale (editeur_tei.py : 1 917 → 1 036 lignes ;
  son constructeur passe de 430 à 94 lignes). La carte des modules est
  dans docs/DEVELOPPEMENT.md ; la règle (découper ce qui change souvent,
  non ce qui est long) au chapitre 19 de ce dossier.
• Deux méthodes que rien n'appelait sont retirées : _focus_inside et
  find_source_previous (le bouton « précédent » et Maj+F3 passaient déjà
  par find_previous).

VARIANS V0.9.4.6 — MACOS, JOURNAL DES ERREURS, TÉLÉCHARGEMENTS VÉRIFIÉS

• macOS : la suite des tests y passe désormais, et GitHub Actions la lance
  à chaque envoi, avec Ubuntu et Windows. Trois défauts propres au Mac
  sont corrigés. Les boîtes de message n'y montraient pas leur titre
  (« Document non valide », « Fichier modifié hors de Varians »…) : il
  devient leur message principal, en gras. Entrée dans la liste de Ctrl+E
  et de Ctrl+Espace n'insérait rien. F8 sur une feuille XSLT et
  « Transformer » pouvaient rester bloqués jusqu'à la fermeture de
  Varians, une fois Saxon chargé dans la fenêtre (validation faite par
  Varians lui-même, avec des règles Schematron) : les transformations
  sont désormais attendues comme la validation.
• Journal des erreurs (Aide → Journal des erreurs) : le fichier
  varians.log garde les erreurs inattendues (la barre d'état les
  signale), les erreurs affichées et les processus séparés en échec ;
  1 Mo au plus, plus deux fichiers plus anciens ; jamais le texte des
  documents. À joindre à un signalement.
• Téléchargements vérifiés : une version téléchargée des TEI Stylesheets
  est comparée à l'empreinte SHA-256 que GitHub publie ; différente, elle
  est refusée. Les modèles TEI, lus par morceaux dans l'archive de TEI P5,
  ont le contrôle CRC-32 de chaque modèle lu.
• Robustesse : « Page ↗ » d'un témoin n'ouvre plus qu'une adresse web
  (http, https) ; l'image d'un témoin est refusée au-delà de 250 Mo ;
  versions testées des dépendances (constraints.txt) pour les tests et
  les archives ; tests aussi sous Python 3.13.

VARIANS V0.9.4.5 — SÉLECTION D'UNE VUE À L'AUTRE

• Une sélection passe de la Vue XSLT / CSS à la source, et inversement, et
  entre l'aperçu et l'éditeur de fragment, par son texte et ce qui
  l'entoure (citation et contexte, comme une annotation du web), et non
  plus par un rang d'occurrence. Elle peut traverser une balise
  (<persName>, <hi>, <choice>…) ou une entité (&amp;, &#8217;) : avant,
  rien n'était trouvé. Un mot répété revient à sa place sans <lb/> ni
  crayon ✎ (avant : l'occurrence la plus proche de l'ancien curseur, un
  commentaire XML compris), même quand la feuille rend les notes en fin
  de page ou ajoute des appels de note.
• Un aller-retour sans changement marche dans les deux sens : aperçu →
  source → aperçu rend aussi la sélection de départ, même quand la feuille
  affiche plusieurs fois le même texte de la source (index, résumé,
  registre).
• Une sélection introuvable (texte écrit par la feuille, titre non
  affiché) est signalée dans la barre d'état.
• Plus rapide : le passage de la source à l'aperçu prenait plus de 10 s
  sur un fichier de 456 Ko avec une feuille « catalogue », 64 ms
  désormais ; édition exemple : 22 ms au lieu de 155 ms.

VARIANS V0.9.4.4 — MODÈLES DE DOCUMENT ET VUES XSLT / CSS

• Nouveau document XML : les modèles de la TEI (TEI P5, les mêmes que dans
  Oxygen XML Editor : All, Lite, Bare, Manuscript description, Corpus,
  Drama…, avec leurs textes d'exemple en anglais), « Même schéma que
  l'édition », les modèles du dossier modeles/ du projet et un document
  vide d'élément racine libre. Le document créé déclare son schéma et est
  validé dès son affichage.
• Modèles TEI à jour, comme les TEI Stylesheets : au lancement, au plus une
  fois par mois, Varians propose les modèles d'une nouvelle version de TEI
  P5 (seuls les modèles sont lus dans l'archive de la TEI, quelques
  mégaoctets) ; bouton « Modèles TEI… » dans la boîte.
• Validation jamais figée : F8 et l'enregistrement attendent 2 s au plus,
  le résultat s'affiche à son arrivée ; une compilation de schéma sans fin
  est abandonnée au bout d'une minute (« RNG : validation abandonnée »).
  Correctif de la boucle sans fin de libxml2 sur les schémas « Manuscript
  description », « Corpus », « Speech » et « ENRICH » de la TEI.
• Vue XSLT / CSS pour tout document XML du projet (index, fichier
  d'autorités, texte glosé…), sauf une feuille XSLT ou un fichier
  Schematron, modifiable par fragments (crayons ✎). Vues nommées dans
  project.xml (<view>, sous <edition> ou <document>) : liste « Mise en
  forme » (vue du projet, puis vues du document, retenue par document),
  menu « Vues » (Nouvelle vue…, avec feuille et CSS de départ ; Modifier
  la vue… ; Retirer la vue, fichiers gardés ; Ouvrir la feuille XSLT),
  éléments modifiables propres à une vue.
  Les boutons « XSLT… » et « CSS… » disparaissent. La feuille de Varians
  montre aussi un document sans <text> (une entrée de liste par
  paragraphe).
• Vues en XSLT 2.0 et 3.0, par Saxon, dans un processus à part : la
  fenêtre ne se fige jamais ; crayons dans tous les modes ; feuille de
  départ en 1.0 ou 3.0. « Édition critique », choisie comme vue de
  l'édition, suit les témoins (repères de ligne dans l'aperçu seulement).
  L'aperçu prévient quand les repères de ligne d'une feuille ne
  correspondent pas aux lignes du témoin pivot. Aide : écrire la feuille
  d'une vue, suivre les témoins avec sa propre feuille.
• CSS d'une vue : automatiquement, la CSS du projet ne s'ajoute pas à une
  feuille qui produit son propre <style> ; la boîte de la vue permet un
  autre choix (celle du projet, aucune, un fichier ; projectCss dans
  project.xml). Les variables CSS, que Qt ne comprend pas (var()), sont
  remplacées par leur valeur, aussi dans le <style> produit par la
  feuille. Aide : ce que l'aperçu sait afficher (un HTML 4 et une CSS 2
  simplifiés : tableaux pour la mise en page, ni flex ni grid, rien ne
  se masque, images à adresse complète).
• Vérification d'une installation (--self-test) : le processus d'aperçu
  Saxon.

VARIANS V0.9.4.3 — PROJET SANS TÉMOIN

• Un projet peut se créer sans aucun témoin (édition, validation, aperçu,
  transformations) ; les témoins s'ajoutent plus tard par Fichier ▸
  Paramètres du projet. project.xml : <witnesses/> vide, sans pivot. La
  préparation de la transcription du témoin pivot demande un témoin.
• Transcription vierge sans témoin : son <sourceDesc> reçoit en commentaire
  le mode d'emploi de la <listWit> (exemple compris), puis un <bibl> à
  remplir : <bibl><!-- Décrivez ici la source de votre document. --></bibl>.
• Premier témoin : Varians crée la <listWit> dans le <sourceDesc>, à la
  place de ce <bibl> s'il est intact, sinon en dessous ; le commentaire
  reste. Quand la TEI ne permet pas de déclarer un témoin ajouté
  (paragraphes dans le <sourceDesc>, pas de <sourceDesc>, édition mal
  formée, identifiant déjà pris), l'ajout est refusé et la boîte dit quoi
  corriger. À chaque enregistrement des paramètres, Varians propose de
  déclarer les témoins du projet absents de la <listWit>.
• Fenêtre sans témoin : pas de colonne de témoins, « Aucun témoin » dans la
  barre d'état. Viewer web : le texte seul (texte établi), sans
  fac-similé.
• Coloration : un commentaire sur plusieurs lignes est coloré en entier.
• Projet rouvert (projets récents, démarrage, Ouvrir un projet) : le
  document qui était affiché l'est de nouveau, et le curseur de chaque
  document reprend sa ligne et sa colonne (fin de ligne si elle a
  raccourci, dernière ligne si le fichier a raccourci). Places mémorisées
  par projet dans les réglages (projectView/…/cursorPlaces), à la fermeture
  de la fenêtre et avant un rechargement.

VARIANS V0.9.4.2 — GROS FICHIERS ET DÉMARRAGE

• Au-delà de 20 Mo, Varians demande avant d'ouvrir un fichier dans
  l'éditeur (« Annuler » par défaut) : au démarrage, pour « Ouvrir un
  projet… », les projets récents et l'accueil (l'édition et ses parties
  incluses), et au premier affichage d'un document ou d'une partie.
  Varians charge un fichier en entier : 30 Mo prennent ~40 s et 1 Go ; un
  fichier de 700 Mo ne s'ouvrait jamais.
• Démarrage interrompu : si Varians a été fermé avant d'avoir fini de
  rouvrir le dernier projet (fenêtre jamais affichée), ce projet n'est pas
  rouvert au lancement suivant ; l'accueil le dit, et le projet reste dans
  « Réouvrir un projet récent… ». Avant, le même projet bloquait chaque
  lancement.

VARIANS V0.9.4.1 — CORRECTIONS

• Ctrl+Espace dans une liste de pointeurs (wit="#T1 #T3") : le curseur
  juste devant un pointeur, la valeur choisie s'insère devant lui
  (wit="#T2 #T1 #T3") au lieu de le remplacer ; les pointeurs déjà
  présents ne sont plus reproposés. Même règle pour la liste qui s'ouvre
  à la frappe.
• Pré-passage DOCX/ODT : une didascalie entre deux blocs ne répond plus
  qu'à une règle de la feuille ; Saxon signalait une règle ambiguë
  (XTDE0540) dans le journal de la transformation.
• Cache IIIF abîmé (iiif/<témoin>.manifest.json illisible) : le projet
  s'ouvre quand même ; le témoin garde les images de son cache
  d'alignement.
• Surface IIIF sans libellé : « Page n » compté à partir de 1.
• Générer le viewer web : le compte rendu donne le nombre de
  lignes du pivot sans ligne dans leur JSON d'alignement (l'ancien
  avertissement sur les pages absentes du cache ne pouvait plus rien
  signaler).
• Boîtes « Nouveau projet » et « Paramètres du projet » : leur titre
  donne la version courante.
• Code : docstrings des fonctions et classes publiques ; « témoin
  pivot » dans les commentaires.

VARIANS V0.9.4.0 — CHANGER LE SIGLE D'UN TÉMOIN

• Fichier → Paramètres du projet… → « Changer le sigle… » : le sigle
  d'un témoin (P devient P2) change d'un bloc partout où il est écrit —
  project.xml (témoin, pivot, pivots des textes, texte du viewer web,
  paramètres des scénarios, requêtes XPath), déclaration du <witness>,
  pointeurs #P de l'édition, de ses parties et des documents du projet,
  surfaces P-p0001 et leurs zones, JSON d'alignement ; fichiers et
  dossiers renommés (alignments/P.json, alignments/<texte>/P.json,
  images/P/, alto/P/, iiif/…). Aperçu d'abord (fichiers, nombre de
  changements, renommages, citations de l'ancien sigle à vérifier), copie
  .bak de chaque fichier, tout remis en état au moindre échec, et à la
  prochaine ouverture après un arrêt brutal (journal). Un sigle
  pris est refusé ; un échange passe par un sigle provisoire.
• Le sigle d'un témoin enregistré ne se change plus dans sa boîte
  « Modifier… », qui en faisait un nouveau témoin sans rien mettre à jour.
• Réglages d'affichage du témoin (ordre, hauteur, fenêtre détachée)
  reportés sur le nouveau sigle.

VERSION PRÊTE À L'EMPLOI (0.9.4.0, PUBLIÉE APRÈS LA VERSION)

• Archives sans Python à installer, pour Windows, macOS (Apple Silicon et
  Intel) et Linux, jointes aux releases par le workflow « Binaries »
  (packaging/, packaging/LISEZMOI.md) : PyInstaller, LISEZMOI en sept
  langues et textes des licences dans l'archive, empreinte SHA-256.
• Varians --self-test RAPPORT.json : vérification d'une installation
  (traductions, aide, ressources, projet, processus de validation et de
  transformation lxml et Saxon, fenêtre et son icône) ; la construction
  échoue si elle n'est pas entièrement réussie.
• Icône de Varians (le logo sur un carré blanc arrondi) pour l'exécutable,
  les fenêtres et la barre des tâches ; sous Windows, en mode source, la
  barre des tâches ne montre plus l'icône de Python.
• Aide ×7 et README : la version prête à l'emploi d'abord, puis Python.
• GitHub : formulaire « Signaler un problème / Report a problem » pour les
  testeurs (.github/ISSUE_TEMPLATE/signalement.yml).

VARIANS V0.9.3.4 — RED TEAM 2 : ROBUSTESSE ET COHÉRENCE

Compte rendu complet : docs/RED_TEAM.md, seconde partie.

• Grands documents : la frappe reste fluide (1 Mo : 130 → 10 ms par
  frappe) ; « Tout lister » ne fige plus la fenêtre ; recherche XPath et
  formateur linéaires ; l'aperçu automatique se fait hors du fil de la
  fenêtre ; les documents très imbriqués sont lus par l'aperçu, l'export
  web et les paquets DOCX/ODT/EPUB.
• Formateur : une espace insécable n'est plus prise pour un blanc ;
  xml:space lu dans l'arbre.
• Lignes du pivot : un <lb/> dans un commentaire, une CDATA ou une
  instruction n'est plus compté ; numérotation d'une édition en parties
  recalculée quand sa structure change.
• Fichiers abîmés : un JSON d'alignement illisible n'empêche plus d'ouvrir
  le projet (message traduit, avec l'endroit) ; U+2029 écrit &#x2029; à
  l'ouverture ; inclusions XInclude en éventail arrêtées.
• Cohérence des sorties, l'Édition critique faisant référence : <lb> des
  autres témoins selon la règle TEI dans le viewer ; fenêtre d'une
  variante du viewer comme l'apparat de l'Édition critique ; apparat dans
  une note, folios, hi, préliminaires et annexes dans l'Édition critique,
  le pré-passage DOCX/ODT et l'aperçu.
• Textes : formes plurielles de chaque langue ; plus de texte resté dans
  l'ancienne langue après un changement ; messages des conflits du
  <facsimile>, du squelette du pivot et des associations OCR traduits ;
  un témoin sans données pour le texte affiché le dit au bureau comme sur
  le web.

VARIANS V0.9.3.3 — RED TEAM : INTÉGRITÉ DES DONNÉES ET SÉCURITÉ

Compte rendu complet : docs/RED_TEAM.md (pistes, corrections, tests,
limites connues).

• Texte exact : les espaces insécables (U+00A0) et U+2028 ne sont plus
  changés à l'enregistrement ; après un caractère hors du plan de base
  (𝔄), formatage, complétion, Ctrl+E, synchronisation… tombent juste.
• Enregistrer : un fichier modifié hors de Varians depuis sa lecture n'est
  plus écrasé sans un mot (Écraser / Recharger / Annuler) ; un encodage
  déclaré autre que UTF-8 est corrigé après accord ; droits et fins de
  ligne CRLF gardés ; un fichier en lecture seule n'est pas remplacé, et
  Varians le dit ; project.xml écrit de façon atomique avec copie .bak,
  ses commentaires et le choix du texte du viewer web gardés.
• Schémas et règles d'un document reçu : seul le site de la TEI
  (tei-c.org) est consulté sans accord, une question par autre site ; les
  règles Schematron s'exécutent sans réseau et n'écrivent aucun fichier ;
  celles prises hors du projet ne sont appliquées qu'avec accord ; F8
  repose les questions refusées ; le cache des schémas ne déborde jamais
  de son dossier.
• Vérifier une feuille XSLT ou des règles affichées ne consulte plus le
  réseau. Un scénario Saxon n'écrit que dans le dossier de son résultat.
• Sorties : le viewer web ne peut plus exécuter de script venu du texte ;
  l'Édition critique ne garde que des liens sûrs ; les libellés IIIF sont
  affichés en texte brut ; l'export web ne copie que de vraies images, et
  une image IIIF file:// n'est plus lue.

VARIANS V0.9.3.2 — FRAPPE PLUS RAPIDE AVEC DES FAC-SIMILÉS

• Frappe dans une édition dont les pages ont des tei_surface_id : à chaque
  pause de la frappe, la synchronisation des témoins relisait les folios
  de chaque témoin (libellé de chaque page, avec le chemin de son image
  résolu sur le disque ; tout le document analysé une fois par témoin ;
  liste des folios du panneau reconstruite), puis tout le texte jusqu'au
  curseur pour chaque témoin suivi par pages. Désormais : libellés des
  pages calculés une fois par liste de pages ; folios lus dans le seul
  <facsimile>, une fois pour tous les témoins et seulement quand il
  change ; liste d'un panneau reconstruite seulement si ses folios
  changent ; <pb> lus une fois par texte. Sur un essai de 700 Ko, trois
  témoins de 300 pages : environ 90 ms par frappe avant, 11 ms après ;
  déplacer le curseur sans modifier le texte : 20 ms avant, 0,2 ms après
  (Linux ; davantage sous Windows, où la résolution des chemins coûte
  plus).
• Un texte momentanément mal formé hors du <facsimile> (balise en cours
  de frappe) ne fait plus disparaître les zones des folios (1v/2r d'une
  double page) de la liste du panneau ; un <facsimile> mal formé ramène
  toujours aux seules surfaces.

VARIANS V0.9.3.1 — THÉÂTRE, LEÇONS HORS <LEM>, AIDE REFAITE

• Théâtre : chaque réplique (<sp>) est un bloc, son locuteur (<speaker>) en
  tête, en petites capitales, dans le viewer web, l'aperçu (Vue XSLT / CSS)
  et l'Édition critique. Une didascalie (<stage>) est partout entre
  parenthèses, en italique : un bloc entre deux répliques ou deux
  paragraphes, une ligne dans une strophe, dans la phrase quand elle est
  dans un paragraphe ; les parenthèses touchent son texte.
• Leçons hors <lem> : dans le texte établi, les leçons retenues faute de
  <lem> (celles qui restent à trancher) peuvent être surlignées en jaune.
  Viewer web : case « Leçons hors <lem> » de l'en-tête ; son état de départ
  se choisit dans la boîte « Générer viewer web » et se garde dans
  project.xml (<webViewer highlightNonLem="true">). Édition critique : case
  « Surligner les leçons hors <lem> » de la page, cochée au départ par le
  paramètre surligner-hors-lemme. Dans la boîte d'un scénario, les
  paramètres oui/non de l'édition critique sont des cases à cocher.
• Textes des feuilles livrées dans la langue de l'interface : Édition
  critique (titres, phrases, infobulles, messages d'erreur), apparat en
  notes des scénarios DOCX et ODT, Vue XSLT / CSS (infobulles, « [lacune] »,
  « page »). Ils viennent des catalogues i18n (clés publication.*, 7
  langues) ; Varians passe à la feuille, sauf si le scénario les fixe,
  langue (la langue de l'interface ; ${langue} dans une valeur) et
  catalogues (l'adresse de ses catalogues). Le scénario « Édition
  critique » a un paramètre langue, choisi dans une liste (« Langue de
  l'interface », puis chaque langue) pour publier dans une autre langue.
  Les abréviations latines de l'apparat (om., add., lacuna incipit et
  desinit, sic) restent en latin. Sans catalogue (langue inconnue, copie
  hors de Varians), les textes sont en français, comme le repli .NET de
  l'aperçu.
• Correction : dans la liste ouverte en tapant « # » dans un attribut de
  référence (@wit, @ref…), et dans celle des noms d'attributs, Entrée ou
  Tab insèrent l'entrée choisie avec les flèches ; ils inséraient toujours
  la première de la liste (un mauvais témoin dans @wit, sans avertissement).
  Dans la boîte de Ctrl+Espace, comme dans celle de Ctrl+E, ↓ dans le champ
  de filtre passe à la liste et descend d'une entrée (la première étant
  présélectionnée, la deuxième) ; Tab passe à la liste sans changer
  d'entrée.
• Menu Aide : « Guide des éléments TEI » (les éléments de TEI P5 sur le
  site du TEI Consortium), entre « Dictionnaire de Latin » et « Aide du
  logiciel », entre deux séparateurs.
• Aide refaite, dans les 7 langues : présentation, démarrage rapide, notions
  clés, puis un chapitre par tâche (projets, édition, validation, aperçu,
  témoins, apparat, parties, viewer, publication, référence) ; elle
  n'annonce plus les versions (cet historique en tient lieu).
• README.txt ne présente plus que le logiciel, son installation et son
  lancement ; l'historique des versions est ici.

VARIANS V0.9.3.0 — TEXTE DE LECTURE DU VIEWER WEB

• Le viewer web lit tous les textes de l'édition : <front>, <body> et
  <back>, et chaque texte d'un <group> (auparavant, le premier <body>
  seulement). Des préliminaires ou des annexes sans titre s'intitulent
  « Préliminaires » ou « Annexes » (7 langues).
• Titres comme dans l'aperçu et l'Édition critique : une division est
  titrée par son premier <head>, sinon par son @n ; son @xml:id n'est plus
  pris pour un titre (les sermons du jeu d'essai n'ont plus de titre
  « RLS 184 »). Le sommaire liste les divisions titrées, en retrait sous la
  division titrée qui les contient.
• Mise en forme : chaque <lg> est une strophe, chaque <l> sur sa ligne et
  son @n en marge ; les <head> sont des titres ; une liste garde ses
  sous-listes (elle n'est plus fondue dans l'entrée qui la contient) ; un
  <table> est un tableau (légende, en-têtes @role="label", cellules
  fusionnées par @cols et @rows, défilement horizontal s'il est large) ;
  <figDesc> est une légende ; une <note> placée entre deux paragraphes est
  un repère, masqué avec les notes (son texte ne se mêle plus à celui de
  l'édition).
• Texte, comme « Édition critique » : un <choice> montre une forme (corr,
  reg, expan, sinon sic, orig, abbr), l'autre en infobulle ; <del> et
  <surplus> sont barrés, <add> souligné de pointillés, <supplied> entre
  crochets ; <gap> donne « […] », sa raison et son étendue en infobulle.
  Les leçons d'un <rdgGrp> sont lues. <hi rend> : exposant, indice,
  souligné. Le texte prend sa langue (@xml:lang), qui règle la césure.
• La recherche, la synchronisation avec les fac-similés et les lacunes
  portent sur tout le texte affiché : titres, vers, entrées de liste,
  cellules. Un clic sur un vers ou une cellule ouvre sa ligne.
• Feuille de l'aperçu (tei-to-html.xsl, scénario « Édition HTML ») et
  « Édition critique » : tableaux avec légende, en-têtes et cellules
  fusionnées ; le crayon ✎ d'un tableau entre dans sa légende.
• Références des citations : dans l'aperçu de la Vue XSLT / CSS, le <ref>
  d'une <cit> (autrefois omis) suit la citation, entre chevrons et en gris.
  Dans « Édition critique » et le viewer web, le <ref> d'une
  <cit type="bible"> est entre chevrons ; celui d'une autre <cit> est une
  note (dans l'Édition critique, appelée par une lettre comme les autres
  notes ; dans le viewer, un rond « n »). Un <ref> hors d'une <cit> ne
  change pas.
• Feuille de l'aperçu (tei-to-html.xsl, scénario « Édition HTML »), comme
  « Édition critique » : une forme d'un <choice> (corr, reg, expan, sinon
  sic, orig, abbr), les autres en infobulle ; <sic> signalé ; <del> et
  <surplus> barrés, <add> souligné ; <supplied> entre crochets ; <gap>
  « [lacune : étendue] » ; <space>. <hi rend> : gras, souligné, exposant,
  indice, petites capitales ; <emph>, <title>, <foreign> en italique.
• Le crayon ✎ de l'aperçu est un petit signe gris, et non plus un lien
  bleu souligné : ses règles de style, ajoutées après la CSS du projet,
  étaient ignorées par Qt.
• Un résultat de recherche XPath sélectionné dans la source reste
  sélectionné en passant à la Vue XSLT / CSS, même s'il contient un apparat
  ou s'il s'agit d'un paragraphe entier (seule la position était gardée).
  Revenir à la source sans avoir changé la sélection de l'aperçu rend la
  sélection de départ.
• Apparat d'« Édition critique » et des scénarios DOCX et ODT : tout texte
  qui ne vient pas d'un témoin est en italique (sigles, om., add., lacuna
  incipit et desinit, commentaires) ; les leçons restent en romain, même
  un <sic> (suivi de « sic » en italique), une citation ou une mise en
  relief.
• « Sigles des témoins » (Édition critique) et viewer web : un élément du
  <witness> qui ne contient que le sigle (<abbr>, <label>…) n'est plus
  répété dans le libellé (« P Paris… » et non « P PParis… »).
• Vue XSLT / CSS : une strophe (<lg>) est un seul bloc en retrait, ses
  vers séparés par des retours à la ligne ; auparavant, l'aperçu (Qt), qui
  ne regroupe pas des blocs imbriqués, en faisait autant de paragraphes.
  Varians donne ce retrait même avec la CSS d'un projet créé par une
  version antérieure ; la CSS du projet le remplace si elle a une règle
  .lg. Dans un navigateur, chaque vers reste un bloc (tei.css).
• Choix du texte du viewer : « Générer viewer web » demande d'abord le
  texte affiché, soit le texte établi (le <lem>, à défaut la leçon du
  témoin choisi, comme « Édition critique » ; désormais par défaut), soit
  le texte du témoin choisi, même quand il n'est pas le <lem> (sa
  transcription reconstituée). Le témoin choisi est par défaut le pivot de
  chaque texte. Là où il n'a pas de leçon (aucune leçon de l'<app> ne le
  nomme), le texte de repli est grisé et encadré, avec une infobulle
  « Pas de leçon de … ici » (« ∅ » s'il est vide) ; une omission
  (<rdg wit="#T2"/>) n'est pas signalée. L'en-tête du viewer et le compte
  rendu en donnent le nombre. La synchronisation suit toujours les lignes
  du pivot (lignes de sa leçon non affichée réparties dans le texte
  affiché ; repère invisible si le témoin omet le passage). Le choix est
  gardé dans project.xml : <webViewer text="established|witness"
  textWitness="T2"/> ; generer_viewer_web.bat le suit.
• Le code propre au corpus de Troyes a été retiré du générateur du viewer.
  Le format de project.xml est inchangé ; un viewer déjà exporté doit être
  exporté de nouveau.

VARIANS V0.9.2.9 — ÉLÉMENTS MODIFIABLES COMME FRAGMENT

• Vue XSLT / CSS : le crayon ✎ n'est plus réservé aux paragraphes. Il
  ouvre dans l'éditeur de fragment chaque bloc posé dans une division du
  <body> : tout élément des classes TEI model.divPart (<p>, <ab>, <lg>,
  <l>, <sp>…) et model.inter (<list>, <table>, <quote>, <cit>, <bibl>…),
  ainsi que <head>, <figure> et <note>, sauf s'il est dans un autre
  élément de cet ensemble (un <lg> a son crayon, ses <l> non ; un <p> a
  le sien, sa <quote> ou sa <note> non). F2, le fragment et les reports
  de sélection entre la source, l'aperçu et le fragment suivent la même
  règle.
• Les classes sont lues dans le schéma RELAX NG du projet, tel que la
  validation l'a trouvé : une personnalisation ODD est suivie. À défaut,
  Varians prend la liste de TEI P5 4.10.2.
• Varians place lui-même les crayons, quelle que soit la feuille XSLT de
  la vue : une feuille enveloppe importe celle-ci, et chaque crayon porte
  le rang exact de son élément. Un élément que la feuille n'affiche pas
  n'a pas de crayon. Le XML du projet n'est pas touché.
• L'étiquette du fragment nomme l'élément ouvert (« Fragment TEI · <lg>
  3/40 ») ; les messages du crayon et du fragment parlent d'éléments.
• La feuille livrée avec Varians (rendering/tei-to-html.xsl) affiche les
  vers (chaque <l> sur sa ligne, chaque <lg> en bloc), les <head> en
  titre, les <list> en liste et les <figure> en bloc ; tei.css, copiée
  dans les nouveaux projets, les met en forme. Le scénario « HTML » gagne
  ces mises en forme. Le format de project.xml est inchangé.
• Listes, dans cette feuille comme dans « Édition critique » : une liste
  est numérotée si elle porte @rend="numbered" ou @type="ordered" (ou
  « numbered ») ; le titre (<head>) d'une liste est placé avant elle (dans
  l'Édition critique, il était écrit dans la liste HTML).
• Feuille de la vue, comme « Édition critique » : une division est titrée
  par son premier <head>, sinon par son @n ; son @xml:id n'est plus pris
  pour un titre. Le sommaire de l'aperçu liste les divisions titrées, par
  niveaux (une division sans titre laisse passer les siennes) ; leur ancre
  est leur @xml:id, sinon un identifiant produit. L'en-tête ne montre plus
  que le titre de l'édition (plus la ligne date · langue de <msContents>),
  et la langue de la page vient de @xml:lang de <text> ou de <TEI>.

VARIANS V0.9.2.8.2 — SIGLES DES TÉMOINS, CRAYON ET F2, PROJET DE TEST

• Sigle d'un témoin : Fichier ▸ Paramètres du projet accepte un sigle qui
  n'est pas un identifiant XML (« 1760 », « T 2 »). Varians en tire
  l'identifiant (xml:id, cible de @wit et @edRef), montré sous le champ :
  chaque caractère interdit devient « _ », et un « _ » précède un sigle
  qui ne commence pas par une lettre (« 1760 » → _1760, « T 2 » → T_2).
  Le sigle est ce que Varians affiche partout ; il est gardé dans
  project.xml (attribut facultatif siglum, seulement pour un tel témoin)
  et, dans la TEI créée avec le projet, dans <idno type="siglum">. Les
  feuilles livrées (aperçu, Édition critique, apparat en notes) et le
  viewer web montrent ce sigle à la place de l'identifiant. Deux sigles
  qui donnent le même identifiant sont refusés. Un projet existant ne
  change pas.
• Un témoin ajouté dans Fichier ▸ Paramètres du projet reçoit son
  <witness> (et, s'il y a lieu, son <idno type="siglum">) à la fin de la
  <listWit> existante de l'édition, dans le style de celle-ci, avec une
  copie .bak. Varians ne crée jamais de <listWit> : sans elle, l'édition
  ne change pas. La boîte « paramètres enregistrés » dit ce qui a été
  ajouté, ou pourquoi rien ne l'a été.
• Marquer la page (et la couche <facsimile>, le découpage des folios, la
  préparation du pivot) accepte tout identifiant XML, en toute écriture
  (« Σ », « 伝本 ») ; l'identifiant de surface proposé garde ces
  caractères (« Σ-p0001 »). Débugger l'apparat suit la même règle.
• Vue XSLT / CSS : le crayon ✎ garde la sélection en cours de l'aperçu ;
  si elle est dans son paragraphe, elle est aussi sélectionnée dans
  l'éditeur de fragment. F2, dans l'aperçu, ouvre le paragraphe de la
  sélection (ou du curseur) dans l'éditeur de fragment. Un paragraphe
  ouvert dont les corrections ne sont pas appliquées n'est plus rechargé.
• Le projet de test passe dans tests/data/exemple ; tests/ est exclu des
  archives des publications GitHub (.gitattributes). Sans argument, le
  générateur du viewer demande un project.xml ; generer_viewer_web.bat
  reçoit le project.xml qu'on dépose sur lui.

VARIANS V0.9.2.8.1 — MENER L'ÉDITION OU FEUILLETER, DÉBUGGER L'APPARAT, CTRL+E

• Viewers des manuscrits : un bouton au livre ouvert, juste après ← → ⤺,
  décide si les flèches et le choix du folio de ce manuscrit mènent
  l'édition. Enfoncé (fond bleu-gris), ils déplacent aussi le curseur dans
  l'édition ; relâché, ils ne font que feuilleter le manuscrit. Par
  défaut, seul le bouton du témoin pivot est enfoncé : les flèches des
  autres témoins ne mènent plus l'édition (elles la menaient depuis la
  0.9.1.4). Le viewer suit toujours l'édition quand le curseur y bouge.
  L'état est retenu pour chaque manuscrit du projet (réglage local,
  project.xml inchangé).
• Aide ▸ Débugger l'apparat : troisième recherche, les <app> qui n'ont
  pas de <lem> (un <lem> dans un <rdgGrp> compte) ; elle reste
  disponible sans <listWit>.
• Ctrl+E : dans la liste, une entrée n'est surlignée que si on la choisit
  (clic, flèches, ou Tab / ↓ depuis le champ, qui sélectionnent la
  première). Entrée insère l'entrée surlignée, sinon le texte saisi ;
  retaper dans le champ efface le choix. Auparavant, le texte saisi
  l'emportait même quand une entrée était surlignée. Ctrl+Espace ne
  change pas.

VARIANS V0.9.2.8 — MENUS ÉDITER ET RECHERCHER, CHERCHER ET REMPLACER

• Deux menus après « Fichier » : « Éditer » (Annuler Ctrl+Z, Refaire
  Ctrl+Y, Couper, Copier, Coller, Sélectionner tout, Indenter le XML,
  Références ; sur le champ qui a le focus, sinon sur le XML) et « Rechercher » (Recherche
  simple Ctrl+F, Occurrence précédente Maj+F3, Occurrence suivante F3,
  Chercher et remplacer… Ctrl+H, Respecter la casse, Expressions
  régulières, Recherche XPath Ctrl+Maj+F). La barre d'outils garde ses
  boutons, sauf « Indenter » et « Références », qui ne sont plus que dans
  le menu Éditer.
• Respecter la casse et Expressions régulières : options du menu, reprises
  par les boutons « Aa » et « .* » près des champs de recherche du XML et
  du fragment, retenues d'une session à l'autre. Expressions de Python
  (module re), ^ et $ pour chaque ligne ; une expression incorrecte est
  signalée. La recherche de la vue XSLT / CSS ne change pas.
• Chercher et remplacer (Ctrl+H) : une barre sous l'éditeur XML, ou la
  ligne « Remplacer par » sous la recherche du fragment. « Remplacer »
  change l'occurrence surlignée puis passe à la suivante ; « Tout
  remplacer » s'annule d'un seul Ctrl+Z ; \1, \g<nom> et \n avec une
  expression régulière. Le texte cherché est pris tel quel, espaces
  compris ; remplacer une balise ouvrante ne touche pas sa fermante.
• Recherche dans l'aide : un champ en haut de la fenêtre d'aide (Ctrl+F),
  sans tenir compte des accents ni de la casse ; plusieurs mots : les
  sections qui les contiennent tous ; entre guillemets, l'expression
  exacte. La liste des sections trouvées, avec un extrait, mène à chacune ;
  les occurrences sont surlignées et se parcourent (◀ ▶, Entrée, F3).
• Tout lister (bouton près du champ de recherche, Rechercher ▸ Lister
  toutes les occurrences, Ctrl+Maj+L) : un panneau sous l'éditeur liste
  toutes les occurrences de la recherche du XML, avec ses options, chacune
  avec sa ligne et son contexte, le résultat surligné et centré (KWIC). Le
  document affiché, ou tout le projet (case « Tout le projet », colonne
  Document). Un clic mène à l'occurrence ; le panneau ouvert suit les
  recherches, les options, le texte et le document affiché.
• Onglets de documents : quand ils ne tiennent plus dans leur rangée, une
  flèche ▾ à sa droite déroule la liste de tous les onglets (le document
  affiché coché), puis « Choisir les documents affichés… ».
• Correction : l'occurrence trouvée est surlignée exactement, même après
  un caractère au-delà de U+FFFF.
• Voir l'aide (Rechercher et remplacer), avec un aide-mémoire des
  expressions régulières (., \d, \w, [...], *, +, ?, {2,4}, *?, |, (...),
  ^, $, \b, échappement par \) et des exemples pour la TEI.

VARIANS V0.9.2.7 — DOCX, ODT, EPUB, HTML EN PLUSIEURS FICHIERS, ÉDITION CRITIQUE

• Scénarios prédéfinis : les scénarios des TEI Stylesheets sont réunis
  dans un sous-groupe dépliable « TEI Stylesheets », replié au départ
  (sous-menu du bouton Transformer).
• Quatre formats de plus, avec les TEI Stylesheets : « TEI : HTML en
  plusieurs fichiers » (publications/tei/pages/index.html et une page par
  division et sous-division, splitLevel=1), « TEI : DOCX (Word) », « TEI :
  ODT (LibreOffice) » et « TEI : EPUB » (publications/tei/edition.docx,
  .odt, .epub). Varians fait l'archive (modèle du TEI-C, images locales
  avec leurs dimensions ; l'EPUB lit ses CSS dans la bibliothèque).
• DOCX et ODT : un pré-passage (rendering/apparat-en-notes.xsl) met
  l'apparat en notes de bas de page, d'après le témoin pivot :
  « leçon ] variante sigles », om., add., lacuna incipit, lacuna desinit ;
  les notes de l'éditeur sans @place deviennent des notes de fin ; seuls
  les folios du pivot restent (⟨12r⟩) ; les sauts de ligne des témoins se
  fondent dans le texte.
• Nouveau scénario prédéfini « Édition critique (HTML) »
  (rendering/edition-critique.xsl, Saxon, publications/edition-critique.html),
  d'après la feuille du kit d'édition critique, retouchée : témoin pivot
  par défaut (temoin-de-base=${pivot}), titres tirés du seul @n, folios du
  témoin choisi, lacunes nommées, apparat (chiffres) et notes (lettres) en
  deux séries, leçons des rdgGrp, une coupure par groupe de <lb>.
• Scénarios : « Format du résultat » (pages, docx, odt, epub) et
  « Pré-passage TEI → TEI » dans la boîte d'un scénario, écrits dans
  project.xml (attributs package et prepare) ; avec Saxon, les paramètres
  sont passés sans type (« false » pour un xs:boolean) ; ${pivot} et
  ${tei}/ dans leurs valeurs. Le paramètre temoin-de-base se choisit dans
  une liste : le témoin pivot en tête (« T1 (pivot) », enregistré
  ${pivot}), les autres témoins, « aucun ». Une feuille de Varians copiée
  dans le projet emporte les feuilles qu'elle inclut.
• Voir XSLT_SCENARIOS.md et l'aide (Édition critique, TEI Stylesheets).

VARIANS V0.9.2.6 — RÈGLES SCHEMATRON : FICHIERS INCLUS NON ENREGISTRÉS

• Fichiers inclus : un fichier inclus par un fichier de règles
  (sch:include, sch:extends, inclusions RELAX NG et XSD), ouvert dans
  Varians et modifié, est appliqué au document avec son texte, sans
  l'enregistrer, comme le fichier de règles lui-même depuis la 0.9.2.5.
  L'info-bulle de l'étiquette Schematron le nomme (« regles.sch (non
  enregistré : motifs.sch) ») ; une règle fautive y mène à sa ligne.
• Vérification d'un fichier .sch (F8) : elle lit de même les fichiers
  qu'il inclut, et elle est refaite au retour sur ce fichier quand l'un
  d'eux a changé (modifié, enregistré).
• La boîte « Règles Schematron du document » propose aussi les phases
  définies dans les fichiers inclus non enregistrés.
• Correction : Varians ne se fige plus en passant d'un long document,
  défilé (une partie de l'édition, par exemple), à un document court.
• Le format de project.xml ne change pas. Voir RELAXNG_VALIDATION.md.

VARIANS V0.9.2.5 — RÈGLES SCHEMATRON : TEXTE NON ENREGISTRÉ, PHASE, NORME 2020, XSD

• Règles non enregistrées : un fichier de règles ouvert dans Varians et
  modifié est appliqué au document avec son texte, sans l'enregistrer ;
  revenir au document après l'avoir modifié le fait valider de nouveau.
  L'info-bulle de l'étiquette Schematron le signale (« regles.sch, non
  enregistré ») ; défaire (Ctrl+Z) jusqu'à l'état enregistré revient aux
  règles du disque.
• Boîte « Règles Schematron du document » : un clic sur l'étiquette
  Schematron de la barre d'état, ou le bouton « Règles… » du panneau de
  validation, l'ouvre. Pour chaque fichier de règles déclaré, la phase se
  choisit dans une liste (phase par défaut, toutes les règles, phases du
  fichier) ; « Ajouter… » déclare un fichier, « Retirer » enlève une
  déclaration, « Ouvrir » affiche le fichier. Les changements sont écrits
  dans les <?xml-model?> du document (de l'édition si une partie est
  affichée), en une seule modification annulable.
• Norme 2020 et 2025 : la vérification et la complétion d'un fichier .sch
  acceptent sch:group, sch:rules, sch:library, sch:param au niveau du
  schéma, @as, @visit-each, @from et @when des phases, @schematronEdition,
  comme SchXslt2 (schéma livré complété, voir son LISEZMOI).
• XSD : les règles intégrées à un XSD déclaré comme Schematron comprennent
  celles des fichiers qu'il inclut ou importe (xs:include, xs:import), en
  local comme à distance (cache). La validation par un XSD n'est pas faite.
• Correction : au changement de langue, les en-têtes du panneau de
  validation ne se décalent plus (colonne Origine, depuis la 0.9.2.3).
• Le format de project.xml ne change pas. Voir RELAXNG_VALIDATION.md.

VARIANS V0.9.2.4 — PHASES ET FICHIERS SCHEMATRON

• Phases : une déclaration Schematron peut choisir sa phase, par l'attribut
  standard phase (comme dans Oxygen) :
    <?xml-model href="regles.sch" type="application/xml"
        schematypens="http://purl.oclc.org/dsdl/schematron" phase="lecons"?>
  #ALL : toutes les règles ; #DEFAULT ou rien : la phase par défaut du
  fichier (defaultPhase), sinon toutes. Une phase inconnue est une règle
  incorrecte, avec la liste des phases du fichier. L'info-bulle de
  l'étiquette Schematron nomme la phase de chaque fichier de règles.
• Règles incorrectes (XPath fautif, phase inconnue, fichier introuvable ou
  mal formé) : une ligne chacune dans le panneau de validation, origine
  « Schematron (règles) », sans rendre le document invalide. Double-clic :
  le fichier des règles s'affiche à la ligne de la règle ; Varians propose
  d'ajouter aux documents du projet un fichier de son dossier qui n'en est
  pas encore un ; un fichier hors du projet ne s'ouvre pas (barre d'état).
• Après l'enregistrement d'un fichier de règles, le document est validé de
  nouveau dès qu'on revient à lui.
• Fichiers .sch dans Varians : « Ajouter un document XML, XSLT ou
  Schematron… » les accepte (copie dans xml/ d'un fichier hors du projet) ;
  « Nouveau fichier Schematron… » crée xml/regles.sch (préfixe tei, une
  règle d'exemple). Un fichier Schematron affiché est vérifié à la place de
  la validation RELAX NG (F8 « Vérifier les règles Schematron », affichage,
  frappe après F8, enregistrement) : bonne formation, structure d'après le
  schéma ISO Schematron livré (resources/schemas/schematron, complété de
  @severity), fichiers inclus, compilation de toutes les phases par Saxon ;
  chaque erreur à sa ligne. Ctrl+Espace propose ses éléments, attributs et
  valeurs (severity, role, queryBinding).
• Limites : phase choisie par la déclaration seulement ; l'édition est
  validée avec les règles enregistrées ; la vérification d'un .sch suit
  l'édition 2016 de la norme (+ @severity) ; ni Schematron 1.5, ni règles
  d'un XSD.
• Le format de project.xml ne change pas. Voir RELAXNG_VALIDATION.md.

VARIANS V0.9.2.3 — RÈGLES SCHEMATRON

• Varians applique désormais les règles Schematron, en même temps que la
  validation RELAX NG (ouverture, frappe, F8, enregistrement), dans le même
  processus séparé : celles qui sont intégrées au RNG employé (91 groupes
  dans tei_all.rng, celles d'une personnalisation ODD), qu'il vienne du
  <?xml-model?> ou des paramètres du projet, puis celles de chaque
  déclaration xml-model de type Schematron (fichier .sch ou RNG ; une
  adresse http est mise en cache comme un RNG distant). Les mêmes règles ne
  sont jamais vérifiées deux fois.
• Panneau « Validation RELAX NG et Schematron » : colonne Origine (XML,
  RELAX NG, XInclude, Schematron), niveau Information ; double-clic vers la
  ligne de l'élément, dans sa partie pour une édition assemblée. Niveau
  d'après @severity, sinon @role (warning, warn, nonfatal : avertissement ;
  info : information ; le reste : erreur).
• Une erreur Schematron compte comme une erreur RELAX NG : onglet orange,
  question « Document non valide » avant d'enregistrer. Un avertissement ou
  une information restent listés sans rendre le document invalide.
• Barre d'état : étiquette Schematron (✓, erreurs, messages, règles
  incorrectes, Saxon manquant, non vérifié), info-bulle avec les fichiers
  des règles et le détail d'une règle incorrecte (fichier, ligne, message) ;
  une règle incorrecte ne rend pas le document invalide.
• Moteur : SchXslt2 1.11.2 (David Maus, licence MIT), livré dans
  resources/schxslt2/ (voir son LISEZMOI), et Saxon (saxonche). Sans Saxon,
  seule la validation RELAX NG est faite.
• Les nouveaux projets déclarent aussi les règles Schematron de TEI All.
• Limites : règles évaluées en XPath 3.1 quel que soit leur queryBinding ;
  phase par défaut seulement ; ni Schematron 1.5, ni règles d'un XSD.
• Un document TEI jusqu'ici valide peut recevoir de nouveaux messages. Le
  format de project.xml ne change pas. Voir RELAXNG_VALIDATION.md.
• Un projet qui garde une copie des traductions (dossier i18n/) y garde
  l'ancien titre du panneau et l'ancien texte de la question
  d'enregistrement ; remplacer ces fichiers par ceux de Varians pour
  adopter les nouveaux.

VARIANS V0.9.2.2 — TEI STYLESHEETS

• Varians apporte les TEI Stylesheets, les feuilles XSLT du TEI Consortium
  (github.com/TEIC/Stylesheets), version 7.61.0 : installées au premier
  usage, une fois pour tous les projets, dans le dossier de données de
  l'utilisateur (Windows : %LOCALAPPDATA%\Varians\tei-stylesheets), elles
  marchent sans réseau. Voir resources/tei-stylesheets/LISEZMOI.md.
• Quatre scénarios prédéfinis, avec Saxon : « TEI : HTML », « TEI : texte »,
  « TEI : Markdown » et « TEI : LaTeX » publient l'édition (assemblée) dans
  publications/tei/. Le HTML reçoit la CSS des TEI Stylesheets, sans lien
  vers tei-c.org ; les textes ajoutés suivent la langue de l'interface.
  Dans un scénario, ${tei}/… désigne un fichier des TEI Stylesheets.
• Personnaliser : « Dupliquer… » un scénario TEI, puis « Ouvrir la
  feuille » crée dans xslt/ une feuille de personnalisation (xsl:import de
  l'adresse officielle des TEI Stylesheets, lue dans la version installée,
  comme dans Oxygen) ; ses paramètres et ses règles l'emportent sur ceux
  du TEI-C, qui ne sont jamais modifiés.
• Mises à jour : au lancement, au plus une fois par mois, Varians cherche
  une nouvelle version, sans rien dire s'il n'y en a pas ou sans réseau ;
  il ne l'installe qu'avec votre accord (Installer / Plus tard), avec une
  fenêtre de progression et Annuler. Fichier ▸ « TEI Stylesheets… » (et le
  bouton de la liste des scénarios) : version, origine, dossier, licence,
  « Rechercher une mise à jour ». Le journal d'une exécution donne la
  version employée.
• Licence des TEI Stylesheets : au choix, BSD à deux clauses ou
  CC BY-SA 3.0, © 2011–2020 TEI Consortium ; le fichier LICENCE les
  accompagne.
• Compte rendu d'une transformation : « Ouvrir le dossier » ouvre le
  dossier du résultat. Les boutons et textes standard des fenêtres
  (« Montrer les détails… », « Fermer »…) suivent la langue de l'interface.
• Plus tard : DOCX, ODT, EPUB, HTML en plusieurs fichiers.
• Le format de project.xml ne change pas. Voir XSLT_SCENARIOS.md.

VARIANS V0.9.2.1 — ÉDITER LES FEUILLES XSLT

• Une feuille XSLT s'ouvre comme un document du projet. Fichier ▸
  « Documents XML / XSLT du projet… », désormais juste sous « Paramètres du
  projet… », ▸ « Ajouter un document XML ou XSLT… » accepte .xsl et .xslt ;
  une feuille venue d'ailleurs est copiée dans le dossier xslt/ du projet
  (au même niveau que xml/), sans jamais remplacer un fichier.
  « Nouvelle feuille XSLT… » crée une feuille minimale 1.0 (lxml) ou 3.0
  (Saxon) dans xslt/.
• « Ouvrir la feuille », dans la liste des scénarios ou dans la boîte d'un
  scénario : affiche la feuille du scénario. Une feuille de Varians
  (${varians}/…) est d'abord copiée dans xslt/ ; une feuille hors du projet
  peut l'être aussi ; le scénario emploie alors la copie.
• Vérification « comme le RNG » : F8 devient « Vérifier la feuille XSLT » ;
  la feuille est compilée, sans être exécutée, avec le moteur de ses
  scénarios (sinon d'après sa version : 1.0 par lxml, une autre par Saxon),
  à son premier affichage, pendant la frappe une fois F8 utilisé, et à
  l'enregistrement. Erreurs avec leur ligne dans le panneau de validation
  (double-clic), barre d'état, couleur de l'onglet.
• Complétion (Ctrl+Espace) des éléments et attributs XSLT, avec le préfixe
  de la feuille, d'après le schéma RELAX NG d'XSLT 3.0 du W3C fourni avec
  Varians (resources/schemas/xslt30, licence BSD) ; XSLT 1.0 seul pour une
  feuille version="1.0".
• Les fichiers annexes d'une feuille (feuilles importées ou incluses,
  images, CSS, JS) sont à placer soi-même dans xslt/.
• Dans tout document, Ctrl+Espace complète un nom d'élément tapé juste
  devant une autre balise (<h devant </p>).
• Un projet qui garde une copie des traductions (dossier i18n/) y garde les
  anciens noms du sous-menu et de « Ajouter un document XML… » : remplacer
  ces fichiers par ceux du dossier i18n/ de Varians.
• Le format de project.xml ne change pas. Voir XSLT_SCENARIOS.md.

VARIANS V0.9.2.0 — SCÉNARIOS DE TRANSFORMATION XSLT

• Fichier ▸ « Scénarios de transformation… » : des scénarios nommés,
  enregistrés dans project.xml (<transformations>), appliquent une feuille
  XSLT à l'édition (assemblée si elle a des parties), au document affiché
  ou à un fichier, et écrivent le résultat dans un fichier (édition HTML,
  index, XML transformé…). Ajouter, Modifier, Dupliquer, Supprimer, Aperçu,
  Exécuter. Le viewer web n'est pas touché.
• Scénarios prédéfinis fournis par Varians : pour l'instant « Édition HTML
  (feuille de Varians) » ; « Dupliquer… » le copie dans le projet pour
  l'adapter. (Les scénarios des TEI Stylesheets viendront ensuite.)
• Deux moteurs : XSLT 1.0 (lxml) et XSLT 3.0 (Saxon-HE, paquet saxonche),
  désormais installé avec Varians : installer_dependances.bat, ou
  pip install -r requirements.txt.
• Un scénario : source, moteur, feuille, CSS facultative (copiée à côté du
  résultat ; son nom est passé à la feuille par le paramètre css),
  résultat (remplacé à chaque exécution ; jamais une source du projet),
  paramètres (chaînes). Avec Saxon, xsl:result-document peut écrire
  d'autres fichiers, seulement dans le dossier du résultat.
• Bouton « Transformer ▾ » à côté de « Générer viewer web » : un clic
  relance le dernier scénario (Ctrl+Shift+T), la flèche donne la liste.
  Varians enregistre d'abord ce que le scénario lit ; la transformation
  tourne dans un processus à part (Annuler). Compte rendu avec « Ouvrir »
  et journal (moteur, paramètres, xsl:message, lectures réseau, écritures
  refusées) ; une erreur indique son fichier et sa ligne, et laisse le
  résultat précédent intact. L'aperçu s'ouvre depuis un dossier temporaire.
• Une feuille peut lire tout fichier local et le réseau (http, https) ;
  elle n'écrit que son résultat. Voir XSLT_SCENARIOS.md.

VARIANS V0.9.1.7 — ONGLETS DES DOCUMENTS

• Onglets des documents : l'onglet du document affiché se distingue
  nettement (fond blanc, filet bleu en haut, nom en gras) ; les autres sont
  en retrait, sur un fond plus sombre. La couleur d'un document mal formé
  (rouge) ou non valide (orange) reste visible, même sur l'onglet courant.

VARIANS V0.9.1.6 — EXPORT WEB D'UNE ÉDITION ASSEMBLÉE

• « Générer viewer web » exporte toute l'édition en parties (XInclude) :
  le texte des parties est dans le viewer, et les lignes du pivot y sont
  comptées d'une partie à l'autre, comme dans la fenêtre. Une édition en un
  seul fichier est exportée avec les mêmes données qu'avant.
• Textes synchronisés à part : chacun garde son pivot et ses JSON
  (alignments/s02/). Quand la ligne choisie y passe, chaque panneau montre
  son témoin dans ce texte (ses lignes, ses pages depuis sa page de départ,
  ou « Pas d'alignement de ce témoin pour ce texte. ») ; le zoom et les
  cadres restent. Les boutons de l'en-tête parcourent toutes les lignes
  dans l'ordre de lecture, d'un texte à l'autre.
• Les flèches ← → de tout panneau du viewer mènent le texte, comme dans la
  fenêtre : le témoin avance dans son propre ordre, d'une partie ou d'un
  texte à l'autre ; un témoin par pages mène par ses <pb>, sa liste de
  folios aussi, ou par son <locus from> ; un panneau absent va au texte
  suivant ou précédent qui a ce témoin ; ⤺ ramène sur la ligne reliée. Les
  messages de la barre d'état (début ou fin du manuscrit, ligne non reliée,
  page non située, place incertaine) s'affichent sous le titre du viewer.
• Lacunes : les bandeaux de la fenêtre sont dans le viewer ; une lacune
  continue d'une partie à l'autre, un texte à part repart sans lacune.
• Pour une édition en un seul fichier aussi : les flèches de tout panneau
  et la liste des folios mènent le texte (elles ne faisaient que
  feuilleter), et les lacunes ont leurs bandeaux. Deux corrections : un
  <pb> sans @facs trouve son folio par son nom même quand l'image porte le
  même nom ; un clic retient la position du fragment cliqué, et non le
  début de sa ligne. Régénérez le viewer pour en bénéficier.
• Avant l'export, Varians enregistre l'édition, ses parties modifiées et le
  fragment non appliqué d'une partie (un échec annule l'export) ; la
  question « Exporter quand même » disparaît. Le compte rendu de l'export
  liste les problèmes d'assemblage (partie introuvable…).
• Limites : la précision des positions est celle des fragments de texte
  affichés ; un <pb> ou un <lb> dans une leçon non retenue ou dans une note
  n'est pas vu par le viewer ; « État des témoins… », « Actualiser les
  synchronisations… », « Marquer la page » et « Double page… » restent
  propres à la fenêtre. Format des données : WEB_VIEWER_ASSEMBLED.md.
• Taille et durée de l'export : inchangées pour une édition en un seul
  fichier (projet exemple : 0,8 s, 5,2 Mo, dont 17 Ko pour le nouveau
  module) ; pour le jeu d'essai « corpus » (3 textes, 3785 lignes, 5
  témoins), 1,4 s et 7,4 Mo, dont 1 Mo de texte, qui manquait, et 1,1 Mo
  pour le parcours des témoins.

VARIANS V0.9.1.5 — VUE XSLT / CSS D'UNE ÉDITION ASSEMBLÉE

• Dans une édition en parties (XInclude), la Vue XSLT / CSS n'est plus en
  lecture seule ; elle s'utilise comme pour une édition en un seul fichier
  et montre toujours toute l'édition. Elle reste ouverte quand une partie
  est affichée ; seul un document auxiliaire la referme.
• Édition par fragment : le crayon ✎ ouvre un paragraphe tel qu'il est
  écrit dans le fichier qui le contient (l'étiquette nomme ce fichier,
  « Fragment TEI · paragraphe 7/12 · s03.xml »). Le fragment appliqué est
  écrit dans ce fichier, même s'il n'est pas affiché ou n'a jamais été
  ouvert : « * » sur son onglet, une seule annulation dans la partie. Le
  fichier doit rester bien formé. Ctrl+S dans le fragment enregistre ce
  fichier, puis le document affiché s'il est modifié.
• Un clic sur une ligne de l'aperçu place le curseur dans le fichier qui la
  contient, dont l'onglet s'ouvre ; les témoins suivent, avec la
  numérotation propre d'un texte synchronisé à part. Table des matières et
  recherche dans l'aperçu : de même.
• Sélections : une chaîne sélectionnée dans l'aperçu est sélectionnée, de
  retour dans l'onglet XML source, dans la partie qui contient le texte, à
  la même occurrence du même paragraphe ; sans sélection, le curseur va à
  la ligne affichée. Inversement depuis une partie ou l'édition. Entre
  l'aperçu et l'éditeur de fragment, comme pour un seul fichier.
• Limites : un paragraphe qui contient lui-même un xi:include s'édite dans
  le fichier de sa balise ; l'export web ne contient pas encore les
  parties (prochaine étape).
• Sous l'aperçu, le nombre de lignes du témoin pivot cliquables est de
  nouveau donné : les versions précédentes disaient, à tort, que la XSLT ne
  produisait pas de marqueurs de ligne (ses repères portent un caractère
  invisible que le décompte n'acceptait pas ; les repères, eux,
  fonctionnaient).
• Éditeur de fragment : si la place manque, la case « Retour automatique à
  la ligne » se raccourcit (son texte reste dans sa bulle d'aide), et
  l'étiquette du fragment reste lisible en entier.
• Tests GUI : les fenêtres de test sont détruites après chaque test (la
  mémoire des serveurs GitHub s'épuisait) ; les appels différés de la
  fenêtre (call_later) ne s'exécutent plus après sa destruction.

VARIANS V0.9.1.4 — SUIVRE UN MANUSCRIT DANS SON PROPRE ORDRE

• Les flèches de tout panneau de témoin mènent l'édition, et non plus
  seulement celles du pivot : le témoin avance dans son propre ordre, et le
  curseur de l'édition va au passage correspondant, dans la bonne partie ou
  le bon texte ; les autres témoins suivent le pivot. Une ligne non reliée
  au pivot laisse l'édition sur la ligne reliée qui la précède. Avec un
  document auxiliaire affiché, les flèches feuillettent seulement le
  témoin.
• D'un texte à l'autre : au bout d'un texte, les flèches passent au texte
  suivant dans le manuscrit, numérotation continue ou texte synchronisé à
  part. Le pivot fait de même : un pivot commun à plusieurs textes se
  parcourt d'un seul tenant.
• Témoins par pages : les flèches et la liste des folios mènent l'édition à
  la page choisie (sa première ligne dans un JSON du témoin, sinon son <pb>,
  sinon le début du texte dont le <locus from> est cette page ; sans repère,
  l'édition reste et un message le dit).
• Panneau d'un témoin absent du texte affiché : ses flèches mènent au texte
  suivant ou précédent qui a ce témoin.
• Ordre des textes dans un manuscrit : déduit de ses pages (images déclarées,
  sinon pages communes à ses JSON, sinon <locus from> ou foliotation) ; un
  texte qui ne s'y rattache pas garde sa place dans l'ordre de l'édition.
  « Affichage → État des témoins… » donne cet ordre pour chaque manuscrit et
  signale une place incertaine.
• L'export web ne contient pas encore les parties ni les lacunes (étape
  suivante : Vue XSLT / CSS et export web de l'édition assemblée).

VARIANS V0.9.1.3 — LACUNES DES TÉMOINS, TÉMOINS PAR PAGES DANS UN TEXTE À PART

• Lacunes : le passage qu'un témoin n'a pas s'encadre par <lacunaStart/> et
  <lacunaEnd/>, placés, comme le veut la TEI, dans une leçon : le témoin est
  celui du <rdg> ou du <lem> qui les contient
  (<app><lem wit="#T1"/><rdg wit="#T2"><lacunaStart/></rdg></app>), ou,
  dans une leçon de plusieurs témoins, celui de leur propre @wit
  (<rdg wit="#T2 #P">… <lacunaStart wit="#P"/></rdg>). Hors d'une leçon,
  <lacunaStart wit="#T2"/> est reconnu aussi, mais la validation TEI le
  signale comme une erreur.
  Dans une lacune, le panneau du témoin garde la ligne (ou la page) où son
  texte s'interrompt, avec un bandeau « Lacune ». Pendant une lacune du
  pivot, les témoins par lignes restent sur sa dernière ligne, avec un
  message ; les témoins par pages continuent de suivre leurs <pb>.
• « Débugger l'apparat » : « <app> incomplets » n'attend plus de leçon d'un
  témoin dans sa lacune (XPath 1.0 ordinaire, comme avant).
• Textes synchronisés à part : un témoin sans JSON pour un texte, mais qui
  a ce texte (un <pb edRef> dans le texte, ou un <locus target> dans son
  <witness>), y suit ses pages au lieu du message d'absence. Avant son
  premier <pb> dans le texte : sa page de départ, le @from de son <locus>,
  sinon la page qui précède celle de ce premier <pb>, dans l'ordre de ses
  pages. « Marquer la page » y fonctionne aussi.
• Tests : deux tests de délai de la validation, trop sensibles à la
  vitesse des machines GitHub, ont été rendus plus robustes.
• L'export web ne montre pas encore les lacunes ni les parties.

VARIANS V0.9.1.2 — SÉLECTIONS PARTAGÉES ENTRE L'APERÇU ET L'ÉDITEUR DE FRAGMENT

• Vue XSLT / CSS : le crayon ✎ ouvre un paragraphe dans l'éditeur de
  fragment sans déplacer les images des témoins ; un clic sur le texte de
  l'aperçu les synchronise toujours.
• L'éditeur de fragment ouvert, une chaîne sélectionnée dans ce paragraphe
  de l'aperçu (glisser, double-clic) est aussi sélectionnée dans l'éditeur
  de fragment, qui prend le focus : le passage à corriger est trouvé tout
  de suite. Une sélection dans un autre paragraphe ne change rien ; on
  ouvre ce paragraphe par son crayon.
• Inversement, une sélection faite dans l'éditeur de fragment est
  sélectionnée dans l'aperçu, qui défile jusqu'à elle ; le focus reste dans
  l'éditeur. Même occurrence d'un mot répété, y compris d'un mot coupé par
  un <lb break="no"/>.
• Le report d'une sélection entre les onglets Source et XSLT / CSS est
  inchangé, et désormais vérifié par des tests qui l'exécutent. Pour une
  édition en parties, l'aperçu reste en lecture seule : ce report et
  l'éditeur de fragment y viendront avec l'édition par fragment de
  l'édition assemblée.
• Réalisé en V0.9.1.3 : les lacunes et les témoins par pages dans un texte
  synchronisé à part ; le parcours d'un manuscrit dans son propre ordre
  vient en V0.9.1.4.

VARIANS V0.9.1.1 — TEXTES SYNCHRONISÉS À PART, MODE D'EMPLOI XINCLUDE

• Corpus dont les textes ne sont pas transmis par les mêmes témoins : dans
  une édition en parties, un texte qui a son dossier d'alignements est
  synchronisé à part. Un JSON par témoin et par texte, au format habituel :
  alignments/s02/B.json pour xml/sermons/s02.xml (le dossier porte le nom du
  fichier du texte, sans extension). Rien à déclarer ; les autres textes
  suivent la numérotation continue (V0.9.1.0).
• Pivot propre à un texte : <parts><part name="s02" base="B"/></parts>
  dans project.xml, écrit à la main ; Varians le garde quand on enregistre
  les paramètres du projet.
• Quand un tel texte est affiché, les panneaux des témoins prennent ses
  alignements et son pivot ; disposition, zoom et fenêtres détachées ne
  changent pas. Un témoin sans JSON pour le texte garde son panneau, avec
  « Pas d'alignement de ce témoin pour ce texte ». L'état de structure
  compte les lignes du texte ; un clic dans le pivot reste dans le texte.
• « État des témoins… » et « Actualiser les synchronisations… » portent
  sur le texte affiché ; le diagnostic liste les textes synchronisés à
  part, leur pivot, leurs témoins et les problèmes de leurs dossiers.
• Aide : nouveau mode d'emploi « Mettre en place une édition en parties
  (XInclude) » : organiser les fichiers, écrire les xi:include, déclarer
  les témoins, choisir la synchronisation de chaque texte, vérifier.
• Viendront en V0.9.1.3 : les lacunes, les témoins synchronisés par pages
  dans un texte synchronisé à part, le parcours d'un manuscrit dans son
  propre ordre. La V1.0 attendra les scénarios de transformation XSLT.
• Un projet sans dossier par texte est inchangé.

VARIANS V0.9.1.0 — SYNCHRONISATION DES TÉMOINS À TRAVERS LES PARTIES

• Pour une édition assemblée par XInclude (V0.9.0.0), les témoins se
  synchronisent de nouveau. Cas d'une collection découpée en fichiers par
  commodité : les lignes du pivot (<lb edRef="#pivot"/>) sont comptées dans
  l'ordre de l'édition assemblée, d'une partie à l'autre, comme dans une
  édition en un seul fichier ; les JSON d'alignement sont ceux d'aujourd'hui,
  un par témoin pour toute l'édition.
• Le curseur de l'édition ou d'une partie fait suivre les témoins ; un clic
  ou un défilement dans le pivot place le curseur dans la partie qui
  contient la ligne et ouvre son onglet (même masqué).
• Les témoins, leurs fenêtres détachées et l'état de structure restent
  affichés sur une partie ; l'état de structure et l'avertissement à
  l'enregistrement comptent les lignes de toute l'édition assemblée.
• Témoins en mode page : le dernier <pb> qui les concerne est cherché dans
  l'ordre de l'édition, y compris dans une partie précédente (page tenue à
  la jonction de deux textes). Les folios sont lus dans le <facsimile> de
  l'édition.
• Depuis une partie, « Marquer la page » insère le <pb> dans la partie et
  complète le <facsimile> de l'édition ; « Double page… » écrit ses zones
  dans l'édition. L'édition est alors modifiée sans être affichée (« * »
  sur son onglet).
• Condition : le pivot contient les textes dans l'ordre de l'édition ;
  Varians vérifie le nombre de lignes, pas leur ordre. Les autres témoins
  peuvent avoir un autre ordre ou ne pas avoir un texte.
• Limites : la synchronisation d'un corpus aux témoins variables (un JSON
  par texte, alignments/s02/B.json) viendra en V0.9.2.0 ; la Vue XSLT / CSS
  de l'édition assemblée reste en lecture seule, sans synchronisation par
  un clic ; l'export web ne contient pas encore les parties.
• Un projet sans xi:include est inchangé ; format de project.xml inchangé.

VARIANS V0.9.0.0 — ÉDITIONS ASSEMBLÉES PAR XINCLUDE

• Une édition peut inclure ses parties (un fichier par sermon, par
  exemple) selon la norme XInclude : <xi:include href="s01.xml"/> pour un
  fragment, ou xpointer="s02", "element(s02)", "element(/1/2/1/1)" pour un
  élément d'un document TEI complet. L'édition déclarée dans project.xml
  reste le document maître ; ses parties se déduisent de ses xi:include,
  sans autre déclaration. Une partie peut en inclure d'autres.
• Chaque partie a son onglet, nommé d'après son fichier, dans l'ordre
  d'inclusion. Elle s'édite et s'enregistre seule, avec son propre
  historique d'annulation ; la liste des parties est relue à chaque
  enregistrement. Renommer et Retirer ne concernent que les documents
  auxiliaires. « Enregistrer sous » dans un autre dossier avertit que les
  xi:include ne trouveraient plus les parties.
• Validation RELAX NG de l'édition assemblée, avec le schéma de l'édition
  et le texte non enregistré des parties : une colonne Document indique
  le fichier de chaque erreur, et un double-clic y mène. Partie absente
  ou mal formée, inclusion circulaire, xi:fallback, parse="text" : signalés
  à la ligne du xi:include. Chaque onglet prend la couleur de ses erreurs.
• Références : l'édition et ses parties forment un seul document. #id se
  cherche d'abord dans son propre fichier (en-tête compris), puis dans les
  autres parties ; F12, la commande Références et la complétion en
  tiennent compte. Dans une partie, la complétion prend le schéma de
  l'édition, et « Débugger l'apparat » les témoins de la partie (son
  <listWit>, sinon les <locus target> de l'édition, sinon ses @wit).
• Limites de cette version :
  - la synchronisation des témoins est suspendue pour une édition qui a
    des parties (navigation libre, état indiqué dans la barre d'état) ;
    elle viendra en V0.9.1.0 (numérotation continue) et V0.9.2.0 (un JSON
    de synchronisation par texte) ;
  - la Vue XSLT / CSS montre l'édition assemblée, parties comprises
    (texte non enregistré compris), mais en lecture seule : l'édition par
    fragment n'y est pas encore possible ;
  - l'export web ne contient pas encore les parties ; un message le dit
    avant l'export.
• Un projet sans xi:include est inchangé ; format de project.xml inchangé.

VARIANS V0.8.9.2 — VALIDATION RELAX NG SANS FIGER LA FENÊTRE

• La validation RELAX NG se fait désormais dans un processus séparé, que
  Varians lance au premier besoin. La première validation après le
  lancement compile le schéma (TEI_ALL : une dizaine de secondes) : la
  fenêtre reste utilisable pendant ce temps, et une petite lueur tourne
  dans la barre d'état, à côté de « RNG : validation en cours… ». Avant,
  l'application restait figée (« Ne répond pas » sous Windows).
• Le schéma compilé est gardé pour toute la session, même si l'on ouvre
  un autre projet.
• F8 (Valider RNG) et l'enregistrement attendent le résultat, en laissant
  la fenêtre s'afficher ; clics et frappes sont ignorés pendant cette
  attente. L'enregistrement garde donc sa vérification RELAX NG.
• Si ce processus ne peut pas être lancé, Varians valide lui-même comme
  avant, et le signale une fois dans la barre d'état.
• Compatible avec une future version autonome (PyInstaller, Nuitka…) :
  c'est Varians lui-même qui est relancé, avec l'option interne
  --relaxng-worker, sans interpréteur Python ni fichier .py à part.
• Aucun changement des résultats de validation, des données TEI, JSON,
  ALTO/PAGE, du viewer web ni du format de project.xml.

VARIANS V0.8.9.1 — DÉBUGGER L'APPARAT

• Aide ▸ Débugger l'apparat… : requêtes XPath toutes prêtes pour repérer
  les erreurs de l'apparat critique du document affiché, encodé en
  parallel segmentation (<app>, <lem>, <rdg>, <rdgGrp>, @wit="#A #B") :
  - <app> où un témoin est cité plusieurs fois (leçon ambiguë) ;
  - <app> incomplets (un témoin du <listWit> n'a pas de leçon ; pour un
    <app> imbriqué, les témoins de la leçon qui le contient) ;
  - <app> où un témoin choisi apparaît, ou n'apparaît pas, dans <lem> ou
    <rdg>, ou dans <rdg> seulement.
  Un <lem> sans @wit est réputé couvrir les témoins absents des <rdg>.
• Mes requêtes : requêtes XPath personnelles, nommées, enregistrées dans
  project.xml (élément <xpathQueries>, voir PROJECT_MANAGEMENT.md) et
  réutilisables à volonté.
• La requête est lancée dans le panneau XPath : un clic sur un résultat
  mène à l'<app>. C'est du XPath 1.0 ordinaire (préfixe tei:), que l'on
  peut copier dans d'autres outils XML.
• Limite : une version antérieure à 0.8.9.1 ouvre normalement un projet
  qui contient des requêtes, mais les efface si l'on y enregistre les
  paramètres du projet.
• Aucun changement des données TEI, JSON, ALTO/PAGE ni du viewer web.

VARIANS V0.8.9.0 — ONGLETS DE DOCUMENTS AFFICHÉS

• Affichage ▸ Choisir les documents affichés… : une case par document du
  projet (Édition, documents auxiliaires) et un ordre réglable (Monter,
  Descendre). Ce choix est mémorisé localement pour le projet ; project.xml
  n'est pas modifié.
• Clic droit sur un onglet : Masquer l'onglet, Renommer l'onglet…,
  Choisir les documents affichés…, Retirer le document du projet. Ces
  commandes portent sur le document de l'onglet cliqué, même s'il n'est
  pas affiché.
• Un document masqué reste dans le projet : ses modifications sont gardées
  et Varians propose de les enregistrer avant de quitter. F12, Ctrl+clic ou
  un double-clic dans le panneau « Références » qui y mènent font
  réapparaître son onglet, durablement.
• Le dernier onglet visible ne peut pas être masqué. À l'ouverture du
  projet, l'édition est affichée, avec son onglet.
• Renommer l'onglet… écrit le nom dans l'attribut label du <document>, dans
  project.xml (copie .bak) ; un nom vide revient au nom du fichier.
• Un projet qui ne compte que l'édition est inchangé : pas de rangée
  d'onglets, commande inactive.
• Aucun changement des données TEI, JSON, ALTO/PAGE, du viewer web ni du
  format de project.xml.

VARIANS V0.8.8.0 — RÉFÉRENCES ENTRE DOCUMENTS

• Références : dans un attribut pointeur (@ref, @corresp, @target, @who,
  @wit, @edRef…), « personnes.xml#bernard » désigne l'élément bernard du
  fichier personnes.xml, et « #bernard », comme en TEI standard, un élément
  du document lui-même. Les liens restent ainsi lisibles par tous les
  outils XML. Les adresses web ne sont pas traitées.
• Saisie : taper « # » dans la valeur ouvre d'elle-même la liste des
  identifiants (« personnes.xml#bernard — Bernardus »), limitée au type
  d'entrée attendu (persName/@ref → person, placeName/@ref → place…), @wit
  compris (témoins du <listWit>). Un identifiant d'un autre document est
  inséré sous la forme fichier.xml#id.
• rdg/@wit propose désormais, comme lem/@wit, les <witness> décrits dans la
  TEI (le <listWit>), que vérifie la commande « Références », et non plus la
  liste des témoins de project.xml. Un projet existant garde sa copie de
  rendering/custom-elements.xml : pour adopter cette règle, y remplacer
  source="witnesses" par source="ids" elements="witness". Entrée ou Tab insère, Échap ferme ;
  Ctrl+Espace reste disponible. custom-elements.xml : nouvelle source
  <values source="ids" elements="…"/> (voir CUSTOM_ELEMENTS.md).
• Navigation : F12, Ctrl+clic ou clic droit ▸ Aller à la cible affiche
  l'élément visé, même dans un autre document ; Alt+← (Revenir) ramène au
  point de départ. Une cible définie plusieurs fois est choisie dans une
  liste.
• Vérification : le bouton « Références » de la barre d'outils liste dans
  un panneau les références introuvables, ambiguës, vers un fichier absent,
  ou en forme courte (« #bernard ») alors que la cible est dans un autre
  document — avec la forme à écrire ; un double-clic y mène, « Vérifier à nouveau » relance la
  vérification. Elle n'empêche jamais d'enregistrer.
• Viewer web : les cases « Variantes » et « Notes » permettent au lecteur
  de masquer les marqueurs correspondants ; le navigateur mémorise le
  choix. Régénérez le viewer pour en bénéficier.
• Terminologie : « témoin pivot » remplace « manuscrit pivot » dans les
  sept langues, et le rôle s'appelle « Pivot » dans les paramètres du
  projet. Le pivot sert à la synchronisation, sans préjuger de sa place
  dans le stemma ni de son statut dans l'édition. project.xml est inchangé
  (role="base").
• Projets créés avant la V0.8.8.0 : leur dossier i18n/ contient une copie
  des traductions, prioritaire sur celle de Varians ; ils affichent donc
  encore « manuscrit pivot ». Pour adopter les nouveaux termes, supprimez
  le dossier i18n/ du projet (Varians emploie alors ses propres
  traductions) ou remplacez ses fichiers par ceux du dossier i18n/ de
  Varians. Si vous aviez personnalisé des messages, reportez-les ensuite.
• Aucun changement des données TEI, JSON, ALTO/PAGE ni du format de
  project.xml.

VARIANS V0.8.7.0 — DOCUMENTS XML AUXILIAIRES

• Un projet peut réunir, à côté de l'édition, d'autres documents XML :
  fichier d'autorités (personnes, lieux), notes, etc. Menu
  Fichier ▸ Documents XML du projet : Ajouter un document XML… (un fichier
  situé hors du projet est copié dans xml/, sans jamais remplacer un
  fichier), Nouveau document XML… (élément racine au choix), Retirer le
  document du projet (le fichier n'est jamais supprimé).
• Une rangée d'onglets « Édition | … » apparaît au-dessus de la source XML
  dès qu'un document auxiliaire existe ; elle reste invisible pour un projet
  simple.
• Chaque document garde son historique d'annulation, sa position, son état
  « modifié » (*) et sa validation RELAX NG, qui suit son propre
  <?xml-model?>.
• Les manuscrits, la vue XSLT / CSS et les commandes des témoins ne
  concernent que l'édition : ils sont masqués pendant l'affichage d'un autre
  document, puis retrouvés tels quels. « Marquer la page » et
  « Double page… » n'écrivent jamais dans l'édition lorsqu'elle n'est pas
  affichée.
• Ctrl+S enregistre le document affiché ; avant de quitter ou de changer de
  projet, Varians propose d'enregistrer tous les documents modifiés. L'export
  web enregistre et utilise l'édition seule.
• project.xml : les documents sont déclarés par un élément facultatif
  <documents> (voir PROJECT_MANAGEMENT.md). Un projet sans document
  auxiliaire reste strictement inchangé. Limite : une version antérieure à
  0.8.7.0 ouvre un tel projet normalement, mais efface <documents> si l'on y
  enregistre les paramètres du projet.
• Aucun changement des données TEI, JSON, ALTO/PAGE ni du viewer web.

VARIANS V0.8.6.0 — RESTRUCTURATION, TESTS ET CORRECTIFS

• Code : editeur_tei.py, auparavant d'environ 7 900 lignes, est découpé en
  modules, un par responsabilité ; l'état d'un document ouvert est regroupé
  dans document_session.py. Carte des modules : docs/DEVELOPPEMENT.md.
• Tests : en plus des tests historiques, des tests pilotent la véritable
  fenêtre de Varians (tests/gui/) ; ils sont lancés automatiquement sur GitHub
  sous Linux et Windows à chaque envoi.
• Saisie : taper une nouvelle balise dans un long document ne fige plus
  l'éditeur (0,12 s par frappe au lieu de plusieurs dizaines de secondes sur
  le projet exemple).
• Synchronisation : une modification à l'intérieur d'une balise (par exemple
  edRef="#T" complété en "#T1") est aussitôt prise en compte.
• Vue XSLT / CSS : une erreur de feuille XSLT est signalée telle quelle
  (fichier, ligne, message) ; une transformation peut lire des fichiers
  locaux, mais ne peut ni écrire de fichier ni accéder au réseau.
• Fermer une fenêtre juste après l'ouverture d'un document, ou pendant le
  chargement d'images, n'affiche plus d'erreur dans la console.
• Aucun changement du format des projets (project.xml), des données TEI,
  JSON, ALTO/PAGE ni du viewer web.
• Historique : les rapports TEST_REPORT_*.txt, les addenda PASSATION_V*.md
  et RELEASE_MANIFEST_SHA256.txt cités ci-dessous sont dans docs/historique/ ;
  le dossier de passation V0.8.5.26.2 est dans docs/passation_V0.8.5.26.2/.

VARIANS V0.8.5.26.2 — CORRECTIF DU RAFRAÎCHISSEMENT RELAX NG

• Après une modification XML, les diagnostics attachés à une révision antérieure sont invalidés sans délai.
• Après la première ouverture du panneau de validation, le contrôle automatique différé se poursuit même si le panneau est masqué ou si XPath est ouvert.
• À la réouverture du panneau, Varians revalide si la révision courante n’a pas encore été contrôlée.
• Le signal QTextDocument.contentsChanged couvre également les modifications directes via QTextCursor et l’historique annuler/refaire.
• Les résultats tardifs d’un contrôle portant sur une ancienne révision ne sont jamais affichés comme diagnostics courants.
• La validation F8 demeure disponible ; aucune modification du schéma, du texte TEI, des images, des JSON ou du viewer web.

Ceci est un correctif ciblé fondé sur la distribution complète V0.8.5.26.1. Les sept langues et les aides sont conservées. Voir PASSATION_V0_8_5_26_2.md et TEST_REPORT_V0_8_5_26_2.txt.

--- HISTORIQUE DU README PRÉCÉDENT ---
VARIANS V0.8.5.26.1 — CORRECTIFS ERGONOMIQUES DU VIEWER WEB

• Recherche plein texte : « Graphies médiévales » est un simple libellé ; les trois cases u/v, i/j et c/t déclenchent directement les équivalences. Sans case : recherche exacte (hors casse).
• Export depuis l'éditeur : reprend exactement la liste des manuscrits visibles et leur ordre d'affichage au moment de l'export.
• Le pivot technique reste disponible pour la synchronisation même si son panneau est masqué, sans publication de ses images.
• La génération autonome depuis la ligne de commande garde le comportement historique : tous les témoins.

Les fonctions A01/A02/A03 de la V0.8.5.26 sont conservées. L'ancienne roadmap reste suspendue.

IMPORTANT : régénérer le fichier web_output/viewer.html après mise à jour. Pour distribuer un export filtré sans anciennes images, le copier avec ses seules ressources nécessaires dans un répertoire propre.
Voir PASSATION_V0_8_5_26_1.md et TEST_REPORT_V0_8_5_26_1.txt.

--- HISTORIQUE DU README PRÉCÉDENT ---
VARIANS V0.8.5.26 — VERSION INTERMÉDIAIRE DE RÉFÉRENCE

Nouveautés : A01 validation RELAX NG actualisée, A02 complétion automatique des noms d’attributs, A03 recherche plein texte avec équivalences médiévales dans le viewer web.

Base : V0.8.5.25.3. La synchronisation `<lb/>` vers les manuscrits secondaires n’a pas été remplacée. L’ancienne roadmap est suspendue et sera redéfinie.

Démarrage : python editeur_tei.py  |  Dépendances : pip install -r requirements.txt
Tests : python -m pytest -q
Export web : python -m web_viewer.generator project.xml
Voir PASSATION_V0_8_5_26.md et ROADMAP_EN_REDEFINITION.md.

--- HISTORIQUE DU README PRÉCÉDENT ---
CORRECTIF V0.8.5.25.3 — 14 octobre 2026
Le viewer exporté synchronise le clic sur le texte, les marqueurs de notes/variantes et les références éditoriales avec les lignes vérifiables des manuscrits.
La ligne sélectionnée est marquée en bleu et centrée dans la fenêtre du témoin.
Toute portion non ancrée ou clé de ligne introuvable produit un diagnostic, jamais une correspondance inventée.
IMPORTANT : regénérer le HTML depuis cette version ; un ancien viewer.html ne se met pas à jour automatiquement.

V0.8.5.25.3 : résolution des <lb edRef="#pivot"/> du viewer web sur le même ordre global de lignes physiques JSON que l’éditeur ; les <pb/> de folio ne réinitialisent plus les clés. Les témoins secondaires suivent uniquement leurs base_keys existants. Voir WEB_VIEWER_PIVOT_LB_PARITY.md.

Consulter PASSATION_V0_8_5_25_2.md et WEB_VIEWER_TEXT_CLICK_FIX.md.

VARIANS 0.8.5.25.1 — CORRECTIF NAVIGATION PAR LIGNES DU VIEWER WEB
===================================================================
Le numéro de folio dans <pb n="…"> ne correspond pas nécessairement à l'ID
physique des pages dans le JSON de synchronisation. Le viewer rapproche
désormais les pages par leurs liens explicites @facs vers <surface>/<zone>,
puis, uniquement lorsque le lien est certain, par ID technique exact ou
libellé exact unique d'un témoin identifié. Aucun rapprochement par rang,
position de Canvas ou ressemblance de texte n'est créé.
Le pivot et les témoins secondaires possédant des base_keys réels sont alors
affichés en recadrage de lignes plutôt qu'en mode pages. Les témoins non
synchronisés restent en mode pages. Voir WEB_VIEWER_LINE_SYNC_FIX.md,
PASSATION_V0_8_5_25_1.md et TEST_REPORT_V0_8_5_25_1.txt.

VARIANS 0.8.5.25 — IIIF HAUTE RÉSOLUTION DU VIEWER WEB
==========================================================
Nouveau module web_viewer/iiif.js : IIIF Image API v1/v2/v3, tailles selon
zoom et résolution, régions, limites annoncées dans manifest/info.json,
replis (région réduite, image entière recadrée localement, vignette).
Chargements obsolètes annulés lors des changements de page ou de témoin.
Images externes signalées explicitement : une archive HTML autonome ne
rend PAS un service IIIF accessible hors ligne ou sans autorisation.
Tests JS/Chromium complémentaires ; sept aides mises à jour.
Voir WEB_VIEWER_IIIF.md et TEST_REPORT_V0_8_5_25.txt.

VARIANS 0.8.5.24 — PARITÉ GÉOMÉTRIQUE DU VIEWER WEB
=====================================================
Marge de recadrage de 24 px, contexte des lignes limité aux colonnes et pages
physiques, polygones PAGE concaves avec tous leurs sommets et leurs bornes.
Zones TEI des doubles pages exprimées dans les pixels de l'image source,
sans multiplication abusive par l'échelle OCR. Repli sur l'image complète
pour les lignes sans géométrie ; aucune synchronisation fondée sur des liens
base_keys orphelins. Images locales manquantes consignées à l'export.
Accès localStorage facultatif, même en contexte de navigation restreint.

Voir WEB_VIEWER_GEOMETRY.md et TEST_REPORT_V0_8_5_24.txt.

VARIANS 0.8.5.23 — SURLIGNAGE BIDIRECTIONNEL DES BALISES XML
==============================================================
Le curseur dans une balise ouvrante OU fermante souligne les deux membres
correspondants en bleu pâle ; un jumelage ambigu n'est jamais inventé.
Imbrication, espaces de noms, autofermantes et XML mal formé : tests dédiés.
Aucune modification du XML, du renommage, du repliage ou des fichiers projet.
Voir XML_TAG_HIGHLIGHT.md et ROADMAP_REVISED_2026_10.md.

VARIANS 0.8.5.22 — REPLIAGE STRUCTUREL XML
===========================================
Nouveau : Affichage > Repliage XML, chevrons dans la marge, Ctrl+Alt+F
(élément courant) et Ctrl+Alt+Maj+F (tout déplier). Le XML source est
préservé intégralement. Guide technique : XML_FOLDING.md.

VARIANS 0.8.5.20 — DOUBLE PAGE COMPACTE, VIGNETTE ET MARQUAGE CIBLÉ
======================================================================

La commande « Double page… » partage désormais la barre d'outils du témoin.
La rangée supplémentaire « Folios » est retirée (les flèches continuent de
naviguer entre les parties logiques en mode page).

La fenêtre montre la VIGNETTE DE L'IMAGE ENTIÈRE, indépendamment du cadrage
synchronisé de l'éditeur. On peut déplacer la ligne rouge à la souris ; le
pourcentage reste éditable, et la position exacte est enregistrée en PIXELS
source dans les coordonnées TEI. Les images locales sont décodées à petite
résolution, les images IIIF sont récupérées en vignette asynchrone.

La terminologie est neutre : « Partie gauche » / « Partie droite » ; leurs
libellés peuvent identifier des folios, des pages ou d'autres unités.

« Marquer la page » emploie la zone de la partie actuellement affichée :
- en mode lignes synchronisées, d'après les coordonnées de la ligne courante ;
- en mode page, d'après la partie choisie ;
- si la ligne franchit la séparation, manque de géométrie ou est ambiguë,
  une fenêtre demande de sélectionner explicitement la partie.
Le <pb/> vise la zone choisie (facs="#…-left/right"), et pas la surface entière.

Les deux zones produites par Varians peuvent être réajustées à l'aide de la
même fenêtre, sans supprimer ni renommer les identifiants ni les <pb/> déjà
présents. Les autres zonages TEI restent protégés contre les remplacements.

Voir DOUBLE_PAGE_PARTS.md, FOLIO_NAVIGATION.md et TEST_REPORT_V0_8_5_20.txt.

VARIANS 0.8.5.19 — CORRECTION DU BOUTON « DOUBLE PAGE… »
========================================================

La commande fonctionne en mode page comme en mode lignes synchronisées.
Les dimensions et les surfaces sont contrôlées avant toute modification.

VARIANS 0.8.5.18 — Navigation par folios et images à double page

Affichage > État des témoins… : rapport des sources d’images, lignes et liens pivot.
Affichage > Actualiser les synchronisations… (Ctrl+Shift+R) : relire sans fermer l’éditeur.
Les modifications TEI et les fichiers JSON/ALTO/images sont préservés.
Documentation : WITNESS_DIAGNOSTICS.md et TEST_REPORT_V0_8_5_17.txt.

VARIANS 0.8.5.16 — Visibilité ET ordre des témoins affichés
===========================================================

Affichage > Choisir les témoins affichés… : cocher les témoins et les déplacer
avec Monter / Descendre. L'ordre des panneaux d'images est mémorisé localement
par projet, comme leur visibilité et leur hauteur. Le manuscrit pivot, les
identifiants de témoin, les JSON, les surfaces TEI et project.xml ne changent
pas. Les témoins masqués conservent leur position ; les nouveaux sont ajoutés
en fin de liste. Les sept traductions et aides sont actualisées.

Voir DISPLAY_NAVIGATION.md et TEST_REPORT_V0_8_5_16.txt.

VARIANS 0.8.5.15 — Images IIIF et diagnostic de synchronisation par lignes
==========================================================================

Correctif du visualiseur pour les manuscrits IIIF avec images de dimensions
variables et JSON de synchronisation nouvellement associés.

- Un aperçu IIIF ou une copie locale plus petite que le Canvas ne doit plus
  placer les contours ALTO/PAGE hors de l'image et perturber le zoom à 100 %.
- En mode page, les cadres sont recalculés dans les dimensions du bitmap
  réellement affiché, sans modifier les coordonnées source.
- Quand un service IIIF Image API est présent, la pleine résolution est
  demandée en priorité ; l'URL d'image du Manifest reste un repli.
- Un JSON de témoin dépourvu de base_keys ne déclenche toujours pas une
  fausse synchronisation. L'interface indique désormais explicitement la
  raison du maintien de la navigation par pages. Un JSON dont les clés ne
  correspondent à aucune ligne pivot est également signalé.
- Aucun fichier source, JSON, ALTO/PAGE, TEI ou cache projet n'est réécrit.
- Le cas particulier L ne peut être confirmé sans examiner alignments/L.json.
- Tests : tests/test_v08515_iiif_preview_scale_and_sync_diagnostics.py.

VARIANS 0.8.5.14 — Images IIIF préservées lors de l’ajout d’ALTO/PAGE
=====================================================================

Correctif non destructif de la régression d’affichage des témoins IIIF
sans JSON de synchronisation après import d’un ALTO/PAGE indépendant.

- Les images du manifeste IIIF (et leurs copies locales) restent les pages
  canoniques du témoin, que les fichiers OCR soient associés ou non.
- Les fichiers OCR enrichissent seulement les canvases identifiés avec certitude :
  lien manuel, identité IIIF, folio unique, nom exact d’une copie locale
  téléchargée et indexée. Jamais d’association par ordre de fichiers.
- Les ALTO/PAGE impossibles à associer sont conservés dans le cache dérivé,
  sans image fictive ; leur nombre apparaît dans l’infobulle du témoin.
- Les identifiants de page, de surface TEI, le JSON de synchronisation et
  les données des autres témoins restent inchangés.
- Le moteur commun protège également le viewer web.
- Documentation technique : IIIF_SYNC_RESOLUTION.md, IMAGE_SOURCES.md,
  DEVELOPER_HANDOFF.md et tests/test_v08514_iiif_alto_independence.py.

VARIANS 0.8.5.13 — Complétion des balises fermantes XML
======================================================

- Dans le XML source et les fragments, taper </ propose immédiatement la
  fermeture de l'élément ouvert le plus proche ; Entrée/Tab accepte, Échap
  ignore et Ctrl+Espace permet de rappeler la suggestion.
- Un QName partiellement saisi (</di) est complété sans ajouter de > en double.
- La suggestion respecte l'imbrication, les balises autofermantes, les espaces
  de noms et les zones non XML (commentaires, CDATA). Pas de devinette en cas
  de balisage momentanément ambigu. Les fonctions RNG existantes restent.
- Nouvelle documentation dans XML_EDITING.md, 7 aides linguistiques mises à
  jour et nouveaux tests ciblés.

VARIANS 0.8.5.8 — Correctif des lignes JSON partielles et <lb/> sans @n
=========================================================================

Reprise complète et non régressive de Varians 0.8.5.7.

- Un JSON Varians-Synchro décrivant un extrait de folio (par ex. lignes 41–68)
  génère autant de <lb/> que de lignes effectivement répertoriées (28), sans
  supposer que la première ligne commence à 1 ni compléter les lignes absentes.
- Un intervalle non continu fait l'objet d'un avertissement ; numéros dupliqués
  ou invalides : aucun <lb/> spéculatif.
- Les nouveaux <lb/> ne portent plus @n ; ils conservent edRef, sans @facs.
- Une page sélectionnée avec JSON `lines: []` conserve son <pb/>. Une page
  du JSON dépourvue d'image/surface sélectionnée est signalée dans l'aperçu.
- Le JSON, ses identifiants et les données TEI existantes ne sont pas altérés.
- Aides en français, anglais, allemand, japonais, tchèque, italien et russe
  mises à jour ; voir TEI_PIVOT_SCAFFOLD.md.

IMPORTANT : la génération ne peut être relancée sur une TEI déjà préparée.
Utilisez un projet neuf ou une copie dont le corps TEI est encore vide.

VARIANS 0.8.5.7 — correction de visibilité de la préparation TEI pivot

Correctif de l'interface de création : les options pb/lb sont désormais dans
une section dédiée juste sous « Point de départ », avant les ressources.
Les fenêtres Nouveau projet et Paramètres du projet disposent d'un défilement
vertical et de boutons de validation toujours visibles, y compris sur de
petits écrans. Le titre précise la version lancée (« Varians 0.8.5.7 »),
ce qui facilite la détection d'une ancienne exécution encore active dans
Spyder ou d'un raccourci vers une ancienne distribution.

Pour activer la préparation : Fichier > Nouveau projet > Commencer une
nouvelle transcription > section « Préparation de la transcription du
témoin pivot » > cocher pb (et conserver lb coché). La génération reste
volontaire et demande une confirmation après création du projet.

VARIANS 0.8.5.6 — préparation facultative de la TEI à partir du témoin pivot

Depuis un projet nouvellement créé ou les paramètres du projet, un témoin pivot
muni de surfaces et de fichiers ALTO/PAGE et/ou de synchronisation JSON peut
amorcer une transcription vide : <pb/> reliés aux surfaces par @facs et au
témoin par @edRef ; <lb/> facultatifs, décomptés par page, sans liens aux zones.
La génération est précédée d'un aperçu et d'une confirmation explicite ; une
sauvegarde datée protège le document. Les TEI déjà remplies sont intouchables.
Le moteur ne modifie pas les JSON, les base_keys ni les autres témoins.
Voir TEI_PIVOT_SCAFFOLD.md et TEST_REPORT_V0_8_5_6.txt.

VARIANS 0.8.5.5 — association fiable des pages synchronisées et des Canvas IIIF

Correctif développé à partir de la V0.8.5.4 complète (aucun retour à une version antérieure).
Nouveau module iiif_resolution.py : correspondance par Canvas, service IIIF Image,
URL d'image normalisée, identification OCR explicite ou folio unique.
Aucun lien par indice de manifeste ; le JSON Varians-Synchro et les base_keys
sont préservés. Association manuelle page JSON -> Canvas dans le sélecteur,
source locale / IIIF affichée et état du rapprochement.
Les nouveaux témoins IIIF privilégient une sélection explicite. L'export web
et l'éditeur partagent le même moteur. Voir IIIF_SYNC_RESOLUTION.md.

VARIANS 0.8.5.4 — association automatique prudente des images IIIF et des ALTO/PAGE

Dans la sélection des images IIIF, Varians propose désormais automatiquement
les associations ALTO/PAGE dont les noms d'image correspondent exactement
(extension et casse ignorées). Il exploite également le nom de l'image source
inscrit dans les fichiers OCR, pour gérer les XML renommés. Les correspondances
ambiguës restent à attribuer manuellement. Les liens enregistrés ont priorité.
Un bouton « Associer automatiquement (noms exacts) » permet de compléter les
associations des sélections déjà existantes. Aucun appariement par position.

La sélection des images et le gestionnaire IIIF de la V0.8.5.3 restent inchangés.
Voir IIIF_CANVAS_SELECTION.md et le rapport TEST_REPORT_V0_8_5_4.txt.

VARIANS 0.8.5.3 — sélection des canvases IIIF, liaisons OCR, tri naturel

NOUVEAU : lorsqu'un manuscrit IIIF comporte des centaines d'images, on peut
retenir seulement les folios utilisés pour l'édition, dans Paramètres du projet
→ Témoins → Modifier → « Choisir les images et associer les OCR… ».
L'identité du canvas (URI IIIF si disponible) est enregistrée dans project.xml.
Chaque image retenue peut être associée MANUELLEMENT à un fichier ALTO/PAGE,
même si les noms de fichiers ou l'ordre diffèrent totalement.

Les images exclues ne sont plus téléchargées en mode « sélection » et ne
provoquent plus la création de nouvelles surfaces TEI. Les surfaces existantes
ne sont jamais supprimées silencieusement : lors d'un changement de sélection,
Varians peut proposer de supprimer UNIQUEMENT les surfaces qui correspondent
exactement à sa génération initiale et qui ne sont ni annotées ni référencées.
La confirmation est facultative et une copie datée de la TEI est créée avant
suppression. En cas de doute, choisir « Non ».

Les nouvelles listes d'images locales et de fichiers ALTO/PAGE sont triées par
ordre numérique naturel (1r, 1v, 2r, …, 10r), et un bouton permet de réappliquer
ce tri aux listes existantes tout en conservant les ajustements manuels possibles.

Cette version conserve la prise en charge mixte ALTO/PAGE, l'export web et le
choix entre copies locales et IIIF distant. Voir IIIF_CANVAS_SELECTION.md,
PAGE_IIIF_LOCAL.md et TEST_REPORT_V0_8_5_3.txt.

VARIANS 0.8.5.2 — gestionnaire IIIF et téléchargement sélectif ALTO/PAGE

NOUVEAUTÉS : chaque témoin IIIF peut demander toutes les images du manifeste ou
uniquement celles associées de manière non ambiguë à un ALTO/PAGE fourni.
Le gestionnaire (Fichier → Gestionnaire de téléchargements IIIF…) affiche les
pages sélectionnées, téléchargées, manquantes et exclues ; téléchargement sur
thread distinct, pause/reprise/arrêt entre images, journal d'erreurs, reprise
sans re-télécharger les images terminées, et choix « tous les témoins ».
Le mode historique « toutes les pages » reste le défaut pour les projets
existants. Après enregistrement, le téléchargement ne bloque plus l'éditeur.
Les copies partielles restent exploitables en mode hybride ; les pages exclues
peuvent encore nécessiter le réseau. Paramètre d'export web inchangé.
Aide intégrée et textes d'interface mis à jour dans les sept langues.
Voir PAGE_IIIF_LOCAL.md § 6 et TEST_REPORT_V0_8_5_2.txt.

VARIANS 0.8.5.1 — correctif d'identité des lignes PERO OCR (ALTO / PAGE)

Cette version conserve toutes les évolutions de la 0.8.5.0 (PAGE XML,
polygones, copie locale des images IIIF, export web et les sept langues).
Correction ciblée : une migration ALTO → PAGE retrouve la même ligne
PERO OCR par son UUID commun même si le préfixe ou l'ordre change.
Les synchronisations éditoriales ne sont plus déplacées vers une ligne
présentant un autre UUID. Voir PAGE_IIIF_LOCAL.md et
TEST_REPORT_V0_8_5_1.txt.

VARIANS 0.8.5.1 — PAGE XML / ALTO / copie de travail IIIF locale

VARIANS — ÉDITEUR XML TEI POUR L'ECDOTIQUE — V0.8.4.2
=====================================================



NOUVEAUTÉ V0.8.4.2 — TRANSMISSION DÉVELOPPEUR ET INTERNATIONALISATION
-----------------------------------------------------------------------
- Le libellé de fichier « edition.xml » a été retiré de la barre d'outils :
  le nom du fichier reste disponible dans le titre de la fenêtre, où il est utile.
- Nouvelle documentation de maintenance : DEVELOPER_HANDOFF.md présente la
  philosophie, les invariants, l'architecture, les contrats de données, les
  risques de compatibilité et la procédure de modification ; CODE_MAP.md fournit
  une carte rapide modules/fonctions/tests.
- Cinq nouvelles traductions complètes de l'interface rejoignent le français et
  l'anglais : allemand, japonais, tchèque, italien et russe.
- L'aide F1 est elle aussi disponible dans les sept langues livrées.
- Les catalogues sont contrôlés pour l'identité des clés et des variables de
  formatage, afin d'éviter les erreurs au runtime.
- Voir DEVELOPER_HANDOFF.md, CODE_MAP.md, I18N_FORMAT.md et
  TEST_REPORT_V0_8_4_2.txt.


NOUVEAUTÉ V0.8.4.1 — XPATH ET AIDE DÉVELOPPÉE
-------------------------------------------------
- Un clic sur un résultat XPath sélectionne maintenant l'élément XML complet,
  depuis la balise ouvrante jusqu'à la fin de la balise fermante.
- Les éléments imbriqués de même nom utilisent le moteur structurel de paires
  XML ; les éléments autofermants sont sélectionnés intégralement.
- L'aide intégrée F1 a été entièrement développée et mise à jour en français
  et en anglais : projets, édition, RNG, XPath, indentation sûre, images,
  fac-similé, ALTO, synchronisation, affichage des témoins et viewer web.
- Voir TEST_REPORT_V0_8_4_1.txt.


NOUVEAUTÉ V0.8.4 — CONSOLIDATION DES MODES DE PROJET
------------------------------------------------------
- La présence d'un JSON d'alignement ne suffit plus à activer le mode ligne :
  le témoin de base doit contenir de vraies lignes de référence et un témoin
  secondaire de vrais `base_keys` (ou `keys816` en lecture historique).
- L'état de synchronisation est évalué sur le JSON brut, avant superposition
  d'un ALTO indépendant. Un ALTO ne peut donc jamais transformer un JSON vide
  en fausse synchronisation.
- Desktop et viewer web utilisent désormais les mêmes critères : un secondaire
  sans `base_keys` reste en mode page des deux côtés.
- Un JSON de base vide/provisoire + images/ALTO retombe proprement en mode page
  et ne masque plus les images du viewer web.
- Nouvelle matrice de non-régression couvrant TEI seule, images, ALTO et sync.
- Voir CONSOLIDATION.md et TEST_REPORT_V0_8_4.txt.


NOUVEAUTÉ V0.8.3 — AFFICHAGE ET NAVIGATION DE TRAVAIL
---------------------------------------------------------
- Nouveau menu « Affichage » entre « Fichier » et « Aide ».
- « Recharger les images » quitte la barre d'outils et rejoint ce menu.
- « Choisir les témoins affichés… » permet de cocher de 0 à n témoins parmi
  ceux du projet. Ce choix est mémorisé localement par projet et ne modifie pas
  project.xml.
- Les panneaux des témoins sont maintenant placés dans un splitter vertical :
  leur hauteur est redimensionnable et mémorisée. Un double-clic sur l'en-tête
  d'un témoin le maximise temporairement ; un second double-clic restaure les
  proportions précédentes.
- Si aucun témoin n'est affiché, toute la colonne images disparaît.
- Le menu « Langue » est désormais placé en bas du menu « Affichage ».
- La barre d'outils regroupe « Valider RNG », « Indenter » et « XPath » ; la
  recherche source est repoussée à droite.
- La synchronisation de sélection XML ↔ XSLT/CSS ne choisit plus la première
  occurrence globale d'une chaîne répétée. Varians transporte le paragraphe et
  le rang de l'occurrence à l'intérieur de ce paragraphe, avec repli
  positionnel si la transformation XSLT diffère légèrement.
- Voir DISPLAY_NAVIGATION.md et TEST_REPORT_V0_8_3.txt.


NOUVEAUTÉ V0.8.1 — INDENTATION TEI SÛRE
-----------------------------------------
- Nouveau bouton « Indenter » dans la barre d'outils.
- Le formateur ne modifie que les blancs structurels dont la réécriture est
  jugée sûre ; les contenus mixtes restent intacts.
- Protection absolue de xml:space="preserve" et des contextes contenant un
  <lb/> direct : aucun blanc nouveau n'est introduit autour de <lb/>.
- Le modèle RELAX NG indique si un élément peut contenir du texte ; en cas
  d'ambiguïté Varians s'abstient.
- custom-elements.xml accepte formatting="inline", "block" ou "preserve".
- XML mal formé : aucune réécriture. Tous les changements d'indentation sont
  groupés dans une seule opération Undo.
- Voir TEI_FORMATTER.md et TEST_REPORT_V0_8_1.txt.


NOUVEAUTÉ V0.8.0 — ÉDITION XML ASSISTÉE PAR PAIRES
----------------------------------------------------
- Nouveau moteur lexical `xml_tag_pairs.py`, indépendant de Qt, qui apparie
  correctement les balises XML y compris lorsque des éléments de même nom sont
  imbriqués. Commentaires, CDATA, instructions de traitement et déclarations
  ne sont jamais interprétés comme des éléments.
- Quand le curseur ou la sélection se trouve dans une balise ouvrante appariée,
  la balise fermante correspondante est surlignée avec le bleu pâle commun de
  Varians.
- Si une balise ouvrante complète est supprimée, sa fermeture correspondante
  est supprimée dans la même opération Undo, sans toucher au contenu intérieur.
  Le comportement couvre clavier, Couper et suppression par le menu contextuel.
- Si le QName d'une balise ouvrante est renommé, le QName de la fermeture
  associée est renommé automatiquement. Les attributs ne sont jamais modifiés.
- Les balises autofermantes ne sont pas concernées par l'appariement.
- Les automatismes sont déclenchés par `QTextDocument.contentsChange`, ce qui
  évite de rescanner/différencier tout le document à chaque frappe ordinaire.
- Voir XML_EDITING.md et TEST_REPORT_V0_8_0.txt.

HOTFIX V0.7.9.2 — MARQUAGE DE PAGE CONSERVATEUR
-------------------------------------------------
- « Marquer la page » est désormais une commande d’insertion uniquement.
- Si le curseur est à l’intérieur de n’importe quelle balise XML, y compris
  <pb/>, aucune insertion et aucune modification n’est effectuée.
- Le message « Placez le curseur dans le texte ou entre deux balises. » est
  affiché dans la barre d’état.
- Les positions immédiatement avant « < » et immédiatement après « > » restent
  des points d’insertion valides.
- Le garde-fou est vérifié avant toute synchronisation de <facsimile> : une
  commande refusée ne modifie donc absolument pas la TEI.
- Contrôles détaillés : TEST_REPORT_V0_7_9_2.txt.

HOTFIX V0.7.9.1 — FRONTIÈRES DU CURSEUR
- Ce hotfix historique a corrigé les positions immédiatement avant/après <pb/>.
- Depuis V0.7.9.2, le curseur à l’intérieur d’un <pb/> est lui aussi refusé : aucun balisage existant n’est modifié par « Marquer la page ».

NOUVEAUTÉ V0.7.9.1 — FAC-SIMILÉ TEI ET MODE PAGE
------------------------------------------------
- Les images du projet reçoivent un identifiant de surface TEI stable et un
  libellé « Folio / page ».
- Varians complète `<facsimile>` de façon incrémentale et non destructive ;
  aucune surface/zone existante n'est reconstruite ou supprimée automatiquement.
- Le bouton « Marquer la page » insère `<pb n="…" facs="#…"/>` uniquement hors de toute balise.
- Sans JSON de synchronisation, y compris lorsqu'un ALTO est présent, Varians
  affiche désormais la page entière. L'ALTO reste une géométrie facultative.
- Le dernier `<pb facs>` précédant le curseur détermine la page affichée.
- Le viewer web suit la même logique et embarque les images locales nécessaires.
- Voir FACSIMILE_PAGES.md pour les garde-fous et le modèle détaillé.
- Contrôles détaillés : TEST_REPORT_V0_7_9_1.txt.


NOUVEAUTÉ V0.7.8 — PAGES / IMAGES LOCALES / ALTO
---------------------------------------------------
- Une ressource ALTO indépendante n'est plus confondue avec une synchronisation
  TEI : elle ne fixe plus un nombre attendu de <lb> et n'active pas à elle seule
  la navigation synchronisée du témoin de base.
- Le nombre de lignes attendu vient exclusivement du JSON de synchronisation
  explicite et est calculé avant toute superposition d'un ALTO indépendant.
- Les photographies locales sans ALTO sont désormais feuilletées une page à la
  fois ; l'ancien contexte ±1, conçu pour trois lignes ALTO, n'empile plus deux
  ou trois pages photographiques dans le même panneau.
- Le statut du panneau indique clairement la position courante (page n/N).
- Les fusions ressources ont été testées avec 4 images + 4 ALTO, ainsi qu'avec
  synchronisation + ALTO + images : toutes les pages sont conservées et les
  base_keys existants restent intacts.

NOUVEAUTÉ V0.7.7 — STABILISATION INTERFACE / PROJETS
----------------------------------------------------
- La couleur de sélection/survol claire du panneau XPath est désormais la
  palette commune des listes et tableaux de Varians, notamment RELAX NG.
- Lorsqu'aucune source d'image n'existe dans le projet, la colonne manuscrits
  est entièrement masquée ; le viewer web devient lui aussi textuel pleine largeur.
- Les éditions créées from scratch structurent maintenant les témoins dans
  sourceDesc/listWit/witness avec xml:id, utilisable directement par @wit.
- À chaque ouverture de document, tous les diagnostics RELAX NG précédents sont
  vidés avant validation afin qu'un autre projet ne puisse laisser de résultats
  visuellement obsolètes.







NOUVEAUTÉ V0.7.6 — SYNCHRONISATION FACULTATIVE ET AJOUTABLE ULTÉRIEUREMENT
----------------------------------------------------------------------------
La synchronisation inter-témoins est désormais gérée comme une ressource
facultative au même titre que les images et les ALTO. Dans la fiche d’un
témoin, un JSON de synchronisation peut être ajouté, remplacé ou retiré à
n’importe quel moment. Par défaut, un nouveau JSON peut être copié dans
alignments/<sigle>.json pour garder le projet portable ; il est aussi possible
de conserver une référence externe. Les sources d’images et ALTO déjà
déclarées ne sont pas modifiées par cette opération.

NOUVEAUTÉ V0.7.5 — ALTO INDÉPENDANT
=====================================

Les fichiers ALTO peuvent désormais être associés à un témoin indépendamment
de sa source d’images et de son fichier de synchronisation. Dans la fiche d’un
témoin, choisir « Fichiers ALTO séparés », ajouter les XML ALTO et choisir de
les copier dans le projet ou de conserver des références externes.

Varians extrait les pages, dimensions, TextLine, bbox et texte HTR/OCR. Quand
un fichier de synchronisation existe déjà, les données ALTO sont fusionnées en
préservant les base_keys, scores et autres métadonnées. Sans synchronisation,
les lignes ALTO restent utilisables comme structure physique du témoin.

L’association avec des images locales privilégie le nom d’image déclaré dans
sourceImageInformation/fileName puis utilise l’ordre des listes comme repli.

NOUVEAUTÉ V0.7.4 — IMPORT DE MANIFEST IIIF
=============================================
- La fiche d’un témoin propose maintenant « Manifest IIIF ».
- Les Manifest IIIF Presentation API 2 et 3 sont pris en charge.
- Varians extrait automatiquement l’ordre des canvases, leurs libellés,
  dimensions, URL d’image et services IIIF Image API.
- Le Manifest est mis en cache sous `iiif/<sigle>.manifest.json` dans le projet :
  l’ouverture du projet ne dépend donc pas d’un nouveau téléchargement des
  métadonnées.
- Le bouton « Charger / actualiser » permet de tester l’URL et affiche le nombre
  de pages et la version Presentation détectée.
- Si un alignement ALTO existe déjà, les nouvelles images IIIF remplacent
  seulement la couche visuelle, dans le même ordre ; lignes et `base_keys` sont
  conservés.

Voir IMAGE_SOURCES.md et TEST_REPORT_V0_7_4.txt.


NOUVEAUTÉ V0.7.3 — IMAGES LOCALES
===================================
- La fiche d’un témoin propose maintenant « Images locales ».
- Plusieurs JPEG/PNG/TIFF/BMP/WebP peuvent être sélectionnés, réordonnés et
  recevoir des libellés éditoriaux.
- Par défaut, Varians copie les images dans `images/<sigle>/` pour rendre le
  projet portable ; il est aussi possible de conserver des références externes.
- Un témoin sans ALTO ni synchronisation peut feuilleter ces images de manière
  autonome dans l’application de bureau.
- Si un alignement existe déjà, les images locales remplacent seulement la source
  visuelle des pages ; les lignes ALTO et `base_keys` sont préservés.
- L’affichage local utilise l’auto-orientation EXIF de Qt.

Voir IMAGE_SOURCES.md, PROJECT_MANAGEMENT.md et TEST_REPORT_V0_7_3.txt.

NOUVEAUTÉ V0.7.2 — TÉMOIN SANS IMAGE EXPLICITE
================================================
- La source d’image est désormais un choix explicite dans la fiche d’un témoin.
- « Aucune image pour le moment » est un état normal et persistant du projet.
- Ce choix est sérialisé sous <images type="none"/> dans project.xml.
- Les anciens témoins sans bloc <images> restent en mode automatique : les
  images décrites dans leurs anciens JSON d’alignement continuent à fonctionner.
- Le modèle réserve déjà les types files et iiif pour les prochaines étapes.

NOUVEAUTÉ V0.7.1 — NOUVELLE TRANSCRIPTION « FROM SCRATCH »
---------------------------------------------------------------
- Fichier > Nouveau projet… propose maintenant deux points de départ :
  * une édition TEI existante ;
  * une nouvelle transcription sans fichier XML préalable.
- Dans le second cas, Varians crée automatiquement `xml/edition.xml` avec un
  `teiHeader` minimal, un `<body><p>…</p></body>` prêt à éditer et le titre du
  projet.
- Aucun fichier image, ALTO ou synchronisation n'est requis : un premier témoin
  sans ressource suffit.
- En mode de schéma automatique, le nouveau TEI reçoit une instruction
  `xml-model` vers TEI All afin de rendre disponibles validation et complétion
  RNG dès que le schéma est accessible ; le cache de Varians permet ensuite la
  réutilisation hors ligne.
- Le mode schéma projet et le mode sans schéma restent disponibles.

Voir PROJECT_MANAGEMENT.md et TEST_REPORT_V0_7_1.txt.

NOUVEAUTÉ V0.7.0 — SOURCES D’IMAGES FLEXIBLES / TÉMOINS SANS RESSOURCES
--------------------------------------------------------------------------
- Première couche du nouveau modèle de ressources : une page peut utiliser une
  source `image` de type `iiif`, `file` ou `none`.
- Les anciens blocs `iiif` restent entièrement compatibles et ne nécessitent
  aucune migration.
- Les fichiers locaux sont déjà compris par le moteur d’affichage de bureau
  lorsqu’un JSON les déclare manuellement ; l’assistant d’import arrivera dans
  une version ultérieure.
- Un témoin peut désormais être déclaré dans project.xml sans fichier
  `alignment`. L’édition TEI fonctionne alors sans image, ALTO ni
  synchronisation.
- Le contrôle du nombre de <lb> n’impose plus de total attendu lorsqu’aucun
  alignement du témoin de base n’est disponible.
- Le viewer web continue à fonctionner pour les projets IIIF existants et sait
  transporter le nouveau bloc générique dans ses données ; le paquetage des
  images locales sera ajouté avec l’interface d’import.

Voir IMAGE_SOURCES.md, ALIGNMENT_FORMAT.md et PROJECT_MANAGEMENT.md.

NOUVEAUTÉ V0.6.4 — WRAP VISUEL DANS L’ÉDITEUR DE FRAGMENT
-------------------------------------------------------------
- L’éditeur de fragment TEI dispose maintenant de la même case « Retour
  automatique à la ligne (affichage uniquement) » que la vue XML source.
- Le repli reste purement visuel : il ne modifie ni le XML, ni les numéros de
  lignes logiques, ni les offsets utilisés pour la validation et la réinjection.
- La préférence est mémorisée localement pour les ouvertures suivantes. Lors de
  sa première utilisation, elle hérite du réglage de la vue XML source.

NOUVEAUTÉ V0.6.3 — ÉDITION DANS LE SOUS-DOSSIER XML
-------------------------------------------------------
Les nouveaux projets placent désormais le document TEI dans `xml/edition.xml`.
`project.xml` reste le seul fichier XML de configuration directement visible à
la racine d'un dossier projet, afin d'éviter de confondre le projet et l'édition.

Nouvelle arborescence :
  project.xml
  xml/
    edition.xml
  alignments/
  rendering/
  i18n/
  web_output/

Les anciens projets avec `edition.xml` à la racine restent entièrement lisibles :
Varians respecte le chemin déclaré dans `<edition file="…"/>` et ne déplace pas
automatiquement leurs fichiers.

NOUVEAUTÉ V0.6.2 — ÉTAT « AUCUN PROJET OUVERT »
---------------------------------------------------
- Correction du texte affiché après fermeture de l’écran d’accueil lorsqu’aucun
  projet n’est ouvert : le message ne peut plus être rogné verticalement.
- L’état vide est maintenant placé dans un panneau central de largeur contrôlée,
  avec hauteur minimale, marges internes et retour à la ligne explicite.
- Aucun autre comportement de la V0.6.1 n’est modifié.


NOUVEAUTÉ V0.6.1 — LISTES DE POINTEURS ET LISIBILITÉ XPATH
-------------------------------------------------------------
- Dans le panneau de résultats XPath, le survol et la sélection utilisent
  désormais des bleus très pâles afin de conserver un contraste élevé du texte.
- Ctrl+Espace reconnaît les listes de pointeurs lorsque toutes les valeurs
  proposées commencent par #. Les pointeurs déjà présents sont retirés de la
  liste des propositions.
- Après <rdg wit="#T2|">, les valeurs restantes du projet sont proposées et
  l'espace séparateur est inséré automatiquement.
- Dans <rdg wit="#T2 #T|">, seul le token partiel #T est remplacé : la valeur
  déjà saisie #T2 est conservée. Les pointeurs placés à droite du curseur sont
  eux aussi exclus afin d'éviter les doublons.


NOUVEAUTÉ V0.6.0 — CUSTOM-ELEMENTS : AIDE DE SAISIE DISTINCTE DU RNG
-----------------------------------------------------------------------
- Ctrl+E et Ctrl+Espace fusionnent désormais les suggestions du RELAX NG et
  celles de rendering/custom-elements.xml en affichant leur provenance :
  « RNG », « Projet » ou « RNG + Projet ».
- Ces indications séparent explicitement validité et commodité : une suggestion
  Projet n'est jamais présentée comme une règle de validité RELAX NG.
- custom-elements.xml peut fournir des listes de valeurs d'attribut avec
  valuesMode="append" ou valuesMode="replace". Le mode replace ne restreint que
  les propositions de l'interface, jamais le schéma.
- Les valeurs peuvent être explicites (<value>…) ou dynamiques. La source
  witnesses génère les pointeurs à partir des témoins déclarés dans project.xml.
  Le fichier livré configure donc rdg/@wit sans figer #T1/#T2/#P dans le logiciel.
- Le logo Varians fourni par le projet remplace définitivement l'illustration
  provisoire de la V0.5.9.

Voir CUSTOM_ELEMENTS.md, RNG_COMPLETION.md, help/fr.html et help/en.html.

NOUVEAUTÉ V0.5.9 — SESSION, MARQUE ET CTRL+E PILOTÉ PAR LE RNG
-----------------------------------------------------------------
- Varians rouvre au démarrage le dernier projet qui était encore ouvert lorsque
  l'application a été quittée. La préférence est distincte de la liste des récents.
- Fichier > Fermer le projet (Ctrl+W) revient à l'accueil sans quitter Varians et
  empêche ce projet d'être rouvert automatiquement au prochain démarrage.
- L'accueil devient une carte centrale compacte : logo Varians, nom « Varians »
  en Cormorant Garamond SemiBold lorsqu'elle est installée, sous-titre, responsable,
  version et logos institutionnels CIHAM/CNRS.
- Aide > À propos… réaffiche la même identité visuelle dans une boîte dédiée.
- Ctrl+E interroge désormais le RNG à la position exacte de la sélection/du curseur
  et propose en premier les éléments autorisés. Le champ reste éditable afin de
  préserver le fonctionnement historique pendant la correction d'un document.
- Les attributs configurés dans custom-elements.xml continuent d'être ajoutés après
  le choix de l'élément ; l'enrichissement/restriction des suggestions par ce fichier
  reste l'étape suivante.

Voir RNG_COMPLETION.md, PROJECT_MANAGEMENT.md, help/fr.html, help/en.html et
TEST_REPORT_V0_5_9.txt.

NOUVEAUTÉ V0.5.8 — WRAP VISUEL, XPATH ET CORRECTIF CTRL+ESPACE
-------------------------------------------------------------------
- Correction de Ctrl+Espace juste avant la fermeture d'une balise vide :
  <lb edRef="#T1"|/> est désormais reconnu comme contexte d'attribut et propose
  les attributs encore autorisés par le RNG.
- La vue XML source dispose d'une case « Retour automatique à la ligne » : le
  repli est purement visuel, ne modifie pas le XML et ne crée pas de nouveaux
  numéros de lignes logiques. Le choix est mémorisé localement.
- Une recherche XPath a été ajoutée (bouton XPath / Ctrl+Shift+F). Les résultats
  sont affichés dans un panneau inférieur ; un simple clic place le curseur sur
  l'élément correspondant dans le XML.
- Les expressions XPath standards avec le préfixe tei: sont acceptées. Pour le
  cas courant d'une TEI à espace de noms par défaut, une requête simple comme
  //note est automatiquement réinterprétée comme //tei:note si nécessaire.
- La future extension de custom-elements.xml pourra fournir des valeurs de saisie
  recommandées ou plus restrictives (par ex. rdg/@wit = #T1, #T2, #P) sans
  confondre cette aide éditoriale avec la validité RELAX NG.

Voir help/fr.html, help/en.html, RNG_COMPLETION.md et TEST_REPORT_V0_5_8.txt.


NOUVEAUTÉ V0.5.7 — ACCUEIL, AIDE ET VALEURS D’ATTRIBUTS RNG
-------------------------------------------------------------
- L'application démarre désormais sans charger le projet de démonstration.
- La fenêtre est maximisée au démarrage et lors du passage à un autre projet.
- Un écran d'accueil léger affiche le titre du projet logiciel, Marjorie Burghart
  comme responsable / Principal Investigator, les logos CIHAM et CNRS et la version.
  Il disparaît au premier clic, sans bloquer l'action cliquée.
- Le projet de démonstration reste livré sous project.xml mais ne s'ouvre plus
  automatiquement.
- Un menu Aide a été ajouté à côté de Fichier : Enigma, Dictionnaire de Latin,
  puis l'aide intégrée du logiciel (F1). Les ressources en ligne s'ouvrent dans
  le navigateur système.
- Ctrl+? ouvre https://www.vocabula.lat/?q= avec le texte sélectionné ; à défaut,
  le mot sous le curseur est utilisé.
- Ctrl+Espace complète maintenant les valeurs d'attributs lorsque le RNG fournit
  une énumération finie explicite via value / choice / ref. Les patterns ouverts
  (text, data, listes libres...) ne produisent volontairement aucune pseudo-liste.
- Les annotations étrangères présentes dans les RNG TEI générés sont ignorées
  lors du calcul de ces énumérations.

Voir RNG_COMPLETION.md, help/fr.html, help/en.html et TEST_REPORT_V0_5_7.txt.


NOUVEAUTÉ V0.5.6 — CTRL+S SANS RECOMPILATION RNG INUTILE
----------------------------------------------------------
- Les schémas RELAX NG compilés sont désormais mis en cache.
- Le cache est invalidé automatiquement si le RNG racine ou un include/externalRef local change.
- Ctrl+S réutilise le résultat du contrôle automatique de bonne formation lorsqu'il correspond exactement à la révision courante.
- Si F8/l'ouverture a déjà validé la même révision avec le même schéma, Ctrl+S réutilise également ce résultat RNG.
- La sauvegarde n'extrait le texte de l'éditeur qu'une seule fois.
- Le fichier .bak est conservé par renommage atomique au lieu d'une copie intégrale préalable ; le nouveau contenu est d'abord écrit dans un temporaire du même dossier.
- Les avertissements XML mal formé / RNG invalide restent en place : aucun garde-fou n'est supprimé.

Voir RELAXNG_VALIDATION.md et TEST_REPORT_V0_5_6.txt pour les détails.

NOUVEAUTÉ V0.5.5 — COMPLÉTION ET CONTRÔLE XML PLUS FLUIDES
------------------------------------------------------------
- Ctrl+Espace conserve maintenant des points de reprise lexicaux : après une modification locale, il ne rescane plus systématiquement tout le document depuis le début.
- La résolution xml-model/RNG est réutilisée tant que les déclarations xml-model n'ont pas changé ; un RNG distant n'est donc plus re-résolu à chaque complétion.
- Le contrôle automatique de bonne formation XML reste actif, mais son parsing complet s'effectue hors du thread graphique après une courte pause de saisie.
- Le même instantané de texte sert au contrôle XML et à la reconstruction des repères <lb>, évitant une seconde lecture intégrale.
- Lors d'une frappe textuelle ordinaire, les positions des <lb> sont ajustées par décalage au lieu de relancer un balayage complet des milliers de balises. Un balayage complet reste déclenché si l'édition touche réellement la structure des balises.
- Les validations explicites nécessaires à la sauvegarde et F8 restent synchrones : aucun garde-fou de validité n'est supprimé.

Voir RNG_COMPLETION.md et TEST_REPORT_V0_5_5.txt pour les détails.

NOUVEAUTÉ V0.5.4 — POSITION DANS LES SÉQUENCES RELAX NG
--------------------------------------------------------
- Ctrl+Espace tient maintenant compte des frères directs déjà présents avant le curseur.
- Les structures group, choice, optional, zeroOrMore, oneOrMore et interleave sont conservées dans le modèle de complétion.
- Dans une séquence A puis B, après A seul B est proposé.
- Lorsque le curseur est au milieu d'un contenu existant, les frères situés à droite servent aussi de contrainte afin d'éviter les insertions incompatibles.
- Si le contenu déjà présent à gauche est lui-même invalide, le moteur revient volontairement à la liste large du parent pour rester utile pendant la correction.
- Le correctif V0.5.3 des contextes <rdg|> / <rdg |> / <rdg wi|> est conservé.
- À ce stade elles ne l’étaient pas encore ; la complétion des valeurs finies est désormais réalisée en V0.5.7.
- La validation F8 reste l’autorité pour la validité du document.

Voir RNG_COMPLETION.md et TEST_REPORT_V0_5_4.txt pour les détails.

NOUVEAUTÉ V0.5.3 — CONTEXTE DES BALISES OUVRANTES
--------------------------------------------------
- <rdg|>, <rdg |> et <rdg wi|> sont correctement reconnus comme contextes d'attributs.
- <rdg>| reste un contexte de contenu d'élément.

NOUVEAUTÉ V0.5.1 — XML-MODEL ET ÉTATS DE VALIDITÉ
---------------------------------------------------
- Trois modes de schéma : détection automatique <?xml-model?>, schéma du projet, aucun RNG.
- Les href RNG relatifs et distants sont pris en charge ; les schémas distants et leurs dépendances sont mis en cache.
- Un bouton ↻ du panneau permet de rafraîchir un schéma distant.
- Les déclarations Schematron de <?xml-model?> sont détectées et signalées (leurs règles sont appliquées depuis la V0.9.2.3).
- Onglets rouge pâle : XML non bien formé.
- Onglets orange pâle : XML bien formé mais invalide selon RELAX NG.
- La sauvegarde est désormais autorisée dans les deux cas après un avertissement explicite.
- L'éditeur de fragment reste strict : il refuse toujours d'appliquer un fragment qui rendrait le document mal formé.

Voir RELAXNG_VALIDATION.md pour le contrat détaillé.

NOUVEAUTÉS V0.4
----------------
Le menu Fichier contient maintenant :
- Nouveau projet… (Ctrl+N)
- Ouvrir un projet… (Ctrl+O)
- Réouvrir un projet récent…
- Paramètres du projet…
- Enregistrer l'édition (Ctrl+S)
- Enregistrer l'édition sous… (Ctrl+Maj+S)
- Configuration Ctrl+E…
- Générer le viewer web
- Quitter (Ctrl+Q)

NOUVEAU PROJET
--------------
L'assistant « Nouveau projet… » demande un dossier vide, un point de départ (TEI existante ou nouvelle transcription), une langue et
les témoins avec leurs fichiers d'alignement JSON. L'un des témoins est défini
comme témoin de base.

Le projet créé est autonome :
  project.xml
  xml/
    edition.xml
  alignments/
  rendering/
  i18n/
  web_output/

Les ressources génériques de rendu et d'internationalisation sont copiées dans
le nouveau projet. Les alignements doivent déjà exister dans cette V0.4 ; ils
seront à terme produits par l'outil d'alignement séparé TEI ↔ ALTO.

PARAMÈTRES DU PROJET
--------------------
« Fichier > Paramètres du projet… » permet de modifier graphiquement :
- le titre et la TEI ;
- la langue ;
- XSLT / CSS / custom-elements.xml ;
- le dossier i18n ;
- le dossier et le nom du viewer web ;
- les témoins, leurs libellés et alignements ;
- le témoin de base.

Avant modification, project.xml est copié en project.xml.bak. Le projet est
rechargé après sauvegarde des paramètres.

PROJETS RÉCENTS
---------------
L'application mémorise jusqu'à 10 project.xml récemment ouverts. Cet historique
est une préférence locale de l'application et n'est jamais écrit dans un projet.
Le sous-menu « Réouvrir un projet récent… » permet de passer rapidement d'une
édition à l'autre et de nettoyer la liste.

Un chemin récent qui n'existe plus est retiré de la liste lorsqu'on le choisit.

PLUSIEURS PROJETS
-----------------
Chaque édition possède son propre dossier et son propre project.xml ; aucune
configuration spécifique à une édition n'est supposée globale. On peut donc
maintenir plusieurs éditions/projets et passer de l'un à l'autre via les récents.

La V0.4 conserve une seule fenêtre de projet active à la fois. Le format et la
gestion des projets n'empêchent pas une évolution ultérieure vers plusieurs
fenêtres simultanées.

INTERFACE ET CORRECTIONS V0.3 CONSERVÉES
----------------------------------------
- les onglets XML source / Vue XSLT-CSS restent l'interface principale ;
- pas de boutons redondants XML/XSLT dans la barre ;
- pas de bouton « Aller au XML » ;
- Configuration Ctrl+E s'édite dans un éditeur XML interne ;
- correction du tremblement liée aux scrollbars des viewers ;
- internationalisation externe FR/EN ;
- générateur web dans web_viewer/.

INTERNATIONALISATION
--------------------
Les textes visibles sont dans :
  i18n/fr.xml
  i18n/en.xml

Les catalogues ont les mêmes clés et incluent maintenant les dialogues de
création/modification de projet et le menu des projets récents.
Voir I18N_FORMAT.md.

LANCEMENT
---------
Démarrage normal, sans projet chargé :
  python editeur_tei.py

Ouverture directe d'un projet précis :
  python editeur_tei.py chemin/vers/project.xml

Sous Windows : lancer_editeur.bat

VIEWER WEB
----------
Depuis l'éditeur :
  Fichier > Générer le viewer web

Indépendamment :
  python web_viewer/generator.py project.xml

DOCUMENTATION
-------------
PROJECT_MANAGEMENT.md  gestion des projets V0.4
ALIGNMENT_FORMAT.md    contrat des fichiers d'alignement
I18N_FORMAT.md         format des traductions
RELAXNG_VALIDATION.md  validation RELAX NG et panneau d’erreurs

TESTS EFFECTUÉS
---------------
- complétion des valeurs d'attributs RNG finies et refus des patterns ouverts ;
- contexte de valeur d'attribut entre guillemets et remplacement de la valeur entière ;
- accueil sans projet, présence des ressources/logo/aide et cohérence FR/EN ;
- complétion RNG positionnelle : séquences, choix, optionnels, répétitions et interleave ;
- prise en compte des frères XML avant et après le curseur ;
- séquences exprimées par plusieurs <ref> frères ;
- compilation syntaxique de tous les modules Python ;
- parsing FR/EN et mêmes clés de traduction ;
- création programmatique d'un nouveau projet autonome ;
- chemins relatifs vérifiés dans le project.xml créé ;
- relecture du projet créé avec project_config.py ;
- modification/sérialisation d'un projet ;
- génération du viewer web : 3 témoins et 3790 lignes de base.

LIMITATION DE TEST
------------------
PySide6 n'est pas installé dans l'environnement de construction utilisé ici.
Les nouveaux dialogues Qt n'ont donc pas pu être manipulés graphiquement ; leur
syntaxe et leur branchement ont été contrôlés statiquement, et toute la logique
de fichiers/projets a été testée hors interface.

V0.4.1 — correctif <lb break="no"/>
-----------------------------------
Correction de la vue XSLT lorsque le même nœud texte XML est situé entre deux
<lb break="no"/> (par exemple deux témoins différents). La XSLT nettoie
maintenant les espaces de début ET de fin du nœud texte dans ce cas.
Exemple corrigé : ope + <lb edRef="#T1" break="no"/> + rosa -> operosa.
Aucune modification du générateur web n'était nécessaire.

V0.4.2 — Choix de la source XSLT
--------------------------------
Fichier > Nouveau projet… : « XSLT par défaut de l’éditeur » est le choix
initial. La XSLT n'est alors pas copiée dans le dossier du projet : les
correctifs de la XSLT installée sont utilisés automatiquement.
« XSLT personnalisée » crée au contraire une copie locale modifiable.
Fichier > Paramètres du projet… permet de changer de mode ensuite.
Les projets antérieurs continuent à utiliser leur XSLT propre sans migration
implicite ; aucune XSLT existante n'est écrasée ou supprimée.
Lire XSLT_POLICY.md pour les détails et la procédure de migration.

V0.4.3 — Menu Fichier compact et recherche XML sécurisée
--------------------------------------------------------
- Le menu déroulant « Fichier » se trouve désormais SUR la barre d'outils,
  à gauche. La barre de menu distincte a été supprimée pour gagner en hauteur.
- Le contenu du menu et les raccourcis existants (Ctrl+N/O/S/Maj+S/Q)
  restent disponibles, ainsi que les projets récents.
- Dans l'onglet XML source, la recherche souligne visuellement son résultat
  d'un jaune très vif, sans le sélectionner dans le document éditable.
  Ainsi, Entrée ne remplace plus le texte par un retour à la ligne.
- Après une recherche, le focus retourne au champ « Rechercher source » :
  Entrée passe à l'occurrence suivante ; les boutons « Précédent » / « Suivant »
  et les raccourcis F3 / Maj+F3 fonctionnent toujours.
- La même sécurité s'applique à la recherche dans l'éditeur de fragments.
- Le résultat courant reste surligné même si l'onglet XML n'a pas le focus ;
  le surlignage disparaît si l'on modifie le texte ou si la recherche échoue.
- Les versions V8o/V11, les données TEI, les alignements, le projet et la XSLT
  restent inchangés. L'internationalisation FR/EN est conservée.

Pour contrôler le mécanisme sans installation Qt :
  python tests/test_recherche_sans_qt.py

Les vérifications GUI du menu et du surlignage restent à réaliser avec PySide6.

V0.4.4 — Ctrl+E : imbrication et insertion sans sélection
--------------------------------------------------------
- Avec texte sélectionné : Ctrl+E entoure la sélection, puis laisse sélectionné
  le NOUVEL élément complet (balises comprises). Un second Ctrl+E peut entourer
  immédiatement le premier élément (ex. <rdg><app>…</app></rdg>).
- Sans sélection : Ctrl+E + « note » produit <note></note>, avec le curseur
  entre les balises ; Ctrl+E + « lb/ » produit <lb/>.
- Les attributs de custom-elements.xml sont conservés. Sans sélection, si un
  attribut n'a pas de defaultValue, le curseur reste d'abord entre ses guillemets.
- Fonctionne dans l'onglet XML source et dans l'éditeur de fragments, en FR/EN.
- Les projets et leurs personnalisations ne sont pas modifiés.
- Tests hors Qt : python tests/test_ctrl_e_sans_qt.py

V0.4.5 — Ctrl+E : sélection intérieure, compatible avec l'usage Oxygen
------------------------------------------------------------------------
- Quand du texte est sélectionné, Ctrl+E l'entoure de balises et conserve
  exactement LE TEXTE sélectionné, sans les balises nouvellement insérées.
- Enchaînement : [uerbum] → Ctrl+E app → <app>[uerbum]</app>
  → Ctrl+E rdg → <app><rdg>[uerbum]</rdg></app>.
  (Les crochets [ ] représentent la sélection, pas du XML.)
- Cette correction remplace le comportement de la V0.4.4 qui sélectionnait
  le bloc entier et pouvait conduire à une imbrication inversée.
- La direction d'une sélection faite de droite à gauche est aussi conservée.
- Sans sélection, comportement V0.4.4 inchangé : insertion <note>|</note>,
  insertion <lb/>, attributs sans defaultValue prioritaires.
- Le changement vaut pour la source XML et l'éditeur de fragments.
- Tester hors Qt : python tests/test_ctrl_e_sans_qt.py.


CORRECTIF V0.4.6 — SPYDER ET MODULES DES ANCIENNES VERSIONS
---------------------------------------------------------
Lorsque plusieurs versions ont été exécutées dans le même noyau Spyder,
Python peut réutiliser project_management.py / project_config.py / i18n.py
provenant d'un autre dossier. Le symptôme est par exemple :
« cannot import name create_local_xslt_if_needed from project_management »
avec un chemin pointant vers V0.4 au lieu de V0.4.5.

L'éditeur V0.4.6 place son propre dossier en tête du chemin de recherche
et élimine de la mémoire les modules de CETTE application chargés depuis
d'autres versions. Cela n'affecte pas les fichiers XML du projet.

Pour démarrer dans Spyder, lancez editeur_tei.py depuis le dossier V0.4.6.
En cas de blocage dû à un noyau déjà instable, redémarrer le noyau Python
de Spyder reste un dépannage possible, mais ne devrait plus être requis.

Si vous ouvrez un projet précédemment créé, utilisez
Fichier > Ouvrir un projet… et sélectionnez son project.xml.


MISE À JOUR V0.4.7 — RECHERCHE DANS LA VUE XSLT
--------------------------------------------------
Dans la vue XSLT, rechercher « effeminatus » trouve désormais aussi la forme
affichée « effe[WORD JOINER]minatus » (U+2060 au point de jonction d'un
<lb break="no"/>). Le texte visible et les marqueurs de synchronisation avec
les images ne sont pas modifiés.

La recherche riche repose sur QTextDocument.find(QRegularExpression) et accepte
U+2060 entre les caractères du mot recherché, en conservant les positions
exactes de QTextCursor pour sélectionner et synchroniser le passage. Elle
continue à distinguer les VRAIS espaces de ces caractères invisibles.
Le champ de recherche garde le focus (Entrée = occurrence suivante).

Les deux modes XSLT (par défaut de l'éditeur / personnalisée) restent pris
en charge ; ce correctif s'applique au moteur de recherche de l'éditeur et
ne nécessite donc pas de mise à jour des fichiers projet ni des XSLT locales
qui utilisent U+2060. L'isolation des modules Spyder de la V0.4.6 est gardée.

Test fonctionnel ciblé :
  python tests/test_recherche_xslt_joiner_sans_qt.py
Voir TEST_REPORT_V0_4_7.txt pour les tests et leurs limites.

MISE À JOUR V0.4.9 — SÉLECTION CONSERVÉE ENTRE XML ET XSLT
-----------------------------------------------------------
Lorsqu'un utilisateur sélectionne une chaîne dans l'onglet XML source puis
passe à la vue XSLT, l'éditeur tente désormais de sélectionner le même passage
visible dans l'aperçu. Le transfert fonctionne aussi dans l'autre sens.

Le transfert privilégie l'occurrence la plus proche de la ligne du témoin de
base actuellement active, afin d'éviter de sauter vers une occurrence identique
située ailleurs dans le sermon ou le document.

Cas particulier : si une sélection de la vue XSLT traverse un <lb break="no"/>,
le texte y est continu (par ex. « simplex »), tandis que la source XML contient
une balise au milieu. Dans la source, la sélection correspondante englobe alors
la plage continue « sim ... <lb break="no"/> ... plex », balise comprise. C'est
le seul équivalent possible avec une sélection QTextCursor continue.

Si aucune correspondance fiable n'est trouvée, l'ancien comportement est
conservé : l'éditeur synchronise et centre le passage sans créer de sélection
artificielle.

Test textuel hors Qt :
  python tests/test_selection_onglets_sans_qt.py
Documentation développeur (V0.8.4.2)
------------------------------------
Pour une reprise complète du projet par un développeur, lire en priorité
`DEVELOPER_HANDOFF.md`, puis `CODE_MAP.md`. Ces documents décrivent la
philosophie de sûreté éditoriale, les contrats de données, la carte des modules,
les invariants de compatibilité, la matrice de tests et les zones de dette
technique. Les documents spécialisés (`PROJECT_MANAGEMENT.md`,
`FACSIMILE_PAGES.md`, `ALTO_IMPORT.md`, `SYNCHRONIZATION.md`, etc.) complètent
ce dossier de transmission.

Depuis la V0.8.4.2, l'interface installée fournit les catalogues français,
anglais, allemand, japonais, tchèque, italien et russe. Les noms des standards
TEI, ALTO, IIIF, XPath, RELAX NG, Schematron, XSLT et CSS sont conservés tels
quels dans les traductions.


## Extension Varians 0.8.5 — PAGE XML et copies IIIF

Voir **PAGE_IIIF_LOCAL.md** pour les procédures, les formats ALTO/PAGE mixtes, les copies locales IIIF, les deux cases indépendantes par témoin (éditeur / export), les chemins, le protocole de cache et les limites. Les anciens projets restent lisibles sans migration.


VARIANS 0.8.5.9 — CORRECTION DU CADRAGE AUX CHANGEMENTS DE COLONNE

Une ligne correctement synchronisée pouvait apparaître sur une image trop large,
car la fenêtre de contexte comprenait la dernière ligne de la colonne précédente
et la première de la colonne suivante. Le recadrage de l'image ignore désormais
les lignes voisines séparées par un changement de colonne ou de page ; la
synchronisation et les données TEI ne sont pas modifiées. Version établie
uniquement sur les sources complètes de Varians 0.8.5.8.


V0.8.5.10 — CADRES DES LIGNES
- Restaure l'encadrement du témoin secondaire lorsque plusieurs correspondances
  non contiguës auraient placé le centre sur une ligne non synchronisée.
- Cadres orange = synchronisés, bleus = ligne consultée manuellement.
- État activé plus visible, diagnostic si la ligne ne possède pas de géométrie.
- Fenêtre PySide6 : PAGE polygonal / ALTO rectangulaire (ou polygonal si fourni).
- Viewer web : surlignage rectangulaire à ce stade.


V0.8.5.11 — NAVIGATION MIXTE PAR TÉMOIN
- Un témoin avec images seules suit ses pb/edRef/facs (ou n exact et unique),
  pendant que le pivot et les témoins synchronisés suivent les lb/base_keys.
- Même logique pour le texte source, la vue mise en forme et le viewer web.
- Voir MIXED_NAVIGATION.md pour les invariants et les essais.


VARIANS V0.8.5.12 — PANNEAUX DÉFILABLES ET MANUSCRIT PIVOT
============================================================
* Une colonne d'images de quatre manuscrits (ou plus) défile verticalement,
  sans écraser les panneaux du bas. Les poignées, boutons de maximisation et
  tailles mémorisées restent utilisables.
* Deux manuscrits peuvent porter le même @n (par exemple 3r) : la navigation
  suit les repères TEI @edRef + @n, puis la surface, témoin par témoin.
  @facs reste prioritaire ; pas d'association spéculative.
* « Manuscrit pivot » désigne le référent technique de synchronisation,
  jamais une décision concernant le manuscrit de base de l'édition critique.
  Les sept traductions et aides sont à jour, sans rupture du format project.xml.
* Tests : tests/test_v08512_scroll_pivot_name.py et suite historique.
* Pour une vérification visuelle, utiliser l'application sous PySide6/Windows,
  macOS ou Linux avec quatre témoins visibles.


Varians V0.8.5.18 — Navigation par folios et images doubles
Voir FOLIO_NAVIGATION.md. Une surface peut contenir deux zones de folio ; aucun changement des JSON/ALTO ou des images source.

V0.8.5.22 : repliage structurel XML non destructif (menu Affichage, chevrons en marge). Voir XML_FOLDING.md.
```
