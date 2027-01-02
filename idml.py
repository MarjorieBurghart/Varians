# -*- coding: utf-8 -*-
"""Un fichier IDML (InDesign) d'après ``rendering/edition-idml.xsl``, sans Qt.

``build`` reçoit le document intermédiaire de la feuille et rend l'archive :
des pages chaînées au format voulu, des styles nommés en français que
l'on règle dans InDesign, des marques d'index, et l'apparat de deux façons :

- ``lines`` faux (réglage « apparat-indesign » à ``notes``) : chaque entrée
  est une note de bas de page d'InDesign, dans la même série que les notes de
  l'éditeur ;
- ``lines`` vrai (par défaut) : chaque passage annoté est entre deux repères,
  des notes d'InDesign (objets ``<Note>``, non imprimés). Le script
  ``rendering/varians-apparat.jsx``, lancé dans InDesign, écrit l'apparat et
  les sources au bas des pages d'après les lignes. Un repère s'écrit
  « v|A|12|D » au début et « v|A|12|F|lemme<r/> ] leçon <i>B</i> » à la fin
  (A : apparat, C : références bibliques, B : autres sources). À la place de
  <r/>, le script met en exposant le numéro d'ordre du lemme, s'il est
  plusieurs fois sur sa ligne. Seules les notes de
  l'éditeur sont des notes de bas de page.

La structure suit celle de fichiers écrits par InDesign. ``export`` rend ce
qu'un scénario écrit : l'archive, et le script à côté s'il sert.

Les index de l'édition deviennent un seul index, car InDesign n'en a qu'un
par document : le titre de chacun en est le premier niveau.
"""
from __future__ import annotations

import io
import math
import re
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

from lxml import etree

from latex_index import _levels

SCRIPT = Path(__file__).resolve().parent / "rendering" / "varians-apparat.jsx"
MIMETYPE = "application/vnd.adobe.indesign-idml-package"
_NS = 'xmlns:idPkg="http://ns.adobe.com/AdobeInDesign/idml/1.0/packaging" DOMVersion="8.0"'
_HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
_MM = 72 / 25.4
_PARAGRAPH = "ParagraphStyle/"
_CHARACTER = "CharacterStyle/"
_NO_CHARACTER = "CharacterStyle/$ID/[No character style]"
_SIZES = {"tres-petite": 0.8, "petite": 0.9, "normale": 1, "grande": 1.1, "tres-grande": 1.3, "enorme": 1.57,
          "geante": 1.88}
# InDesign n'a pas le latin : la coupure italienne en est la plus proche.
_LANGUAGES = {"la": "Italian", "it": "Italian", "fr": "French", "fro": "French", "frm": "French",
              "en": "English: UK", "es": "Spanish: Castilian", "de": "German: Reformed"}
_BLOCKS = {"p": "Texte", "suite": "Texte sans retrait", "titre": "Titre", "titre-strophe": "Titre de strophe",
           "locuteur": "Locuteur", "item": "Liste", "vers": "Vers"}
_NOTES = {"apparat": "Note critique", "bible": "Référence biblique", "source": "Note de source", "editeur": "Note de l'éditeur"}
_LAYERS = {"apparat": "A", "bible": "C", "source": "B"}          # les étages de varians-apparat.jsx

# Les styles de caractère : nom, et attributs d'InDesign. La fonte à part.
_STYLES = {"it": ("Italique", 'FontStyle="Italic"'), "gras": ("Gras", 'FontStyle="Bold"'),
           "it gras": ("Italique gras", 'FontStyle="Bold Italic"'),
           "sc": ("Petites capitales", 'Capitalization="SmallCaps"'),
           "sup": ("Exposant", 'Position="Superscript"'), "sub": ("Indice", 'Position="Subscript"'),
           "soul": ("Souligné", 'Underline="true"'), "rature": ("Barré", 'StrikeThru="true"'),
           "folio": ("Folio", ""), "appel": ("Appel de note", ""),
           # ‹ › étirés à la hauteur des majuscules : des chevrons, et non de petits guillemets.
           "chevron": ("Chevron", 'HorizontalScale="110" VerticalScale="210"')}

_TOKENS = re.compile(
    r"\\text(?P<font>it|bf|sc|superscript|subscript)\{|\\(?P<line>uline|sout)\{|\\signe\{"
    r"|\\ensuremath\{\\(?P<angle>langle|rangle)\}|\\(?P<word>textbackslash|textasciitilde|textasciicircum|allowbreak|quad|ldots)\{\}"
    r"|\\hspace\*\{1\.5em\}|\\textendash|\\(?P<char>[{}$&#%_ ,\-])|(?P<command>\\[A-Za-z]+|\\)"
    r"|(?P<brace>[{}~])|(?P<text>[^\\{}~]+)", re.S)
_FONTS = {"it": "it", "bf": "gras", "sc": "sc", "superscript": "sup", "subscript": "sub", "uline": "soul", "sout": "rature"}
_WORDS = {"textbackslash": "\\", "textasciitilde": "~", "textasciicircum": "^", "allowbreak": "\u200b", "quad": "\u2003",
          "ldots": "…"}
_CHARS = {" ": " ", ",": "\u202f", "-": "\u00ad"}
# Les chevrons ⟨ ⟩ manquent à Minion Pro et à la plupart des polices : ‹ ›.
_GLYPHS = str.maketrans("\u27e8\u27e9", "\u2039\u203a")
_TAGS = {"it": "i", "gras": "b", "sc": "c", "sup": "e", "sub": "n", "soul": "u", "rature": "s", "chevron": "g"}


def runs(tex, styles=()):
    """Le texte et les styles des morceaux de *tex*, écrit avec les seules
    commandes de ``edition-latex.xsl`` ; une autre commande est une erreur."""
    found, stack = [], [tuple(styles)]

    def add(text):
        if found and found[-1][1] == stack[-1]:
            found[-1] = (found[-1][0] + text, stack[-1])
        elif text:
            found.append((text, stack[-1]))

    for match in _TOKENS.finditer(tex):
        kind, value = match.lastgroup, match.group()
        if kind in ("font", "line"):
            stack.append((*stack[-1], _FONTS[match[kind]]))
        elif value == "\\signe{" or value == "{":
            stack.append(stack[-1])
        elif value == "}":
            if len(stack) == 1:
                raise ValueError(f"accolade en trop : {tex[:60]}")
            stack.pop()
        elif kind == "angle":
            add("\u27e8" if match[kind] == "langle" else "\u27e9")
        elif kind == "word":
            add(_WORDS[match[kind]])
        elif kind == "char":
            add(_CHARS.get(match[kind], match[kind]))
        elif kind == "text":
            add(value)
        elif value == "~":
            add("\u00a0")
        elif value == "\\textendash":
            add("\u2013")
        elif value.startswith("\\hspace"):
            add("\u2003")
        else:
            raise ValueError(f"commande inconnue : {value}")
    if len(stack) != 1:
        raise ValueError(f"accolade manquante : {tex[:60]}")
    return found


def _style_id(name):
    """Un nom dans un identifiant : InDesign y écrit « : » et « % » ainsi."""
    return name.replace("%", "%25").replace(":", "%3a")


def _range(content, styles=(), extra=""):
    """Un passage : son style de caractère ; les autres, en forçage."""
    styles = set(styles)
    names = []
    if {"it", "gras"} <= styles:
        names.append("it gras")
        styles -= {"it", "gras"}
    names += [name for name in _STYLES if name in styles]
    reference = _CHARACTER + _style_id(_STYLES[names[0]][0]) if names else _NO_CHARACTER
    attributes = "".join(" " + _STYLES[name][1] for name in names[1:] if _STYLES[name][1])
    return f"<CharacterStyleRange AppliedCharacterStyle={quoteattr(reference)}{attributes}{extra}>{content}</CharacterStyleRange>"


def _split_angles(text, styles):
    """Les morceaux de *text*, les chevrons à part, dans leur propre style."""
    for part in re.split("([\u27e8\u27e9])", text):
        if part:
            # L'espace d'un deux-points ou d'un guillemet ne coupe pas une ligne.
            yield ((part.translate(_GLYPHS), ("chevron",)) if part in "\u27e8\u27e9"
                   else (re.sub(r" (?=[:;?!»])|(?<=«) ", "\u00a0", part), styles))


def _text(text, styles=()):
    return "".join(_range(f"<Content>{escape(part)}</Content>", own) for part, own in _split_angles(text, styles))


def _tex(tex, styles=()):
    return "".join(_text(*run) for run in runs(tex, styles))


def _paragraph(style, content, last=False):
    return (f"<ParagraphStyleRange AppliedParagraphStyle={quoteattr(_PARAGRAPH + _style_id(style))}>{content}"
            + ("" if last else _range("<Br/>")) + "</ParagraphStyleRange>")


def _plain(tex):
    return "".join(text for text, _styles in runs(tex))


class _Index:
    """L'index d'InDesign : des sujets emboîtés, quatre niveaux au plus."""

    def __init__(self, titles):
        self.titles = titles                       # {nom: titre}
        self.topics = {}                           # {(titre, niveau…): (clé, identifiant)}
        self.marks = 0

    def mark(self, name, tex):
        levels = [(f"{list(self.titles).index(name):02}", self.titles[name]),
                  *((key, _plain(text)) for key, text in _levels(tex))][:4]
        path, reference = (), "varindex"
        for key, text in levels:
            path += (text,)
            reference += "Topicn" + _style_id(text)
            self.topics.setdefault(path, (key, reference))
        self.marks += 1
        return _range(f'<PageReference Self="varpr{self.marks}" PageReferenceType="CurrentPage"'
                      f' ReferencedTopic={quoteattr(reference)}/>')

    def xml(self):
        def topics(parent):
            return "".join(
                f"<Topic Self={quoteattr(reference)} SortOrder={quoteattr(key)} Name={quoteattr(path[-1])}>{topics(path)}</Topic>"
                for path, (key, reference) in self.topics.items() if path[:-1] == parent)
        return f'<Index Self="varindex">{topics(())}</Index>' if self.topics else ""


def _marker(level, number, text=None):
    """Un repère : une note d'InDesign, invisible à l'impression."""
    content = f"v|{level}|{number}|" + ("D" if text is None else "F|" + text)
    return _range(
        '<Note Collapsed="true" CreationDate="2000-01-01T00:00:00" ModificationDate="2000-01-01T00:00:00" UserName="Varians"'
        ' AppliedDocumentUser="dDocumentUser0"><ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/$ID/[No paragraph style]">'
        + _range(f"<Content>{escape(content)}</Content>") + "</ParagraphStyleRange></Note>")


def _tagged(tex):
    """*tex* pour un repère : « ego <i>om.</i> »."""
    found = []
    for run, outer in runs(tex):
        for text, styles in _split_angles(run, outer):
            text = escape(text)
            for style in dict.fromkeys(styles):
                text = f"<{_TAGS[style]}>{text}</{_TAGS[style]}>"
            found.append(text)
    return "".join(found)


def _block(block, index, separator, numbers=None):
    """Les passages d'un bloc. Les espaces : comme ``f:tex-bloc``, une seule
    entre deux mots, aucune au bord du bloc ni avant un appel de note.
    *numbers* : {passage: numéro} s'il faut des repères ; sinon, des notes."""
    out, due, edge, called = [_tex(block.get("avant"))], False, True, False
    for child in block:
        space = " " if due and not edge else ""
        if child.tag == "t":
            text = child.text or ""
            words = text.strip(" \t\r\n")
            if words:
                before = " " if (due or text[0] in " \t\r\n") and not edge else ""
                out.append(_text(before + re.sub(r"[ \t\r\n]+", " ", words), child.get("s").split()))
                due, edge, called = text[-1] in " \t\r\n", False, False
            else:
                due = due or bool(text)
        elif child.tag == "debut" and numbers is not None:
            out += [_text(space), _marker(*numbers[child.get("n")])]
            due, edge = False, due or edge
        elif child.tag == "note" and numbers is not None and child.get("genre") != "editeur":
            lemma = _tagged(child.get("lemme"))
            out.append(_marker(*numbers[child.get("n")],
                               (lemma + "<r/>" + separator + " " if lemma else "") + _tagged(child.get("tex"))))
        elif child.tag == "note":
            lemma = child.get("lemme")
            body = _text("\u2002") + (_tex(lemma) + _text(separator + " ") if lemma else "") + _tex(child.get("tex"))
            if called:                              # deux appels de suite : « 1,2 »
                out.append(_text(",", ("sup",)))
            out.append(_range("<Footnote>" + _paragraph(
                _NOTES[child.get("genre")], _range("<Content><?ACE 4?></Content>") + body, last=True)
                + "</Footnote>", ("appel",), ' Position="Superscript"'))
            called = True
        elif child.tag == "o":
            out.append(_text(f"{space}\u27e8{child.text}\u27e9", ("folio",)))
            due, edge, called = due, False, False
            if space:                               # l'espace suit aussi le folio
                due = True
        elif child.tag == "x":
            glued = child.get("colle") == "true"
            tex = child.get("tex")                  # LaTeX fond deux espaces en une, non InDesign
            out.append(_tex(tex) if glued or not space else _text(space) + _tex(tex.lstrip(" ")))
            due, edge, called = due and glued, False, False
        elif child.tag == "i" and index is not None:
            out.append(index.mark(child.get("index"), child.get("tex")))
    return "".join(out)


def _story(identifier, content):
    return (_HEAD + f'<idPkg:Story {_NS}><Story Self="{identifier}" AppliedTOCStyle="n" TrackChanges="false"'
            ' StoryTitle="$ID/" AppliedNamedGrid="n"><StoryPreference OpticalMarginAlignment="false" OpticalMarginSize="12"'
            ' FrameType="TextFrameType" StoryOrientation="Horizontal" StoryDirection="LeftToRightDirection"/>'
            '<InCopyExportOption IncludeGraphicProxies="true" IncludeAllResources="false"/>'
            f'{content}</Story></idPkg:Story>')


def _frame(identifier, story, box, before="n", after="n", overrides=False):
    """Un bloc de texte ; *box* : gauche, haut, droite, bas, dans la planche."""
    left, top, right, bottom = (f"{value:.4f}" for value in box)
    points = "".join(f'<PathPointType Anchor="{x} {y}" LeftDirection="{x} {y}" RightDirection="{x} {y}"/>'
                     for x, y in ((left, top), (left, bottom), (right, bottom), (right, top)))
    return (f'<TextFrame Self="{identifier}" ParentStory="{story}" PreviousTextFrame="{before}" NextTextFrame="{after}"'
            f' ContentType="TextType" OverriddenPageItemProps=""{" AllowOverrides=" + chr(34) + "true" + chr(34) if overrides else ""}'
            ' ItemLayer="varlayer" Locked="false" AppliedObjectStyle="ObjectStyle/$ID/[None]" Visible="true" Name="$ID/"'
            ' ItemTransform="1 0 0 1 0 0"><Properties><PathGeometry><GeometryPathType PathOpen="false"><PathPointArray>'
            f'{points}</PathPointArray></GeometryPathType></PathGeometry></Properties>'
            '<TextFramePreference TextColumnCount="1"/></TextFrame>')


class _Page:
    """Les mesures, en points ; l'axe de la planche est la reliure."""

    def __init__(self, root):
        number = {name: float(root.get(name)) for name in (
            "largeur", "hauteur", "marge-interieure", "marge-exterieure", "marge-haut", "marge-bas", "corps", "interligne")}
        self.width, self.height = number["largeur"] * _MM, number["hauteur"] * _MM
        self.inner, self.outer = number["marge-interieure"] * _MM, number["marge-exterieure"] * _MM
        self.top, self.bottom = number["marge-haut"] * _MM, number["marge-bas"] * _MM
        self.size = number["corps"]
        self.leading = self.size * 1.2 * number["interligne"]
        self.facing = root.get("recto-verso") == "true"

    def text(self, left):
        """Le rectangle d'empagement de la page de gauche ou de droite."""
        start = -self.width + self.outer if left else self.inner
        return (start, -self.height / 2 + self.top, start + self.width - self.inner - self.outer, self.height / 2 - self.bottom)

    def xml(self, identifier, left, name, master, overrides=""):
        width = self.width - self.inner - self.outer
        return (f'<Page Self="{identifier}" GeometricBounds="0 0 {self.height:.4f} {self.width:.4f}"'
                f' ItemTransform="1 0 0 1 {-self.width if left else 0:.4f} {-self.height / 2:.4f}" Name="{name}"'
                f' AppliedTrapPreset="TrapPreset/$ID/kDefaultTrapStyleName" OverrideList="{overrides}" AppliedMaster="{master}"'
                ' MasterPageTransform="1 0 0 1 0 0" TabOrder="" GridStartingPoint="TopOutside" UseMasterGrid="true">'
                f'<MarginPreference ColumnCount="1" ColumnGutter="12" Top="{self.top:.4f}" Bottom="{self.bottom:.4f}"'
                f' Left="{self.inner:.4f}" Right="{self.outer:.4f}" ColumnDirection="Horizontal" ColumnsPositions="0 {width:.4f}"/></Page>')

    def count(self, root):
        """Le nombre de pages, estimé largement : InDesign compose, pas nous."""
        width = self.width - self.inner - self.outer
        height = self.height - self.top - self.bottom
        used = 0.0
        for block in root.iter("bloc", "temoin"):
            length = len("".join(block.itertext())) + sum(len(x.get("tex")) for x in block.iter("x"))
            used += math.ceil(length / (width / (self.size * 0.41)) + 0.3) * self.leading
            for note in block.iter("note"):
                length = len(_plain(note.get("tex"))) + len(_plain(note.get("lemme") or "")) + 6
                used += math.ceil(length / (width / (self.size * 0.82 * 0.41))) * self.size
            if block.get("type") == "titre":
                used += 2 * self.leading
        return max(2, math.ceil(used / height * 1.06) + 1)


def _paragraph_styles(root, page):
    """(nom, parent, attributs, interligne) des styles de paragraphe."""
    size, leading = page.size, page.leading
    small = round(size * 0.82, 1)
    head = size * _SIZES[root.get("taille-titres")]
    title = size * _SIZES[root.get("taille-titre")]
    face = {"italique": ' FontStyle="Italic"', "gras": ' FontStyle="Bold"',
            "petites-capitales": ' Capitalization="SmallCaps"'}.get(root.get("style-titres"), "")
    main = {"italique": ' FontStyle="Italic"', "gras": ' FontStyle="Bold"',
            "petites-capitales": ' Capitalization="SmallCaps"'}.get(root.get("style-titre"), "")
    centre = ' Justification="CenterAlign"'
    between = float(root.get("espace-paragraphes")) * _MM
    # Un filet court au-dessus de chaque étage.
    rule = (f'RuleAbove="true" RuleAboveLineWeight="0.4" RuleAboveOffset="{small:g}" RuleAboveLeftIndent="0"'
            f' RuleAboveRightIndent="{page.width - page.inner - page.outer - 72:.3f}" RuleAboveWidth="ColumnWidth"')
    headings = centre if root.get("alignement-titres") == "centre" else ' Justification="LeftAlign"'
    return [
        ("Base", "", f'FontStyle="Regular" PointSize="{size:g}" Justification="LeftJustified" Hyphenation="true"'
         ' Composer="HL Composer" Ligatures="true"', leading),
        ("Texte", "Base", f'FirstLineIndent="{size * 1.5:g}" SpaceAfter="{between:.3f}"', None),
        ("Texte sans retrait", "Texte", 'FirstLineIndent="0"', None),
        ("Vers", "Base", f'LeftIndent="{size * 3:g}" FirstLineIndent="{-size * 1.5:g}" Justification="LeftAlign"', None),
        ("Vers, fin de strophe", "Vers", f'SpaceAfter="{leading / 2:g}"', None),
        ("Liste", "Base", f'LeftIndent="{size * 1.5:g}" FirstLineIndent="{-size * 1.5:g}"', None),
        ("Locuteur", "Base", 'Capitalization="SmallCaps" KeepWithNext="1"', None),
        ("Titre de l'édition", "Base", f'PointSize="{title:g}" SpaceAfter="{leading:g}" Hyphenation="false"{centre}{main}', title * 1.2),
        ("Auteur", "Base", f'SpaceAfter="{leading:g}"{centre}', None),
        ("Titre", "Base", f'PointSize="{head:g}" KeepWithNext="2" Hyphenation="false" '
         f'SpaceBefore="{float(root.get("espace-avant-titres")) * _MM:.3f}" '
         f'SpaceAfter="{float(root.get("espace-apres-titres")) * _MM:.3f}"{headings}{face}', head * 1.2),
        ("Titre de strophe", "Base", 'FontStyle="Italic" KeepWithNext="1"', None),
        ("Titre des sigles", "Base", f'FontStyle="Italic" SpaceBefore="{leading:g}" KeepWithNext="1"{centre}', None),
        ("Sigles", "Base", f'LeftIndent="{size * 2:g}" FirstLineIndent="{-size * 2:g}"', None),
        ("Note", "Base", f'PointSize="{small:g}"', small * 1.2),
        *((name, "Note", "", None) for name in _NOTES.values()),
        ("Apparat", "Note", rule, None),
        ("Étage biblique", "Note", f'SpaceBefore="{float(root.get("espace-avant-sources")):g}" {rule}', None),
        ("Étage des sources", "Note", f'SpaceBefore="{float(root.get("espace-avant-sources")):g}" {rule}', None),
        ("Numéro de ligne", "Base", f'PointSize="{round(size * 0.7, 1):g}" Hyphenation="false"', None),
        ("Titre courant", "Base", f'PointSize="{size * 0.9:g}" Capitalization="SmallCaps" Hyphenation="false"{centre}', None),
        ("Pagination", "Base", 'Justification="AwayFromBindingSide"', None),
        ("Index, titre", "Base", f'FontStyle="Italic" SpaceBefore="{leading:g}" KeepWithNext="2"{centre}', None),
        ("Index, niveau 1", "Note", 'FontStyle="Bold" Justification="LeftAlign" KeepWithNext="1"', None),
        ("Index, niveau 2", "Note", f'LeftIndent="{size:g}" Justification="LeftAlign"', None),
        ("Index, niveau 3", "Note", f'LeftIndent="{size * 2:g}" Justification="LeftAlign"', None),
    ]


def _bold(font):
    """Le nom du gras de *font*. Le Minion Pro d'Adobe n'est pas toujours
    livré avec « Bold » (essai dans InDesign) ; il a « Semibold »."""
    return "Semibold" if font.casefold().startswith("minion") else "Bold"


def _styles_xml(root, page, language):
    font = escape(root.get("police"))
    # Les pages d'un index, au bout de la ligne après des points, comme en LaTeX.
    tab = ('<TabList type="list"><ListItem type="record"><Alignment type="enumeration">RightAlign</Alignment>'
           '<AlignmentCharacter type="string">.</AlignmentCharacter><Leader type="string">.</Leader>'
           f'<Position type="unit">{page.width - page.inner - page.outer:.3f}</Position></ListItem></TabList>')
    characters = "".join(
        f'<CharacterStyle Self={quoteattr(_CHARACTER + _style_id(name))} Imported="false" Name={quoteattr(name)} {attributes}'
        + (f' BaselineShift="{-0.17 * page.size:.2f}">' if name == "Chevron" else ">") +
        '<Properties><BasedOn type="string">$ID/[No character style]</BasedOn></Properties></CharacterStyle>'
        for name, attributes in _STYLES.values())
    paragraphs = []
    for name, parent, attributes, leading in _paragraph_styles(root, page):
        based = (f'<BasedOn type="object">{escape(_PARAGRAPH + _style_id(parent))}</BasedOn>' if parent
                 else '<BasedOn type="string">$ID/[No paragraph style]</BasedOn>')
        own = _PARAGRAPH + _style_id(name)
        paragraphs.append(
            f'<ParagraphStyle Self={quoteattr(own)} Name={quoteattr(name)} Imported="false" NextStyle={quoteattr(own)} {attributes}'
            + (f' AppliedLanguage={quoteattr("$ID/" + language)}' if not parent and language else "") + f'><Properties>{based}'
            + (f'<Leading type="unit">{leading:.3f}</Leading>' if leading else "")
            + ("" if parent else f'<AppliedFont type="string">{font}</AppliedFont>')
            + (tab if name.startswith("Index, niveau") else "") + "</Properties></ParagraphStyle>")
    xml = (
        _HEAD + f'<idPkg:Styles {_NS}><RootCharacterStyleGroup Self="varcs">'
        f'<CharacterStyle Self="{_NO_CHARACTER}" Imported="false" Name="$ID/[No character style]"/>{characters}'
        '</RootCharacterStyleGroup><RootParagraphStyleGroup Self="varps">'
        '<ParagraphStyle Self="ParagraphStyle/$ID/[No paragraph style]" Name="$ID/[No paragraph style]" Imported="false"'
        ' FillColor="Color/Black"/><ParagraphStyle Self="ParagraphStyle/$ID/NormalParagraphStyle" Name="$ID/NormalParagraphStyle"'
        ' Imported="false" NextStyle="ParagraphStyle/$ID/NormalParagraphStyle"><Properties>'
        f'<BasedOn type="string">$ID/[No paragraph style]</BasedOn></Properties></ParagraphStyle>{"".join(paragraphs)}'
        '</RootParagraphStyleGroup><RootCellStyleGroup Self="varcells"><CellStyle Self="CellStyle/$ID/[None]"'
        ' AppliedParagraphStyle="ParagraphStyle/$ID/[No paragraph style]" Name="$ID/[None]"/></RootCellStyleGroup>'
        '<RootTableStyleGroup Self="vartables"><TableStyle Self="TableStyle/$ID/[No table style]" Name="$ID/[No table style]"/>'
        '</RootTableStyleGroup><RootObjectStyleGroup Self="varobjects"><ObjectStyle Self="ObjectStyle/$ID/[None]" Name="$ID/[None]"/>'
        '</RootObjectStyleGroup></idPkg:Styles>')
    return xml.replace('FontStyle="Bold', f'FontStyle="{_bold(root.get("police"))}')


def _preferences_xml(root, page, lines):
    facing = str(page.facing).lower()
    restart = "PageRestart" if root.get("notes-par-page") == "true" else "DontRestart"
    numbering = "LowerLetters" if lines and root.get("appels-notes") == "lettres" else "Arabic"
    levels = " ".join(f'Level{number}Style={quoteattr(_PARAGRAPH + name)}' for number, name in enumerate(
        ("Index, titre", "Index, niveau 1", "Index, niveau 2", "Index, niveau 3"), 1))
    return (
        _HEAD + f'<idPkg:Preferences {_NS}>'
        '<TextPreference TypographersQuotes="true" HighlightSubstitutedFonts="true" UseOpticalSize="true" SuperscriptSize="58.3"'
        ' SuperscriptPosition="33.3" SubscriptSize="58.3" SubscriptPosition="33.3" SmallCap="70" SmartTextReflow="true"'
        ' AddPages="EndOfStory" LimitToMasterTextFrames="true" PreserveFacingPageSpreads="false" DeleteEmptyPages="true"/>'
        f'<FootnoteOption StartAt="1" Prefix="" Suffix="" FootnoteTextStyle="{_PARAGRAPH}Note" FootnoteMarkerStyle='
        f'{quoteattr(_CHARACTER + "Appel de note")} SeparatorText="&#x2002;" SpaceBetween="0" Spacer="8" RuleOn="true"'
        ' RuleLineWeight="0.4" RuleTint="100" RuleLeftIndent="0" RuleWidth="72" RuleOffset="0" ContinuingRuleOn="true"'
        ' ContinuingRuleLineWeight="0.4" ContinuingRuleTint="100" ContinuingRuleLeftIndent="0" ContinuingRuleWidth="72"'
        ' ContinuingRuleOffset="0"><Properties><FootnoteNumberingStyle type="enumeration">'
        f'{numbering}</FootnoteNumberingStyle>'
        f'<RestartNumbering type="enumeration">{restart}</RestartNumbering>'
        '<ShowPrefixSuffix type="enumeration">NoPrefixSuffix</ShowPrefixSuffix>'
        '<MarkerPositioning type="enumeration">SuperscriptMarker</MarkerPositioning></Properties></FootnoteOption>'
        f'<DocumentPreference PageHeight="{page.height:.4f}" PageWidth="{page.width:.4f}" CreatePrimaryTextFrame="true"'
        f' PagesPerDocument="1" FacingPages="{facing}" DocumentBleedTopOffset="0" DocumentBleedBottomOffset="0"'
        ' DocumentBleedInsideOrLeftOffset="0" DocumentBleedOutsideOrRightOffset="0" DocumentBleedUniformSize="true"'
        ' AllowPageShuffle="true" OverprintBlack="true" Intent="PrintIntent" PageBinding="LeftToRight"'
        ' ColumnDirection="Horizontal" MasterTextFrame="true"/>'
        f'<MarginPreference ColumnCount="1" ColumnGutter="12" Top="{page.top:.4f}" Bottom="{page.bottom:.4f}"'
        f' Left="{page.inner:.4f}" Right="{page.outer:.4f}" ColumnDirection="Horizontal"/>'
        '<ViewPreference HorizontalMeasurementUnits="Millimeters" VerticalMeasurementUnits="Millimeters"'
        ' TypographicMeasurementUnits="Points" TextSizeMeasurementUnits="Points" StrokeMeasurementUnits="Points"/>'
        # Le style des titres : le titre courant suit.
        f'<IndexOptions Title="Indices" TitleStyle={quoteattr(_PARAGRAPH + "Titre")} ReplaceExistingIndex="true"'
        ' IncludeBookDocuments="false" IncludeHiddenEntries="false" IndexFormat="NestedFormat" IncludeSectionHeadings="false"'
        f' IncludeEmptyIndexSections="false" {levels} PageNumberStyle="{_NO_CHARACTER}" FollowingTopicSeparator="^t"'
        ' BetweenEntriesSeparator="; " PageRangeSeparator="^=" BetweenPageNumbersSeparator=", "'
        ' BeforeCrossReferenceSeparator=". " EntryEndSeparator=""/></idPkg:Preferences>')


_GRAPHIC = (
    _HEAD + f'<idPkg:Graphic {_NS}><Color Self="Color/Black" Model="Process" Space="CMYK" ColorValue="0 0 0 100"'
    ' ColorOverride="Specialblack" AlternateSpace="NoAlternateColor" AlternateColorValue="" Name="Black" ColorEditable="false"'
    ' ColorRemovable="false" Visible="true" SwatchCreatorID="7937"/><Color Self="Color/Paper" Model="Process" Space="CMYK"'
    ' ColorValue="0 0 0 0" ColorOverride="Specialpaper" AlternateSpace="NoAlternateColor" AlternateColorValue="" Name="Paper"'
    ' ColorEditable="true" ColorRemovable="false" Visible="true" SwatchCreatorID="7937"/><Color Self="Color/Registration"'
    ' Model="Registration" Space="CMYK" ColorValue="100 100 100 100" ColorOverride="Specialregistration"'
    ' AlternateSpace="NoAlternateColor" AlternateColorValue="" Name="Registration" ColorEditable="false" ColorRemovable="false"'
    ' Visible="true" SwatchCreatorID="7937"/><Swatch Self="Swatch/None" Name="None" ColorEditable="false"'
    ' ColorRemovable="false" Visible="true" SwatchCreatorID="7937"/><StrokeStyle Self="StrokeStyle/$ID/Solid"'
    ' Name="$ID/Solid"/></idPkg:Graphic>')


def _fonts_xml(font):
    faces = "".join(
        f'<Font Self={quoteattr(f"varfontFontn{font} {face}")} FontFamily={quoteattr(font)} Name={quoteattr(f"{font} {face}")}'
        f' PostScriptName="$ID/" Status="Installed" FontStyleName="{face}" FontType="Unknown" WritingScript="0" FullName=""'
        ' FullNameNative="" FontStyleNameNative="" PlatformName="$ID/" Version=""/>'
        for face in ("Regular", "Italic", _bold(font), _bold(font) + " Italic"))
    return _HEAD + f'<idPkg:Fonts {_NS}><FontFamily Self="varfont" Name={quoteattr(font)}>{faces}</FontFamily></idPkg:Fonts>'


_BACKING = (
    _HEAD + f'<idPkg:BackingStory {_NS}><XmlStory Self="varbacking" AppliedTOCStyle="n" TrackChanges="false" StoryTitle="$ID/"'
    ' AppliedNamedGrid="n"><StoryPreference OpticalMarginAlignment="false" OpticalMarginSize="12" FrameType="TextFrameType"'
    ' StoryOrientation="Horizontal" StoryDirection="LeftToRightDirection"/><ParagraphStyleRange'
    ' AppliedParagraphStyle="ParagraphStyle/$ID/NormalParagraphStyle"><CharacterStyleRange'
    f' AppliedCharacterStyle="{_NO_CHARACTER}"/></ParagraphStyleRange></XmlStory></idPkg:BackingStory>')
_CONTAINER = (
    _HEAD + '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles>'
    '<rootfile full-path="designmap.xml" media-type="text/xml"/></rootfiles></container>')
_RUNNING = "Titre courant"


def _language_xml(language):
    main, _colon, sub = language.partition(": ")
    return (f'<Language Self={quoteattr("Language/$ID/" + _style_id(language))} Name={quoteattr("$ID/" + language)}'
            f' PrimaryLanguageName="$ID/{main}" SublanguageName="$ID/{sub}" HyphenationVendor="Hunspell" SpellingVendor="Hunspell"/>')


def _master(page, title, running):
    """Le gabarit : empagement principal, titre courant, pagination.
    *running* : False si aucune page n'a de titre courant. Rend le XML et les
    textes (identifiant, contenu)."""
    sides = ((True, "g"), (False, "d")) if page.facing else ((False, "d"),)
    pages, frames, stories = [], [], [("vargm", _paragraph("Texte", _range(""), last=True))]
    for left, side in sides:
        box = page.text(left)
        others = [f"varg{other}" for _left, other in sides if other != side]
        pages.append(page.xml(f"vargp{side}", left, "A", "n"))
        frames.append(_frame(f"varg{side}", "vargm", box, others[0] if others and not left else "n",
                             others[0] if others and left else "n", overrides=True))
        band = (box[1] - 2.2 * page.leading, box[1] - 0.8 * page.leading)
        variable = (f'<TextVariableInstance Self="vartvi{side}" Name="{_RUNNING}" ResultText={quoteattr(title)}'
                    f' AssociatedTextVariable="dTextVariablen{_RUNNING}"/>')
        content = _text(title) if left or not running else _range(variable)
        stories += [(f"vargt{side}", _paragraph("Titre courant", content, last=True)),
                    (f"vargn{side}", _paragraph("Pagination", _range("<Content><?ACE 18?></Content>"), last=True))]
        room = 2.5 * page.size                                # le numéro, puis le titre à côté
        number = (box[0], box[0] + room) if left else (box[2] - room, box[2])
        frames.append(_frame(f"varft{side}", f"vargt{side}", (box[0] + room, band[0], box[2] - room, band[1]), overrides=True))
        frames.append(_frame(f"varfn{side}", f"vargn{side}", (number[0], band[0], number[1], band[1]), overrides=True))
    first = "vargg" if page.facing else "vargd"
    return (_HEAD + f'<idPkg:MasterSpread {_NS}><MasterSpread Self="varmaster" ItemTransform="1 0 0 1 0 0"'
            ' OverriddenPageItemProps="" Name="A-Gabarit" NamePrefix="A" BaseName="Gabarit" ShowMasterItems="true"'
            f' PageCount="{len(sides)}" PrimaryTextFrame="{first}">{"".join(pages)}{"".join(frames)}'
            '</MasterSpread></idPkg:MasterSpread>'), stories


def _spreads(page, count, first):
    """Les planches : (identifiant, XML). *first* : le numéro de la première
    page ; un numéro pair est à gauche."""
    groups, left = [], page.facing and first % 2 == 0
    for rank in range(count):
        side = page.facing and (left if rank % 2 == 0 else not left)
        if side or not groups or not page.facing:
            groups.append([])
        groups[-1].append((rank, side))
    found = []
    for number, group in enumerate(groups):
        pages, frames = [], []
        for rank, side in group:
            pages.append(page.xml(f"varp{rank}", side, rank + first, "varmaster",
                                  f"{'vargg' if side else 'vargd'} vart{rank}"))
            frames.append(_frame(f"vart{rank}", "vartext", page.text(side), f"vart{rank - 1}" if rank else "n",
                                 f"vart{rank + 1}" if rank + 1 < count else "n"))
        found.append((f"vars{number}", _HEAD + f'<idPkg:Spread {_NS}><Spread Self="vars{number}" FlattenerOverride="Default"'
                      f' AllowPageShuffle="true" ItemTransform="1 0 0 1 0 {number * (page.height + 180):.4f}"'
                      f' ShowMasterItems="true" PageCount="{len(group)}" BindingLocation="{int(group[0][1])}"'
                      f' PageTransitionType="None">{"".join(pages)}{"".join(frames)}</Spread></idPkg:Spread>'))
    return found


def _label(root):
    """Les réglages que lit varians-apparat.jsx."""
    settings = {"numerotation": "numerotation-lignes", "pas": "pas-lignes", "premier": "premier-numero-ligne",
                "marge": "marge-lignes", "unique": "numero-ligne-unique", "gras": "numeros-gras",
                "separateur": "separateur-entrees", "ecart": "espace-avant-apparat"}
    value = "\n".join(f"{key}={root.get(name)}" for key, name in settings.items())
    return ("<Properties><Label><KeyValuePair Key=\"varians\" Value="
            + quoteattr(value) + "/></Label></Properties>")


def export(document: bytes) -> tuple[bytes, dict[str, bytes]]:
    """L'archive IDML, et les fichiers à mettre à côté ({nom: contenu}) : le
    script d'InDesign, si l'apparat est par numéros de ligne."""
    script = {} if _in_footnotes(etree.fromstring(document)) else {SCRIPT.name: SCRIPT.read_bytes()}
    return build(document), script


def _in_footnotes(root):
    return root.get("apparat") == "notes"


def build(document: bytes, pages: int = 0, lines: bool | None = None) -> bytes:
    """L'archive IDML du document intermédiaire *document*. *pages* : leur
    nombre, s'il est connu (sinon, une estimation). *lines* : des repères
    pour l'apparat par numéros de ligne, au lieu de notes de bas de page ; None : ce que dit le document."""
    root = etree.fromstring(document)
    page = _Page(root)
    titles = {index.get("nom"): index.get("titre") for index in root.iter("index")}
    index = _Index(titles) if titles else None
    paragraphs = [("Titre de l'édition", _text(e.text)) for e in root.iter("titre")]
    paragraphs += [("Auteur", _text(e.text)) for e in root.iter("auteur")]
    for witnesses in root.iter("temoins"):
        paragraphs.append(("Titre des sigles", _text(witnesses.get("titre"))))
        paragraphs += [("Sigles", _text(e.get("sigle"), ("it",)) + _text("\u2003" + (e.text or "")))
                       for e in witnesses.iter("temoin")]
    if lines is None:
        lines = not _in_footnotes(root)
    blocks = list(root.iter("bloc"))
    numbers = {}
    if lines:
        for note in root.iter("note"):
            if note.get("n"):
                numbers.setdefault(note.get("n"), (_LAYERS[note.get("genre")], len(numbers) + 1))
    for rank, block in enumerate(blocks):
        style = _BLOCKS[block.get("type")]
        if style == "Vers" and (rank + 1 == len(blocks) or blocks[rank + 1].get("groupe") != block.get("groupe")):
            style = "Vers, fin de strophe"
        paragraphs.append((style, _block(block, index, root.get("separateur-lemme"), numbers if lines else None)))
    content = "".join(_paragraph(style, xml, rank + 1 == len(paragraphs)) for rank, (style, xml) in enumerate(paragraphs))

    title = root.get("titre")
    language = _LANGUAGES.get(root.get("langue"), "")
    first = int(root.get("premiere-page"))
    count = pages or page.count(root)
    running = any(block.get("type") == "titre" for block in blocks)
    master, stories = _master(page, title, running)
    stories.append(("vartext", content))
    spreads = _spreads(page, count, first)
    variable = (
        f'<TextVariable Self="dTextVariablen{_RUNNING}" Name="{_RUNNING}" VariableType="MatchParagraphStyleType">'
        f'<MatchParagraphStylePreference TextBefore="" TextAfter="" AppliedParagraphStyle="{_PARAGRAPH}Titre"'
        ' SearchStrategy="LastOnPage" ChangeCase="None" DeleteEndPunctuation="false"/></TextVariable>')
    design = (
        _HEAD + '<?aid style="50" type="document" readerVersion="6.0" featureSet="257" product="8.0(370)" ?>\n'
        f'<Document {_NS} Self="d" StoryList="{" ".join(name for name, _xml in stories)}" Name={quoteattr(title)}'
        ' ZeroPoint="0 0" ActiveLayer="varlayer">' + (_label(root) if lines else "") + (_language_xml(language) if language else "")
        + '<idPkg:Graphic src="Resources/Graphic.xml"/><idPkg:Fonts src="Resources/Fonts.xml"/>'
        '<idPkg:Styles src="Resources/Styles.xml"/><idPkg:Preferences src="Resources/Preferences.xml"/>'
        f'{variable}<Layer Self="varlayer" Name="Texte" Visible="true" Locked="false" IgnoreWrap="false" ShowGuides="true"'
        ' LockGuides="false" UI="true" Expendable="true" Printable="true"><Properties><LayerColor type="enumeration">LightBlue'
        '</LayerColor></Properties></Layer><idPkg:MasterSpread src="MasterSpreads/MasterSpread_varmaster.xml"/>'
        + "".join(f'<idPkg:Spread src="Spreads/Spread_{name}.xml"/>' for name, _xml in spreads)
        + f'<Section Self="varsection" Length="{count}" Name="" ContinueNumbering="false" IncludeSectionPrefix="false"'
        f' PageNumberStart="{first}" Marker="" PageStart="varp0" SectionPrefix=""><Properties>'
        '<PageNumberStyle type="enumeration">Arabic</PageNumberStyle></Properties></Section>'
        + ('<DocumentUser Self="dDocumentUser0" UserName="Varians"/>' if lines else "") + (index.xml() if index else "")
        + '<idPkg:BackingStory src="XML/BackingStory.xml"/>'
        + "".join(f'<idPkg:Story src="Stories/Story_{name}.xml"/>' for name, _xml in stories) + "</Document>")
    parts = [("designmap.xml", design), ("META-INF/container.xml", _CONTAINER), ("Resources/Graphic.xml", _GRAPHIC),
             ("Resources/Fonts.xml", _fonts_xml(root.get("police"))), ("Resources/Styles.xml", _styles_xml(root, page, language)),
             ("Resources/Preferences.xml", _preferences_xml(root, page, lines)), ("XML/BackingStory.xml", _BACKING),
             ("MasterSpreads/MasterSpread_varmaster.xml", master),
             *((f"Spreads/Spread_{name}.xml", xml) for name, xml in spreads),
             *((f"Stories/Story_{name}.xml", _story(name, xml)) for name, xml in stories)]
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        # Comme l'epub : le type d'abord, non comprimé.
        archive.writestr(zipfile.ZipInfo("mimetype"), MIMETYPE)
        for name, xml in parts:
            archive.writestr(name, xml.encode("utf-8"))
    return buffer.getvalue()
