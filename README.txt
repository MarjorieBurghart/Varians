VARIANS V0.9.4.8 — ÉDITEUR XML TEI POUR L'ECDOTIQUE

Varians est un éditeur XML pour l'édition critique de textes transmis par des
manuscrits, encodés en TEI. Il réunit dans une même fenêtre la transcription,
les images des témoins et une vue de lecture, et publie l'édition sans autre
outil :
• éditer la TEI : complétion d'après le schéma, aide au balisage, recherche
  (expressions régulières, XPath), références entre documents ;
• valider : RELAX NG et règles Schematron, pendant la frappe ;
• lire et corriger l'édition mise en forme (Vue XSLT / CSS) ;
• voir les manuscrits (images locales ou IIIF, lignes ALTO ou PAGE XML),
  synchronisés avec la transcription, page par page ou ligne par ligne ;
• contrôler l'apparat critique ;
• publier : viewer web autonome, édition critique HTML, DOCX, ODT, EPUB…
  (TEI Stylesheets fournies), et toute feuille XSLT.

L'interface est en français, anglais, allemand, japonais, tchèque, italien et
russe. Responsable du projet : Marjorie Burghart.


INSTALLATION
------------
Version prête à l'emploi, sans Python à installer : une archive pour
Windows, macOS (Apple Silicon ou Intel) et Linux, jointe à chaque version
publiée,
  https://github.com/MarjorieBurghart/Varians/releases
Décompressez-la et lancez Varians ; son LISEZMOI (sept langues) explique le
premier lancement (Varians n'est pas signé). Ces archives sont construites
et vérifiées par le workflow « Binaries » (packaging/LISEZMOI.md).

Avec Python 3 (version testée : 3.12) et trois bibliothèques : PySide6,
lxml et Saxon (paquet saxonche).

  Sous Windows : exécutez une fois installer_dependances.bat
  Ailleurs :     pip install -r requirements.txt

  Ces commandes prennent les dernières versions des bibliothèques ; les
  versions testées sont dans constraints.txt :
                 pip install -r requirements.txt -c constraints.txt


LANCEMENT
---------
  Sous Windows : lancer_editeur.bat
  Ailleurs :     python editeur_tei.py

Pour ouvrir directement un projet :
  python editeur_tei.py chemin/vers/project.xml

Le viewer web d'un projet peut aussi être produit sans ouvrir Varians :
déposez son project.xml sur generer_viewer_web.bat, ou
  python -m web_viewer.generator chemin/vers/project.xml


LICENCE
-------
Varians est un logiciel libre, distribué sous la licence GNU GPL, version 3
ou (à votre choix) toute version ultérieure : voir le fichier LICENSE.
Identifiant SPDX : GPL-3.0-or-later.

La licence couvre les fichiers de Varians : le code Python, les feuilles
XSLT et la CSS de rendering/, le viewer web (web_viewer/), l'aide (help/),
les traductions (i18n/), le modèle de projet et les icônes de
resources/. Les ressources de tiers livrées avec Varians gardent leur
licence, notée à côté d'elles :
• resources/tei-stylesheets : TEI Stylesheets (CC BY-SA 3.0 ou BSD) ;
• resources/templates/tei : modèles du TEI Consortium (CC BY 3.0 et BSD,
  LICENCE.txt) ;
• resources/schxslt2 : SchXslt2 (MIT, en tête de transpile.xsl) ;
• resources/schemas/schematron : schéma ISO Schematron (notice de l'ISO/IEC
  en tête du fichier) ;
• resources/schemas/xslt30 : schéma XSLT 3.0 (BSD, Innovimax).
Les logos resources/ciham.png et resources/cnrs.png appartiennent à leurs
institutions : ils ne sont pas sous licence libre. La version prête à
l'emploi contient aussi Python, Qt et PySide6, lxml, Saxon HE… : leurs
licences sont dans le dossier licences de l'archive, et le LISEZMOI les
nomme.

CODE SIGNING POLICY (POLITIQUE DE SIGNATURE)
-------------------------------------------
Politique de signature de la version prête à l'emploi, condition de la
signature gratuite de SignPath Foundation (rôles, ce qui est signé,
confidentialité) : docs/CODE_SIGNING_POLICY.md
  https://github.com/MarjorieBurghart/Varians/blob/main/docs/CODE_SIGNING_POLICY.md

SIGNALER UN PROBLÈME
--------------------
Sur GitHub, « New issue » ▸ « Signaler un problème / Report a problem » :
  https://github.com/MarjorieBurghart/Varians/issues
Le formulaire demande la version (Aide → À propos…), le système et les
étapes pour reproduire. Si Varians ne démarre pas ou si une fonction
manque, joignez le rapport de vérification : Varians --self-test
rapport.json (commande exacte pour chaque système dans le LISEZMOI de
l'archive ; avec Python : python editeur_tei.py --self-test rapport.json).

DOCUMENTATION
-------------
• Le mode d'emploi est dans Varians : Aide → Aide du logiciel (F1), dans la
  langue de l'interface. Il commence par une présentation et un démarrage
  rapide.
• Formats et fonctionnement : PROJECT_MANAGEMENT.md (projets et
  project.xml), ALIGNMENT_FORMAT.md (fichiers d'alignement),
  CUSTOM_ELEMENTS.md (custom-elements.xml), XSLT_SCENARIOS.md,
  I18N_FORMAT.md (traductions), CODE_MAP.md (carte du code).
• Pour reprendre le développement : DEVELOPER_HANDOFF.md, qui contient aussi
  l'historique des versions.


TESTS
-----
  pip install -r requirements-dev.txt
  python -m pytest -q
