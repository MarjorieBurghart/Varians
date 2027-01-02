# -*- coding: utf-8 -*-
"""Réglages de l'édition imprimée (LaTeX), sans Qt.

Décrit, pour le formulaire (``latex_dialog.LatexOptionsDialog``), chaque
paramètre de ``rendering/edition-latex.xsl`` : son type, sa valeur par
défaut, ses choix et leurs libellés. Rien n'y demande de connaître XSLT ou
LaTeX. Les noms et les valeurs par défaut sont ceux de la feuille :
``tests/test_latex_options.py`` compare les deux.

L'édition pour InDesign (``rendering/edition-idml.xsl``) a le même formulaire,
moins ce qui se règle dans InDesign : ``groups(True)``, ``options(True)``.

Dans project.xml, un réglage laissé à sa valeur par défaut n'est pas écrit
(``to_params``) : le scénario ne porte que les choix de l'utilisateur.

Les libellés sont écrits ici en français. Ils passent par
``tr(clé, default=libellé)`` avec les clés de ``texts`` : il suffit d'ajouter
ces clés aux catalogues i18n pour les traduire.
"""
from __future__ import annotations

import html
import re
from dataclasses import dataclass, replace

STYLESHEET = "edition-latex.xsl"
INDESIGN_STYLESHEET = "edition-idml.xsl"
KEY = "latex.options."


@dataclass(frozen=True)
class Option:
    """Un réglage. ``kind`` : ``bool`` (case à cocher), ``choice`` (menu),
    ``editable`` (menu où l'on peut écrire), ``witness`` (menu auquel
    s'ajoutent les témoins du projet), ``text``, ``code`` (plusieurs lignes),
    ``int`` ou ``decimal``. ``needs`` : (réglage, valeurs) sans lequel il est
    sans effet, donc grisé."""
    name: str
    kind: str
    default: str
    label: str
    choices: tuple[tuple[str, str], ...] = ()
    minimum: float = 0
    maximum: float = 0
    step: float = 1
    unit: str = ""
    zero: str = ""
    help: str = ""
    needs: tuple[str, tuple[str, ...]] | None = None


@dataclass(frozen=True)
class Group:
    """Un onglet du formulaire."""
    key: str
    label: str
    options: tuple[Option, ...]


_ON = ("true",)
_SIZES = (("tres-petite", "Très petite"), ("petite", "Petite"), ("normale", "Comme le texte"),
          ("grande", "Un peu plus grande"), ("tres-grande", "Grande"), ("enorme", "Très grande"), ("geante", "Énorme"))
_SIDES = (("exterieur", "À l'extérieur"), ("interieur", "À l'intérieur"), ("centre", "Au centre"),
          ("gauche", "À gauche"), ("droite", "À droite"))
_STYLES = (("romain", "Romain"), ("italique", "Italique"), ("gras", "Gras"), ("petites-capitales", "Petites capitales"))
_LANGUAGES = (
    ("la", "Latin"), ("fr", "Français"), ("oc", "Occitan"), ("it", "Italien"), ("es", "Espagnol"), ("ca", "Catalan"),
    ("pt", "Portugais"), ("en", "Anglais"), ("de", "Allemand"), ("nl", "Néerlandais"), ("grc", "Grec ancien"),
    ("el", "Grec moderne"), ("eu", "Basque"), ("br", "Breton"), ("bg", "Bulgare"), ("hr", "Croate"), ("da", "Danois"),
    ("et", "Estonien"), ("fi", "Finnois"), ("gl", "Galicien"), ("cy", "Gallois"), ("hu", "Hongrois"),
    ("ga", "Irlandais"), ("is", "Islandais"), ("lv", "Letton"), ("lt", "Lituanien"), ("nb", "Norvégien"),
    ("pl", "Polonais"), ("ro", "Roumain"), ("ru", "Russe"), ("sr", "Serbe"), ("sk", "Slovaque"), ("sl", "Slovène"),
    ("sv", "Suédois"), ("cs", "Tchèque"), ("tr", "Turc"), ("uk", "Ukrainien"))
_CONTENTS = (("edition", "Le titre de l'édition"), ("division", "Le titre de la division en cours"),
             ("texte", "Un autre texte"), ("aucun", "Rien"))


def _index(name, label, short, title, text=""):
    """Les réglages d'un index : la case, le titre, le texte d'introduction."""
    needs = ("index-" + name, _ON)
    return (Option("index-" + name, "bool", "false", label, help=text),
            Option("titre-index-" + name, "text", title, f"Titre de {short}", needs=needs),
            Option("prologue-index-" + name, "text", "", f"Texte d'introduction de {short}", needs=needs))


def _space(name, default, label, unit=" mm", **more):
    return Option(name, "decimal", default, label, minimum=0, maximum=100, unit=unit, **more)


def _margin(name, default, label, **more):
    return Option(name, "decimal", default, label, minimum=0, maximum=100, unit=" mm", **more)


GROUPS = (
    Group("page", "Page", (
        Option("format-page", "editable", "a4", "Format du papier", (
            ("a4", "A4 (210 × 297 mm)"), ("b5", "B5 (176 × 250 mm)"), ("a5", "A5 (148 × 210 mm)"),
            ("160x240", "160 × 240 mm"), ("155x235", "155 × 235 mm"), ("a6", "A6 (105 × 148 mm)"), ("b6", "B6 (125 × 176 mm)"),
            ("lettre", "Letter (216 × 279 mm)"), ("executive", "Executive (184 × 267 mm)"),
            ("legal", "Legal (216 × 356 mm)")),
            help="Pour un autre format, écrivez la largeur et la hauteur en millimètres : 165x245."),
        Option("recto-verso", "bool", "true", "Recto verso (pages de gauche et de droite en miroir)"),
        _margin("marge-interieure", "25", "Marge intérieure", help="Du côté de la reliure."),
        _margin("marge-exterieure", "35", "Marge extérieure", help="Du côté de la tranche."),
        _margin("marge-haut", "25", "Marge du haut"),
        _margin("marge-bas", "30", "Marge du bas"),
        _margin("marge-reliure", "0", "Supplément pour la reliure",
                help="Largeur perdue dans la reliure, ajoutée à la marge intérieure."),
        Option("police", "editable", "Libertinus Serif", "Police", (
            ("Libertinus Serif", "Libertinus Serif"), ("EB Garamond", "EB Garamond"), ("Junicode", "Junicode"),
            ("TeX Gyre Pagella", "TeX Gyre Pagella (Palatino)"), ("TeX Gyre Termes", "TeX Gyre Termes (Times)")),
            help="Vous pouvez écrire le nom d'une autre police installée sur l'ordinateur."),
        Option("corps", "choice", "11", "Taille du texte",
               tuple((str(n), f"{n} points") for n in (8, 9, 10, 11, 12, 14, 17, 20))),
        Option("interligne", "decimal", "1.1", "Interligne", minimum=0.8, maximum=2.5, step=0.05),
        _space("espace-paragraphes", "0", "Espace après chaque paragraphe"),
    )),
    Group("titles", "Titres", (
        Option("imprimer-titre", "bool", "true", "Imprimer le titre de l'édition en tête"),
        Option("style-titre", "choice", "romain", "Style du titre de l'édition",
               _STYLES + (("capitales", "Capitales"),), needs=("imprimer-titre", _ON)),
        Option("taille-titre", "choice", "enorme", "Taille du titre de l'édition", _SIZES,
               needs=("imprimer-titre", _ON)),
        Option("liste-temoins", "bool", "true", "Imprimer la liste des témoins et de leurs sigles"),
        Option("table-matieres", "bool", "false", "Imprimer une table des matières"),
        Option("titre-table", "text", "Table des matières", "Titre de la table", needs=("table-matieres", _ON)),
        Option("style-titres", "choice", "italique", "Style des titres", _STYLES),
        Option("taille-titres", "choice", "grande", "Taille des titres", _SIZES),
        Option("alignement-titres", "choice", "centre", "Position des titres",
               (("centre", "Centrés"), ("gauche", "À gauche"))),
        _space("espace-avant-titres", "4", "Espace avant un titre"),
        _space("espace-apres-titres", "1", "Espace après un titre"),
    )),
    Group("headers", "En-têtes et pagination", (
        Option("contenu-courant-gauche", "choice", "edition", "En haut des pages de gauche", _CONTENTS,
               help="Sans recto verso, ce titre courant est sur toutes les pages."),
        Option("titre-courant-gauche", "text", "", "Texte des pages de gauche",
               needs=("contenu-courant-gauche", ("texte",))),
        Option("contenu-courant-droite", "choice", "division", "En haut des pages de droite", _CONTENTS),
        Option("titre-courant-droite", "text", "", "Texte des pages de droite",
               needs=("contenu-courant-droite", ("texte",))),
        Option("position-titres-courants", "choice", "centre", "Position des titres courants", _SIDES,
               help="Si le numéro de page est à cette place, le titre courant se met à côté."),
        Option("style-titres-courants", "choice", "petites-capitales", "Style des titres courants", (
            ("petites-capitales", "Petites capitales"), ("italique", "Italique"), ("romain", "Romain"))),
        Option("taille-titres-courants", "choice", "petite", "Taille des titres courants", _SIZES),
        Option("place-pagination", "choice", "haut", "Numéros de page",
               (("haut", "En haut de la page"), ("bas", "En bas de la page"), ("aucune", "Aucun"))),
        Option("position-pagination", "choice", "exterieur", "Position des numéros de page", _SIDES,
               needs=("place-pagination", ("haut", "bas"))),
        Option("style-pagination", "choice", "arabe", "Style des numéros de page", (
            ("arabe", "1, 2, 3"), ("romain", "i, ii, iii"), ("romain-capitales", "I, II, III"),
            ("lettres", "a, b, c"), ("lettres-capitales", "A, B, C"))),
        Option("taille-pagination", "choice", "normale", "Taille des numéros de page", _SIZES,
               needs=("place-pagination", ("haut", "bas"))),
        Option("entete-premiere-page", "bool", "true", "Numéro et titre courant sur la première page aussi"),
        Option("premiere-page", "int", "1", "Numéro de la première page", minimum=1, maximum=9999),
    )),
    Group("text", "Texte", (
        Option("langue-texte", "choice", "auto", "Langue du texte (coupures de mots)",
               (("auto", "Celle qu'indique le document (xml:lang)"),) + _LANGUAGES),
        Option("langue-notes", "choice", "texte", "Langue des notes de l'éditeur",
               (("texte", "La même que le texte"),) + _LANGUAGES),
        Option("numerotation-lignes", "choice", "page", "Les lignes sont numérotées", (
            ("page", "À partir de 1 à chaque page"), ("continue", "En continu dans toute l'édition"),
            ("paragraphe", "À partir de 1 à chaque paragraphe"))),
        Option("pas-lignes", "int", "5", "Montrer un numéro toutes les", minimum=0, maximum=100, unit=" lignes",
               zero="Ne pas les montrer"),
        Option("premier-numero-ligne", "int", "0", "Premier numéro montré", minimum=0, maximum=100,
               zero="Automatique"),
        Option("marge-lignes", "choice", "exterieure", "Numéros de ligne dans la marge", (
            ("exterieure", "Extérieure"), ("interieure", "Intérieure"), ("gauche", "Gauche"), ("droite", "Droite"))),
        Option("folios", "choice", "marge", "Changements de folio", (
            ("marge", "Dans la marge"), ("texte", "Dans le texte, entre chevrons"),
            ("aucun", "Ne pas les montrer"))),
        Option("marge-folios", "choice", "opposee", "Marge des folios", (
            ("opposee", "Opposée aux numéros de ligne"), ("exterieure", "Extérieure"), ("interieure", "Intérieure"),
            ("gauche", "Gauche"), ("droite", "Droite")), needs=("folios", ("marge",))),
        Option("folios-temoin", "witness", "base", "Folios de", (
            ("base", "Celui du texte de base"), ("tous", "Tous les témoins")), needs=("folios", ("marge", "texte"))),
        Option("folios-sigle", "bool", "false", "Donner le sigle du témoin avec le folio",
               needs=("folios", ("marge", "texte"))),
        Option("marque-folio", "text", "|", "Signe dans le texte à l'endroit du changement de folio",
               needs=("folios", ("marge",)), help="Vide : aucun signe."),
        Option("citations-italiques", "bool", "false", "Mettre les citations en italique"),
        Option("guillemets-citations", "choice", "aucun", "Guillemets autour des citations", (
            ("aucun", "Aucun"), ("chevrons", "«…»"), ("anglais", "“…”"), ("simples", "‘…’"), ("allemands", "„…“"),
            ("polonais", "„…”"), ("suedois", "”…”"), ("chevrons-inverses", "»…«"), ("droits", "\"…\""))),
        Option("espace-guillemets", "bool", "false", "Espace insécable entre les guillemets et la citation",
               needs=("guillemets-citations", ("chevrons", "anglais", "simples", "allemands", "polonais", "suedois",
                                               "chevrons-inverses", "droits"))),
    )),
    Group("apparatus", "Apparat critique", (
        Option("disposition-apparat", "choice", "suite", "Disposition", (
            ("suite", "Entrées à la suite"), ("lignes", "Une entrée par ligne"), ("deux-colonnes", "Deux colonnes"),
            ("trois-colonnes", "Trois colonnes"))),
        Option("separateur-lemme", "editable", "crochet", "Après le lemme", (
            ("crochet", "Un crochet : lemme ] variante"), ("deux-points", "Deux-points : lemme: variante"),
            ("aucun", "Une espace")), help="Vous pouvez aussi écrire un autre signe."),
        Option("longueur-lemme", "int", "10", "Abréger un lemme de plus de", minimum=0, maximum=100, unit=" mots",
               zero="Ne jamais abréger", help="Le lemme garde ses premiers et ses derniers mots."),
        Option("mot-omission", "text", "om.", "Mot pour une omission"),
        Option("mot-addition", "text", "add.", "Mot pour une addition",
               help="L'addition prend pour lemme le mot qui la précède : inquit ] mecum add. B"),
        Option("mot-addition-avant", "text", "praem.", "Mot pour une addition en tête de paragraphe",
               help="Aucun mot ne la précède : elle prend pour lemme le mot qui la suit."),
        Option("mot-suppression", "text", "delevi", "Mot pour un passage que l'édition supprime",
               help="Un passage balisé comme superflu quitte le texte : trois ] quatre delevi"),
        Option("mot-conjecture", "text", "scripsi", "Mot pour une conjecture de l'éditeur",
               help="Une leçon que l'édition attribue à l'éditeur : rex ] scripsi, res A B. Vide : aucun mot."),
        Option("mot-correction", "text", "correxi", "Mot pour une correction de l'éditeur",
               help="Une faute corrigée dans le texte : rex ] correxi, res. Vide : aucun mot."),
        Option("mot-faute", "text", "sic pro", "Mots pour une faute corrigée dans une leçon",
               help="Par exemple : res ] ress sic pro res A"),
        Option("mot-rature", "text", "del.", "Mot pour un passage supprimé par le scribe",
               help="Par exemple : trois ] quatre del."),
        Option("mot-correction-scribe", "text", "corr. ex", "Mots pour une correction faite par le scribe",
               help="Par exemple : rex ] lex corr. ex dux B"),
        Option("mot-correction-illisible", "text", "e corr.", "Mots pour une correction du scribe sur un mot illisible",
               help="Par exemple : rex ] lex e corr. B"),
        Option("separateur-variantes", "text", ",", "Entre deux variantes d'un même lieu"),
        Option("numero-ligne-unique", "bool", "true", "Ne pas répéter le numéro d'une même ligne"),
        Option("separateur-entrees", "text", "", "Signe entre deux entrées d'une même ligne",
               needs=("numero-ligne-unique", _ON), help="Par exemple ‖ ou •. Vide : une espace."),
        Option("mot-incertain", "text", "(?)", "Mots pour une lecture incertaine",
               help="Par exemple : rex ] lex (?) B"),
        Option("forme-main", "choice", "exposant", "Main d'une correction", (
            ("exposant", "En exposant : B²"), ("mot", "En toutes lettres : B m. 2"))),
        Option("sigles-italiques", "bool", "true", "Sigles des témoins en italique"),
        Option("numeros-gras", "bool", "true", "Numéros de ligne en gras"),
        _space("espace-avant-apparat", "8", "Espace au-dessus de l'apparat", unit=" points"),
        Option("minuscules-apparat", "bool", "true", "Lemmes et variantes en minuscules"),
        Option("majuscule-noms-propres", "bool", "false", "Garder la majuscule des noms propres",
               needs=("minuscules-apparat", _ON), help="Ceux que l'édition balise (persName, placeName, name…)."),
    )),
    Group("sources", "Sources et notes", (
        Option("references-bibliques", "choice", "texte", "Références bibliques", (
            ("texte", "Dans le texte, entre chevrons ⟨ ⟩"), ("etage", "En bas de page, à leur propre étage")),
               help="En bas de page, chaque référence renvoie à sa ligne, sans appel de note."),
        Option("autres-references", "choice", "etage", "Autres sources", (
            ("etage", "En bas de page, à leur propre étage"), ("notes", "En bas de page, avec un appel de note"),
            ("texte", "Dans le texte, entre chevrons ⟨ ⟩"))),
        _space("espace-avant-sources", "8", "Espace au-dessus des sources et des notes", unit=" points"),
        Option("notes-editeur", "bool", "true", "Imprimer les notes de l'éditeur"),
        Option("appels-notes", "choice", "lettres", "Appels de note",
               (("lettres", "Lettres : a, b, c"), ("chiffres", "Chiffres : 1, 2, 3"))),
        Option("notes-par-page", "bool", "true", "Recommencer les appels de note à chaque page"),
    )),
    Group("indexes", "Index", (
        *_index("bible", "Index des sources bibliques", "l'index biblique", "Index locorum Sacrae Scripturae",
                "Dans l'ordre des livres de la Bible. Les références sont lues dans le texte (« Mt. 22, 21 ») "
                "ou les attributs."),
        Option("noms-des-livres", "choice", "la", "Noms des livres de la Bible",
               (("la", "En latin"), ("fr", "En français"), ("en", "En anglais")), needs=("index-bible", _ON)),
        *_index("sources", "Index des autres sources", "l'index des sources", "Index fontium",
                "Auteur, œuvre et passage des citations qui ne sont pas bibliques."),
        *_index("exempla", "Index des exempla", "l'index des exempla", "Index exemplorum",
                "Les citations <cit type=\"exemplum\"> dont le bibl a un numéro (n)."),
        *_index("interpretations", "Index des interprétations de noms", "l'index des interprétations",
                "Index interpretationum nominum", "Les <cit type=\"interp\" n=\"Esther = abscondita\">."),
        *_index("noms", "Index des noms de personnes", "l'index des personnes", "Index nominum",
                "Les noms balisés qui ont un attribut key, ou un ref vers une fiche."),
        *_index("lieux", "Index des noms de lieux", "l'index des lieux", "Index locorum"),
        Option("renvois-index", "choice", "ligne", "Les index renvoient",
               (("ligne", "À la page et à la ligne"), ("page", "À la page seulement"))),
    )),
    Group("advanced", "Avancé", (
        Option("commandes-latex", "code", "", "Commandes LaTeX personnelles",
               help="Facultatif, pour qui connaît LaTeX. Elles sont ajoutées à la fin du préambule, donc après les "
                    "réglages de Varians, chaque fois que le LaTeX est refait. Par exemple : \\usepackage{microtype}"),
    )),
)
OPTIONS = {option.name: option for group in GROUPS for option in group.options}

# Sans effet sur un fichier InDesign : les gabarits, les styles et l'index s'y règlent.
_NOT_IN_INDESIGN = {
    "table-matieres", "titre-table", "contenu-courant-gauche", "titre-courant-gauche", "contenu-courant-droite",
    "titre-courant-droite", "position-titres-courants", "style-titres-courants", "taille-titres-courants",
    "place-pagination", "position-pagination", "style-pagination", "taille-pagination", "entete-premiere-page",
    "langue-notes", "marge-folios", "marque-folio", "disposition-apparat", "renvois-index", "commandes-latex"}
_IN_INDESIGN = {
    "police": {"default": "Minion Pro", "choices": (("Minion Pro", "Minion Pro"), ("EB Garamond", "EB Garamond"),
                                                    ("Junicode", "Junicode"), ("Times New Roman", "Times New Roman")),
               "help": "Une police que connaît l'ordinateur où est InDesign."},
    "folios": {"default": "texte", "choices": (("texte", "Dans le texte, entre chevrons"),
                                               ("aucun", "Ne pas les montrer"))},
}
_INDESIGN_APPARATUS = Option("apparat-indesign", "choice", "lignes", "Renvois de l'apparat", (
    ("lignes", "Aux numéros de ligne, avec le script de Varians"), ("notes", "Par des notes de bas de page d'InDesign")),
    help="Le script est à côté du fichier. Le relancer après chaque correction.")


def _indesign_groups():
    found = []
    for group in GROUPS:
        kept = tuple(replace(option, **_IN_INDESIGN.get(option.name, {})) for option in group.options
                     if option.name not in _NOT_IN_INDESIGN and not option.name.startswith("prologue-"))
        if group.key == "apparatus":
            kept = (_INDESIGN_APPARATUS, *kept)
        if group.key == "headers":                      # il n'en reste que le premier numéro de page
            found[0] = replace(found[0], options=found[0].options + kept)
        elif kept:
            found.append(replace(group, options=kept))
    return tuple(found)


_INDESIGN_GROUPS = _indesign_groups()
_INDESIGN_OPTIONS = {option.name: option for group in _INDESIGN_GROUPS for option in group.options}


def groups(indesign=False) -> tuple[Group, ...]:
    """Les onglets du formulaire, pour le PDF ou pour InDesign."""
    return _INDESIGN_GROUPS if indesign else GROUPS


def options(indesign=False) -> dict[str, Option]:
    """Les réglages par nom, pour le PDF ou pour InDesign."""
    return _INDESIGN_OPTIONS if indesign else OPTIONS

# Autres textes du formulaire.
WORDS = {
    "title": "Personnaliser l'édition imprimée",
    "title.indesign": "Personnaliser l'édition pour InDesign",
    "from_pdf": "Reprendre les réglages du PDF",
    "from_pdf.tip": "Ceux du scénario « {name} ». La police et ce qui se règle dans InDesign ne changent pas.",
    "customize": "Personnaliser…",
    "customize.tip": "Régler la mise en page de l'édition imprimée",
    "base_text": "Texte de base",
    "base_text.help": "Quand l'apparat n'a pas de <lem>, le texte imprimé est celui de ce témoin.",
    "language": "Langue des mots de l'éditeur",
    "language.help": "« lacune », « Sigles des témoins »…",
    "sample": "Exemple",
    "reset": "Valeurs par défaut",
}


def texts() -> dict[str, str]:
    """Tous les textes du formulaire : clé i18n et français. À recopier dans
    les catalogues pour les traduire."""
    found = {KEY + key: text for key, text in WORDS.items()}
    for group in GROUPS:
        found[f"{KEY}group.{group.key}"] = group.label
        for option in group.options:
            found[f"{KEY}{option.name}"] = option.label
            if option.help:
                found[f"{KEY}{option.name}.help"] = option.help
            if option.zero:
                found[f"{KEY}{option.name}.zero"] = option.zero
            if option.unit.strip() not in ("", "mm"):
                found[f"{KEY}{option.name}.unit"] = option.unit
            for value, label in option.choices:
                found[f"{KEY}{option.name}.{value}"] = label
    for name, option in _INDESIGN_OPTIONS.items():          # ce qu'InDesign a de propre
        if name not in OPTIONS:
            found[f"{KEY}{name}"] = option.label
            found.update({f"{KEY}{name}.{value}": label for value, label in option.choices})
        if name not in OPTIONS or option.help != OPTIONS[name].help:
            found[help_key(option, True)] = option.help
    for value, label in _INDESIGN_OPTIONS["police"].choices:
        found.setdefault(f"{KEY}police.{value}", label)
    return found


def help_key(option: Option, indesign=False) -> str:
    """La clé i18n de l'aide d'un réglage : la sienne si elle diffère pour InDesign."""
    own = indesign and (option.name not in OPTIONS or option.help != OPTIONS[option.name].help)
    return f"{KEY}{option.name}.help" + (".indesign" if own else "")


def uses_options(xslt: str) -> bool:
    """Vrai si la feuille *xslt* d'un scénario est l'édition imprimée, ou pour InDesign, celle
    de Varians ou une copie du même nom dans le projet."""
    return _file_name(xslt) in (STYLESHEET, INDESIGN_STYLESHEET)


def for_indesign(xslt: str) -> bool:
    """Vrai si la feuille *xslt* est celle de l'édition pour InDesign."""
    return _file_name(xslt) == INDESIGN_STYLESHEET


def _file_name(xslt):
    return re.split(r"[\\/]", xslt or "")[-1]


def valid(option: Option, value: str) -> bool:
    """Vrai si la feuille sait lire *value*."""
    if option.kind == "bool":
        return value in ("true", "false")
    if option.kind == "choice":
        return value in dict(option.choices)
    if option.kind in ("int", "decimal"):
        if not re.fullmatch(r"\d+" if option.kind == "int" else r"\d+(\.\d+)?", value):
            return False
        return option.minimum <= float(value) <= option.maximum
    if option.name == "format-page":
        return value in dict(option.choices) or bool(re.fullmatch(r"\d+(\.\d+)?x\d+(\.\d+)?", value))
    return True


def page_format(text: str) -> str:
    """« 165 × 245 mm », écrit par l'utilisateur, tel que la feuille le lit
    (« 165x245 »)."""
    match = re.fullmatch(r"\s*(\d+(?:[.,]\d+)?)\s*(?:mm)?\s*[x×X*]\s*(\d+(?:[.,]\d+)?)\s*(?:mm)?\s*", text)
    return "x".join(match.groups()).replace(",", ".") if match else text.strip()


def values(params, indesign=False) -> dict[str, str]:
    """La valeur de chaque réglage d'après les paramètres d'un scénario ; une
    valeur absente ou que la feuille ne saurait pas lire est celle par
    défaut."""
    given = dict(reversed(tuple(params)))       # à nom égal, la première compte
    if given.get("references-bibliques") == "notes":        # ancien choix : des notes avec appel
        given["references-bibliques"] = "etage"
    return {name: given[name] if name in given and valid(option, given[name]) else option.default
            for name, option in options(indesign).items()}


def from_pdf(params, chosen) -> dict[str, str]:
    """Les réglages InDesign *chosen*, avec ceux du scénario PDF *params* ; la
    police reste celle d'InDesign."""
    pdf = values(params)
    return {name: pdf[name] if name in pdf and name != "police" and valid(option, pdf[name]) else chosen[name]
            for name, option in options(True).items()}


def to_params(chosen, params=(), indesign=False) -> tuple[tuple[str, str], ...]:
    """Les paramètres du scénario pour les réglages *chosen* : ceux qui ne sont
    pas du formulaire, gardés tels quels, puis ceux qui diffèrent du défaut."""
    known = options(indesign)
    kept = tuple((name, value) for name, value in params if name not in known)
    return kept + tuple((name, chosen[name]) for name, option in known.items()
                        if chosen.get(name, option.default) != option.default)


# --- Exemple du formulaire ------------------------------------------------------

_QUOTES = {"aucun": ("", ""), "chevrons": ("«", "»"), "anglais": ("“", "”"), "simples": ("‘", "’"),
           "allemands": ("„", "“"), "polonais": ("„", "”"), "suedois": ("”", "”"), "chevrons-inverses": ("»", "«"),
           "droits": ("&quot;", "&quot;")}


def sample_html(chosen) -> str:
    """Quelques lignes fictives avec leur apparat, leurs sources et leurs notes,
    pour montrer l'effet des réglages *chosen* sans composer l'édition. Une
    imitation : seule la feuille XSLT fait foi."""
    def on(name):
        return chosen[name] == "true"

    def said(name):
        return html.escape(chosen[name].strip())

    def italic(text):
        return f"<i>{text}</i>" if text else ""

    lower = on("minuscules-apparat")
    petrus = "petrus" if lower and not on("majuscule-noms-propres") else "Petrus"
    paulus = "paulus" if lower and not on("majuscule-noms-propres") else "Paulus"
    dixit = "dixit" if lower else "Dixit"
    sigla = italic if on("sigles-italiques") else str
    after = {"crochet": "&nbsp;]", "deux-points": ":", "aucun": "&nbsp;"}.get(
        chosen["separateur-lemme"], "&nbsp;" + said("separateur-lemme"))
    between = said("separateur-variantes")

    def entry(lemma, *variants):
        return f"{lemma}{after} " + f"{between} ".join(f"{text} {sigla(who)}" for text, who in variants)

    limit = int(chosen["longueur-lemme"])
    words = "et cum esset in ciuitate magna uidit turbam multam nimis et docebat".split()
    if limit and len(words) > max(limit, 6):
        long = " ".join(words[:3]) + " … " + " ".join(words[-3:])
    elif limit and len(words) > limit:
        long = f"{words[0]} … {words[-1]}"
    else:
        long = " ".join(words)
    entries = [(1, entry(dixit, ("ait", "B"), (italic(said("mot-omission")), "C"))),
               (1, entry(petrus, (paulus, "C"))),
               (1, entry("inquit", ("mecum " + italic(said("mot-addition")), "B"))),
               (2, entry(long, (italic(said("mot-omission")), "B")))]
    lines, last = [], None
    for number, text in entries:
        shown = f"<b>{number}</b>" if on("numeros-gras") else str(number)
        if number == last and on("numero-ligne-unique"):
            shown = said("separateur-entrees")
        last = number
        lines.append(f"{shown} {text}".strip())
    apparatus = ("&nbsp;&nbsp; " if chosen["disposition-apparat"] == "suite" else "<br>").join(lines)

    first, second = "Gn 1, 1", "Verg., <i>Aen.</i> 1, 1"
    notes, layers, inline = [], [], {}
    for name, line, text in (("references-bibliques", 2, first), ("autres-references", 3, second)):
        inline[name] = ""
        if chosen[name] == "texte":
            inline[name] = f" ⟨{text}⟩"
        elif chosen[name] == "etage":
            layers.append(f"<b>{line}</b> {text}" if on("numeros-gras") else f"{line} {text}")
        else:
            notes.append(text)
            inline[name] = f"<sup>{_call(chosen, len(notes))}</sup>"
    last_note = ""
    if on("notes-editeur"):
        notes.append("Note de l'éditeur.")
        last_note = f"<sup>{_call(chosen, len(notes))}</sup>"
    opening, closing = _QUOTES[chosen["guillemets-citations"]]
    if opening and on("espace-guillemets"):
        opening, closing = f"{opening}&nbsp;", f"&nbsp;{closing}"

    def quote(text):
        return opening + (italic(text) if on("citations-italiques") else text) + closing

    who = "A " if on("folios-sigle") or chosen["folios-temoin"] == "tous" else ""
    folio = {"marge": said("marque-folio"), "texte": f"⟨{who}12v⟩ ",
             "aucun": ""}[chosen["folios"]]
    margin = f" <small>[{who}12v]</small>" if chosen["folios"] == "marge" else ""
    text = (f"Dixit Petrus: «&nbsp;Venite&nbsp;», inquit.<br>Et cum esset in ciuitate magna uidit turbam multam nimis et docebat, "
            f"{quote('in principio')}{inline['references-bibliques']}.<br>{folio}Item poeta: {quote('arma uirumque cano')}"
            f"{inline['autres-references']}, et cetera{last_note}.{margin}")
    parts = [f"<p>{text}</p>", f"<hr><p><small>{apparatus}</small></p>"]
    parts += [f"<hr><p><small>{layer}</small></p>" for layer in layers]
    if notes:
        parts.append("<hr><p><small>" + "&nbsp;&nbsp; ".join(
            f"<sup>{_call(chosen, rank)}</sup>{note}" for rank, note in enumerate(notes, 1)) + "</small></p>")
    return "".join(parts)


def _call(chosen, rank):
    return "abc"[rank - 1] if chosen["appels-notes"] == "lettres" else str(rank)
