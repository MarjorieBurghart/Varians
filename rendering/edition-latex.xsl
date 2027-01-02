<?xml version="1.0" encoding="UTF-8"?>
<!--
  Édition imprimée : une édition critique TEI en LaTeX, avec reledmac
  (XeLaTeX ou LuaLaTeX). Scénario Saxon, XSLT 3.0.

  Les conventions de l'apparat reprennent celles de la feuille TEI vers LaTeX
  de la TEI Critical Apparatus Toolbox (Marjorie Burghart) : apparat en bas de
  casse, addition précédée du dernier mot du texte (« inquit ] mecum add. B »),
  lemme long abrégé, <note type="altLem">, sources à un étage séparé,
  citations coupées reliées par @next et @prev, index des noms et des lieux.
  Leçon retenue, sigles, lacunes, folios et coupures de mots : règles communes
  de Varians (apparat-commun.xsl).

  Tous les choix de mise en page sont des paramètres, décrits pour
  l'utilisateur par latex_options.py (le formulaire) ; un test vérifie que
  les deux listes et les valeurs par défaut sont les mêmes.

  Fonctionnement, en trois passes :
  1. mode « plat » : le texte établi devient une suite plate de morceaux :
     f:b (un bloc commence : paragraphe, vers, titre…), f:t (du texte et ses
     styles), f:d et f:f (début et fin d'un passage annoté), f:n (une note),
     f:o (un folio), f:i (une entrée d'index) ;
  2. f:blocs : les morceaux sont réunis en blocs ; les bornes d'un passage
     tombées entre deux blocs vont au bloc voisin, comme la source ou la note
     qui suit une citation en vers ;
  3. mode « ecrire » : chaque bloc devient \pstart … \pend, une suite de vers
     une \stanza. Un passage contenu dans un bloc est un \edtext ; un passage
     qui en couvre plusieurs a des repères (\edlabel, \xxref), car \edtext
     ne franchit pas un paragraphe.

  Aucune commande LaTeX ne vient du document : tout son texte passe par f:tex.
-->
<xsl:stylesheet version="3.0"
  xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
  xmlns:xs="http://www.w3.org/2001/XMLSchema"
  xmlns:tei="http://www.tei-c.org/ns/1.0"
  xmlns:array="http://www.w3.org/2005/xpath-functions/array"
  xmlns:map="http://www.w3.org/2005/xpath-functions/map"
  xmlns:f="urn:varians:apparat"
  exclude-result-prefixes="#all">

  <xsl:include href="apparat-commun.xsl"/>
  <xsl:variable name="avec-marques" as="xs:boolean" select="true()"/>
  <xsl:include href="index-bible.xsl"/>
  <xsl:output method="text" encoding="UTF-8"/>
  <xsl:strip-space elements="tei:TEI tei:teiHeader tei:text tei:front tei:body tei:back tei:div tei:div1
    tei:div2 tei:div3 tei:div4 tei:div5 tei:div6 tei:div7 tei:lg tei:list tei:table tei:row tei:app
    tei:rdgGrp tei:listWit tei:cit tei:sp tei:spGrp tei:figure tei:choice tei:subst"/>
  <xsl:mode name="plat" on-no-match="shallow-skip"/>
  <xsl:mode name="tex" on-no-match="shallow-skip"/>
  <xsl:mode name="mot" on-no-match="shallow-skip"/>
  <xsl:mode name="ecrire" on-no-match="shallow-skip"/>

  <!-- Page -->
  <xsl:param name="format-page" as="xs:string" select="'a4'"/>
  <xsl:param name="recto-verso" as="xs:boolean" select="true()"/>
  <xsl:param name="marge-interieure" as="xs:decimal" select="25"/>
  <xsl:param name="marge-exterieure" as="xs:decimal" select="35"/>
  <xsl:param name="marge-haut" as="xs:decimal" select="25"/>
  <xsl:param name="marge-bas" as="xs:decimal" select="30"/>
  <xsl:param name="marge-reliure" as="xs:decimal" select="0"/>
  <xsl:param name="police" as="xs:string" select="'Libertinus Serif'"/>
  <xsl:param name="corps" as="xs:integer" select="11"/>
  <xsl:param name="interligne" as="xs:decimal" select="1.1"/>
  <!-- Titres, en-têtes, pagination -->
  <xsl:param name="imprimer-titre" as="xs:boolean" select="true()"/>
  <xsl:param name="style-titre" as="xs:string" select="'romain'"/>
  <xsl:param name="taille-titre" as="xs:string" select="'enorme'"/>
  <xsl:param name="liste-temoins" as="xs:boolean" select="true()"/>
  <xsl:param name="table-matieres" as="xs:boolean" select="false()"/>
  <xsl:param name="titre-table" as="xs:string" select="'Table des matières'"/>
  <xsl:param name="style-titres" as="xs:string" select="'italique'"/>
  <xsl:param name="taille-titres" as="xs:string" select="'grande'"/>
  <xsl:param name="alignement-titres" as="xs:string" select="'centre'"/>
  <xsl:param name="espace-avant-titres" as="xs:decimal" select="4"/>
  <xsl:param name="espace-apres-titres" as="xs:decimal" select="1"/>
  <xsl:param name="contenu-courant-gauche" as="xs:string" select="'edition'"/>
  <xsl:param name="contenu-courant-droite" as="xs:string" select="'division'"/>
  <xsl:param name="titre-courant-gauche" as="xs:string" select="''"/>
  <xsl:param name="titre-courant-droite" as="xs:string" select="''"/>
  <xsl:param name="style-titres-courants" as="xs:string" select="'petites-capitales'"/>
  <xsl:param name="taille-titres-courants" as="xs:string" select="'petite'"/>
  <xsl:param name="position-titres-courants" as="xs:string" select="'centre'"/>
  <xsl:param name="place-pagination" as="xs:string" select="'haut'"/>
  <xsl:param name="position-pagination" as="xs:string" select="'exterieur'"/>
  <xsl:param name="style-pagination" as="xs:string" select="'arabe'"/>
  <xsl:param name="taille-pagination" as="xs:string" select="'normale'"/>
  <xsl:param name="entete-premiere-page" as="xs:boolean" select="true()"/>
  <xsl:param name="premiere-page" as="xs:integer" select="1"/>
  <!-- Texte -->
  <xsl:param name="langue-texte" as="xs:string" select="'auto'"/>
  <xsl:param name="langue-notes" as="xs:string" select="'texte'"/>
  <xsl:param name="espace-paragraphes" as="xs:decimal" select="0"/>
  <xsl:param name="numerotation-lignes" as="xs:string" select="'page'"/>
  <xsl:param name="pas-lignes" as="xs:integer" select="5"/>
  <xsl:param name="premier-numero-ligne" as="xs:integer" select="0"/>
  <xsl:param name="marge-lignes" as="xs:string" select="'exterieure'"/>
  <xsl:param name="folios" as="xs:string" select="'marge'"/>
  <xsl:param name="folios-temoin" as="xs:string" select="'base'"/>
  <xsl:param name="marge-folios" as="xs:string" select="'opposee'"/>
  <xsl:param name="folios-sigle" as="xs:boolean" select="false()"/>
  <xsl:param name="marque-folio" as="xs:string" select="'|'"/>
  <xsl:param name="citations-italiques" as="xs:boolean" select="false()"/>
  <xsl:param name="guillemets-citations" as="xs:string" select="'aucun'"/>
  <xsl:param name="espace-guillemets" as="xs:boolean" select="false()"/>
  <!-- Apparat -->
  <xsl:param name="minuscules-apparat" as="xs:boolean" select="true()"/>
  <xsl:param name="majuscule-noms-propres" as="xs:boolean" select="false()"/>
  <xsl:param name="longueur-lemme" as="xs:integer" select="10"/>
  <xsl:param name="mot-omission" as="xs:string" select="'om.'"/>
  <xsl:param name="mot-addition" as="xs:string" select="'add.'"/>
  <xsl:param name="mot-addition-avant" as="xs:string" select="'praem.'"/>
  <xsl:param name="mot-suppression" as="xs:string" select="'delevi'"/>
  <xsl:param name="mot-incertain" as="xs:string" select="'(?)'"/>
  <xsl:param name="forme-main" as="xs:string" select="'exposant'"/>
  <xsl:param name="mot-rature" as="xs:string" select="'del.'"/>
  <xsl:param name="mot-conjecture" as="xs:string" select="'scripsi'"/>
  <xsl:param name="mot-correction" as="xs:string" select="'correxi'"/>
  <xsl:param name="mot-faute" as="xs:string" select="'sic pro'"/>
  <xsl:param name="mot-correction-scribe" as="xs:string" select="'corr. ex'"/>
  <xsl:param name="mot-correction-illisible" as="xs:string" select="'e corr.'"/>
  <xsl:param name="separateur-lemme" as="xs:string" select="'crochet'"/>
  <xsl:param name="separateur-variantes" as="xs:string" select="','"/>
  <xsl:param name="separateur-entrees" as="xs:string" select="''"/>
  <xsl:param name="sigles-italiques" as="xs:boolean" select="true()"/>
  <xsl:param name="numeros-gras" as="xs:boolean" select="true()"/>
  <xsl:param name="numero-ligne-unique" as="xs:boolean" select="true()"/>
  <xsl:param name="disposition-apparat" as="xs:string" select="'suite'"/>
  <xsl:param name="espace-avant-apparat" as="xs:decimal" select="8"/>
  <xsl:param name="espace-avant-sources" as="xs:decimal" select="8"/>
  <!-- Sources et notes -->
  <xsl:param name="references-bibliques" as="xs:string" select="'texte'"/>
  <xsl:param name="autres-references" as="xs:string" select="'etage'"/>
  <xsl:param name="notes-editeur" as="xs:boolean" select="true()"/>
  <xsl:param name="appels-notes" as="xs:string" select="'lettres'"/>
  <xsl:param name="notes-par-page" as="xs:boolean" select="true()"/>
  <!-- Index -->
  <xsl:param name="index-noms" as="xs:boolean" select="false()"/>
  <xsl:param name="titre-index-noms" as="xs:string" select="'Index nominum'"/>
  <xsl:param name="prologue-index-noms" as="xs:string" select="''"/>
  <xsl:param name="index-lieux" as="xs:boolean" select="false()"/>
  <xsl:param name="titre-index-lieux" as="xs:string" select="'Index locorum'"/>
  <xsl:param name="prologue-index-lieux" as="xs:string" select="''"/>
  <xsl:param name="index-bible" as="xs:boolean" select="false()"/>
  <xsl:param name="titre-index-bible" as="xs:string" select="'Index locorum Sacrae Scripturae'"/>
  <xsl:param name="prologue-index-bible" as="xs:string" select="''"/>
  <xsl:param name="index-sources" as="xs:boolean" select="false()"/>
  <xsl:param name="titre-index-sources" as="xs:string" select="'Index fontium'"/>
  <xsl:param name="prologue-index-sources" as="xs:string" select="''"/>
  <xsl:param name="index-exempla" as="xs:boolean" select="false()"/>
  <xsl:param name="titre-index-exempla" as="xs:string" select="'Index exemplorum'"/>
  <xsl:param name="prologue-index-exempla" as="xs:string" select="''"/>
  <xsl:param name="index-interpretations" as="xs:boolean" select="false()"/>
  <xsl:param name="titre-index-interpretations" as="xs:string" select="'Index interpretationum nominum'"/>
  <xsl:param name="prologue-index-interpretations" as="xs:string" select="''"/>
  <xsl:param name="noms-des-livres" as="xs:string" select="'la'"/>
  <xsl:param name="renvois-index" as="xs:string" select="'ligne'"/>
  <!-- Du LaTeX, écrit tel quel à la fin du préambule. -->
  <xsl:param name="commandes-latex" as="xs:string" select="''"/>

  <!-- ===== Texte et commandes LaTeX ===== -->

  <!-- Le texte d'un document, sans caractère actif pour LaTeX ; une adresse
       web peut se couper après sa ponctuation. -->
  <xsl:function name="f:tex" as="xs:string">
    <xsl:param name="texte" as="xs:string?"/>
    <xsl:variable name="morceaux" as="xs:string*">
      <xsl:analyze-string select="string($texte)" regex="https?://[^\s]+">
        <xsl:matching-substring>
          <xsl:sequence select="replace(f:echapper(.), '([^/:]/|\.|\?|=|-|\\&amp;|\\%|\\_)', '$1\\allowbreak{}')"/>
        </xsl:matching-substring>
        <xsl:non-matching-substring><xsl:sequence select="f:echapper(.)"/></xsl:non-matching-substring>
      </xsl:analyze-string>
    </xsl:variable>
    <xsl:sequence select="string-join($morceaux, '')"/>
  </xsl:function>
  <xsl:variable name="f:codes" as="map(xs:string, xs:string)" select="map {
    '\': '\textbackslash{}', '{': '\{', '}': '\}', '$': '\$', '&amp;': '\&amp;', '#': '\#', '%': '\%', '_': '\_',
    '~': '\textasciitilde{}', '^': '\textasciicircum{}', '[': '{[}', ']': '{]}',
    '&#x27E8;': '\ensuremath{\langle}', '&#x27E9;': '\ensuremath{\rangle}',
    '&#xA0;': '~', '&#x202F;': '\,', '&#xAD;': '\-', '&#x2060;': '', '&#x200B;': '\allowbreak{}'}"/>
  <xsl:function name="f:echapper" as="xs:string">
    <xsl:param name="texte" as="xs:string"/>
    <xsl:variable name="morceaux" as="xs:string*">
      <xsl:analyze-string select="$texte" regex="[\\{{}}$&amp;#%_~\^\[\]&#x27E8;&#x27E9;&#xA0;&#x202F;&#xAD;&#x2060;&#x200B;&#x1D00;-&#x1DBF;&#x1E00;-&#x1EFF;&#x2C60;-&#x2C7F;&#x2E00;-&#x2E7F;&#xA720;-&#xA7FF;&#xAB30;-&#xAB6F;&#xE000;-&#xF8FF;]">
        <!-- Les signes rares (abréviations médiévales, usage privé MUFI)
             passent par \signe : une police qui ne les a pas les perdrait
             sans rien dire. -->
        <xsl:matching-substring><xsl:sequence select="($f:codes(.), '\signe{' || . || '}')[1]"/></xsl:matching-substring>
        <xsl:non-matching-substring><xsl:sequence select="."/></xsl:non-matching-substring>
      </xsl:analyze-string>
    </xsl:variable>
    <xsl:sequence select="string-join($morceaux, '')"/>
  </xsl:function>

  <xsl:variable name="f:commandes" as="map(xs:string, xs:string)" select="map {
    'it': '\textit', 'gras': '\textbf', 'sc': '\textsc', 'sup': '\textsuperscript', 'sub': '\textsubscript',
    'soul': '\uline', 'rature': '\sout'}"/>
  <xsl:function name="f:habiller" as="xs:string">
    <xsl:param name="tex" as="xs:string"/>
    <xsl:param name="styles" as="xs:string*"/>
    <xsl:sequence select="fold-left(distinct-values($styles), $tex,
      function($t, $s) { $f:commandes($s) || '{' || $t || '}' })"/>
  </xsl:function>
  <xsl:function name="f:it" as="xs:string">
    <xsl:param name="tex" as="xs:string"/>
    <xsl:sequence select="if ($tex = '') then '' else '\textit{' || $tex || '}'"/>
  </xsl:function>

  <!-- Les styles d'un <hi> : les mêmes mots que l'édition critique HTML. -->
  <xsl:function name="f:styles" as="xs:string*">
    <xsl:param name="e" as="element()"/>
    <xsl:variable name="r" select="lower-case(string-join(($e/@rend, $e/@style), ' '))"/>
    <xsl:variable name="mots" select="tokenize($r, '[\s,;:]+')"/>
    <xsl:sequence select="
      (if (matches($r, 'italic|italique') or $e/self::tei:emph or $e/self::tei:title or $e/self::tei:foreign) then 'it' else (),
       if (matches($r, 'bold|gras')) then 'gras' else (),
       if (matches($r, 'underline|souligne')) then 'soul' else (),
       if (matches($r, 'small-?caps|petites-capitales')) then 'sc' else (),
       if ($mots = ('sup', 'superscript', 'super', 'exposant')) then 'sup' else (),
       if ($mots = ('sub', 'subscript', 'indice')) then 'sub' else ())"/>
  </xsl:function>

  <!-- Bas de casse de l'apparat ; un nom propre balisé
       garde sa majuscule si l'utilisateur le demande. -->
  <xsl:function name="f:casse" as="xs:string">
    <xsl:param name="t" as="text()"/>
    <xsl:param name="texte" as="xs:string"/>
    <xsl:sequence select="if (not($minuscules-apparat) or ($majuscule-noms-propres and exists($t/ancestor::*
        [self::tei:persName or self::tei:placeName or self::tei:name or self::tei:orgName or self::tei:geogName
         or self::tei:settlement or self::tei:region or self::tei:country]))) then $texte else lower-case($texte)"/>
  </xsl:function>

  <xsl:function name="f:forme" as="element()?">
    <xsl:param name="choice" as="element(tei:choice)"/>
    <xsl:sequence select="$choice/(tei:corr, tei:reg, tei:expan, tei:sic, tei:orig, tei:abbr, *[1])[1]"/>
  </xsl:function>

  <!-- Une note qui donne le lemme de l'apparat, ou le commente : ni l'une ni
       l'autre n'est une note du texte. -->
  <xsl:function name="f:lemme-impose" as="element()?">
    <xsl:param name="a" as="element(tei:app)"/>
    <xsl:sequence select="$a//tei:note[@type = 'altLem'][ancestor::tei:app[1] is $a][1]"/>
  </xsl:function>

  <!-- ===== Mode « mot » : le texte nu du lemme et des mots voisins ===== -->
  <xsl:template match="text()" mode="mot"><xsl:value-of select="f:casse(., f:texte-net(.))"/></xsl:template>
  <xsl:template match="tei:app" mode="mot"><xsl:apply-templates select="f:choix(.)/node()" mode="mot"/></xsl:template>
  <xsl:template match="tei:choice" mode="mot"><xsl:apply-templates select="f:forme(.)" mode="mot"/></xsl:template>
  <xsl:template match="tei:note | tei:cit/tei:ref | tei:cit/tei:bibl | tei:cit/tei:biblStruct | tei:figDesc" mode="mot"/>
  <xsl:template match="tei:gap" mode="mot"><xsl:value-of select="f:texte-gap(.)"/></xsl:template>
  <xsl:template match="tei:lb" mode="mot"><xsl:if test="f:lb-espace(.)"><xsl:text> </xsl:text></xsl:if></xsl:template>
  <xsl:template match="tei:space | tei:caesura" mode="mot"><xsl:text> </xsl:text></xsl:template>
  <xsl:template match="tei:p | tei:ab | tei:l | tei:head | tei:item | tei:cell | tei:stage | tei:speaker" mode="mot">
    <xsl:text> </xsl:text><xsl:apply-templates mode="mot"/><xsl:text> </xsl:text>
  </xsl:template>

  <!-- Les mots d'un lemme : sans ponctuation, abrégés s'ils sont trop nombreux
       (les trois premiers … les trois derniers). -->
  <xsl:function name="f:mots" as="xs:string*">
    <xsl:param name="texte" as="xs:string"/>
    <xsl:variable name="mots" select="tokenize($texte) ! replace(., '^[,.;:!?…«»“”„&quot;()]+|[,.;:!?…«»“”„&quot;()]+$', '')"/>
    <xsl:sequence select="$mots[. != '']"/>
  </xsl:function>
  <xsl:function name="f:lemme" as="xs:string">
    <xsl:param name="texte" as="xs:string"/>
    <xsl:variable name="mots" select="f:mots($texte)"/>
    <!-- Un lemme de seule ponctuation la garde. -->
    <xsl:sequence select="if (empty($mots)) then f:tex(normalize-space($texte))
      else if ($longueur-lemme gt 0 and count($mots) gt max(($longueur-lemme, 6)))
        then f:tex(string-join($mots[position() le 3], ' ')) || ' \ldots{} '
             || f:tex(string-join($mots[position() gt last() - 3], ' '))
      else if ($longueur-lemme gt 0 and count($mots) gt $longueur-lemme)
        then f:tex($mots[1]) || ' \ldots{} ' || f:tex($mots[last()])
      else f:tex(string-join($mots, ' '))"/>
  </xsl:function>

  <!-- ===== Mode « tex » : le contenu d'une note ou d'une leçon ===== -->
  <!-- apparat : dans une entrée de l'apparat (bas de casse, leçons en romain) ;
       faux dans une note de l'éditeur ou une référence. -->
  <xsl:template match="text()" mode="tex">
    <xsl:param name="apparat" tunnel="yes" as="xs:boolean" select="false()"/>
    <xsl:param name="montrer" tunnel="yes" as="element()?" select="()"/>
    <xsl:variable name="texte" select="if ($apparat) then f:casse(., f:texte-net(.)) else f:texte-net(.)"/>
    <xsl:variable name="subst" select="f:subst-a-finir(., $montrer)"/>
    <xsl:variable name="flou" select="f:flou-a-finir(., $montrer)"/>
    <xsl:variable name="coupe" select="if ($subst or $flou) then string-length(f:lettres-de-fin(.)) else 0"/>
    <xsl:value-of select="f:tex(substring($texte, 1, $coupe))"/>
    <xsl:if test="$subst"><xsl:call-template name="f:tex-corr-ex"><xsl:with-param name="subst" select="$subst"/></xsl:call-template></xsl:if>
    <xsl:if test="$flou"><xsl:value-of select="f:tex-incertain()"/></xsl:if>
    <xsl:value-of select="f:tex(substring($texte, $coupe + 1))"/>
  </xsl:template>
  <!-- <unclear> : « lex (?) ». -->
  <xsl:function name="f:tex-incertain" as="xs:string">
    <xsl:variable name="mot" select="if (normalize-space($mot-incertain) = '') then $f:incertain else $mot-incertain"/>
    <!-- Un signe, « (?) », est en romain ; un mot latin, en italique. -->
    <xsl:sequence select="' ' || (if (matches($mot, '\p{L}')) then f:it(f:tex($mot)) else f:tex($mot))"/>
  </xsl:function>
  <xsl:template match="tei:unclear" mode="tex">
    <xsl:param name="montrer" tunnel="yes" as="element()?" select="()"/>
    <xsl:apply-templates mode="tex"/>
    <xsl:if test="f:flou-ici(., $montrer)"><xsl:value-of select="f:tex-incertain()"/></xsl:if>
  </xsl:template>
  <!-- <add> : « locum add. interl. ». -->
  <xsl:template match="tei:add" mode="tex">
    <xsl:param name="montrer" tunnel="yes" as="element()?" select="()"/>
    <xsl:apply-templates mode="tex"/>
    <xsl:if test="f:ajout-de-scribe(., $montrer)">
      <xsl:value-of select="' ' || f:it(f:tex(normalize-space($mot-addition || ' ' || f:lieu(.))))"/>
    </xsl:if>
  </xsl:template>
  <!-- <subst> : voir apparat-commun.xsl. -->
  <xsl:template match="tei:subst[f:subst-de-scribe(.)] | tei:del[f:rature-de-mot(.)]" mode="tex">
    <xsl:param name="montrer" tunnel="yes" as="element()?" select="()"/>
    <xsl:apply-templates select="tei:add/node()" mode="tex"/>
    <xsl:if test="f:corr-ex-en-ligne(., $montrer) and empty(f:fin-de-mot(.))">
      <xsl:call-template name="f:tex-corr-ex"><xsl:with-param name="subst" select="."/></xsl:call-template>
    </xsl:if>
  </xsl:template>
  <xsl:template name="f:tex-corr-ex">
    <xsl:param name="subst" as="element()"/>
    <xsl:variable name="mot" select="if (normalize-space($mot-correction-scribe) = '') then $f:corr-ex else $mot-correction-scribe"/>
    <xsl:choose>
      <xsl:when test="f:illisible($subst)">
        <xsl:value-of select="' ' || f:it(f:tex(if (normalize-space($mot-correction-illisible) = '') then $f:e-corr else $mot-correction-illisible))"/>
      </xsl:when>
      <xsl:otherwise>
        <xsl:value-of select="' ' || f:it(f:tex($mot)) || ' ' || f:tex(f:casse(($subst//text())[1], f:debut-de-mot($subst)))"/>
        <xsl:apply-templates select="f:avant-correction($subst)/node()" mode="tex"/>
        <xsl:value-of select="f:tex(f:casse(($subst//text())[1], f:lettres-de-fin(f:fin-de-mot($subst))))"/>
      </xsl:otherwise>
    </xsl:choose>
  </xsl:template>
  <xsl:template match="tei:subst[f:subst-de-scribe(.)] | tei:del[f:rature-de-mot(.)]" mode="mot"><xsl:apply-templates select="tei:add/node()" mode="mot"/></xsl:template>
  <xsl:template match="tei:hi | tei:emph | tei:title | tei:foreign" mode="tex">
    <xsl:param name="apparat" tunnel="yes" as="xs:boolean" select="false()"/>
    <xsl:variable name="contenu"><xsl:apply-templates mode="tex"/></xsl:variable>
    <xsl:value-of select="f:habiller(string($contenu), f:styles(.)[not($apparat and . = 'it')])"/>
  </xsl:template>
  <xsl:template match="tei:choice" mode="tex">
    <xsl:param name="montrer" tunnel="yes" as="element()?" select="()"/>
    <xsl:choose>
      <xsl:when test="f:sic-en-ligne(., $montrer)">
        <xsl:apply-templates select="tei:sic[1]/node()" mode="tex"/>
        <xsl:value-of select="' ' || f:it(f:tex(if (normalize-space($mot-faute) = '') then $f:sic-pro else $mot-faute)) || ' '"/>
        <xsl:apply-templates select="tei:corr[1]/node()" mode="tex"/>
      </xsl:when>
      <xsl:otherwise><xsl:apply-templates select="f:forme(.)" mode="tex"/></xsl:otherwise>
    </xsl:choose>
  </xsl:template>
  <xsl:template match="tei:sic" mode="tex">
    <xsl:param name="apparat" tunnel="yes" as="xs:boolean" select="false()"/>
    <xsl:apply-templates mode="tex"/>
    <xsl:if test="$apparat"> \textit{sic}</xsl:if>
  </xsl:template>
  <xsl:template match="tei:supplied" mode="tex">{[}<xsl:apply-templates mode="tex"/>{]}</xsl:template>
  <!-- <surplus> : voir apparat-commun.xsl. « montrer » : la leçon retenue, quand
       elle est imprimée en entier, comme variante. -->
  <xsl:template match="tei:surplus" mode="tex">
    <xsl:param name="montrer" tunnel="yes" as="element()?" select="()"/>
    <xsl:if test="not(f:retire(.)) or f:lecon-de(.) is $montrer"><xsl:apply-templates mode="tex"/></xsl:if>
  </xsl:template>
  <!-- <del> du scribe : « dux del. ». -->
  <xsl:template match="tei:del[f:rature(.)]" mode="tex">
    <xsl:param name="montrer" tunnel="yes" as="element()?" select="()"/>
    <xsl:if test="not(f:retire(.)) or . is $montrer or f:lecon-de(.) is $montrer">
      <xsl:apply-templates mode="tex"/><xsl:value-of select="' ' || f:it(f:tex(f:mot-rature()))"/>
    </xsl:if>
  </xsl:template>
  <xsl:function name="f:mot-rature" as="xs:string">
    <xsl:sequence select="if (normalize-space($mot-rature) = '') then $f:del else $mot-rature"/>
  </xsl:function>
  <xsl:template match="tei:surplus | tei:del[f:rature(.)]" mode="mot">
    <xsl:if test="not(f:retire(.))"><xsl:apply-templates mode="mot"/></xsl:if>
  </xsl:template>
  <xsl:template match="tei:del" mode="tex">
    <xsl:variable name="contenu"><xsl:apply-templates mode="tex"/></xsl:variable>
    <xsl:value-of select="f:habiller(string($contenu), 'rature')"/>
  </xsl:template>
  <xsl:template match="tei:gap" mode="tex"><xsl:value-of select="f:it(f:tex(f:texte-gap(.)))"/></xsl:template>
  <xsl:template match="tei:space" mode="tex"><xsl:text> </xsl:text></xsl:template>
  <xsl:template match="tei:caesura" mode="tex"><xsl:text> | </xsl:text></xsl:template>
  <xsl:template match="tei:lb" mode="tex"><xsl:if test="f:lb-espace(.)"><xsl:text> </xsl:text></xsl:if></xsl:template>
  <xsl:template match="tei:figDesc" mode="tex"/>
  <xsl:template match="tei:p | tei:ab | tei:head | tei:item | tei:cell | tei:stage | tei:speaker" mode="tex">
    <xsl:if test="preceding-sibling::*"><xsl:text> </xsl:text></xsl:if><xsl:apply-templates mode="tex"/>
  </xsl:template>
  <xsl:template match="tei:l" mode="tex">
    <xsl:if test="preceding::tei:l intersect (ancestor::tei:rdg | ancestor::tei:lem | ancestor::tei:note)[last()]//tei:l"> / </xsl:if>
    <xsl:apply-templates mode="tex"/>
  </xsl:template>
  <xsl:template match="tei:cit" mode="tex">
    <xsl:apply-templates select="f:corps-de-cit(.)" mode="tex"/>
    <xsl:if test="f:source(.)"> \ensuremath{\langle}<xsl:value-of select="f:tex-source(.)"/>\ensuremath{\rangle}</xsl:if>
  </xsl:template>
  <xsl:template match="tei:lacunaStart | tei:lacunaEnd" mode="tex">
    <xsl:value-of select="f:it(if (self::tei:lacunaStart) then $f:lacuna-incipit else $f:lacuna-desinit)"/>
    <xsl:if test="f:sigles-lacune(.) != ''"><xsl:text> </xsl:text><xsl:value-of select="f:tex-sigles(f:sigles-lacune(.))"/></xsl:if>
  </xsl:template>
  <!-- Une note dans une leçon ou dans une note : entre parenthèses. -->
  <xsl:template match="tei:note" mode="tex">
    <xsl:variable name="contenu"><xsl:apply-templates mode="tex">
      <xsl:with-param name="apparat" tunnel="yes" select="false()"/></xsl:apply-templates></xsl:variable>
    <xsl:value-of select="if (f:note-de-lecon(.)) then ' ' || normalize-space($contenu) || f:apres-note-de-lecon(.)
                          else ' (' || normalize-space($contenu) || ')'"/>
  </xsl:template>
  <xsl:template match="tei:note[@type = 'altLem'][ancestor::tei:app]" mode="tex" priority="1"/>
  <!-- Un apparat dans une leçon ou dans une note : la leçon retenue, puis son
       entrée entre crochets ; aucune variante n'est perdue. -->
  <xsl:template match="tei:app" mode="tex">
    <xsl:variable name="a" select="f:apparat(.)"/>
    <xsl:apply-templates select="$a?retenue/node()" mode="tex"/>
    <xsl:if test="array:size($a?variantes) gt 0">
      <xsl:text> {[}</xsl:text>
      <xsl:if test="$a?lemme"><xsl:value-of select="f:tex-lemme(.)"/> {]} </xsl:if>
      <xsl:value-of select="f:tex-entree(., $mot-addition)"/>
      <xsl:text>{]}</xsl:text>
    </xsl:if>
  </xsl:template>

  <xsl:function name="f:tex-sigles" as="xs:string">
    <xsl:param name="sigles" as="xs:string"/>
    <xsl:sequence select="if ($sigles-italiques) then f:it(f:tex($sigles)) else f:tex($sigles)"/>
  </xsl:function>
  <xsl:function name="f:tex-lemme" as="xs:string">
    <xsl:param name="a" as="element(tei:app)"/>
    <xsl:variable name="impose" select="f:lemme-impose($a)"/>
    <xsl:variable name="texte">
      <xsl:choose>
        <!-- <note type="altLem"> : tel que l'éditeur l'a écrit. -->
        <xsl:when test="$impose"><xsl:apply-templates select="$impose/node()" mode="tex"/></xsl:when>
        <xsl:when test="empty(f:choix($a))"><xsl:value-of select="f:tex($f:non-disponible)"/></xsl:when>
        <xsl:otherwise>
          <xsl:variable name="mots"><xsl:apply-templates select="f:choix($a)/node()" mode="mot"/></xsl:variable>
          <xsl:value-of select="f:lemme(string($mots))"/>
        </xsl:otherwise>
      </xsl:choose>
    </xsl:variable>
    <xsl:sequence select="normalize-space($texte)"/>
  </xsl:function>
  <!-- « scripsi », « correxi », ou le nom d'une source : l'origine du lemme, en tête des
       variantes. -->
  <xsl:function name="f:tex-mention" as="xs:string">
    <xsl:param name="apparat" as="map(*)"/>
    <xsl:variable name="mention" select="if ($apparat?mention = $f:editeur) then $mot-conjecture
      else if ($apparat?mention = $f:correcteur) then $mot-correction else $apparat?mention"/>
    <xsl:sequence select="if ($mention = '') then '' else f:it(f:tex($mention))"/>
  </xsl:function>
  <!-- « variante sigles, variante sigles » ; $add : le mot d'une addition. -->
  <xsl:function name="f:tex-variantes" as="xs:string">
    <xsl:param name="apparat" as="map(*)"/>
    <xsl:param name="add" as="xs:string"/>
    <xsl:variable name="variantes" as="xs:string*">
      <xsl:for-each select="$apparat?variantes?*">
        <xsl:variable name="lecon">
          <xsl:choose>
            <xsl:when test="?genre = 'corr'">
              <xsl:call-template name="f:tex-corr-ex"><xsl:with-param name="subst" select="?lecon"/><xsl:with-param name="apparat" tunnel="yes" select="true()"/></xsl:call-template>
            </xsl:when>
            <xsl:when test="?genre = 'om'">
              <xsl:if test="not(f:omission-dite(?lecon))"><xsl:value-of select="f:it(f:tex($mot-omission))"/></xsl:if>
              <xsl:apply-templates select="?lecon//tei:note" mode="tex"/>
            </xsl:when>
            <xsl:otherwise>
              <xsl:apply-templates select="(?lecon[self::tei:del], ?lecon[not(self::tei:del)]/node())" mode="tex">
                <xsl:with-param name="apparat" tunnel="yes" select="true()"/>
                <xsl:with-param name="montrer" tunnel="yes" select="?lecon"/>
              </xsl:apply-templates>
              <xsl:if test="?genre = 'add' and not(f:rature-seule(?lecon))"><xsl:text> </xsl:text><xsl:value-of select="f:it(f:tex(normalize-space($add || ' ' || f:lieu-de-lecon(?lecon))))"/></xsl:if>
            </xsl:otherwise>
          </xsl:choose>
        </xsl:variable>
        <xsl:sequence select="normalize-space($lecon) || (if (?sigles = '') then '' else ' ' || f:tex-sigles(?sigles))
          || (if (?suppression and $mot-suppression != '') then (if (?sigles = '') then ' ' else ', ') || f:it(f:tex($mot-suppression)) else '')"/>
      </xsl:for-each>
    </xsl:variable>
    <xsl:sequence select="string-join((if (exists($variantes)) then f:tex-mention($apparat)[. != ''] else (), $variantes), f:tex($separateur-variantes) || ' ')"/>
  </xsl:function>
  <xsl:function name="f:tex-entree" as="xs:string">
    <xsl:param name="a" as="element(tei:app)"/>
    <xsl:param name="add" as="xs:string"/>
    <!-- Une note de l'apparat entier (<app><note>, <witDetail>). -->
    <xsl:variable name="remarques" as="xs:string*">
      <xsl:for-each select="$a/(tei:note[not(@type = 'altLem')] | tei:witDetail)">
        <xsl:variable name="note"><xsl:apply-templates mode="tex"><xsl:with-param name="apparat" tunnel="yes" select="false()"/></xsl:apply-templates></xsl:variable>
        <xsl:sequence select="' (' || normalize-space($note) || ')'"/>
      </xsl:for-each>
    </xsl:variable>
    <xsl:variable name="entree" select="f:tex-variantes(f:apparat($a), $add) || string-join($remarques, '')"/>
    <!-- reledmac prend « plus » et « minus » en tête de note pour des mots de TeX. -->
    <xsl:sequence select="(if (matches($entree, '^(plus|minus)')) then '{}' else '') || $entree"/>
  </xsl:function>

  <!-- ===== Citations ===== -->
  <xsl:function name="f:source" as="element()*">
    <xsl:param name="cit" as="element(tei:cit)"/>
    <xsl:sequence select="$cit/(tei:ref | tei:bibl | tei:biblStruct)[normalize-space()]"/>
  </xsl:function>
  <xsl:function name="f:corps-de-cit" as="node()*">
    <xsl:param name="cit" as="element(tei:cit)"/>
    <xsl:sequence select="$cit/node()[not(self::tei:ref or self::tei:bibl or self::tei:biblStruct)]"/>
  </xsl:function>
  <xsl:function name="f:tex-source" as="xs:string">
    <xsl:param name="cit" as="element(tei:cit)"/>
    <xsl:variable name="sources" as="xs:string*">
      <xsl:for-each select="f:source($cit)">
        <xsl:variable name="s"><xsl:apply-templates mode="tex"/></xsl:variable>
        <xsl:sequence select="normalize-space($s)"/>
      </xsl:for-each>
    </xsl:variable>
    <xsl:sequence select="string-join($sources, '; ')"/>
  </xsl:function>
  <xsl:function name="f:lie" as="element(tei:cit)?">
    <xsl:param name="cit" as="element(tei:cit)"/>
    <xsl:param name="cible" as="attribute()?"/>
    <xsl:sequence select="if (starts-with(normalize-space($cible), '#'))
      then root($cit)//tei:cit[@xml:id = substring(normalize-space($cible), 2)][1] else ()"/>
  </xsl:function>
  <!-- Les morceaux d'une citation coupée, dans l'ordre (@next et @prev). -->
  <xsl:function name="f:chaine" as="element(tei:cit)+">
    <xsl:param name="cit" as="element(tei:cit)"/>
    <xsl:sequence select="f:chainer($cit, ())"/>
  </xsl:function>
  <xsl:function name="f:chainer" as="element(tei:cit)+">
    <xsl:param name="file" as="element(tei:cit)*"/>
    <xsl:param name="vus" as="element(tei:cit)*"/>
    <xsl:variable name="tous" select="$vus | $file"/>
    <xsl:variable name="suite" select="($file ! (f:lie(., @next), f:lie(., @prev))) except $tous"/>
    <xsl:sequence select="if (empty($suite)) then $tous else f:chainer($suite, $tous)"/>
  </xsl:function>
  <!-- La place de la source : texte, bible (son propre étage), etage (celui des
       autres sources) ou notes. Une référence biblique en note n'a jamais
       d'appel : « notes », valeur d'un ancien formulaire, est l'étage. -->
  <xsl:function name="f:place-source" as="xs:string">
    <xsl:param name="cit" as="element(tei:cit)"/>
    <xsl:sequence select="if (f:chaine($cit) ! f:citation-biblique(.) = true()) then (if ($references-bibliques = 'texte') then 'texte' else 'bible') else $autres-references"/>
  </xsl:function>

  <!-- ===== Passe 1 : mode « plat » ===== -->
  <xsl:template match="text()" mode="plat">
    <xsl:param name="styles" tunnel="yes" as="xs:string*" select="()"/>
    <xsl:variable name="net" select="f:texte-etabli(.)"/>
    <xsl:if test="$net != ''"><f:t s="{$styles}" m="{f:casse(., $net)}"><xsl:value-of select="$net"/></f:t></xsl:if>
  </xsl:template>
  <xsl:template name="f:mot-ajoute">
    <xsl:param name="texte" as="xs:string"/>
    <xsl:param name="styles" tunnel="yes" as="xs:string*" select="()"/>
    <f:t s="{$styles}" m=""><xsl:value-of select="$texte"/></f:t>
  </xsl:template>

  <xsl:template match="tei:hi | tei:emph | tei:title | tei:foreign" mode="plat">
    <xsl:param name="styles" tunnel="yes" as="xs:string*" select="()"/>
    <xsl:apply-templates mode="plat"><xsl:with-param name="styles" tunnel="yes" select="distinct-values(($styles, f:styles(.)))"/></xsl:apply-templates>
  </xsl:template>
  <!-- Ôté du texte ; les folios qu'il contient restent. -->
  <xsl:template match="tei:surplus | tei:del[f:rature(.)]" mode="plat">
    <xsl:choose>
      <xsl:when test="not(f:retire(.))"><xsl:apply-templates mode="plat"/></xsl:when>
      <xsl:otherwise>
        <xsl:if test="f:retire-seul(.)">
          <xsl:variable name="a" select="f:apparat-surplus(.)"/>
          <f:d n="{generate-id()}"/>
          <f:f n="{generate-id()}" etage="A" croise="false" addition="true" lemme=""
               entree="{f:tex-variantes($a, $mot-addition)}" avant="{f:tex-variantes($a, $mot-addition-avant)}"/>
        </xsl:if>
        <xsl:apply-templates select=".//tei:pb" mode="plat"/>
      </xsl:otherwise>
    </xsl:choose>
  </xsl:template>
  <xsl:template match="tei:subst[f:subst-de-scribe(.)] | tei:del[f:rature-de-mot(.)]" mode="plat">
    <xsl:variable name="a" select="if (f:subst-seul(.)) then f:apparat-subst(.) else ()"/>
    <xsl:if test="exists($a)"><f:d n="{generate-id()}"/></xsl:if>
    <xsl:apply-templates select="f:avant-correction(.)//tei:pb | tei:add/node()" mode="plat"/>
    <xsl:if test="exists($a)">
      <f:f n="{generate-id()}" etage="A" croise="false" addition="{not($a?lemme)}"
           lemme="{if ($a?lemme) then f:lemme(f:casse((.//text())[1], $a?mot)) else ''}"
           entree="{f:tex-variantes($a, $mot-addition)}" avant="{f:tex-variantes($a, $mot-addition-avant)}"/>
    </xsl:if>
  </xsl:template>
  <xsl:template match="tei:del" mode="plat">
    <xsl:param name="styles" tunnel="yes" as="xs:string*" select="()"/>
    <xsl:apply-templates mode="plat"><xsl:with-param name="styles" tunnel="yes" select="distinct-values(($styles, 'rature'))"/></xsl:apply-templates>
  </xsl:template>
  <xsl:template match="tei:choice" mode="plat">
    <xsl:choose>
      <xsl:when test="f:corrige-seul(.)">
        <xsl:variable name="a" select="f:apparat-correction(.)"/>
        <xsl:variable name="mots"><xsl:apply-templates select="tei:corr[1]/node()" mode="mot"/></xsl:variable>
        <f:d n="{generate-id()}"/>
        <xsl:apply-templates select="tei:corr[1]/node()" mode="plat"/>
        <f:f n="{generate-id()}" etage="A" croise="false" addition="{not($a?lemme)}"
             lemme="{if ($a?lemme) then f:lemme(string($mots)) else ''}"
             entree="{f:tex-variantes($a, $mot-addition)}" avant="{f:tex-variantes($a, $mot-addition-avant)}"/>
      </xsl:when>
      <xsl:otherwise><xsl:apply-templates select="f:forme(.)" mode="plat"/></xsl:otherwise>
    </xsl:choose>
  </xsl:template>
  <xsl:template match="tei:supplied" mode="plat">
    <xsl:call-template name="f:mot-ajoute"><xsl:with-param name="texte" select="'['"/></xsl:call-template>
    <xsl:apply-templates mode="plat"/>
    <xsl:call-template name="f:mot-ajoute"><xsl:with-param name="texte" select="']'"/></xsl:call-template>
  </xsl:template>
  <xsl:template match="tei:gap" mode="plat">
    <xsl:call-template name="f:mot-ajoute">
      <xsl:with-param name="texte" select="f:texte-gap(.)"/><xsl:with-param name="styles" tunnel="yes" select="'it'"/>
    </xsl:call-template>
  </xsl:template>
  <xsl:template match="tei:space" mode="plat"><f:t s="" m=" "><xsl:text> </xsl:text></f:t></xsl:template>
  <xsl:template match="tei:lb" mode="plat"><xsl:if test="f:lb-espace(.)"><f:t s="" m=" "><xsl:text> </xsl:text></f:t></xsl:if></xsl:template>
  <xsl:template match="tei:caesura" mode="plat"><f:x tex="\quad{{}}"/></xsl:template>
  <xsl:template match="tei:figDesc | tei:lacunaStart | tei:lacunaEnd" mode="plat"/>

  <!-- Les témoins d'un <pb> : @edRef, sinon @ed. -->
  <xsl:function name="f:temoins-du-folio" as="xs:string*">
    <xsl:param name="pb" as="element()"/>
    <xsl:sequence select="tokenize(string(($pb/@edRef[normalize-space()], $pb/@ed)[1])) ! replace(., '^.*#', '')"/>
  </xsl:function>
  <!-- Les folios du témoin de base (« base », règle commune), de tous les
       témoins (« tous ») ou d'un témoin (son identifiant). Un <pb> sans
       témoin est toujours montré. -->
  <xsl:function name="f:folio-voulu" as="xs:boolean">
    <xsl:param name="pb" as="element()"/>
    <xsl:variable name="temoins" select="f:temoins-du-folio($pb)"/>
    <xsl:sequence select="$folios-temoin = 'tous' or empty($temoins) or (if ($folios-temoin != 'base') then $temoins = $folios-temoin
      else if (normalize-space($pb/@edRef) != '') then f:folio-montre($pb) else ($f:sans-temoin or $temoins = $f:temoin))"/>
  </xsl:function>
  <!-- Ceux d'une leçon qui n'est pas imprimée. -->
  <xsl:function name="f:folios-hors-texte" as="element()*">
    <xsl:param name="a" as="element(tei:app)"/>
    <xsl:param name="retenue" as="element()?"/>
    <xsl:sequence select="if ($folios-temoin = 'base') then f:folios-ecartes($a, $retenue)
      else f:lecons($a)[not(. is $retenue)]//tei:pb[f:folio-voulu(.)][$folios-temoin = 'tous' or exists(f:temoins-du-folio(.))
        or tokenize(string(ancestor::*[@wit][1]/@wit)) ! replace(., '^.*#', '') = $folios-temoin]"/>
  </xsl:function>
  <xsl:template match="tei:pb" mode="plat">
    <xsl:if test="$folios != 'aucun' and @n and f:folio-voulu(.)">
      <f:o><xsl:value-of select="string-join((
        if ($f:sans-temoin or $folios-sigle or $folios-temoin = 'tous') then f:temoins-du-folio(.) ! f:sigle(.) else (),
        normalize-space(@n)), ' ')"/></f:o>
    </xsl:if>
  </xsl:template>

  <!-- Blocs. Après un bloc placé dans un paragraphe (vers cités, liste), le
       paragraphe reprend (« suite »). -->
  <xsl:template name="f:bloc">
    <xsl:param name="type" as="xs:string"/>
    <xsl:param name="groupe" as="xs:string" select="''"/>
    <xsl:param name="avant" as="xs:string" select="''"/>
    <xsl:param name="contenu" as="node()*" select="node()"/>
    <f:b type="{$type}" groupe="{$groupe}" avant="{$avant}"/>
    <xsl:apply-templates select="$contenu" mode="plat"/>
    <xsl:if test="ancestor::tei:p or ancestor::tei:ab or ancestor::tei:item"><f:b type="suite" groupe="" avant=""/></xsl:if>
  </xsl:template>
  <xsl:template match="tei:p | tei:ab" mode="plat">
    <xsl:call-template name="f:bloc"><xsl:with-param name="type" select="'p'"/></xsl:call-template>
  </xsl:template>
  <xsl:template match="tei:head" mode="plat">
    <xsl:call-template name="f:bloc"><xsl:with-param name="type" select="if (parent::tei:lg) then 'titre-strophe' else 'titre'"/></xsl:call-template>
  </xsl:template>
  <!-- Une division sans <head> : son @n en titre. -->
  <xsl:template match="tei:div | tei:div1 | tei:div2 | tei:div3 | tei:div4 | tei:div5 | tei:div6 | tei:div7" mode="plat">
    <xsl:if test="not(tei:head) and normalize-space(@n) != ''">
      <f:b type="titre" groupe="" avant=""/><f:t s="" m=""><xsl:value-of select="@n"/></f:t>
    </xsl:if>
    <xsl:apply-templates mode="plat"/>
  </xsl:template>
  <xsl:template match="tei:l" mode="plat">
    <xsl:variable name="r" select="lower-case(string(@rend))"/>
    <xsl:call-template name="f:bloc">
      <xsl:with-param name="type" select="'vers'"/>
      <xsl:with-param name="groupe" select="generate-id((ancestor::tei:lg[1], ancestor::*[not(self::tei:app or self::tei:lem or self::tei:rdg)][1])[1])"/>
      <xsl:with-param name="avant" select="if (matches($r, '(^|\s)(indent|retrait)(\s|$)')) then '\hspace*{1.5em}' else ''"/>
    </xsl:call-template>
  </xsl:template>
  <xsl:template match="tei:item" mode="plat">
    <xsl:variable name="liste" select="ancestor::tei:list[1]"/>
    <xsl:call-template name="f:bloc">
      <xsl:with-param name="type" select="'item'"/>
      <xsl:with-param name="avant" select="if ($liste/@type = ('ordered', 'numbered') or tokenize($liste/@rend) = 'numbered')
        then (count(preceding-sibling::tei:item) + 1) || '.\ ' else '\textendash\ '"/>
    </xsl:call-template>
  </xsl:template>
  <xsl:template match="tei:speaker" mode="plat">
    <xsl:call-template name="f:bloc"><xsl:with-param name="type" select="'locuteur'"/></xsl:call-template>
  </xsl:template>
  <xsl:template match="tei:stage" mode="plat">
    <xsl:variable name="bloc" select="exists(parent::tei:sp | parent::tei:spGrp | parent::tei:lg | parent::tei:body | parent::tei:front
      | parent::tei:back | parent::*[matches(local-name(), '^div[1-7]?$')])"/>
    <xsl:if test="$bloc"><f:b type="suite" groupe="" avant=""/></xsl:if>
    <xsl:call-template name="f:mot-ajoute"><xsl:with-param name="texte" select="'('"/><xsl:with-param name="styles" tunnel="yes" select="'it'"/></xsl:call-template>
    <xsl:apply-templates mode="plat"><xsl:with-param name="styles" tunnel="yes" select="'it'"/></xsl:apply-templates>
    <xsl:call-template name="f:mot-ajoute"><xsl:with-param name="texte" select="')'"/><xsl:with-param name="styles" tunnel="yes" select="'it'"/></xsl:call-template>
  </xsl:template>
  <!-- Un tableau : une ligne par rangée. -->
  <xsl:template match="tei:row" mode="plat">
    <f:b type="suite" groupe="" avant=""/>
    <xsl:for-each select="tei:cell">
      <xsl:if test="position() gt 1"><f:x tex="\quad{{}}"/></xsl:if>
      <xsl:apply-templates mode="plat"/>
    </xsl:for-each>
  </xsl:template>

  <xsl:template match="tei:note" mode="plat">
    <xsl:if test="$notes-editeur">
      <xsl:variable name="contenu"><xsl:apply-templates mode="tex"/></xsl:variable>
      <f:n tex="{normalize-space($contenu)}"/>
    </xsl:if>
  </xsl:template>
  <xsl:template match="tei:note[@type = 'altLem'][ancestor::tei:app]" mode="plat" priority="1"/>

  <xsl:function name="f:guillemets" as="xs:string*">
    <xsl:variable name="paire" select="map {'chevrons': ('«', '»'), 'anglais': ('“', '”'), 'simples': ('‘', '’'),
      'allemands': ('„', '“'), 'polonais': ('„', '”'), 'suedois': ('”', '”'), 'chevrons-inverses': ('»', '«'),
      'droits': ('&quot;', '&quot;')}($guillemets-citations)"/>
    <xsl:variable name="espace" select="if ($espace-guillemets) then '&#xA0;' else ''"/>
    <xsl:sequence select="if (exists($paire)) then ($paire[1] || $espace, $espace || $paire[2]) else ()"/>
  </xsl:function>
  <xsl:template match="tei:quote | tei:q | tei:said" mode="plat">
    <xsl:param name="styles" tunnel="yes" as="xs:string*" select="()"/>
    <!-- « q » et « said » ne sont pas des citations : seul <quote> suit les réglages. -->
    <xsl:variable name="cite" select="exists(self::tei:quote) and empty(ancestor::tei:quote)"/>
    <!-- Une citation en vers ou en paragraphes est détachée : sans guillemets. -->
    <xsl:variable name="marques" select="if (not($cite) or .//(tei:l | tei:p | tei:ab)) then () else f:guillemets()"/>
    <xsl:if test="exists($marques)"><xsl:call-template name="f:mot-ajoute"><xsl:with-param name="texte" select="$marques[1]"/></xsl:call-template></xsl:if>
    <xsl:apply-templates mode="plat">
      <xsl:with-param name="styles" tunnel="yes" select="if ($cite and $citations-italiques) then distinct-values(($styles, 'it')) else $styles"/>
    </xsl:apply-templates>
    <xsl:if test="exists($marques)"><f:x colle="1" tex="{f:habiller(f:tex($marques[2]), $styles)}"/></xsl:if>
  </xsl:template>

  <xsl:template match="tei:cit" mode="plat">
    <xsl:variable name="chaine" select="f:chaine(.)"/>
    <xsl:variable name="cit" select="."/>
    <xsl:variable name="source" select="string-join($chaine[exists(f:source(.))] ! f:tex-source(.), '; ')"/>
    <xsl:variable name="place" select="if ($source = '') then 'aucune' else f:place-source(.)"/>
    <xsl:variable name="id" select="generate-id($chaine[1])"/>
    <xsl:if test=". is $chaine[1]"><xsl:sequence select="f:index-de-citation($chaine)"/></xsl:if>
    <xsl:if test="$place = ('bible', 'etage') and . is $chaine[1]"><f:d n="{$id}"/></xsl:if>
    <xsl:apply-templates select="f:corps-de-cit(.)" mode="plat"/>
    <xsl:if test=". is $chaine[last()]">
      <xsl:choose>
        <xsl:when test="$place = ('bible', 'etage')">
          <f:f n="{$id}" etage="{if ($place = 'bible') then 'C' else 'B'}" lemme="" entree="{$source}" croise="{count($chaine) gt 1}"/>
        </xsl:when>
        <xsl:when test="$place = 'notes'"><f:n tex="{$source}"/></xsl:when>
        <xsl:when test="$place = 'texte'"><f:x source="1" tex=" \ensuremath{{\langle}}{$source}\ensuremath{{\rangle}}"/></xsl:when>
      </xsl:choose>
    </xsl:if>
  </xsl:template>

  <xsl:template match="tei:app" mode="plat">
    <xsl:variable name="app" select="."/>
    <xsl:variable name="a" select="f:apparat(.)"/>
    <xsl:variable name="ecartes" select="f:folios-hors-texte(., $a?retenue)"/>
    <xsl:apply-templates select="$ecartes[f:folio-en-tete(., $app)]" mode="plat"/>
    <xsl:variable name="texte" as="element()*">
      <xsl:choose>
        <xsl:when test="exists($a?retenue)"><xsl:apply-templates select="$a?retenue/node()" mode="plat"/></xsl:when>
        <xsl:otherwise>
          <xsl:call-template name="f:mot-ajoute"><xsl:with-param name="texte" select="$f:non-disponible"/><xsl:with-param name="styles" tunnel="yes" select="'it'"/></xsl:call-template>
        </xsl:otherwise>
      </xsl:choose>
    </xsl:variable>
    <xsl:choose>
      <xsl:when test="array:size($a?variantes) = 0"><xsl:sequence select="$texte"/></xsl:when>
      <xsl:otherwise>
        <xsl:variable name="impose" select="exists(f:lemme-impose(.))"/>
        <f:d n="{generate-id()}"/>
        <xsl:sequence select="$texte"/>
        <!-- Une addition sans lemme imposé prend pour lemme le mot voisin,
             connu à la passe 3. -->
        <f:f n="{generate-id()}" etage="A" croise="false"
             addition="{not($a?lemme) and not($impose)}"
             lemme="{if ($a?lemme or $impose) then f:tex-lemme(.) else ''}"
             entree="{f:tex-entree(., $mot-addition)}" avant="{f:tex-entree(., $mot-addition-avant)}"/>
      </xsl:otherwise>
    </xsl:choose>
    <xsl:apply-templates select="$ecartes[not(f:folio-en-tete(., $app))]" mode="plat"/>
  </xsl:template>

  <!-- Index. -->
  <xsl:function name="f:entree-index" as="xs:string">
    <xsl:param name="nom" as="element()"/>
    <xsl:variable name="ref" select="tokenize(normalize-space($nom/@ref))[contains(., '#')][1]"/>
    <xsl:variable name="fichier" select="substring-before($ref, '#')"/>
    <xsl:variable name="id" select="substring-after($ref, '#')"/>
    <xsl:variable name="document" select="if ($id = '') then () else if ($fichier = '') then root($nom)
      else for $uri in resolve-uri($fichier, base-uri($nom)) return if (doc-available($uri)) then doc($uri) else ()"/>
    <xsl:variable name="fiche" select="$document//*[@xml:id = $id][1]"/>
    <xsl:sequence select="normalize-space(string(($nom/@key[normalize-space()],
      $fiche/(tei:persName | tei:placeName | tei:geogName | tei:name)[normalize-space()][1])[1]))"/>
  </xsl:function>
  <xsl:template match="tei:persName | tei:placeName | tei:name | tei:geogName | tei:settlement" mode="plat">
    <xsl:variable name="index" select="if (self::tei:persName or self::tei:name[@type = ('person', 'personne', 'pers')]) then 'noms'
      else if (self::tei:name[not(@type = ('place', 'lieu'))]) then '' else 'lieux'"/>
    <xsl:apply-templates mode="plat"/>
    <xsl:if test="($index = 'noms' and $index-noms) or ($index = 'lieux' and $index-lieux)">
      <xsl:variable name="entree" select="f:entree-index(.)"/>
      <xsl:if test="$entree != ''"><f:i index="{$index}"><xsl:value-of select="$entree"/></f:i></xsl:if>
    </xsl:if>
  </xsl:template>

  <!-- Les index voulus, dans l'ordre d'impression. « nombres » : les entrées
       finissent par des nombres, que des points séparent de ceux des pages. -->
  <xsl:variable name="f:index" as="map(*)*" select="$f:index-automatiques, $f:index-libres"/>
  <xsl:variable name="f:index-automatiques" as="map(*)*" select="(
    map {'nom': 'bible', 'voulu': $index-bible, 'titre': $titre-index-bible, 'prologue': $prologue-index-bible, 'nombres': true()},
    map {'nom': 'sources', 'voulu': $index-sources, 'titre': $titre-index-sources, 'prologue': $prologue-index-sources, 'nombres': true()},
    map {'nom': 'exempla', 'voulu': $index-exempla, 'titre': $titre-index-exempla, 'prologue': $prologue-index-exempla, 'nombres': true()},
    map {'nom': 'interpretations', 'voulu': $index-interpretations, 'titre': $titre-index-interpretations,
         'prologue': $prologue-index-interpretations, 'nombres': false()},
    map {'nom': 'noms', 'voulu': $index-noms, 'titre': $titre-index-noms, 'prologue': $prologue-index-noms, 'nombres': false()},
    map {'nom': 'lieux', 'voulu': $index-lieux, 'titre': $titre-index-lieux, 'prologue': $prologue-index-lieux, 'nombres': false()}
    )[?voulu]"/>

  <!-- ===== Index libres (TEI P5, 3.9.2) =====
       <index indexName="themes"><term>vertus</term><index><term>foi</term></index></index>
       là où mène l'entrée, et <divGen type="themes"><head>…</head></divGen> pour
       chaque index à imprimer, dans cet ordre. Sans @indexName : type="index". -->
  <xsl:function name="f:nom-index" as="xs:string">
    <xsl:param name="index" as="element(tei:index)"/>
    <xsl:sequence select="normalize-space(string((($index/ancestor-or-self::tei:index)[1]/@indexName[normalize-space()], 'index')[1]))"/>
  </xsl:function>
  <!-- Les entrées : pas celles que rien n'imprime, dans une note ou une leçon écartée. -->
  <xsl:variable name="f:entrees-libres" as="element(tei:index)*" select="$f:racine//tei:text//tei:index[not(parent::tei:index)][tei:term[normalize-space()]]"/>
  <xsl:variable name="f:index-libres" as="map(*)*">
    <xsl:for-each-group select="$f:racine//tei:text//tei:divGen" group-by="normalize-space(@type)">
      <xsl:variable name="entrees" select="$f:entrees-libres[f:nom-index(.) = current-grouping-key()]"/>
      <xsl:if test="exists($entrees)">
        <!-- Un nom sans accent ni signe : c'est aussi celui d'un fichier. -->
        <xsl:variable name="emboite" select="exists($entrees//tei:index/tei:term)"/>
        <!-- Avec des sous-entrées : « varians-ref », qui ne les sépare pas de leur tête. -->
        <xsl:sequence select="map {'nom': 'libre' || position(), 'type': current-grouping-key(), 'prologue': '', 'nombres': $emboite,
          'titre': string((current-group()/(tei:head, @n)[normalize-space()] ! normalize-space(.), 'Index')[1]),
          'emboite': $emboite}"/>
      </xsl:if>
    </xsl:for-each-group>
  </xsl:variable>
  <xsl:template name="f:verifier-index">
    <xsl:for-each-group select="$f:entrees-libres" group-by="f:nom-index(.)">
      <xsl:if test="not(current-grouping-key() = $f:index-libres?type)">
        <xsl:message select="'Index « ' || current-grouping-key() || ' » : il n''est pas imprimé, faute de &lt;divGen type=&quot;' || current-grouping-key()
          || '&quot;> (entrées : ' || count(current-group()) || ')'"/>
      </xsl:if>
    </xsl:for-each-group>
    <xsl:for-each select="distinct-values($f:racine//tei:text//tei:divGen/@type ! normalize-space(.))[not(. = ('toc', 'figlist', 'tablist', $f:index-libres?type))]">
      <xsl:message select="'Index « ' || . || ' » : aucune entrée &lt;index indexName=&quot;' || . || '&quot;>'"/>
    </xsl:for-each>
    <xsl:variable name="perdues" select="$f:entrees-libres[f:entree-perdue(.)]"/>
    <xsl:if test="exists($perdues)">
      <xsl:message select="'Index : entrées ignorées, car elles sont dans une note ou dans une variante : ' || count($perdues)
        || ' (« ' || normalize-space($perdues[1]/tei:term[1]) || ' »…)'"/>
    </xsl:if>
  </xsl:template>
  <xsl:function name="f:entree-perdue" as="xs:boolean">
    <xsl:param name="index" as="element(tei:index)"/>
    <xsl:variable name="lecon" select="f:lecon-de($index)"/>
    <xsl:sequence select="exists($index/(ancestor::tei:note | ancestor::tei:ref | ancestor::tei:bibl))
      or (exists($lecon) and not($lecon is f:choix($lecon/ancestor::tei:app[1])))"/>
  </xsl:function>
  <xsl:template match="tei:index" mode="plat">
    <xsl:variable name="index" select="$f:index-libres[?type = f:nom-index(current())]"/>
    <xsl:if test="exists($index)">
      <xsl:for-each select="f:chemins(., 1, $index?emboite)"><f:i index="{$index?nom}" tex="{.}"/></xsl:for-each>
    </xsl:if>
  </xsl:template>
  <xsl:template match="tei:divGen" mode="plat"/>
  <xsl:template match="tei:index" mode="tex mot"/>
  <!-- « clé@texte!clé@texte » : chaque <term>, avec les sous-entrées de l'<index>
       qui le suit. Trois niveaux, comme makeindex ; au-delà, à la suite. -->
  <xsl:function name="f:chemins" as="xs:string*">
    <xsl:param name="index" as="element(tei:index)"/>
    <xsl:param name="rang" as="xs:integer"/>
    <xsl:param name="gras" as="xs:boolean"/>
    <xsl:for-each select="$index/tei:term[normalize-space()]">
      <xsl:variable name="suite" select="following-sibling::*[1][self::tei:index]"/>
      <xsl:variable name="termes" select="., (if ($rang = 3) then $suite//tei:term else ())"/>
      <xsl:variable name="textes" as="xs:string*">
        <xsl:for-each select="$termes">
          <xsl:variable name="t"><xsl:apply-templates mode="tex"><xsl:with-param name="apparat" tunnel="yes" select="false()"/></xsl:apply-templates></xsl:variable>
          <xsl:sequence select="normalize-space($t)"/>
        </xsl:for-each>
      </xsl:variable>
      <xsl:variable name="tex" select="replace(string-join($textes, ', '), '([!@|&quot;])', '&quot;$1')"/>
      <xsl:variable name="cle" select="f:cle-de-tri(string((@sortKey[normalize-space()], .)[1]))"/>
      <!-- makeindex refuse une clé vide. -->
      <xsl:variable name="niveau" select="(if ($cle = '') then '0' else $cle) || '@' || (if ($gras and $rang = 1) then '\textbf{' || $tex || '}' else $tex)"/>
      <xsl:sequence select="if ($rang lt 3 and exists($suite/tei:term[normalize-space()]))
        then f:chemins($suite, $rang + 1, $gras) ! ($niveau || '!' || .) else $niveau"/>
    </xsl:for-each>
  </xsl:function>

  <!-- Le début d'un élément, pour un message. -->
  <xsl:function name="f:extrait" as="xs:string">
    <xsl:param name="element" as="element()"/>
    <xsl:variable name="texte" select="normalize-space($element)"/>
    <xsl:sequence select="if (string-length($texte) gt 70) then substring($texte, 1, 69) || '…' else $texte"/>
  </xsl:function>
  <!-- Les entrées d'index d'une citation (de tous ses morceaux). -->
  <xsl:function name="f:index-de-citation" as="element(f:i)*">
    <xsl:param name="chaine" as="element(tei:cit)+"/>
    <xsl:variable name="types" select="$chaine ! tokenize(lower-case(string(@type)))"/>
    <xsl:choose>
      <xsl:when test="$types = 'interp'">
        <!-- <cit type="interp" n="Esther = abscondita"> -->
        <xsl:for-each select="if ($index-interpretations) then $chaine/@n[contains(., '=')] else ()">
          <f:i index="interpretations" tex="{f:niveau((), normalize-space(substring-before(., '=')), '\textbf')}!{
            f:niveau((), normalize-space(substring-after(., '=')), '')}"/>
        </xsl:for-each>
      </xsl:when>
      <xsl:when test="$types = 'exemplum'">
        <xsl:for-each select="if ($index-exempla) then $chaine/tei:bibl/@n[normalize-space()] else ()">
          <f:i index="exempla" tex="{f:niveau('x' || f:cle-numerique(.), 'Ex. ' || normalize-space(.), '')}"/>
        </xsl:for-each>
      </xsl:when>
      <xsl:when test="$chaine ! f:citation-biblique(.) = true()">
        <xsl:if test="$index-bible">
          <xsl:variable name="references" select="$chaine ! f:references(.)"/>
          <xsl:if test="empty($references)">
            <xsl:message select="'Index biblique : citation sans référence lisible : « ' || f:extrait(($chaine ! f:source(.), $chaine)[1]) || ' »'"/>
          </xsl:if>
          <xsl:for-each select="$references">
            <xsl:if test="f:hors-du-livre(.)">
              <xsl:message select="'Index biblique : ' || f:nom-du-livre(?livre, $noms-des-livres) || ' n''a pas de chapitre ' || ?chapitre
                || ' : « ' || f:extrait(($chaine ! f:source(.), $chaine)[1]) || ' »'"/>
            </xsl:if>
            <xsl:variable name="livre" select="f:niveau('l' || f:rang-du-livre(?livre), f:nom-du-livre(?livre, $noms-des-livres), '\textbf')"/>
            <f:i index="bible" tex="{$livre}{if (?chapitre = 0) then '' else '!' || f:niveau(
              'c' || format-integer(?chapitre, '0000') || 'v' || f:cle-numerique(?versets), string-join((?chapitres, ?versets[. != '']), ', '), '')}"/>
          </xsl:for-each>
        </xsl:if>
      </xsl:when>
      <xsl:when test="$index-sources">
        <xsl:for-each select="$chaine ! f:source(.)"><xsl:sequence select="f:sources-indexees(.)"/></xsl:for-each>
      </xsl:when>
    </xsl:choose>
  </xsl:function>

  <!-- Une source non biblique : auteur, œuvre, passage. L'auteur et l'œuvre
       viennent de sa fiche (<listBibl>), que montre <index corresp="#…"
       n="passage"/>, ou l'attribut de la référence, ou de ses balises, ou à
       défaut du texte : « Verg., Aen. 1, 1 ». -->
  <xsl:function name="f:sources-indexees" as="element(f:i)*">
    <xsl:param name="source" as="element()"/>
    <xsl:variable name="renvois" select="$source//tei:index[@corresp]"/>
    <xsl:choose>
      <xsl:when test="exists($renvois)">
        <xsl:for-each select="$renvois">
          <xsl:variable name="fiche" select="f:fiche-de-source(@corresp)"/>
          <!-- « 048@\textbf{ep.48} » : clé de tri et texte, à la façon de makeindex. -->
          <xsl:variable name="passage" select="replace(replace(@n, '^[^@]*@', ''), '\\\w+\{([^}]*)\}', '$1')"/>
          <xsl:sequence select="f:entree-source(f:auteur-de-fiche($fiche), f:titre-de-fiche($fiche), $passage, substring-before(@n, '@'))"/>
        </xsl:for-each>
      </xsl:when>
      <xsl:otherwise>
        <xsl:variable name="fiche" select="($source/descendant-or-self::*/(@corresp | @sameAs | @target | @ref)[starts-with(., '#')] ! f:fiche-de-source(.))[1]"/>
        <xsl:variable name="passage" select="normalize-space(string-join($source//(tei:biblScope | tei:citedRange), ', '))"/>
        <xsl:variable name="auteur" select="normalize-space(string(($source//tei:author)[1]))"/>
        <xsl:variable name="titre" select="normalize-space(string(($source//tei:title)[1]))"/>
        <xsl:variable name="texte" select="replace(normalize-space($source), '^[Cc]f\.?\s+|[.\s]+$', '')"/>
        <xsl:choose>
          <xsl:when test="exists($fiche)">
            <xsl:sequence select="f:entree-source(f:auteur-de-fiche($fiche), f:titre-de-fiche($fiche), $passage, '')"/>
          </xsl:when>
          <xsl:when test="$auteur != '' or $titre != ''"><xsl:sequence select="f:entree-source($auteur, $titre, $passage, '')"/></xsl:when>
          <xsl:when test="matches($texte, '^[^,\d]+,\s*[^\d]*\p{L}[^\d]*\d.*$')">
            <xsl:variable name="suite" select="normalize-space(substring-after($texte, ','))"/>
            <xsl:variable name="oeuvre" select="replace($suite, '^(.*?)[\s,]+([IVXLC]+\W.*|\d.*)$', '$1')"/>
            <xsl:sequence select="f:entree-source(normalize-space(substring-before($texte, ',')), $oeuvre,
              replace(substring($suite, string-length($oeuvre) + 1), '^[\s,]+', ''), '')"/>
          </xsl:when>
          <xsl:when test="matches($texte, '^[^,\d]+,[^,\d]+$')">
            <xsl:sequence select="f:entree-source(normalize-space(substring-before($texte, ',')), normalize-space(substring-after($texte, ',')), '', '')"/>
          </xsl:when>
          <xsl:otherwise><xsl:sequence select="f:entree-source($texte, '', '', '')"/></xsl:otherwise>
        </xsl:choose>
      </xsl:otherwise>
    </xsl:choose>
  </xsl:function>
  <xsl:function name="f:fiche-de-source" as="element()?">
    <xsl:param name="renvoi" as="attribute()"/>
    <xsl:sequence select="(root($renvoi)//(tei:bibl | tei:biblStruct | tei:biblFull)[@xml:id = substring-after(tokenize($renvoi)[1], '#')])[1]"/>
  </xsl:function>
  <!-- L'auteur d'une fiche : le sien, sinon le titre de sa liste. -->
  <xsl:function name="f:auteur-de-fiche" as="xs:string">
    <xsl:param name="fiche" as="element()?"/>
    <xsl:sequence select="normalize-space(string(($fiche//tei:author, $fiche/parent::tei:listBibl/tei:head)[1]))"/>
  </xsl:function>
  <xsl:function name="f:titre-de-fiche" as="xs:string">
    <xsl:param name="fiche" as="element()?"/>
    <xsl:sequence select="normalize-space(string(($fiche//tei:title, $fiche[not(.//tei:author)])[1]))"/>
  </xsl:function>
  <xsl:function name="f:entree-source" as="element(f:i)?">
    <xsl:param name="auteur" as="xs:string"/>
    <xsl:param name="titre" as="xs:string"/>
    <xsl:param name="passage" as="xs:string"/>
    <xsl:param name="cle" as="xs:string"/>
    <xsl:variable name="niveaux" select="(
      if ($auteur = '') then () else f:niveau((), $auteur, '\textbf'),
      if ($titre = '') then () else f:niveau((), $titre, '\textit'),
      if ($passage = '') then () else f:niveau('p' || f:cle-numerique(if ($cle != '') then $cle else f:romains-en-chiffres($passage)), $passage, ''))"/>
    <xsl:if test="exists($niveaux)"><f:i index="sources" tex="{string-join($niveaux, '!')}"/></xsl:if>
  </xsl:function>
  <xsl:function name="f:romains-en-chiffres" as="xs:string">
    <xsl:param name="texte" as="xs:string"/>
    <xsl:variable name="mots" as="xs:string*">
      <xsl:analyze-string select="$texte" regex="\p{{L}}+">
        <xsl:matching-substring><xsl:sequence select="if (matches(., '^[IVXLC]+$')) then string(f:nombre(.)) else ."/></xsl:matching-substring>
        <xsl:non-matching-substring><xsl:sequence select="string(.)"/></xsl:non-matching-substring>
      </xsl:analyze-string>
    </xsl:variable>
    <xsl:sequence select="string-join($mots)"/>
  </xsl:function>

  <!-- ===== Passe 2 : les blocs ===== -->
  <xsl:function name="f:blocs" as="element(f:bloc)*">
    <xsl:param name="plat" as="element()*"/>
    <xsl:variable name="bruts" as="element(f:bloc)*">
      <xsl:for-each-group select="$plat" group-starting-with="f:b">
        <xsl:variable name="suite" select="@type = 'suite'"/>
        <f:bloc plein="{exists(current-group()[(self::f:t and normalize-space()) or (self::f:x and not(@source and $suite))])}">
          <xsl:copy-of select="self::f:b/@*"/>
          <xsl:if test="not(self::f:b)"><xsl:attribute name="type" select="'suite'"/></xsl:if>
          <!-- Un mot coupé par un saut de ligne du manuscrit redevient un seul
               morceau : LaTeX peut alors le couper ailleurs. -->
          <xsl:for-each-group select="current-group()[not(self::f:b)]" group-adjacent="if (self::f:t) then 't' || @s else generate-id()">
            <xsl:choose>
              <xsl:when test="self::f:t">
                <f:t s="{@s}" m="{string-join(current-group()/@m, '')}"><xsl:value-of select="current-group()" separator=""/></f:t>
              </xsl:when>
              <xsl:otherwise><xsl:sequence select="."/></xsl:otherwise>
            </xsl:choose>
          </xsl:for-each-group>
        </f:bloc>
      </xsl:for-each-group>
    </xsl:variable>
    <!-- Une borne au bord d'un bloc, ou dans un bloc vide, va au voisin où est
         le texte du passage : « + » au bloc plein suivant, « - » au précédent. -->
    <xsl:variable name="places" as="element(f:bloc)*">
      <xsl:for-each select="$bruts">
        <xsl:variable name="plein" select="@plein = 'true'"/>
        <xsl:variable name="debuts" select="f:d/@n/string()"/>
        <xsl:variable name="fins" select="f:f/@n/string()"/>
        <xsl:variable name="suite" select="@type = 'suite'"/>
        <xsl:variable name="textes" select="f:t[normalize-space()] | f:x[not(@source and $suite)]"/>
        <xsl:copy>
          <xsl:copy-of select="@*"/>
          <xsl:for-each select="*">
            <xsl:copy>
              <xsl:copy-of select="@*"/>
              <xsl:attribute name="va" select="
                if (self::f:d and not(@n = $fins) and (not($plein) or . &gt;&gt; $textes[last()])) then '+'
                else if (self::f:f and not(@n = $debuts) and (not($plein) or . &lt;&lt; $textes[1])) then '-'
                else if ($suite and (self::f:n or self::f:x[@source]) and (not($plein) or . &lt;&lt; $textes[1])) then '-'
                else if ($plein) then '' else if (self::f:d or self::f:f) then '-' else if (self::f:t) then 'x' else '+'"/>
              <xsl:sequence select="node()"/>
            </xsl:copy>
          </xsl:for-each>
        </xsl:copy>
      </xsl:for-each>
    </xsl:variable>
    <xsl:variable name="pleins" select="$places[@plein = 'true']"/>
    <!-- Le rang, parmi les blocs pleins, du bloc où va chaque borne déplacée. -->
    <xsl:variable name="deplaces" as="map(*)*">
      <xsl:iterate select="$places">
        <xsl:param name="rang" as="xs:integer" select="0"/>
        <xsl:variable name="ici" select="if (@plein = 'true') then $rang + 1 else $rang"/>
        <xsl:sequence select="*[@va = '+'] ! map {'e': ., 'bloc': min(($ici + 1, count($pleins))), 'tete': $ici lt count($pleins)}"/>
        <xsl:variable name="avant" select="$rang"/>
        <xsl:sequence select="*[@va = '-'] ! map {'e': ., 'bloc': max(($avant, 1)), 'tete': $avant = 0}"/>
        <xsl:next-iteration><xsl:with-param name="rang" select="$ici"/></xsl:next-iteration>
      </xsl:iterate>
    </xsl:variable>
    <xsl:variable name="par-bloc" select="map:merge($deplaces ! map:entry(?bloc, .), map {'duplicates': 'combine'})"/>
    <xsl:for-each select="$pleins">
      <xsl:variable name="arrivees" select="$par-bloc(position())"/>
      <xsl:copy>
        <xsl:copy-of select="@* except @plein"/>
        <xsl:sequence select="$arrivees[?tete]?e, *[@va = ''], $arrivees[not(?tete)]?e"/>
      </xsl:copy>
    </xsl:for-each>
  </xsl:function>

  <!-- ===== Passe 3 : le LaTeX d'un bloc ===== -->
  <!-- Les espaces : une seule entre deux mots, aucune au bord du bloc, avant
       une note ou avant la fin d'un passage. -->
  <xsl:function name="f:tex-bloc" as="xs:string">
    <xsl:param name="bloc" as="element(f:bloc)"/>
    <xsl:variable name="debuts" select="$bloc/f:d/@n/string()"/>
    <xsl:variable name="fins" select="$bloc/f:f[not(@croise = 'true')]/@n/string()"/>
    <xsl:variable name="dedans" select="$debuts[. = $fins]"/>
    <xsl:variable name="sortie" as="xs:string*">
      <xsl:iterate select="$bloc/*">
        <!-- due : une espace attend le prochain mot ; colle : le texte écrit
             finit par une espace, ou le bloc commence. -->
        <xsl:param name="due" as="xs:boolean" select="false()"/>
        <xsl:param name="colle" as="xs:boolean" select="true()"/>
        <xsl:param name="lu" as="xs:string" select="''"/>
        <xsl:variable name="espace" select="if ($due and not($colle)) then ' ' else ''"/>
        <xsl:choose>
          <xsl:when test="self::f:t">
            <xsl:variable name="s" select="string(.)"/>
            <xsl:variable name="mots" select="replace($s, '^[ \t\r\n]+|[ \t\r\n]+$', '')"/>
            <xsl:variable name="devant" select="$due or matches($s, '^[ \t\r\n]')"/>
            <xsl:if test="$mots != ''">
              <xsl:sequence select="(if ($devant and not($colle)) then ' ' else '') || f:habiller(f:tex($mots), tokenize(@s))"/>
            </xsl:if>
            <xsl:next-iteration>
              <xsl:with-param name="due" select="if ($mots = '') then $due or $s != '' else matches($s, '[ \t\r\n]$')"/>
              <xsl:with-param name="colle" select="$colle and $mots = ''"/>
              <xsl:with-param name="lu" select="$lu || @m"/>
            </xsl:next-iteration>
          </xsl:when>
          <xsl:when test="self::f:d">
            <xsl:sequence select="$espace || (if (@n = $dedans) then '\edtext{' else '\edlabel{' || @n || '-d}')"/>
            <xsl:next-iteration>
              <xsl:with-param name="due" select="false()"/><xsl:with-param name="colle" select="$due or $colle"/>
            </xsl:next-iteration>
          </xsl:when>
          <xsl:when test="self::f:f">
            <xsl:variable name="suivants" select="string-join(following-sibling::f:t/@m, '')"/>
            <xsl:variable name="addition" select="@addition = 'true'"/>
            <xsl:variable name="precedent" select="if ($addition) then f:mots($lu)[last()] else ()"/>
            <xsl:variable name="suivant" select="if ($addition and empty($precedent)) then f:mots($suivants)[1] else ()"/>
            <xsl:variable name="lemme" select="if ($addition) then f:tex(($precedent, $suivant)[1]) else string(@lemme)"/>
            <xsl:sequence select="
              (if (@n = $dedans) then '}{' else '\edtext{\edlabel{' || @n || '-f}}{\xxref{' || @n || '-d}{' || @n || '-f}')
              || '\lemma{' || $lemme || '}\' || @etage || 'footnote' || (if ($lemme = '') then '[nosep]' else '')
              || '{' || (if (exists($suivant)) then @avant else @entree) || '}}'"/>
            <xsl:next-iteration/>
          </xsl:when>
          <xsl:when test="self::f:n"><xsl:sequence select="'\footnoteA{' || (if ($f:langue-des-notes != '') then '\text' || $f:langue-des-notes || '{' || @tex || '}' else @tex) || '}'"/><xsl:next-iteration/></xsl:when>
          <xsl:when test="self::f:i">
            <xsl:sequence select="(if ($renvois-index = 'ligne') then '\edindex[' else '\index[') || @index || ']{' || (@tex, f:tex-index(.))[1]
              || (if ($style-pagination = 'arabe') then '' else '|numeropage') || '}'"/>
            <xsl:next-iteration/>
          </xsl:when>
          <xsl:when test="self::f:o and $folios = 'marge'">
            <xsl:sequence select="$espace || (if ($marque-folio != '') then f:tex($marque-folio) else '')
              || '\ledsidenote{\footnotesize ' || f:tex(.) || '}'"/>
            <xsl:next-iteration>
              <xsl:with-param name="due" select="$due and $marque-folio != ''"/>
              <xsl:with-param name="colle" select="$colle or ($due and $marque-folio = '')"/>
            </xsl:next-iteration>
          </xsl:when>
          <xsl:when test="self::f:o">
            <xsl:sequence select="$espace || '{\footnotesize\ensuremath{\langle}' || f:tex(.) || '\ensuremath{\rangle}}'"/>
            <xsl:next-iteration><xsl:with-param name="due" select="$due"/><xsl:with-param name="colle" select="$colle"/></xsl:next-iteration>
          </xsl:when>
          <xsl:when test="self::f:x">
            <xsl:sequence select="(if (@colle) then '' else $espace) || @tex"/>
            <xsl:next-iteration>
              <xsl:with-param name="due" select="$due and exists(@colle)"/><xsl:with-param name="colle" select="false()"/>
            </xsl:next-iteration>
          </xsl:when>
          <xsl:otherwise><xsl:next-iteration/></xsl:otherwise>
        </xsl:choose>
      </xsl:iterate>
    </xsl:variable>
    <xsl:sequence select="string-join($sortie, '')"/>
  </xsl:function>
  <!-- « clé de tri@entrée » : les accents ne comptent pas dans le tri. -->
  <xsl:function name="f:tex-index" as="xs:string">
    <xsl:param name="entree" as="xs:string"/>
    <xsl:sequence select="f:niveau((), $entree, '')"/>
  </xsl:function>
  <xsl:function name="f:cle-de-tri" as="xs:string">
    <xsl:param name="texte" as="xs:string"/>
    <xsl:sequence select="replace(lower-case(replace(normalize-unicode(normalize-space($texte), 'NFD'), '\p{M}', '')), '[^\p{L}\p{N} ,.\-]', '')"/>
  </xsl:function>
  <!-- Un niveau d'une entrée : sa clé (à défaut, son texte), sa mise en forme. -->
  <xsl:function name="f:niveau" as="xs:string">
    <xsl:param name="cle" as="xs:string?"/>
    <xsl:param name="texte" as="xs:string"/>
    <xsl:param name="commande" as="xs:string"/>
    <xsl:variable name="tex" select="replace(f:tex($texte), '([!@|&quot;])', '&quot;$1')"/>
    <xsl:sequence select="f:cle-de-tri(($cle, $texte)[1])
      || '@' || (if ($commande = '') then $tex else $commande || '{' || $tex || '}')"/>
  </xsl:function>

  <xsl:variable name="f:tailles" as="map(xs:string, xs:string)" select="map {'tres-petite': '\footnotesize', 'petite': '\small',
    'normale': '\normalsize', 'grande': '\large', 'tres-grande': '\Large', 'enorme': '\LARGE', 'geante': '\huge'}"/>
  <xsl:variable name="f:commande-titre" select="$f:tailles($taille-titres)
    || map {'romain': '', 'italique': '\itshape', 'gras': '\bfseries', 'petites-capitales': '\scshape'}($style-titres)
    || (if ($alignement-titres = 'centre') then '\centering' else '\raggedright')"/>

  <xsl:template name="f:ecrire">
    <xsl:param name="blocs" as="element(f:bloc)*"/>
    <xsl:for-each-group select="$blocs" group-adjacent="if (@type = 'vers') then string(@groupe) else generate-id()">
      <xsl:choose>
        <xsl:when test="@type = 'vers'">
          <xsl:text>&#10;\stanza&#10;</xsl:text>
          <xsl:for-each select="current-group()">
            <xsl:value-of select="@avant || f:tex-bloc(.) || (if (position() = last()) then '\&amp;[][\smallskip]&#10;' else '&amp;&#10;')"/>
          </xsl:for-each>
        </xsl:when>
        <xsl:when test="@type = 'titre'">
          <xsl:variable name="simple" select="f:tex(normalize-space(string-join(f:t, '')))"/>
          <xsl:text>&#10;\pstart[][\Needspace{5\baselineskip}</xsl:text>
          <xsl:value-of select="'\vspace{' || $espace-avant-titres || 'mm}'"/>
          <!-- Avant \pstart : une marque dans le paragraphe décalerait les numéros de ligne. -->
          <xsl:value-of select="'\titrecourant{' || $simple || '}'"/>
          <xsl:if test="$table-matieres"><xsl:value-of select="'\addcontentsline{toc}{section}{' || $simple || '}'"/></xsl:if>
          <xsl:text>\nopagebreak]</xsl:text>
          <xsl:value-of select="$f:commande-titre || '\noindent '"/>
          <xsl:value-of select="f:tex-bloc(.)"/>
          <xsl:value-of select="'&#10;\pend[][\nopagebreak\vspace{' || $espace-apres-titres || 'mm}]&#10;'"/>
        </xsl:when>
        <xsl:otherwise>
          <xsl:value-of select="'&#10;\pstart' || (if (@type = 'titre-strophe') then '[][\Needspace{3\baselineskip}\smallskip]' else '') || '&#10;'"/>
          <xsl:value-of select="map {'p': '', 'suite': '\noindent ', 'titre-strophe': '\noindent\itshape ', 'locuteur': '\noindent\scshape ',
            'item': '\noindent\hangindent=1.5em\hangafter=1 '}(string(@type)) || @avant"/>
          <xsl:value-of select="f:tex-bloc(.)"/>
          <xsl:value-of select="'&#10;\pend' || (if ($espace-paragraphes gt 0 and @type = ('p', 'suite')) then '[][\vspace{' || $espace-paragraphes || 'mm}]' else '') || '&#10;'"/>
        </xsl:otherwise>
      </xsl:choose>
    </xsl:for-each-group>
  </xsl:template>

  <!-- ===== Le document ===== -->
  <xsl:variable name="f:titre" select="normalize-space(string((/*/tei:teiHeader/tei:fileDesc/tei:titleStmt/tei:title)[1]))"/>
  <xsl:variable name="f:langues" as="map(xs:string, xs:string)" select="map {
    'la': 'latin', 'fr': 'french', 'fro': 'french', 'frm': 'french', 'en': 'english', 'de': 'german', 'gmh': 'german',
    'it': 'italian', 'es': 'spanish', 'pt': 'portuguese', 'ca': 'catalan', 'oc': 'occitan', 'pro': 'occitan', 'nl': 'dutch',
    'cs': 'czech', 'pl': 'polish', 'ru': 'russian', 'el': 'greek', 'grc': 'greek', 'bg': 'bulgarian', 'br': 'breton',
    'cy': 'welsh', 'da': 'danish', 'et': 'estonian', 'eu': 'basque', 'fi': 'finnish', 'ga': 'irish', 'gl': 'galician',
    'hr': 'croatian', 'hu': 'hungarian', 'is': 'icelandic', 'lt': 'lithuanian', 'lv': 'latvian', 'nb': 'norwegian',
    'no': 'norwegian', 'ro': 'romanian', 'sk': 'slovak', 'sl': 'slovenian', 'sr': 'serbian', 'sv': 'swedish',
    'tr': 'turkish', 'uk': 'ukrainian'}"/>
  <xsl:variable name="f:code-langue" as="xs:string" select="if ($langue-texte = 'auto')
    then lower-case(string(tokenize(string((/tei:TEI/tei:text/@xml:lang, /*/@xml:lang, //tei:text/@xml:lang)[1]), '-')[1])) else $langue-texte"/>
  <xsl:variable name="f:langue-latex" as="xs:string" select="string($f:langues($f:code-langue))"/>
  <!-- La langue des notes, si elle n'est pas celle du texte. -->
  <xsl:variable name="f:langue-des-notes" as="xs:string" select="string($f:langues($langue-notes)[. != $f:langue-latex])"/>
  <xsl:function name="f:declarer-langue" as="xs:string">
    <xsl:param name="commande" as="xs:string"/>
    <xsl:param name="code" as="xs:string"/>
    <xsl:sequence select="'\' || $commande || (if ($f:langues($code) = 'french') then '[autospacing=false,autospaceguillemets=false,frenchfootnote=false]'
      else if ($code = 'grc') then '[variant=ancient]' else '') || '{' || $f:langues($code) || '}&#10;'"/>
  </xsl:function>
  <!-- Le format : un nom, ou « largeur x hauteur » en millimètres. -->
  <xsl:variable name="f:format" as="xs:string" select="
    let $noms := map {'a4': '210x297', 'a5': '148x210', 'b5': '176x250', 'lettre': '215.9x279.4', 'a6': '105x148', 'b6': '125x176',
          'executive': '184.2x266.7', 'legal': '215.9x355.6'},
        $mesures := ($noms($format-page), $format-page)[1]
    return if (matches($mesures, '^\d+(\.\d+)?x\d+(\.\d+)?$')) then $mesures else '210x297'"/>
  <xsl:function name="f:style-courant" as="xs:string">
    <xsl:param name="tex" as="xs:string"/>
    <xsl:sequence select="if ($style-titres-courants = 'petites-capitales') then '\textsc{' || $tex || '}'
                          else if ($style-titres-courants = 'italique') then '\textit{' || $tex || '}' else $tex"/>
  </xsl:function>

  <xsl:template match="/">
    <xsl:call-template name="f:verifier"/>
    <xsl:call-template name="f:verifier-index"/>
    <xsl:variable name="plat" as="element()*">
      <!-- Un <teiCorpus> est imprimé comme une seule édition. -->
      <xsl:apply-templates select="/tei:TEI/tei:text | /tei:teiCorpus//tei:TEI/tei:text" mode="plat"/>
    </xsl:variable>
    <xsl:call-template name="f:preambule"/>
    <xsl:text>&#10;\AtBeginDocument{%&#10;</xsl:text>
    <xsl:call-template name="f:etages"/>
    <xsl:text>}&#10;</xsl:text>
    <!-- En dernier : elles l'emportent sur les réglages, y compris, dans leur
         propre \AtBeginDocument, sur ceux des étages de notes. -->
    <xsl:if test="normalize-space($commandes-latex) != ''">
      <xsl:value-of select="'&#10;% Commandes personnelles (formulaire, onglet « Avancé »)&#10;'
        || replace($commandes-latex, '\r\n?', '&#10;') || '&#10;'"/>
    </xsl:if>
    <xsl:text>
\begin{document}
\raggedbottom
</xsl:text>
    <xsl:value-of select="'\setcounter{page}{' || $premiere-page || '}&#10;'"/>
    <xsl:if test="not($entete-premiere-page)">\thispagestyle{empty}&#10;</xsl:if>
    <xsl:if test="$imprimer-titre and $f:titre != ''">
      <xsl:value-of select="'\begin{center}{' || $f:tailles($taille-titre) || ' ' || (
        if ($style-titre = 'capitales') then f:tex(upper-case($f:titre)) else
        map {'romain': '', 'italique': '\itshape ', 'gras': '\bfseries ', 'petites-capitales': '\scshape '}($style-titre) || f:tex($f:titre)) || '\par}'"/>
      <xsl:for-each select="/*/tei:teiHeader/tei:fileDesc/tei:titleStmt/(tei:author | tei:editor)[normalize-space()]">
        <xsl:value-of select="'\medskip ' || f:tex(normalize-space(.)) || '\par'"/>
      </xsl:for-each>
      <xsl:text>\end{center}\bigskip&#10;</xsl:text>
    </xsl:if>
    <xsl:if test="$table-matieres">
      <!-- \tableofcontents prendrait une page et le titre de la langue du texte. -->
      <xsl:value-of select="'\begin{center}' || f:it(f:tex($titre-table)) || '\end{center}&#10;\makeatletter{\let\ligne\contentsline\renewcommand{\contentsline}[4]{\ligne{#1}{#2}{\numeropage{#3}}{#4}}\@starttoc{toc}}\makeatother\bigskip&#10;'"/>
    </xsl:if>
    <xsl:if test="$liste-temoins"><xsl:call-template name="f:temoins"/></xsl:if>
    <xsl:text>&#10;\beginnumbering&#10;</xsl:text>
    <xsl:call-template name="f:ecrire"><xsl:with-param name="blocs" select="f:blocs($plat)"/></xsl:call-template>
    <xsl:text>&#10;\endnumbering&#10;</xsl:text>
    <xsl:for-each select="$f:index">
      <xsl:value-of select="(if (normalize-space(?prologue) != '') then '\indexprologue{' || f:tex(?prologue) || '}' else '') || '\printindex[' || ?nom || ']&#10;'"/>
    </xsl:for-each>
    <xsl:text>\end{document}&#10;</xsl:text>
  </xsl:template>

  <xsl:template name="f:temoins">
    <xsl:variable name="temoins" select="/*/tei:teiHeader//tei:listWit//tei:witness[@xml:id]"/>
    <xsl:if test="exists($temoins)">
      <xsl:value-of select="'\begin{center}' || f:it(f:tex(f:libelle('publication.critique.sigla'))) || '\end{center}&#10;\begin{description}&#10;'"/>
      <xsl:for-each select="$temoins">
        <!-- Le libellé laisse de côté le sigle, comme l'édition critique HTML. -->
        <xsl:variable name="sigles" select="f:sigle(string(@xml:id)), string(@xml:id)"/>
        <xsl:variable name="marques" select="descendant::tei:idno[@type = 'siglum'] | descendant::*[normalize-space() = $sigles]"/>
        <xsl:value-of select="'\item[{\normalfont ' || f:tex-sigles($sigles[1]) || '}] ' || f:tex(normalize-space(string-join(
          descendant::text()[empty(ancestor::* intersect $marques)], ''))) || '&#10;'"/>
      </xsl:for-each>
      <xsl:text>\end{description}&#10;\bigskip&#10;</xsl:text>
    </xsl:if>
  </xsl:template>

  <xsl:template name="f:preambule">
    <xsl:variable name="mesures" select="tokenize($f:format, 'x')"/>
    <xsl:text>% !TeX program = xelatex
% Édition produite par Varians. À compiler avec XeLaTeX ou LuaLaTeX, quatre fois
% (numéros de ligne et renvois).
</xsl:text>
    <xsl:value-of select="'\documentclass[' || $corps || 'pt,' || (if ($recto-verso) then 'twoside' else 'oneside') || ',openany]{extbook}&#10;'"/>
    <xsl:value-of select="'\usepackage[paperwidth=' || $mesures[1] || 'mm,paperheight=' || $mesures[2] || 'mm,'
      || (if ($recto-verso) then 'inner=' else 'left=') || $marge-interieure || 'mm,'
      || (if ($recto-verso) then 'outer=' else 'right=') || $marge-exterieure || 'mm,top=' || $marge-haut || 'mm,bottom=' || $marge-bas
      || 'mm,bindingoffset=' || $marge-reliure || 'mm,headheight=15pt,marginparsep=4mm,marginparwidth='
      || format-number(max(($marge-exterieure - 12, 8)), '0.#') || 'mm]{geometry}&#10;'"/>
    <xsl:text>\usepackage{fontspec}
% Aucune substitution automatique de caractères : le texte est celui de l'édition.
\defaultfontfeatures{}
\defaultfontfeatures[\rmfamily,\sffamily]{}
</xsl:text>
    <xsl:call-template name="f:police"/>
    <xsl:text>% Un signe absent de la police est pris dans Junicode.
\IfFontExistsTF{Junicode-Regular.otf}{\newfontfamily\secours{Junicode-Regular.otf}}{%
\IfFontExistsTF{Junicode}{\newfontfamily\secours{Junicode}}{\newcommand{\secours}{\typeout{Varians: police introuvable: Junicode}}}}
\NewDocumentCommand{\signe}{m}{\iffontchar\font`#1 #1\else{\normalfont\secours #1}\fi}
</xsl:text>
    <!-- La langue ne sert qu'à couper les mots : ni espaces ajoutées à la
         ponctuation (français), ni u et v échangés par la police (latin). -->
    <xsl:if test="$f:langue-latex != '' or $f:langue-des-notes != ''">
      <xsl:text>\usepackage{polyglossia}&#10;</xsl:text>
      <xsl:value-of select="if ($f:langue-latex != '') then f:declarer-langue('setmainlanguage', $f:code-langue) else '\setmainlanguage{english}&#10;'"/>
      <xsl:if test="$f:langue-des-notes != ''"><xsl:value-of select="f:declarer-langue('setotherlanguage', $langue-notes)"/></xsl:if>
    </xsl:if>
    <!-- La main d'une correction (B⁴) : toutes les polices n'ont pas ces exposants. -->
    <xsl:if test="exists(//tei:text//@hand)">
      <xsl:for-each select="0, 4 to 9">
        <xsl:variable name="c" select="codepoints-to-string(8304 + .)"/>
        <xsl:value-of select="'\catcode`' || $c || '=\active\protected\def' || $c || '{\iffontchar\font' || (8304 + .) || ' \char' || (8304 + .) || ' \else\textsuperscript{' || . || '}\fi}&#10;'"/>
      </xsl:for-each>
    </xsl:if>
    <xsl:if test="exists(//tei:text//(tei:del | tei:hi[f:styles(.) = 'soul']))">\usepackage[normalem]{ulem}&#10;</xsl:if>
    <xsl:text>\usepackage{setspace,needspace,alphalph,perpage}&#10;</xsl:text>
    <xsl:value-of select="'\setstretch{' || $interligne || '}&#10;'"/>
    <xsl:if test="exists($f:index)">
      <!-- Les styles de makeindex : page et ligne séparées par un point (15.30).
           « varians-ref » : un livre se détache, ne quitte pas sa première
           référence, et des points mènent aux pages : « 1, 26-30 … 8 ». -->
      <xsl:text>\begin{filecontents*}[overwrite]{varians.ist}
page_compositor "."
\end{filecontents*}
\begin{filecontents*}[overwrite]{varians-ref.ist}
page_compositor "."
item_0 "\n \\par\\addvspace{3pt plus 2pt}\\item "
item_x1 "\n \\nopagebreak\\subitem "
item_x2 "\n \\nopagebreak\\subsubitem "
delim_0 "\\dotfill "
delim_1 "\\dotfill "
delim_2 "\\dotfill "
\end{filecontents*}
</xsl:text>
    </xsl:if>
    <xsl:if test="exists($f:index)">
      <xsl:text>\usepackage[innote]{indextools}&#10;</xsl:text>
    </xsl:if>
    <xsl:call-template name="f:entetes"/>
    <xsl:text>\usepackage[series={A,C,B},noend,noeledsec,noledgroup]{reledmac}&#10;</xsl:text>
    <!-- Après reledmac : c'est \makeindex qui y définit \edindex. -->
    <xsl:for-each select="$f:index">
      <xsl:value-of select="'\makeindex[name=' || ?nom || ',title={' || f:tex(?titre) || '},columns=2,intoc'
        || ',options={-s ' || (if (?nombres) then 'varians-ref' else 'varians') || '.ist}]&#10;'"/>
    </xsl:for-each>
    <xsl:if test="exists($f:index)">
      <!-- Le titre d'un index a le style des titres de l'édition, et passe en titre courant. -->
      <xsl:value-of select="'\renewcommand{\pagelinesep}{.}&#10;\newcommand{\titreindex}[1]{\titrecourant{#1}{' || $f:commande-titre
        || '\noindent #1\par}\nopagebreak\bigskip}&#10;\indexsetup{level=\titreindex,headers={\leftmark}{\rightmark}}&#10;'"/>
    </xsl:if>
    <xsl:value-of select="'\lineation{' || map {'page': 'page', 'continue': 'section', 'paragraphe': 'pstart'}($numerotation-lignes) || '}&#10;'"/>
    <!-- « aucune » n'existe pas : l'apparat renvoie aux lignes ; pas = 0 les
         compte sans les montrer. -->
    <xsl:value-of select="if ($pas-lignes le 0) then '\firstlinenum{100000}&#10;'
      else '\firstlinenum{' || (if ($premier-numero-ligne gt 0) then $premier-numero-ligne else $pas-lignes) || '}\linenumincrement{' || $pas-lignes || '}&#10;'"/>
    <xsl:variable name="marges" select="map {'exterieure': 'outer', 'interieure': 'inner', 'gauche': 'left', 'droite': 'right'}"/>
    <xsl:variable name="opposees" select="map {'exterieure': 'inner', 'interieure': 'outer', 'gauche': 'right', 'droite': 'left'}"/>
    <xsl:value-of select="'\linenummargin{' || $marges($marge-lignes) || '}\sidenotemargin{'
      || (if ($marge-folios = 'opposee') then $opposees($marge-lignes) else $marges($marge-folios)) || '}&#10;'"/>
    <xsl:text>\setlength{\stanzaindentbase}{1em}\setstanzaindents{3,2}\setcounter{stanzaindentsrepetition}{1}&#10;</xsl:text>
    <!-- Dans la même marge que les numéros de ligne, les folios sont au-delà. -->
    <xsl:if test="$marge-folios = $marge-lignes">\setlength{\ledlsnotesep}{9mm}\setlength{\ledrsnotesep}{9mm}&#10;</xsl:if>
    <xsl:text>\Xnotefontsize{\footnotesize}\notefontsizeX{\footnotesize}
\Xlemmadisablefontselection
\Xlinerangeseparator{\textendash}
\fnpos{critical-familiar}
</xsl:text>
    <xsl:if test="$numeros-gras">\Xnotenumfont{\normalfont\bfseries}&#10;</xsl:if>
    <xsl:if test="$numero-ligne-unique">\Xnumberonlyfirstinline\Xnumberonlyfirstintwolines&#10;</xsl:if>
    <xsl:if test="$numero-ligne-unique and $separateur-entrees != ''">
      <xsl:value-of select="'\Xsymlinenum{' || f:tex($separateur-entrees) || '}&#10;'"/>
    </xsl:if>
    <xsl:value-of select="'\Xlemmaseparator{' || (map {'crochet': '\rbracket', 'deux-points': ':', 'aucun': '\enspace'}($separateur-lemme), f:tex($separateur-lemme))[1] || '}&#10;'"/>
    <xsl:value-of select="'\renewcommand{\thefootnoteA}{' || (if ($appels-notes = 'lettres') then '\alphalph{\value{footnoteA}}' else '\arabic{footnoteA}') || '}&#10;'"/>
    <xsl:if test="$notes-par-page">\MakePerPage{footnoteA}&#10;</xsl:if>
    <xsl:text>\setlength{\emergencystretch}{3em}</xsl:text>
  </xsl:template>

  <!-- Les étages de notes, dans l'ordre de la page : A l'apparat, C les
       références bibliques, B les autres sources. Dans \AtBeginDocument : pour des notes à la suite,
       reledmac déduit leur hauteur de la largeur du texte, fixée seulement là.
       Il ne compte ni leur dernière ligne, incomplète, ni le jambage du texte :
       on réserve une ligne par étage, que le filet rend, sans quoi les pages
       débordent dans la marge du bas. \Xarrangement rétablit le filet : avant. -->
  <xsl:template name="f:etages">
    <xsl:variable name="disposition" select="map {'suite': 'paragraph', 'lignes': 'normal', 'deux-colonnes': 'twocol', 'trois-colonnes': 'threecol'}($disposition-apparat)"/>
    <xsl:value-of select="'\Xarrangement[A]{' || $disposition || '}\Xarrangement[C]{paragraph}\Xarrangement[B]{paragraph}\arrangementX[A]{paragraph}&#10;'"/>
    <xsl:text>\newlength{\lignedenote}{\footnotesize\global\lignedenote=\baselineskip}&#10;</xsl:text>
    <xsl:for-each select="
        map {'espace': '\Xbeforenotes[A]', 'filet': 'Afootnoterule', 'pt': $espace-avant-apparat, 'suite': $disposition = 'paragraph'},
        map {'espace': '\Xbeforenotes[C]', 'filet': 'Cfootnoterule', 'pt': $espace-avant-sources, 'suite': true()},
        map {'espace': '\Xbeforenotes[B]', 'filet': 'Bfootnoterule', 'pt': $espace-avant-sources, 'suite': true()},
        map {'espace': '\beforenotesX[A]', 'filet': 'footnoteruleA', 'pt': $espace-avant-sources, 'suite': true()}">
      <xsl:value-of select="if (?suite)
        then ?espace || '{\dimexpr' || ?pt || 'pt+\lignedenote\relax}\let\varians' || ?filet || '\' || ?filet
          || '\renewcommand{\' || ?filet || '}{\kern-\lignedenote\varians' || ?filet || '}&#10;'
        else ?espace || '{' || ?pt || 'pt plus 2pt}&#10;'"/>
    </xsl:for-each>
  </xsl:template>

  <!-- La police : par son nom, sinon par les fichiers de TeX Live, sinon
       celle de LaTeX, avec un avertissement : la composition n'échoue pas. -->
  <xsl:template name="f:police">
    <xsl:variable name="fichiers" select="map {
      'Libertinus Serif': ('LibertinusSerif', '-Regular', '-Bold', '-Italic', '-BoldItalic'),
      'EB Garamond': ('EBGaramond', '-Regular', '-Bold', '-Italic', '-BoldItalic'),
      'TeX Gyre Pagella': ('texgyrepagella', '-regular', '-bold', '-italic', '-bolditalic'),
      'TeX Gyre Termes': ('texgyretermes', '-regular', '-bold', '-italic', '-bolditalic')}($police)"/>
    <xsl:variable name="nom" select="replace($police, '[\\{}#%$&amp;~^_,\[\]]', '')"/>
    <xsl:if test="normalize-space($nom) != ''">
      <!-- \latinfont : sans lui, polyglossia demande à la police ses formes
           latines, et certaines y remplacent « ut » par « vt ». -->
      <xsl:variable name="defaut" select="'\newfontfamily\latinfont{Latin Modern Roman}[RawFeature=-locl]'"/>
      <xsl:variable name="par-nom" select="'\setmainfont{' || $nom || '}[RawFeature=-locl]\newfontfamily\latinfont{' || $nom || '}[RawFeature=-locl]'"/>
      <xsl:variable name="absente" select="'\typeout{Varians: police introuvable: ' || $nom || '}'"/>
      <xsl:choose>
        <xsl:when test="exists($fichiers)">
          <xsl:variable name="options" select="'[Extension=.otf,UprightFont=*' || $fichiers[2] || ',BoldFont=*' || $fichiers[3] || ',ItalicFont=*'
            || $fichiers[4] || ',BoldItalicFont=*' || $fichiers[5] || ',RawFeature=-locl]'"/>
          <xsl:value-of select="'\IfFontExistsTF{' || $fichiers[1] || $fichiers[2] || '.otf}{\setmainfont{' || $fichiers[1] || '}' || $options
            || '\newfontfamily\latinfont{' || $fichiers[1] || '}' || $options || '}{%&#10;\IfFontExistsTF{' || $nom || '}{' || $par-nom || '}{' || $absente || '}}&#10;'"/>
        </xsl:when>
        <xsl:otherwise><xsl:value-of select="'\IfFontExistsTF{' || $nom || '}{' || $par-nom || '}{' || $absente || '}&#10;'"/></xsl:otherwise>
      </xsl:choose>
    </xsl:if>
  </xsl:template>

  <!-- La place d'un en-tête sur une page paire (E) ou impaire (O) : L, C ou R ;
       sans recto verso, toutes les pages sont impaires. -->
  <xsl:function name="f:cote" as="xs:string">
    <xsl:param name="position" as="xs:string"/>
    <xsl:param name="page" as="xs:string"/>
    <xsl:sequence select="map {'gauche': 'L', 'droite': 'R', 'centre': 'C', 'exterieur': if ($page = 'E') then 'L' else 'R',
      'interieur': if ($page = 'E') then 'R' else 'L'}($position)"/>
  </xsl:function>
  <xsl:template name="f:entetes">
    <xsl:text>\usepackage{fancyhdr}\pagestyle{fancy}\fancyhf{}\renewcommand{\headrulewidth}{0pt}&#10;</xsl:text>
    <!-- \thepage reste en chiffres arabes, que lit reledmac : seul
         l'affichage change (en-têtes, table, index, où un renvoi est « page-ligne »). -->
    <xsl:variable name="chiffres" select="map {'romain': 'int_to_roman:n', 'romain-capitales': 'int_to_Roman:n', 'lettres': 'int_to_alph:n',
      'lettres-capitales': 'int_to_Alph:n'}($style-pagination)"/>
    <xsl:value-of select="if (empty($chiffres)) then '\newcommand{\numeropage}[1]{#1}&#10;' else
      '\ExplSyntaxOn\tl_new:N\l__varians_page_tl\NewDocumentCommand{\numeropage}{m}{\tl_set:Nx\l__varians_page_tl{#1}'
      || '\regex_replace_all:nnN{(\A|--)(\d+)}{\1\c{' || $chiffres || '}\cB\{\2\cE\}}\l__varians_page_tl\tl_use:N\l__varians_page_tl}\ExplSyntaxOff&#10;'"/>
    <xsl:for-each select="if ($recto-verso) then ('E', 'O') else 'O'">
      <xsl:variable name="page" select="."/>
      <xsl:variable name="ici" select="if ($recto-verso) then $page else ''"/>
      <xsl:variable name="numero" select="f:cote($position-pagination, $page)"/>
      <xsl:if test="$place-pagination != 'aucune'">
        <xsl:value-of select="'\fancy' || (if ($place-pagination = 'haut') then 'head' else 'foot') || '[' || $numero || $ici || ']{'
          || $f:tailles($taille-pagination) || ' \numeropage{\thepage}}&#10;'"/>
      </xsl:if>
      <!-- Sans recto verso, le titre courant est celui des pages de gauche. -->
      <xsl:variable name="gauche" select="$page = 'E' or not($recto-verso)"/>
      <xsl:variable name="contenu" select="if ($gauche) then $contenu-courant-gauche else $contenu-courant-droite"/>
      <xsl:variable name="titre" select="if ($contenu = 'edition') then f:tex($f:titre) else if ($contenu = 'division') then '\rightmark'
        else if ($contenu = 'texte') then f:tex(if ($gauche) then $titre-courant-gauche else $titre-courant-droite) else ''"/>
      <!-- La place du numéro de page est prise : au centre, sinon à l'intérieur. -->
      <xsl:variable name="voulu" select="f:cote($position-titres-courants, $page)"/>
      <xsl:variable name="cote" select="if ($place-pagination != 'haut' or $voulu != $numero) then $voulu
        else if ($voulu != 'C') then 'C' else f:cote('interieur', $page)"/>
      <xsl:if test="$titre != ''">
        <xsl:value-of select="'\fancyhead[' || $cote || $ici || ']{' || $f:tailles($taille-titres-courants) || ' ' || f:style-courant($titre) || '}&#10;'"/>
      </xsl:if>
    </xsl:for-each>
    <xsl:text>\newcommand{\titrecourant}[1]{\markright{#1}}&#10;% Les pages d'index ont les mêmes en-têtes que les autres.
\makeatletter\let\ps@plain\ps@fancy\makeatother
</xsl:text>
  </xsl:template>

</xsl:stylesheet>
