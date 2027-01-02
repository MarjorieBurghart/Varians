<?xml version="1.0" encoding="UTF-8"?>
<!--
  De la TEI courante à TEI4Print (voir resources/schemas/tei4print). Scénario
  Saxon, XSLT 3.0. Paramètre temoin-de-base : comme pour l'édition imprimée.

  Trois règles :
  - ce que les feuilles impriment déjà bien s'imprime de même après la
    conversion (tests/test_vers_tei4print_saxon.py) ;
  - ce qui perd ou change quelque chose est dit, par un message qui donne le
    nombre de cas et des exemples ;
  - rien n'est inventé : ce que la feuille ne sait pas régler reste tel quel, et
    le schéma de TEI4Print le montre.

  Passes : 1. « net » : texte sans sauts de ligne, mots ressoudés ; 2. « t4p » :
  les éléments, un à un ; les divisions sont remises en ordre par t:blocs ;
  3. « fin » : les repères t:dit (messages) et t:fiche (fiches à créer) sortent
  du texte, l'en-tête est refait d'après ce que le texte demande.

  Cette feuille importe edition-latex.xsl pour ses règles de lecture : leçon
  retenue, sigles, références bibliques, styles, auteur et titre d'une source.
-->
<xsl:stylesheet version="3.0"
  xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
  xmlns:xs="http://www.w3.org/2001/XMLSchema"
  xmlns:tei="http://www.tei-c.org/ns/1.0"
  xmlns:f="urn:varians:apparat"
  xmlns:t="urn:varians:tei4print"
  xmlns="http://www.tei-c.org/ns/1.0"
  xpath-default-namespace="http://www.tei-c.org/ns/1.0"
  exclude-result-prefixes="#all">

  <xsl:import href="edition-latex.xsl"/>
  <xsl:output method="xml" encoding="UTF-8" indent="no"/>
  <xsl:mode name="net" on-no-match="shallow-copy"/>
  <xsl:mode name="t4p" on-no-match="shallow-skip"/>
  <xsl:mode name="nu" on-no-match="shallow-copy"/>
  <xsl:mode name="fin" on-no-match="shallow-copy"/>
  <xsl:mode name="lignes" on-no-match="shallow-copy"/>

  <xsl:template match="/">
    <xsl:variable name="net"><xsl:apply-templates select="/" mode="net"/></xsl:variable>
    <xsl:variable name="textes" select="$net/TEI/text | $net/teiCorpus//TEI/text"/>
    <xsl:variable name="brut" as="element(text)">
      <text>
        <xsl:copy-of select="$textes[1]/@xml:lang"/>
        <xsl:if test="$textes/front"><front><xsl:sequence select="t:division($textes/front/node())"/></front></xsl:if>
        <body>
          <xsl:choose>
            <xsl:when test="count($textes) gt 1"><xsl:for-each select="$textes/body"><div><xsl:sequence select="t:division(node())"/></div></xsl:for-each></xsl:when>
            <xsl:otherwise><xsl:sequence select="t:division($textes/body/node())"/></xsl:otherwise>
          </xsl:choose>
          <xsl:for-each select="$textes/group"><xsl:sequence select="t:dit('&lt;group> : ses textes ne sont pas convertis', .)"/></xsl:for-each>
        </body>
        <!-- Les index sont à la fin du livre, où que soit leur <divGen>. -->
        <xsl:variable name="annexes" as="node()*">
          <xsl:sequence select="t:division($textes/back/node())"/>
          <xsl:apply-templates select="$textes//divGen" mode="t4p"><xsl:with-param name="a-la-fin" select="true()"/></xsl:apply-templates>
        </xsl:variable>
        <xsl:variable name="types" select="$textes//cit/tokenize(lower-case(@type))"/>
        <xsl:if test="exists($annexes) or $types = ('interp', 'exemplum')">
          <back>
            <xsl:sequence select="$annexes"/>
            <xsl:if test="$types = 'interp'"><divGen type="interpretationes"><head><xsl:value-of select="$titre-index-interpretations"/></head></divGen></xsl:if>
            <xsl:if test="$types = 'exemplum'"><divGen type="exempla"><head><xsl:value-of select="$titre-index-exempla"/></head></divGen></xsl:if>
          </back>
        </xsl:if>
      </text>
    </xsl:variable>
    <xsl:variable name="messages" as="xs:string*">
      <xsl:if test="$net//listApp">Apparat séparé du texte (&lt;listApp&gt;) : non converti, à replacer dans le texte</xsl:if>
      <xsl:for-each-group select="$brut//t:dit" group-by="@quoi">
        <xsl:variable name="ou" select="distinct-values(current-group()/@ou[. != ''])"/>
        <xsl:sequence select="current-grouping-key() || ' : ' || count(current-group()) || (if (empty($ou)) then '' else ' ('
          || string-join($ou[position() le 3] ! ('« ' || . || ' »'), ', ') || (if (count($ou) gt 3) then '…' else '') || ')')"/>
      </xsl:for-each-group>
    </xsl:variable>
    <xsl:for-each select="$messages"><xsl:message select="'TEI4Print : ' || replace(., '[&lt;&gt;]', '')"/></xsl:for-each>
    <xsl:variable name="texte"><xsl:apply-templates select="$brut" mode="fin"/></xsl:variable>
    <xsl:text>&#10;</xsl:text>
    <xsl:if test="exists($messages)">
      <xsl:comment select="'&#10; À vérifier après la conversion en TEI4Print :&#10;' || replace(string-join($messages ! ('   ' || . || '&#10;')), '--', '- -')"/>
      <xsl:text>&#10;</xsl:text>
    </xsl:if>
    <xsl:variable name="tei">
    <TEI>
      <xsl:copy-of select="/*/@xml:lang"/>
      <xsl:call-template name="t:en-tete">
        <xsl:with-param name="texte" select="$texte"/><xsl:with-param name="creees" select="$brut//t:fiche"/>
      </xsl:call-template>
      <xsl:copy-of select="$texte"/>
    </TEI>
    </xsl:variable>
    <xsl:apply-templates select="$tei" mode="lignes"/>
  </xsl:template>

  <!-- Un repère : ce qui est perdu ou à vérifier, et où. -->
  <xsl:function name="t:dit" as="element(t:dit)">
    <xsl:param name="quoi" as="xs:string"/>
    <xsl:param name="ou" as="node()?"/>
    <xsl:variable name="texte" select="normalize-space(string($ou))"/>
    <t:dit quoi="{$quoi}" ou="{if (string-length($texte) gt 40) then substring($texte, 1, 38) || '…' else $texte}"/>
  </xsl:function>

  <!-- ===== Passe 1 ===== -->
  <!-- Comme f:texte-net, mais les lignes du fichier restent : on le relira, et
       les messages du schéma donnent un numéro de ligne. -->
  <xsl:template match="text//text()" mode="net">
    <xsl:variable name="net" select="f:texte-net(.)"/>
    <xsl:variable name="s" select="replace(replace(string(.), '[ \t]*\r?\n\s*', '&#10;'), '[ \t]+', ' ')"/>
    <xsl:variable name="debut" select="if (matches($net, '^\s')) then $s else replace($s, '^\s+', '')"/>
    <xsl:value-of select="if (matches($net, '\s$')) then $debut else replace($debut, '\s+$', '')"/>
  </xsl:template>
  <xsl:template match="text//lb" mode="net"><xsl:if test="f:lb-espace(.)"><xsl:text> </xsl:text></xsl:if></xsl:template>
  <xsl:template match="text//comment() | text//processing-instruction()" mode="net"/>

  <!-- ===== Passe 2 : divisions et blocs ===== -->
  <xsl:function name="t:bloc" as="xs:boolean">
    <xsl:param name="n" as="node()"/>
    <xsl:sequence select="$n instance of element() and (exists($n/(self::p | self::lg | self::list | self::pb | self::index | self::head | self::div | self::divGen | self::t:dit | self::t:fiche))
      or exists($n/self::app[lem/(p | l)] | $n/self::app[lem[not(node())]]))"/>
  </xsl:function>
  <!-- Le contenu d'une division, converti : titres, blocs, puis divisions. Ce
       qui n'est pas dans un bloc est mis dans un <p>, des vers seuls dans un
       <lg> ; un bloc après une division, dans une division. -->
  <xsl:function name="t:division" as="node()*">
    <xsl:param name="enfants" as="node()*"/>
    <xsl:variable name="convertis"><xsl:apply-templates select="$enfants" mode="t4p"/></xsl:variable>
    <xsl:variable name="blocs">
      <xsl:for-each-group select="$convertis/node()[not(self::text()[not(normalize-space())][empty(preceding-sibling::node()) or preceding-sibling::node()[1][self::l or t:bloc(.)] or following-sibling::node()[1][self::l or t:bloc(.)]])]"
        group-adjacent="if (self::l) then 'vers' else if (t:bloc(.)) then 'bloc' else 'ligne'">
        <xsl:choose>
          <xsl:when test="current-grouping-key() = 'bloc'"><xsl:sequence select="current-group()"/></xsl:when>
          <xsl:when test="current-grouping-key() = 'vers'"><lg><xsl:sequence select="current-group()"/></lg></xsl:when>
          <xsl:when test="normalize-space(string-join(current-group())) or exists(current-group()[self::*])"><p><xsl:sequence select="current-group()"/></p></xsl:when>
        </xsl:choose>
      </xsl:for-each-group>
    </xsl:variable>
    <xsl:for-each-group select="$blocs/*"
      group-starting-with="div[preceding-sibling::*[1][not(self::div)]] | *[not(self::div)][preceding-sibling::*[1][self::div]] | head[preceding-sibling::*[not(self::head or self::pb or self::index or self::t:dit)]]">
      <xsl:choose>
        <xsl:when test="position() = 1 or current-group()[self::div]"><xsl:sequence select="current-group()"/></xsl:when>
        <xsl:when test="every $b in current-group() satisfies $b/self::t:*"><xsl:sequence select="current-group()"/></xsl:when>
        <xsl:otherwise><div><xsl:sequence select="current-group()"/></div></xsl:otherwise>
      </xsl:choose>
    </xsl:for-each-group>
  </xsl:function>

  <xsl:template match="text()" mode="t4p"><xsl:sequence select="."/></xsl:template>
  <!-- Un élément que TEI4Print n'a pas : son texte reste. -->
  <xsl:template match="*" mode="t4p">
    <xsl:sequence select="t:dit('&lt;' || name() || '> retiré, son texte est gardé', .)"/>
    <xsl:apply-templates mode="t4p"/>
  </xsl:template>
  <!-- Ceux qui ne changent rien à l'impression : sans message. -->
  <xsl:template match="w | pc | c | seg | num | date | measure | abbr | expan | ex | orig | reg | corr | orgName | rs | mentioned | soCalled | distinct | gloss | time | q | said | wit" mode="t4p">
    <xsl:apply-templates mode="t4p"/>
  </xsl:template>
  <xsl:template match="anchor | milestone | cb | gb | handShift | fw | figDesc | listApp" mode="t4p"/>
  <xsl:template match="fw | figure | graphic | formula" mode="t4p" priority="1">
    <xsl:sequence select="t:dit('&lt;' || name() || '> retiré', .)"/>
  </xsl:template>
  <xsl:template match="*[local-name() = 'include']" mode="t4p" priority="1">
    <xsl:sequence select="t:dit('Fichier inclus (xi:include) non lu : son texte manque', @href)"/>
  </xsl:template>
  <xsl:template match="space | caesura" mode="t4p"><xsl:text> </xsl:text></xsl:template>

  <xsl:template match="div | div1 | div2 | div3 | div4 | div5 | div6 | div7" mode="t4p">
    <xsl:variable name="contenu" select="t:division(node())"/>
    <xsl:choose>
      <xsl:when test="empty($contenu[not(self::t:*)])"><xsl:sequence select="$contenu"/></xsl:when>
      <xsl:otherwise><div>
        <xsl:copy-of select="@xml:id, @xml:lang, @type"/>
        <!-- Comme à l'impression : sans <head>, le @n est le titre. -->
        <xsl:if test="not(head) and normalize-space(@n) != ''"><head><xsl:value-of select="normalize-space(@n)"/></head></xsl:if>
        <xsl:sequence select="$contenu"/>
      </div></xsl:otherwise>
    </xsl:choose>
  </xsl:template>
  <xsl:template match="p | ab | opener | closer | trailer | byline | salute | signed | dateline" mode="t4p">
    <xsl:choose>
      <!-- Dans une puce, une note, une leçon ou une citation : sans paragraphe. -->
      <xsl:when test="ancestor::*[self::note or self::item or self::rdg or self::quote or self::p or self::head][1]">
        <xsl:if test="preceding-sibling::*[self::p or self::ab]"><xsl:text> </xsl:text></xsl:if>
        <xsl:apply-templates mode="t4p"/>
      </xsl:when>
      <xsl:otherwise><p><xsl:copy-of select="@xml:id, @xml:lang"/><xsl:apply-templates mode="t4p"/></p></xsl:otherwise>
    </xsl:choose>
  </xsl:template>
  <xsl:template match="epigraph | argument" mode="t4p"><xsl:apply-templates mode="t4p"/></xsl:template>
  <xsl:template match="head | item" mode="t4p">
    <xsl:element name="{name()}"><xsl:copy-of select="@xml:id, @xml:lang"/><xsl:apply-templates mode="t4p"/></xsl:element>
  </xsl:template>
  <xsl:template match="item/text()[not(normalize-space())][../p] | list/text() | lg/text()" mode="t4p"/>
  <xsl:template match="list" mode="t4p">
    <list>
      <xsl:copy-of select="@xml:id, @xml:lang"/>
      <xsl:if test="@type = ('ordered', 'numbered') or tokenize(@rend) = 'numbered'"><xsl:attribute name="type" select="'ordered'"/></xsl:if>
      <xsl:apply-templates mode="t4p"/>
    </list>
  </xsl:template>
  <xsl:template match="lg" mode="t4p">
    <xsl:choose>
      <xsl:when test="lg or ancestor::lem or ancestor::rdg"><xsl:apply-templates mode="t4p"/></xsl:when>
      <xsl:otherwise><lg><xsl:copy-of select="@xml:id, @xml:lang"/><xsl:apply-templates mode="t4p"/></lg></xsl:otherwise>
    </xsl:choose>
  </xsl:template>
  <xsl:template match="l" mode="t4p"><l><xsl:copy-of select="@xml:id, @xml:lang"/><xsl:apply-templates mode="t4p"/></l></xsl:template>

  <!-- Tableaux et théâtre : hors de la version 1, un paragraphe par rangée ou
       par réplique. -->
  <xsl:template match="table | sp" mode="t4p"><xsl:sequence select="t:dit('&lt;' || name() || '> : hors de la version 1, mis en paragraphes', .)"/><xsl:apply-templates mode="t4p"/></xsl:template>
  <xsl:template match="row" mode="t4p"><p><xsl:for-each select="cell"><xsl:if test="position() gt 1"><xsl:text> </xsl:text></xsl:if><xsl:apply-templates mode="t4p"/></xsl:for-each></p></xsl:template>
  <xsl:template match="speaker" mode="t4p"><p><hi rend="smallcaps"><xsl:apply-templates mode="t4p"/></hi></p></xsl:template>
  <xsl:template match="stage" mode="t4p"><hi rend="italic">(<xsl:apply-templates mode="t4p"/>)</hi></xsl:template>

  <!-- ===== Dans la ligne ===== -->
  <xsl:template match="hi | emph" mode="t4p">
    <xsl:variable name="styles" select="f:styles(.) ! map {'it': 'italic', 'gras': 'bold', 'soul': 'underline', 'sc': 'smallcaps', 'sup': 'sup', 'sub': 'sub'}(.)"/>
    <xsl:choose>
      <xsl:when test="exists($styles)"><hi rend="{$styles}"><xsl:apply-templates mode="t4p"/></hi></xsl:when>
      <xsl:otherwise>
        <xsl:sequence select="t:dit('&lt;hi> retiré, son style n’est pas imprimé' || (@rend ! (' (' || . || ')')), .)"/>
        <xsl:apply-templates mode="t4p"/>
      </xsl:otherwise>
    </xsl:choose>
  </xsl:template>
  <xsl:template match="foreign | title" mode="t4p">
    <xsl:element name="{name()}"><xsl:copy-of select="@xml:id, @xml:lang"/><xsl:apply-templates mode="t4p"/></xsl:element>
  </xsl:template>
  <xsl:template match="quote" mode="t4p">
    <quote><xsl:copy-of select="@xml:id, @xml:lang"/><xsl:apply-templates mode="t4p"/></quote>
  </xsl:template>
  <xsl:template match="supplied" mode="t4p"><supplied><xsl:apply-templates mode="t4p"/></supplied></xsl:template>
  <xsl:template match="term" mode="t4p">
    <xsl:if test="@target | @ref"><xsl:sequence select="t:dit('Renvoi d’un &lt;term> retiré, son texte est gardé', .)"/></xsl:if>
    <xsl:apply-templates mode="t4p"/>
  </xsl:template>
  <!-- Une référence ou un lien hors d'un <cit> : du texte. -->
  <xsl:template match="ref | bibl | biblStruct | ptr" mode="t4p">
    <xsl:if test="@target"><xsl:sequence select="t:dit('Lien retiré, son texte est gardé', .)"/></xsl:if>
    <xsl:apply-templates mode="t4p"/>
  </xsl:template>
  <xsl:template match="bibl//* | biblStruct//*" mode="t4p" priority="-0.1"><xsl:apply-templates mode="t4p"/></xsl:template>

  <xsl:template match="gap" mode="t4p">
    <xsl:variable name="unite" select="lower-case(normalize-space(@unit))"/>
    <xsl:variable name="nom" select="if (matches($unite, '^(word|mot)')) then 'mot' else if (matches($unite, '^(line|ligne)')) then 'ligne'
      else if (matches($unite, '^(char|letter|lettre|caract)')) then 'lettre' else if (matches($unite, '^(page|folio)')) then replace($unite, 's$', '') else $unite"/>
    <xsl:variable name="etendue" select="if (normalize-space(@extent)) then string(@extent)
      else if (normalize-space(@quantity)) then normalize-space(@quantity || ' ' || $nom || (if ($nom != '' and number(@quantity) gt 1) then 's' else '')) else ''"/>
    <gap><xsl:copy-of select="@reason"/><xsl:if test="$etendue != ''"><xsl:attribute name="extent" select="$etendue"/></xsl:if></gap>
  </xsl:template>

  <xsl:template match="pb" mode="t4p">
    <xsl:variable name="temoins" select="(f:temoins-du-folio(.)[. != ''], f:lecon-de(.) ! f:wit(.), $t:temoin)"/>
    <xsl:choose>
      <xsl:when test="normalize-space(@n) = '' or empty($temoins)"><xsl:sequence select="t:dit('&lt;pb> retiré : il n’a pas de numéro, ou pas de témoin', (@n, @facs)[1])"/></xsl:when>
      <xsl:otherwise>
        <xsl:variable name="pb" select="."/>
        <xsl:for-each select="if (f:temoins-du-folio(.) != '') then f:temoins-du-folio(.) else $temoins[1]">
          <pb edRef="#{.}" n="{normalize-space($pb/@n)}"><xsl:copy-of select="$pb/@break[. = 'no'], $pb/@xml:id[count($temoins) = 1]"/></pb>
        </xsl:for-each>
      </xsl:otherwise>
    </xsl:choose>
  </xsl:template>

  <!-- Le témoin dont le texte est imprimé. -->
  <xsl:variable name="t:temoin" as="xs:string?" select="if ($f:temoin != '') then $f:temoin else if (count($f:temoins) = 1) then $f:temoins else ()"/>

  <xsl:template match="note" mode="t4p">
    <xsl:choose>
      <xsl:when test="ancestor::note">
        <xsl:sequence select="t:dit('Note dans une note : mise dans son texte', .)"/>
        <xsl:text> (</xsl:text><xsl:apply-templates mode="t4p"/><xsl:text>)</xsl:text>
      </xsl:when>
      <xsl:otherwise><note><xsl:copy-of select="@xml:id, @xml:lang, @type[. = 'altLem'][current()/ancestor::app]"/><xsl:apply-templates mode="t4p"/></note></xsl:otherwise>
    </xsl:choose>
  </xsl:template>

  <!-- Noms. @key sans fiche : la fiche est créée. -->
  <xsl:template match="persName | placeName | geogName | settlement | region | country | name" mode="t4p">
    <xsl:variable name="genre" select="if (self::persName or @type = ('person', 'personne', 'pers')) then 'persName'
      else if (self::name[not(@type = ('place', 'lieu'))] or self::region or self::country) then '' else 'placeName'"/>
    <xsl:variable name="renvoi" select="tokenize(@ref)[contains(., '#')][1]"/>
    <xsl:variable name="cle" select="normalize-space(@key)"/>
    <xsl:choose>
      <xsl:when test="$genre = '' or ancestor::persName or ancestor::placeName"><xsl:apply-templates mode="t4p"/></xsl:when>
      <xsl:when test="$cle != ''">
        <xsl:variable name="id" select="t:identifiant($genre, $cle)"/>
        <t:fiche genre="{$genre}" id="{$id}" nom="{$cle}"/>
        <xsl:element name="{$genre}"><xsl:attribute name="ref" select="'#' || $id"/><xsl:apply-templates mode="t4p"/></xsl:element>
      </xsl:when>
      <xsl:otherwise><xsl:element name="{$genre}"><xsl:if test="$renvoi"><xsl:attribute name="ref" select="$renvoi"/></xsl:if><xsl:apply-templates mode="t4p"/></xsl:element></xsl:otherwise>
    </xsl:choose>
  </xsl:template>
  <xsl:template match="forename | surname | genName | roleName | nameLink | addName" mode="t4p"><xsl:apply-templates mode="t4p"/></xsl:template>
  <!-- « verg-aen » ; deux noms différents n'ont jamais le même identifiant. -->
  <xsl:function name="t:identifiant" as="xs:string">
    <xsl:param name="genre" as="xs:string"/>
    <xsl:param name="nom" as="xs:string"/>
    <xsl:variable name="net" select="replace(replace(lower-case(replace(normalize-unicode($nom, 'NFD'), '\p{M}', '')), '[^a-z0-9]+', '-'), '^-+|-+$', '')"/>
    <xsl:variable name="somme" select="fold-left(string-to-codepoints($nom), 7, function($a, $c) { ($a * 31 + $c) mod 9973 })"/>
    <xsl:sequence select="map {'persName': 'pers-', 'placeName': 'lieu-', 'bibl': 'src-'}($genre) || substring($net, 1, 30) || '-' || $somme"/>
  </xsl:function>

  <!-- ===== Citations ===== -->
  <xsl:template match="cit" mode="t4p">
    <xsl:variable name="types" select="tokenize(lower-case(@type))"/>
    <xsl:variable name="sources" select="(ref | bibl | biblStruct)[normalize-space() or descendant-or-self::bibl[@type and (@subtype or @n)]]"/>
    <xsl:variable name="liee" select="exists(f:chaine(.)[2])"/>
    <xsl:variable name="corps" as="node()*"><xsl:apply-templates select="f:corps-de-cit(.)[not(self::text()[not(normalize-space())])]" mode="t4p"/></xsl:variable>
    <!-- TEI4Print veut une citation dans un <quote>. -->
    <xsl:variable name="citation" as="node()*">
      <xsl:choose>
        <xsl:when test="empty($corps) or (count($corps[not(self::t:*)]) = 1 and $corps[self::quote])"><xsl:sequence select="$corps"/></xsl:when>
        <xsl:otherwise><xsl:sequence select="$corps[self::t:*]"/><quote><xsl:sequence select="$corps[not(self::t:*)]"/></quote></xsl:otherwise>
      </xsl:choose>
    </xsl:variable>
    <xsl:variable name="biblique" select="not($types = ('interp', 'exemplum')) and (f:chaine(.) ! f:citation-biblique(.)) = true()"/>
    <xsl:sequence select="$citation[self::t:*]"/>
    <xsl:choose>
      <xsl:when test="empty($sources) and not($liee)">
        <xsl:sequence select="t:dit('&lt;cit> sans référence : la citation est gardée', .)"/>
        <xsl:sequence select="$citation[not(self::t:*)]"/>
      </xsl:when>
      <xsl:otherwise>
        <xsl:variable name="reference" as="element()*">
          <xsl:choose>
            <xsl:when test="empty($sources)"/>
            <xsl:when test="$biblique"><xsl:sequence select="t:ref(.)"/></xsl:when>
            <xsl:otherwise><xsl:sequence select="t:bibl($sources)"/></xsl:otherwise>
          </xsl:choose>
        </xsl:variable>
        <xsl:sequence select="$reference[self::t:*]"/>
        <cit>
          <xsl:if test="$biblique"><xsl:attribute name="type" select="'biblia'"/></xsl:if>
          <xsl:if test="$liee"><xsl:copy-of select="@xml:id, @next, @prev"/></xsl:if>
          <xsl:sequence select="$citation[not(self::t:*)], $reference[not(self::t:*)]"/>
        </cit>
      </xsl:otherwise>
    </xsl:choose>
    <xsl:if test="$types = 'interp' and contains(@n, '=')">
      <index indexName="interpretationes"><term><xsl:value-of select="normalize-space(substring-before(@n, '='))"/></term><index><term><xsl:value-of select="normalize-space(substring-after(@n, '='))"/></term></index></index>
    </xsl:if>
    <xsl:if test="$types = 'exemplum'">
      <xsl:for-each select="bibl/@n[normalize-space()]">
        <index indexName="exempla"><term sortKey="{f:cle-numerique(.)}">Ex. <xsl:value-of select="normalize-space(.)"/></term></index>
      </xsl:for-each>
    </xsl:if>
  </xsl:template>

  <!-- <ref cRef="Mt 22:21">, d'après les attributs ou le texte. -->
  <xsl:function name="t:ref" as="element()*">
    <xsl:param name="cit" as="element(cit)"/>
    <xsl:variable name="references" select="f:references($cit)"/>
    <xsl:variable name="codes" as="xs:string*" select="for $r in $references return
      if ($r?versets = '') then $r?livre || (if ($r?chapitre = 0) then '' else ' ' || $r?chapitres)
      else tokenize($r?versets, '\s*,\s*') ! ($r?livre || ' ' || $r?chapitres || ':' || .)"/>
    <xsl:variable name="sources" select="$cit/(ref | bibl | biblStruct)"/>
    <xsl:variable name="texte" as="node()*">
      <xsl:for-each select="$sources[normalize-space()]">
        <xsl:if test="position() gt 1"><xsl:text>; </xsl:text></xsl:if>
        <xsl:sequence select="t:en-ligne(.)"/>
      </xsl:for-each>
    </xsl:variable>
    <xsl:if test="count(distinct-values($codes)) gt 1"><xsl:sequence select="t:dit('Plusieurs passages dans une référence biblique : à séparer', $sources[1])"/></xsl:if>
    <xsl:if test="empty($references)"><xsl:sequence select="t:dit('Référence biblique illisible : à donner dans @cRef', $sources[1])"/></xsl:if>
    <xsl:if test="exists($references) and empty($texte)"><xsl:sequence select="t:dit('Référence biblique sans texte : dans l’index seulement', $cit)"/></xsl:if>
    <ref>
      <xsl:if test="exists($codes)"><xsl:attribute name="cRef" select="distinct-values($codes)" separator="; "/></xsl:if>
      <xsl:sequence select="t:ebarber($texte)"/>
    </ref>
  </xsl:function>
  <!-- Du texte et des <hi>. -->
  <xsl:function name="t:en-ligne" as="node()*">
    <xsl:param name="e" as="element()"/>
    <xsl:for-each select="$e/node()">
      <xsl:choose>
        <xsl:when test="self::text()"><xsl:sequence select="."/></xsl:when>
        <xsl:when test="self::hi or self::emph or self::title or self::foreign">
          <xsl:variable name="styles" select="f:styles(.) ! map {'it': 'italic', 'gras': 'bold', 'soul': 'underline', 'sc': 'smallcaps', 'sup': 'sup', 'sub': 'sub'}(.)"/>
          <xsl:choose><xsl:when test="exists($styles)"><hi rend="{$styles}"><xsl:value-of select="."/></hi></xsl:when><xsl:otherwise><xsl:value-of select="."/></xsl:otherwise></xsl:choose>
        </xsl:when>
        <xsl:when test="self::index or self::note or self::pb"/>
        <xsl:when test="self::*"><xsl:sequence select="t:en-ligne(.)"/></xsl:when>
      </xsl:choose>
    </xsl:for-each>
  </xsl:function>
  <!-- Sans les espaces du début et de la fin. -->
  <xsl:function name="t:ebarber" as="node()*">
    <xsl:param name="noeuds" as="node()*"/>
    <xsl:for-each select="$noeuds">
      <xsl:choose>
        <xsl:when test="self::text()">
          <xsl:variable name="debut" select="if (position() = 1) then replace(., '^\s+', '') else string(.)"/>
          <xsl:value-of select="if (position() = last()) then replace($debut, '\s+$', '') else $debut"/>
        </xsl:when>
        <xsl:otherwise><xsl:sequence select="."/></xsl:otherwise>
      </xsl:choose>
    </xsl:for-each>
  </xsl:function>

  <!-- <bibl corresp="#…"> : la fiche que la source désigne, sinon une fiche
       créée d'après son auteur et son titre. -->
  <xsl:function name="t:bibl" as="element()*">
    <xsl:param name="sources" as="element()+"/>
    <xsl:variable name="fiche" select="($sources/descendant-or-self::*/(@corresp | @sameAs | @target | @ref)[starts-with(., '#')] ! f:fiche-de-source(.))[1]"/>
    <xsl:variable name="auteur" select="normalize-space(string(($sources//author)[1]))"/>
    <xsl:variable name="titre" select="normalize-space(string(($sources//title)[1]))"/>
    <!-- Sans balises : « Verg., Aen. 1, 1 », lu comme pour l'index des sources. -->
    <xsl:variable name="niveaux" select="if ($auteur || $titre != '') then ()
      else tokenize(string((f:sources-indexees($sources[1])/@tex)[1]), '!') ! replace(., '^.*?@(\\\w+\{)?|\}$', '')"/>
    <xsl:variable name="a" select="if ($auteur || $titre != '') then $auteur else string($niveaux[1])"/>
    <xsl:variable name="i" select="if ($auteur || $titre != '') then $titre else if (count($niveaux) gt 1 and not(matches($niveaux[2], '\d'))) then $niveaux[2] else ''"/>
    <xsl:variable name="id" select="if ($fiche) then string($fiche/@xml:id) else t:identifiant('bibl', $a || ' ' || $i)"/>
    <xsl:if test="empty($fiche)">
      <t:fiche genre="bibl" id="{$id}" auteur="{$a}" titre="{$i}"/>
      <xsl:if test="$auteur || $titre = ''"><xsl:sequence select="t:dit('Fiche de source créée d’après le texte : à relire dans l’en-tête', $sources[1])"/></xsl:if>
    </xsl:if>
    <bibl corresp="#{$id}">
      <xsl:variable name="contenu" as="node()*">
        <xsl:for-each select="$sources[normalize-space()]">
          <xsl:if test="position() gt 1"><xsl:text>; </xsl:text></xsl:if>
          <xsl:apply-templates select="node()" mode="source"/>
        </xsl:for-each>
      </xsl:variable>
      <xsl:variable name="joint"><xsl:sequence select="$contenu"/></xsl:variable>
      <xsl:variable name="net" select="t:ebarber($joint/node())"/>
      <xsl:choose>
        <!-- Le passage est balisé. -->
        <xsl:when test="$net[self::citedRange]"><xsl:sequence select="$net"/></xsl:when>
        <xsl:otherwise>
          <xsl:sequence select="$net[position() lt last()]"/>
          <xsl:for-each select="$net[last()]">
            <xsl:choose>
              <xsl:when test="self::text()">
                <xsl:analyze-string select="." regex="^(.*?[,.\s]\s*|\s*)(((pp?|col|ep|epist|ff?|fol|n|no|l|lib|c|cap|v|serm|hom|§)\.?\s*)?([IVXLC]+|\d+)([\s,.:;–\-]+([a-z]{{1,4}}\.\s*)?([IVXLC]+|\d+)[a-zA-Z]?)*[a-zA-Z]?)(\.?)$">
                  <xsl:matching-substring><xsl:value-of select="regex-group(1)"/><citedRange><xsl:value-of select="regex-group(2)"/></citedRange><xsl:value-of select="regex-group(9)"/></xsl:matching-substring>
                  <xsl:non-matching-substring><xsl:value-of select="."/></xsl:non-matching-substring>
                </xsl:analyze-string>
              </xsl:when>
              <xsl:otherwise><xsl:sequence select="."/></xsl:otherwise>
            </xsl:choose>
          </xsl:for-each>
        </xsl:otherwise>
      </xsl:choose>
    </bibl>
  </xsl:function>
  <xsl:mode name="source" on-no-match="shallow-skip"/>
  <xsl:template match="text()" mode="source"><xsl:sequence select="."/></xsl:template>
  <xsl:template match="title" mode="source"><title><xsl:sequence select="t:en-ligne(.)"/></title></xsl:template>
  <xsl:template match="author | editor | date | publisher | pubPlace" mode="source"><xsl:element name="{name()}"><xsl:sequence select="t:en-ligne(.)"/></xsl:element></xsl:template>
  <xsl:template match="biblScope | citedRange" mode="source"><citedRange><xsl:sequence select="t:en-ligne(.)"/></citedRange></xsl:template>
  <xsl:template match="hi | emph | foreign" mode="source"><xsl:variable name="e"><hi><xsl:sequence select="."/></hi></xsl:variable><xsl:sequence select="t:en-ligne($e/hi)"/></xsl:template>
  <xsl:template match="index | note" mode="source"/>

  <!-- ===== Index libres ===== -->
  <xsl:template match="index" mode="t4p">
    <xsl:variable name="index" select="."/>
    <xsl:choose>
      <xsl:when test="not(term)"/>
      <xsl:when test="f:entree-perdue(.)"><xsl:sequence select="t:dit('Entrée d’index dans une note ou une variante : retirée', .)"/></xsl:when>
      <xsl:otherwise>
        <xsl:for-each select="term">
          <xsl:variable name="terme" select="."/>
          <xsl:for-each select="if ($index/index) then 1 to count($index/index) else 1">
            <index>
              <xsl:if test="not($index/parent::index)"><xsl:attribute name="indexName" select="f:nom-index($index)"/></xsl:if>
              <term><xsl:copy-of select="$terme/@sortKey"/><xsl:sequence select="t:en-ligne($terme)"/></term>
              <xsl:apply-templates select="$index/index[current()]" mode="t4p"/>
            </index>
          </xsl:for-each>
        </xsl:for-each>
      </xsl:otherwise>
    </xsl:choose>
  </xsl:template>
  <xsl:template match="divGen" mode="t4p">
    <xsl:param name="a-la-fin" as="xs:boolean" select="false()"/>
    <xsl:choose>
      <xsl:when test="not($a-la-fin)"/>
      <xsl:when test="root(.)//index[term]/f:nom-index(.) = @type">
        <divGen type="{@type}"><head><xsl:choose>
          <xsl:when test="head"><xsl:sequence select="t:ebarber(t:en-ligne(head[1]))"/></xsl:when>
          <xsl:otherwise><xsl:value-of select="(@n[normalize-space()], 'Index')[1]"/></xsl:otherwise>
        </xsl:choose></head></divGen>
      </xsl:when>
      <xsl:otherwise><xsl:sequence select="t:dit('&lt;divGen> retiré : aucun &lt;index> ne le remplit', @type)"/></xsl:otherwise>
    </xsl:choose>
  </xsl:template>

  <!-- ===== Interventions de l'éditeur et du copiste ===== -->
  <xsl:template match="choice" mode="t4p">
    <xsl:variable name="bloque" select="exists(ancestor::note | ancestor::choice | ancestor::surplus | ancestor::bibl | ancestor::ref)"/>
    <xsl:choose>
      <xsl:when test="sic and corr and not($bloque)">
        <xsl:choose>
          <xsl:when test="not(normalize-space(corr[1])) and empty(f:lecon-de(.))"><surplus><xsl:apply-templates select="sic[1]/node()" mode="t4p"/></surplus></xsl:when>
          <xsl:when test="not(normalize-space(sic[1])) and empty(f:lecon-de(.))"><supplied><xsl:apply-templates select="corr[1]/node()" mode="t4p"/></supplied></xsl:when>
          <!-- Dans un lemme sans témoin : rien à dire de la faute. -->
          <xsl:when test="f:lecon-de(.)/self::lem[not(@wit)]">
            <xsl:sequence select="t:dit('&lt;sic> dans un lemme sans témoin : seule la forme corrigée est gardée', .)"/><xsl:apply-templates select="corr[1]/node()" mode="t4p"/>
          </xsl:when>
          <xsl:otherwise><choice><sic><xsl:apply-templates select="sic[1]/node()" mode="t4p"/></sic><corr><xsl:apply-templates select="corr[1]/node()" mode="t4p"/></corr></choice></xsl:otherwise>
        </xsl:choose>
      </xsl:when>
      <xsl:otherwise><xsl:apply-templates select="f:forme(.)/node()" mode="t4p"/></xsl:otherwise>
    </xsl:choose>
  </xsl:template>
  <!-- « ress sic A » ; dans le texte, le mot seul. -->
  <xsl:template match="sic" mode="t4p">
    <xsl:choose>
      <xsl:when test="t:marque(.) and not(ancestor::sic) and normalize-space()"><sic><xsl:apply-templates mode="t4p"/></sic></xsl:when>
      <xsl:otherwise><xsl:sequence select="t:dit('&lt;sic> hors d’une leçon, ou dans un lemme sans témoin : son texte est gardé', .)"/><xsl:apply-templates mode="t4p"/></xsl:otherwise>
    </xsl:choose>
  </xsl:template>
  <xsl:template match="surplus" mode="t4p">
    <xsl:variable name="lecon" select="f:lecon-de(.)"/>
    <xsl:choose>
      <xsl:when test="empty($lecon) and not(ancestor::note | ancestor::surplus | ancestor::bibl | ancestor::ref)"><surplus><xsl:apply-templates mode="t4p"/></surplus></xsl:when>
      <!-- Dans le lemme, il quitte le texte : voir t:app. -->
      <xsl:when test="$lecon/self::lem and not(ancestor::note)"/>
      <xsl:otherwise><xsl:apply-templates mode="t4p"/></xsl:otherwise>
    </xsl:choose>
  </xsl:template>

  <!-- Une marque du copiste peut-elle rester ? Dans une leçon dont le témoin est
       connu, hors d'une note. -->
  <xsl:function name="t:marque" as="xs:boolean">
    <xsl:param name="e" as="element()"/>
    <xsl:variable name="lecon" select="f:lecon-de($e)"/>
    <xsl:sequence select="exists($lecon/(@wit | self::rdg)) and empty($e/(ancestor::note | ancestor::bibl | ancestor::ref | ancestor::choice | ancestor::surplus))"/>
  </xsl:function>
  <xsl:template match="unclear" mode="t4p">
    <xsl:choose>
      <xsl:when test="t:marque(.) and not(ancestor::unclear)"><unclear><xsl:apply-templates mode="t4p"/></unclear></xsl:when>
      <xsl:otherwise><xsl:sequence select="t:dit('&lt;unclear> hors d’une leçon : son texte est gardé', .)"/><xsl:apply-templates mode="t4p"/></xsl:otherwise>
    </xsl:choose>
  </xsl:template>
  <xsl:template match="add" mode="t4p">
    <xsl:choose>
      <xsl:when test="t:marque(.) and not(ancestor::add | ancestor::subst | ancestor::unclear) and not(t:lettres-avant(.) != '' or t:lettres-apres(.) != '') and normalize-space()">
        <xsl:variable name="place" select="t:place(@place)"/>
        <xsl:if test="@place and $place = '' and not(@place = 'inline')"><xsl:sequence select="t:dit('Place d’un &lt;add> inconnue (' || @place || ') : retirée', .)"/></xsl:if>
        <add><xsl:if test="$place != ''"><xsl:attribute name="place" select="$place"/></xsl:if><xsl:copy-of select="@hand"/><xsl:apply-templates mode="t4p"/></add>
      </xsl:when>
      <xsl:otherwise><xsl:sequence select="t:dit('&lt;add> hors d’une leçon, ou dans un mot : son texte est gardé', .)"/><xsl:apply-templates mode="t4p"/></xsl:otherwise>
    </xsl:choose>
  </xsl:template>
  <xsl:function name="t:place" as="xs:string">
    <xsl:param name="place" as="attribute()?"/>
    <xsl:variable name="p" select="lower-case(string(tokenize($place)[1]))"/>
    <xsl:sequence select="if ($p = ('above', 'interlinear', 'supralinear', 'over')) then 'above' else if ($p = ('below', 'infralinear', 'under')) then 'below'
      else if ($p = ('top', 'bottom')) then $p else if (matches($p, '^marg|margin|^(left|right)$')) then 'margin' else ''"/>
  </xsl:function>
  <!-- Les lettres qui touchent l'élément : celles du mot où il est. -->
  <xsl:function name="t:lettres-avant" as="xs:string">
    <xsl:param name="e" as="element()"/>
    <xsl:variable name="t" select="string($e/preceding-sibling::node()[1][self::text()])"/>
    <xsl:sequence select="if (matches($t, '[\p{L}\p{M}]$')) then replace($t, '^.*?([\p{L}\p{M}]+)$', '$1', 's') else ''"/>
  </xsl:function>
  <xsl:function name="t:lettres-apres" as="xs:string">
    <xsl:param name="e" as="element()"/>
    <xsl:variable name="t" select="string($e/following-sibling::node()[1][self::text()])"/>
    <xsl:sequence select="if (matches($t, '^[\p{L}\p{M}]')) then replace($t, '^([\p{L}\p{M}]+).*$', '$1', 's') else ''"/>
  </xsl:function>

  <!-- Hors d'un apparat, <subst> et <del> donnent une entrée au témoin imprimé. -->
  <xsl:function name="t:seul" as="xs:boolean">
    <xsl:param name="n" as="node()?"/>
    <xsl:sequence select="exists($n/(self::subst[del][add] | self::del[not(parent::subst[add])])) and exists($t:temoin) and empty(f:lecon-de($n))
      and empty($n/(ancestor::note | ancestor::bibl | ancestor::ref | ancestor::choice | ancestor::surplus | ancestor::add | ancestor::del | ancestor::unclear))
      and not($n/following-sibling::node()[1]/self::text()[matches(., '^[\p{L}\p{M}]+$')]/following-sibling::node()[1]/(self::subst | self::del))
      and not($n/preceding-sibling::node()[1]/self::text()[matches(., '^[\p{L}\p{M}]+$')]/preceding-sibling::node()[1]/(self::subst | self::del))"/>
  </xsl:function>
  <xsl:template match="text()[t:seul(following-sibling::node()[1]) or t:seul(preceding-sibling::node()[1])]" mode="t4p" priority="2">
    <xsl:variable name="s" select="if (t:seul(following-sibling::node()[1])) then replace(., '[\p{L}\p{M}]+$', '') else string(.)"/>
    <xsl:value-of select="if (t:seul(preceding-sibling::node()[1])) then replace($s, '^[\p{L}\p{M}]+', '') else $s"/>
  </xsl:template>
  <xsl:template match="subst | del" mode="t4p">
    <xsl:variable name="avant" select="t:lettres-avant(.)"/>
    <xsl:variable name="apres" select="t:lettres-apres(.)"/>
    <xsl:choose>
      <xsl:when test="t:seul(.)">
        <app>
          <lem><xsl:value-of select="$avant"/><xsl:apply-templates select="self::subst/add[1]/node()" mode="t4p"/><xsl:value-of select="$apres"/></lem>
          <rdg wit="#{$t:temoin}"><xsl:value-of select="$avant"/><xsl:sequence select="t:scribe(.)"/><xsl:value-of select="$apres"/></rdg>
        </app>
        <xsl:sequence select="t:dit('&lt;' || name() || '> hors d’un apparat : entrée créée pour le témoin ' || f:sigle($t:temoin), .)"/>
      </xsl:when>
      <xsl:when test="t:marque(.) and (self::del or (del and add))"><xsl:sequence select="t:scribe(.)"/></xsl:when>
      <xsl:otherwise>
        <xsl:sequence select="t:dit('&lt;' || name() || '> : seul le texte corrigé est gardé', .)"/>
        <xsl:apply-templates select="self::subst/add/node()" mode="t4p"/>
      </xsl:otherwise>
    </xsl:choose>
  </xsl:template>
  <!-- <subst> : un <del>, puis un <add> qui porte la main. -->
  <xsl:function name="t:scribe" as="element()*">
    <xsl:param name="e" as="element()"/>
    <xsl:choose>
      <xsl:when test="$e/self::del"><del><xsl:copy-of select="$e/@hand"/><xsl:apply-templates select="$e/node()" mode="nu"/></del></xsl:when>
      <xsl:otherwise>
        <xsl:if test="$e/add/@place[not(. = 'inline')]"><xsl:sequence select="t:dit('Place d’une correction (&lt;subst>) : non imprimée, retirée', $e/add[1])"/></xsl:if>
        <subst>
          <del><xsl:sequence select="if (normalize-space($e/del[1]) or $e/del[1]/gap) then t:nu($e/del[1]/node()) else t:illisible()"/></del>
          <add><xsl:copy-of select="($e/add[1]/@hand, $e/@hand)[1]"/><xsl:sequence select="t:nu($e/add[1]/node())"/></add>
        </subst>
      </xsl:otherwise>
    </xsl:choose>
  </xsl:function>
  <xsl:function name="t:illisible" as="element()"><gap reason="illegible"/></xsl:function>

  <!-- Le contenu d'une leçon recopié dans une autre : sans notes, folios, index. -->
  <xsl:function name="t:nu" as="node()*">
    <xsl:param name="noeuds" as="node()*"/>
    <xsl:variable name="convertis"><xsl:apply-templates select="$noeuds" mode="t4p"><xsl:with-param name="rejetee" select="true()" tunnel="yes"/></xsl:apply-templates></xsl:variable>
    <xsl:variable name="nu"><xsl:apply-templates select="$convertis/node()" mode="nu"/></xsl:variable>
    <xsl:sequence select="t:ebarber($nu/node())"/>
  </xsl:function>
  <xsl:template match="note | pb | index | t:dit | t:fiche | @xml:id" mode="nu"/>
  <xsl:template match="unclear | add | surplus" mode="nu"><xsl:apply-templates mode="nu"/></xsl:template>
  <xsl:template match="app" mode="nu"><xsl:apply-templates select="(lem, rdg)[1]/node()" mode="nu"/></xsl:template>

  <!-- ===== Apparat ===== -->
  <xsl:template match="witDetail" mode="t4p"><note><xsl:apply-templates mode="t4p"/></note></xsl:template>
  <xsl:template match="lacunaStart | lacunaEnd" mode="t4p">
    <xsl:choose>
      <xsl:when test="f:lecon-de(.)/self::rdg"><xsl:element name="{name()}"/></xsl:when>
      <xsl:otherwise><xsl:sequence select="t:dit('&lt;' || name() || '> hors d’un &lt;rdg> : retiré', f:lecon-de(.))"/></xsl:otherwise>
    </xsl:choose>
  </xsl:template>
  <xsl:template match="witStart | witEnd" mode="t4p"/>

  <xsl:variable name="t:avant-correction" as="xs:string+" select="'ac', 'a.c.', 'antecorr', 'antecorrection', 'ante-correctionem', 'antecorrectionem', 'before-correction'"/>
  <xsl:variable name="t:apres-correction" as="xs:string+" select="'pc', 'p.c.', 'postcorr', 'postcorrection', 'post-correctionem', 'postcorrectionem', 'after-correction'"/>
  <xsl:variable name="t:conjectures" as="xs:string+" select="'corr', 'correction', 'emend', 'emendation', 'conj', 'conjecture', 'coni'"/>

  <xsl:template match="app" mode="t4p">
    <xsl:param name="rejetee" as="xs:boolean" select="false()" tunnel="yes"/>
    <xsl:param name="du-temoin" as="xs:string" select="''" tunnel="yes"/>
    <xsl:choose>
      <!-- Dans une leçon rejetée : la leçon de ce témoin, en entier. -->
      <xsl:when test="$rejetee"><xsl:apply-templates select="(f:lecons(.)[$du-temoin != '' and f:wit(.) = $du-temoin], f:choix(.))[1]/node()" mode="t4p"/></xsl:when>
      <xsl:when test="ancestor::note or ancestor::choice or ancestor::surplus or ancestor::bibl or ancestor::ref">
        <xsl:sequence select="t:dit('Apparat dans une note ou une correction : seule la leçon retenue est gardée', f:choix(.))"/>
        <xsl:apply-templates select="f:choix(.)/node()" mode="t4p"/>
      </xsl:when>
      <xsl:otherwise><xsl:sequence select="t:app(.)"/></xsl:otherwise>
    </xsl:choose>
  </xsl:template>

  <xsl:function name="t:app" as="node()*">
    <xsl:param name="app" as="element(app)"/>
    <xsl:variable name="retenue" select="f:choix($app)"/>
    <xsl:variable name="vide" select="exists($retenue) and f:omission($retenue)"/>
    <xsl:variable name="autres" select="f:lecons($app)[not(. is $retenue)][not(self::lem)]"/>
    <!-- Une « leçon » qui n'est qu'une remarque. -->
    <xsl:variable name="remarques" select="$autres[not(@wit | @source | @resp | ancestor::rdgGrp/@wit)][note][not(normalize-space(f:texte(.)))]"/>
    <xsl:variable name="notes" select="$app/descendant::*[self::note or self::witDetail][ancestor::app[1] is $app][empty(f:lecon-de(.)) or not(ancestor::app[1] is f:lecon-de(.)/ancestor::app[1]) or ancestor::rdg intersect $remarques]"/>

    <!-- Les leçons : une par groupe de témoins qui lisent la même chose. -->
    <xsl:variable name="lecons" as="element()*">
      <!-- Un <surplus> dans le lemme : la leçon complète de ses témoins. -->
      <xsl:if test="$retenue/@wit and $retenue//surplus[f:lecon-de(.) is $retenue]">
        <rdg wit="{t:temoins($retenue)}"><xsl:sequence select="t:entiere($retenue)"/></rdg>
      </xsl:if>
      <xsl:for-each select="$autres except $remarques">
        <xsl:variable name="rdg" select="."/>
        <xsl:variable name="main" select="@hand"/>
        <xsl:choose>
          <xsl:when test=".//app and f:wit(.) != ''">
            <xsl:for-each-group select="f:wit(.)" group-by="string($rdg ! t:lecture(., current()))">
              <rdg wit="{string-join(current-group() ! ('#' || .), ' ')}" genre="{$rdg/@type}"><xsl:copy-of select="$main"/><xsl:sequence select="t:lecture($rdg, current-group()[1])"/></rdg>
            </xsl:for-each-group>
          </xsl:when>
          <xsl:otherwise>
            <rdg genre="{lower-case(@type)}">
              <xsl:if test="f:wit(.) != ''"><xsl:attribute name="wit" select="t:temoins(.)"/></xsl:if>
              <xsl:if test="f:wit(.) = () or empty(f:wit(.))"><xsl:copy-of select="@source"/><xsl:if test="not(@source) and @resp"><xsl:attribute name="source" select="@resp"/></xsl:if></xsl:if>
              <xsl:copy-of select="$main"/><xsl:sequence select="t:lecture(., '')"/>
            </rdg>
          </xsl:otherwise>
        </xsl:choose>
      </xsl:for-each>
    </xsl:variable>
    <xsl:variable name="liste"><xsl:sequence select="$lecons"/></xsl:variable>
    <xsl:variable name="corrigees" select="t:corrections($liste/rdg, if ($vide or empty($retenue)) then () else t:nu($retenue/node()), $vide, if ($retenue/@wit) then tokenize(t:temoins($retenue)) else ())"/>
    <!-- « om. » en face d'un lemme vide : rien à dire. -->
    <xsl:variable name="rdg" select="$corrigees[self::rdg][not($vide and not(node()))]"/>

    <xsl:sequence select="$corrigees[self::t:*], $rdg//t:dit"/>
    <xsl:if test="$app/(@from | @to) and not($app/lem)"><xsl:sequence select="t:dit('&lt;app from to> : le passage est à replacer dans un &lt;lem>', $app)"/></xsl:if>
    <xsl:choose>
      <xsl:when test="empty($rdg)">
        <xsl:sequence select="t:dit('&lt;app> sans variante : remplacé par son texte', $retenue)"/>
        <xsl:apply-templates select="$retenue/node()" mode="t4p"/>
        <xsl:for-each select="$notes[not(@type = 'altLem')]"><note><xsl:apply-templates mode="t4p"/></note></xsl:for-each>
      </xsl:when>
      <!-- Le mot que l'éditeur supprime. -->
      <xsl:when test="$vide and $retenue/@resp and not($retenue/@wit) and count($rdg) = 1 and empty($notes)">
        <xsl:sequence select="t:dit('Lemme vide de l’éditeur : &lt;surplus>, sans sigles', $rdg)"/>
        <surplus><xsl:sequence select="$rdg/node()"/></surplus>
      </xsl:when>
      <!-- L'éditeur corrige le seul témoin : « pugnaret ] correxi, pungnaret ». -->
      <xsl:when test="tokenize(lower-case($retenue/@type)) = $t:conjectures and not($retenue/(@wit | @source | @resp)) and count($f:temoins) = 1 and count($rdg) = 1
        and $rdg/@wit and normalize-space($rdg) and empty($rdg//(subst | del | add | unclear | lacunaStart | lacunaEnd | note)) and empty($notes)
        and normalize-space($retenue)">
        <choice><sic><xsl:sequence select="$rdg/node()"/></sic><corr><xsl:apply-templates select="$retenue/node()" mode="t4p"/></corr></choice>
      </xsl:when>
      <xsl:otherwise>
        <app>
          <xsl:copy-of select="$app/@xml:id"/>
          <lem>
            <xsl:choose>
              <!-- Un témoin corrigé, ou dont l'éditeur ôte un mot, a sa leçon plus bas. -->
              <xsl:when test="f:wit($retenue) != ''">
                <xsl:variable name="siens" select="tokenize(t:temoins($retenue))[not(. = $rdg/tokenize(@wit))]"/>
                <xsl:if test="exists($siens)"><xsl:attribute name="wit" select="$siens"/></xsl:if>
              </xsl:when>
              <xsl:when test="$vide"/>
              <xsl:when test="$retenue/@source"><xsl:copy-of select="$retenue/@source"/></xsl:when>
              <xsl:when test="$retenue/@resp"><xsl:copy-of select="$retenue/@resp"/></xsl:when>
              <xsl:when test="tokenize(lower-case($retenue/@type)) = $t:conjectures"><xsl:attribute name="resp" select="'#' || $t:editeur"/></xsl:when>
            </xsl:choose>
            <xsl:choose>
              <xsl:when test="$vide"><xsl:apply-templates select="$retenue//pb" mode="t4p"/></xsl:when>
              <xsl:when test="$retenue/(p | l | ab | lg)"><xsl:apply-templates select="$retenue/*" mode="t4p"/></xsl:when>
              <xsl:when test="$retenue"><xsl:apply-templates select="$retenue/node()" mode="t4p"/></xsl:when>
              <!-- Le témoin choisi n'a pas de leçon. -->
              <xsl:otherwise><gap reason="lacuna"/></xsl:otherwise>
            </xsl:choose>
          </lem>
          <xsl:for-each select="$rdg"><rdg><xsl:copy-of select="@wit, @source"/><xsl:sequence select="node()"/></rdg></xsl:for-each>
          <xsl:for-each select="$notes">
            <note><xsl:copy-of select="@type[. = 'altLem']"/><xsl:apply-templates mode="t4p"/></note>
          </xsl:for-each>
        </app>
        <xsl:if test="empty($retenue)"><xsl:sequence select="t:dit('&lt;app> sans leçon retenue : lemme à écrire', $app)"/></xsl:if>
        <xsl:if test="not($retenue/(@wit | @source | @resp)) and tokenize(lower-case($retenue/@type)) = $t:conjectures"><t:fiche genre="editeur" id="{$t:editeur}"/><xsl:sequence select="t:dit('Lemme corrigé par l’éditeur : « scripsi »', $retenue)"/></xsl:if>
      </xsl:otherwise>
    </xsl:choose>
  </xsl:function>

  <xsl:function name="t:temoins" as="xs:string">
    <xsl:param name="lecon" as="element()"/>
    <xsl:sequence select="string-join(distinct-values(f:wit($lecon)) ! ('#' || .), ' ')"/>
  </xsl:function>
  <!-- Une leçon rejetée, telle que la lit un témoin. -->
  <xsl:function name="t:lecture" as="node()*">
    <xsl:param name="rdg" as="element()"/>
    <xsl:param name="temoin" as="xs:string"/>
    <xsl:variable name="contenu"><xsl:apply-templates select="$rdg/node()" mode="t4p">
      <xsl:with-param name="rejetee" select="true()" tunnel="yes"/><xsl:with-param name="du-temoin" select="$temoin" tunnel="yes"/></xsl:apply-templates></xsl:variable>
    <xsl:sequence select="if ($contenu/* or normalize-space($contenu)) then t:ebarber($contenu/node()) else ()"/>
  </xsl:function>
  <!-- La leçon retenue avec ce que l'éditeur en ôte. -->
  <xsl:function name="t:entiere" as="node()*">
    <xsl:param name="lem" as="element()"/>
    <xsl:variable name="copie"><rdg><xsl:copy-of select="$lem/node()"/></rdg></xsl:variable>
    <xsl:variable name="app"><app><xsl:copy-of select="$copie"/></app></xsl:variable>
    <xsl:sequence select="t:nu($app/app/rdg/node())"/>
  </xsl:function>

  <!-- Avant et après correction : « lex corr. ex dux B ». De même quand une autre
       main (@hand) donne au témoin une seconde leçon. La leçon après
       correction est celle que le témoin a ailleurs dans l'entrée, sinon celle
       du lemme. -->
  <xsl:function name="t:corrections" as="element()*">
    <xsl:param name="rdg" as="element(rdg)*"/>
    <xsl:param name="lemme" as="node()*"/>
    <xsl:param name="vide" as="xs:boolean"/>
    <xsl:param name="temoins-du-lemme" as="xs:string*"/>
    <xsl:variable name="avant" select="$rdg[@wit][@genre = $t:avant-correction or (not(@hand) and tokenize(@wit) = $rdg[@hand]/tokenize(@wit))]"/>
    <xsl:variable name="pris" select="distinct-values($avant/tokenize(@wit))"/>
    <xsl:for-each select="$rdg">
      <xsl:variable name="ici" select="."/>
      <xsl:variable name="temoins" select="tokenize(@wit)"/>
      <xsl:choose>
        <xsl:when test=". intersect $avant">
          <xsl:variable name="suite" select="($rdg except $avant)[tokenize(@wit) = $temoins][1]"/>
          <xsl:variable name="main" select="($suite/@hand, @hand)[1]"/>
          <xsl:variable name="apres" as="node()*">
            <xsl:choose><xsl:when test="$suite"><xsl:variable name="n"><xsl:apply-templates select="$suite/node()" mode="nu"/></xsl:variable><xsl:sequence select="$n/node()"/></xsl:when><xsl:otherwise><xsl:sequence select="$lemme"/></xsl:otherwise></xsl:choose>
          </xsl:variable>
          <xsl:variable name="premier"><xsl:apply-templates select="node()[not(self::note)]" mode="nu"/></xsl:variable>
          <rdg wit="{@wit}">
            <xsl:choose>
              <xsl:when test="empty($apres)"><xsl:if test="$premier/node()"><del><xsl:copy-of select="$main"/><xsl:sequence select="$premier/node()"/></del></xsl:if></xsl:when>
              <xsl:when test="empty($premier/node())"><add><xsl:copy-of select="$main"/><xsl:sequence select="$apres"/></add></xsl:when>
              <xsl:otherwise><subst><del><xsl:sequence select="$premier/node()"/></del><add><xsl:copy-of select="$main"/><xsl:sequence select="$apres"/></add></subst></xsl:otherwise>
            </xsl:choose>
            <xsl:sequence select="note, $suite/note"/>
          </rdg>
          <xsl:sequence select="t:dit('Leçon avant correction : &lt;subst>, &lt;add> ou &lt;del>', .)"/>
        </xsl:when>
        <!-- Ses témoins sont déjà dans une correction. -->
        <xsl:when test="$temoins = $pris">
          <xsl:if test="$temoins[not(. = $pris)]"><rdg wit="{$temoins[not(. = $pris)]}"><xsl:sequence select="node()"/></rdg></xsl:if>
        </xsl:when>
        <xsl:otherwise>
          <xsl:if test="@genre = $t:apres-correction"><xsl:sequence select="t:dit('Leçon après correction, sans le premier état : imprimée comme une leçon simple', .)"/></xsl:if>
          <rdg>
            <xsl:copy-of select="@wit, @source"/>
            <xsl:variable name="seconde"><xsl:apply-templates select="node()[not(self::note)]" mode="nu"/></xsl:variable>
            <xsl:choose>
              <!-- La première main a la leçon retenue. -->
              <xsl:when test="@hand and @wit and $seconde/node() and $temoins = $temoins-du-lemme and exists($lemme)">
                <subst><del><xsl:sequence select="$lemme"/></del><add><xsl:copy-of select="@hand"/><xsl:sequence select="$seconde"/></add></subst><xsl:sequence select="note"/>
              </xsl:when>
              <xsl:when test="@hand and @wit and $seconde/node() and empty($seconde/(subst | del | lacunaStart | lacunaEnd))">
                <xsl:sequence select="t:dit('Leçon d’une autre main (@hand) : écrite comme une addition', .)"/>
                <add><xsl:copy-of select="@hand"/><xsl:sequence select="$seconde"/></add><xsl:sequence select="note"/>
              </xsl:when>
              <xsl:otherwise><xsl:sequence select="node()"/></xsl:otherwise>
            </xsl:choose>
          </rdg>
        </xsl:otherwise>
      </xsl:choose>
    </xsl:for-each>
  </xsl:function>

  <!-- ===== Passe 3 ===== -->
  <xsl:template match="t:dit | t:fiche" mode="fin"/>

  <!-- Un bloc par ligne, en retrait : là où il n'y a que des éléments. -->
  <xsl:template match="TEI | text | front | body | back | div | list | lg | teiHeader | teiHeader//*[*][not(text()[normalize-space()])][not(self::bibl)]" mode="lignes">
    <xsl:variable name="retrait" select="'&#10;' || string-join((1 to count(ancestor::*)) ! '  ')"/>
    <xsl:copy>
      <xsl:copy-of select="@*"/>
      <xsl:for-each select="*"><xsl:value-of select="$retrait || '  '"/><xsl:apply-templates select="." mode="lignes"/></xsl:for-each>
      <xsl:if test="*"><xsl:value-of select="$retrait"/></xsl:if>
    </xsl:copy>
  </xsl:template>

  <!-- L'identifiant de l'éditeur : celui de l'en-tête, sinon un nouveau. -->
  <xsl:variable name="t:responsables" select="$f:racine/*/teiHeader/fileDesc/(titleStmt | editionStmt)"/>
  <xsl:variable name="t:editeur" as="xs:string" select="string(($t:responsables//(editor | respStmt | persName | name)/@xml:id, 'editeur')[1])"/>

  <xsl:template name="t:en-tete">
    <xsl:param name="texte" as="document-node()"/>
    <xsl:param name="creees" as="element(t:fiche)*"/>
    <xsl:variable name="h" select="$f:racine/*/teiHeader"/>
    <xsl:variable name="appels" select="distinct-values($texte//(@source | @resp | @ref | @corresp | @hand) ! tokenize(.)[starts-with(., '#')] ! substring(., 2))"/>
    <xsl:variable name="fiches" as="element()*"><xsl:for-each select="$appels"><xsl:sequence select="($f:racine//*[@xml:id = current()])[1]"/></xsl:for-each></xsl:variable>
    <teiHeader>
      <fileDesc>
        <titleStmt>
          <xsl:for-each select="$h/fileDesc/titleStmt/title"><title><xsl:copy-of select="@type[. = ('main', 'sub', 'short')]"/><xsl:value-of select="normalize-space(.)"/></title></xsl:for-each>
          <xsl:for-each select="$h/fileDesc/titleStmt/(author | editor)"><xsl:element name="{name()}"><xsl:copy-of select="@xml:id"/><xsl:value-of select="normalize-space(.)"/></xsl:element></xsl:for-each>
          <xsl:for-each select="$t:responsables/respStmt"><respStmt><xsl:copy-of select="@xml:id"/><resp><xsl:value-of select="(resp ! normalize-space(.), 'Éditeur')[1]"/></resp><xsl:for-each select="name | persName"><name><xsl:copy-of select="@xml:id"/><xsl:value-of select="normalize-space(.)"/></name></xsl:for-each></respStmt></xsl:for-each>
          <xsl:if test="$creees/@genre = 'editeur' and not($t:responsables//@xml:id = $t:editeur)">
            <respStmt xml:id="{$t:editeur}"><resp>Éditeur</resp><name><xsl:value-of select="(($t:responsables/editor | $t:responsables/respStmt/(name | persName)) ! normalize-space(.), 'Éditeur')[1]"/></name></respStmt>
          </xsl:if>
        </titleStmt>
        <publicationStmt><p><xsl:value-of select="(normalize-space($h/fileDesc/publicationStmt)[. != ''], 'Inédit.')[1]"/></p></publicationStmt>
        <sourceDesc>
          <xsl:variable name="temoins" select="$h//listWit//witness[@xml:id]"/>
          <xsl:variable name="sources" select="$fiches[self::bibl or self::biblStruct or self::biblFull or self::witness[not(. intersect $temoins)] or self::msDesc]"/>
          <xsl:if test="$temoins">
            <listWit>
              <xsl:for-each select="$temoins">
                <xsl:variable name="sigles" select="f:sigle(string(@xml:id)), string(@xml:id)"/>
                <xsl:variable name="marques" select="descendant::idno[@type = 'siglum'] | descendant::*[normalize-space() = $sigles] | descendant::witness"/>
                <witness xml:id="{@xml:id}"><idno type="siglum"><xsl:value-of select="$sigles[1]"/></idno><xsl:value-of select="' ' || normalize-space(string-join(descendant::text()[empty(ancestor::* intersect $marques)], ''))"/></witness>
              </xsl:for-each>
            </listWit>
          </xsl:if>
          <xsl:variable name="nouvelles" as="element()*"><xsl:for-each-group select="$creees[@genre = 'bibl']" group-by="@id"><xsl:sequence select="current-group()[1]"/></xsl:for-each-group></xsl:variable>
          <xsl:if test="exists($sources) or exists($nouvelles)">
            <listBibl>
              <xsl:for-each select="$sources">
                <bibl xml:id="{@xml:id}">
                  <xsl:variable name="sigle" select="(idno[@type = 'siglum'], .//title[@type = ('short', 'abbr', 'abbreviated')])[normalize-space()][1]"/>
                  <xsl:if test="$sigle"><idno type="siglum"><xsl:value-of select="normalize-space($sigle)"/></idno><xsl:text> </xsl:text></xsl:if>
                  <xsl:variable name="auteur" select="f:auteur-de-fiche(.)"/>
                  <xsl:if test="$auteur != ''"><author><xsl:value-of select="$auteur"/></author><xsl:text>, </xsl:text></xsl:if>
                  <title><xsl:value-of select="if (.//title) then f:titre-de-fiche(.) else normalize-space(.)"/></title>
                </bibl>
              </xsl:for-each>
              <xsl:for-each select="$nouvelles">
                <bibl xml:id="{@id}"><xsl:if test="@auteur != ''"><author><xsl:value-of select="@auteur"/></author></xsl:if><xsl:if test="@auteur != '' and @titre != ''">, </xsl:if><xsl:if test="@titre != ''"><title><xsl:value-of select="@titre"/></title></xsl:if></bibl>
              </xsl:for-each>
            </listBibl>
          </xsl:if>
          <xsl:if test="empty($temoins) and empty($sources) and empty($nouvelles)"><p>Sans témoin déclaré.</p></xsl:if>
        </sourceDesc>
      </fileDesc>
      <xsl:variable name="noms" as="element()*">
        <xsl:for-each select="$fiches[persName | placeName | geogName | name][not(self::bibl or self::respStmt or self::editor)]">
          <xsl:variable name="genre" select="if ($texte//placeName/@ref = '#' || @xml:id) then 'placeName' else 'persName'"/>
          <t:fiche genre="{$genre}" id="{@xml:id}" nom="{normalize-space((persName | placeName | geogName | name)[normalize-space()][1])}"/>
        </xsl:for-each>
        <xsl:for-each-group select="$creees[@nom]" group-by="@id"><xsl:sequence select="current-group()[1]"/></xsl:for-each-group>
      </xsl:variable>
      <xsl:variable name="mains" select="$fiches[self::handNote]"/>
      <xsl:if test="exists($noms) or exists($mains)">
        <profileDesc>
          <xsl:if test="$noms/@genre = 'persName'"><particDesc><listPerson><xsl:for-each select="$noms[@genre = 'persName']"><person xml:id="{@id}"><persName><xsl:value-of select="@nom"/></persName></person></xsl:for-each></listPerson></particDesc></xsl:if>
          <xsl:if test="$noms/@genre = 'placeName'"><settingDesc><listPlace><xsl:for-each select="$noms[@genre = 'placeName']"><place xml:id="{@id}"><placeName><xsl:value-of select="@nom"/></placeName></place></xsl:for-each></listPlace></settingDesc></xsl:if>
          <xsl:if test="$mains"><handNotes><xsl:for-each select="$mains"><handNote xml:id="{@xml:id}"><xsl:copy-of select="@n"/><xsl:value-of select="normalize-space(.)"/></handNote></xsl:for-each></handNotes></xsl:if>
        </profileDesc>
      </xsl:if>
    </teiHeader>
  </xsl:template>
</xsl:stylesheet>
