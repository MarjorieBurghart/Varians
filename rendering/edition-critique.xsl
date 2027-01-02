<?xml version="1.0" encoding="UTF-8"?>
<!--
  Édition critique (Varians 0.9.2.7) : une édition TEI en HTML5 autonome,
  d'après la feuille du kit « édition critique TEI », retouchée pour Varians.
  Scénario prédéfini « Édition critique (HTML) » (Saxon, XSLT 3.0).

  - Texte établi : le <lem> prime ; sinon la leçon du témoin
    temoin-de-base (le témoin pivot dans le scénario ; sans valeur, le
    premier <witness> de <listWit>). « aucun » suit les seuls <lem> et
    demande un <lem> dans chaque <app>. Règles communes avec le pré-passage
    des scénarios DOCX et ODT : apparat-commun.xsl.
  - Apparat après chaque division, en deux séries : l'apparat critique,
    appelé par des chiffres, et les notes, moins nombreuses, appelées par
    des lettres (a, b… z, aa…). La leçon précède ses sigles ; om., add., lacuna
    incipit, lacuna desinit ; les leçons d'un <rdgGrp> comptent. Tout texte
    de l'apparat qui ne vient pas d'un témoin (sigles, om., add., lacunes)
    est en italique, sauf une note, où l'éditeur met l'italique par <hi> ; les leçons, même un <sic> (suivi de
    « sic »), une citation ou une mise en relief, y sont en romain.
  - Titre d'une division sans <head> : son @n, sinon rien.
  - Folios : ceux du témoin choisi (et sans @edRef) ; tous avec « aucun ».
  - Vers (<l>, <lg>) et strophes gardent leur structure ; divisions,
    citations, listes, tableaux, répliques et marques de transcription sont
    rendues ; un élément inconnu laisse passer son texte.
  - Leçons hors <lem> (V0.9.3.1) : le texte d'une leçon retenue qui n'est
    pas un <lem> est marqué (classe hors-lemme) ; une case de la page,
    « Surligner les leçons hors <lem> », le surligne en jaune.
  - Textes de la page (V0.9.3.1) : dans la langue de l'interface, lus dans
    les catalogues i18n de Varians (f:libelle, apparat-commun.xsl) ; le
    français sans catalogue.
  - Varians 0.9.3.4 : un apparat dans une note garde son entrée, entre
    crochets ; les folios du témoin choisi dans une leçon non retenue sont
    montrés ; les rendus d'un <hi> se cumulent ; la note d'un lemme n'est
    pas répétée dans son entrée ; « Préliminaires », « Annexes » et « éd. »
    sont traduits.
  Paramètres : temoin-de-base, montrer-folios, montrer-numeros-de-vers,
  sauts-lb (un saut de ligne du témoin choisi par <br>),
  surligner-hors-lemme (case cochée au départ), langue et catalogues
  (passés par Varians).
-->
<xsl:stylesheet version="3.0"
  xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
  xmlns:xs="http://www.w3.org/2001/XMLSchema"
  xmlns:tei="http://www.tei-c.org/ns/1.0"
  xmlns:array="http://www.w3.org/2005/xpath-functions/array"
  xmlns:f="urn:varians:apparat"
  exclude-result-prefixes="#all">

  <xsl:include href="apparat-commun.xsl"/>
  <xsl:variable name="avec-marques" as="xs:boolean" select="true()"/>
  <xsl:variable name="forme-main" as="xs:string" select="'exposant'"/>
  <xsl:output method="html" html-version="5" encoding="UTF-8" indent="yes"/>
  <xsl:mode name="base" on-no-match="shallow-skip"/>
  <xsl:mode name="lecture" on-no-match="shallow-skip"/>
  <xsl:strip-space elements="tei:TEI tei:teiHeader tei:facsimile tei:text
    tei:front tei:body tei:back tei:div tei:div1 tei:div2 tei:div3
    tei:div4 tei:div5 tei:div6 tei:div7 tei:lg tei:list tei:table
    tei:app tei:rdgGrp tei:listWit"/>

  <xsl:param name="montrer-folios" as="xs:boolean" select="true()"/>
  <!-- Dans les vers, les seuls numéros @n encodés. -->
  <xsl:param name="montrer-numeros-de-vers" as="xs:boolean" select="true()"/>
  <!-- Un <lb> est un repère de transcription ; avec sauts-lb, ceux du
       témoin choisi deviennent des sauts de ligne. -->
  <xsl:param name="sauts-lb" as="xs:boolean" select="false()"/>
  <!-- Leçons hors <lem> surlignées au départ ; le lecteur coche ou décoche
       la case de la page. -->
  <xsl:param name="surligner-hors-lemme" as="xs:boolean" select="false()"/>
  <!-- Aperçu de Varians (Varians 0.9.4.4) : un repère invisible par <lb>
       du témoin pivot (paramètre temoin-de-base), pour suivre les témoins : tous,
       une seule fois chacun, dans l'ordre du document. Un <lb> qui n'est
       pas rendu dans le texte (leçon non retenue, autre forme d'un
       <choice>, note) a le sien à la place de l'apparat ou de l'appel.
       Seul l'aperçu donne ce paramètre : une publication n'a pas de
       repères. -->
  <xsl:param name="reperes-lignes" as="xs:boolean" select="false()"/>
  <!-- Une leçon retenue qui n'est pas un <lem>, dans le texte établi. -->
  <xsl:variable name="hors-lemme" as="xs:boolean"
    select="exists(/tei:TEI/tei:text//tei:app[not(ancestor::tei:note)][f:choix(.)/self::tei:rdg][f:dans-texte-etabli(.)])"/>

  <!-- L'unité de l'apparat : la division la plus proche (div, div1…div7),
       à défaut front, body ou back. -->
  <xsl:function name="f:section" as="element()">
    <xsl:param name="n" as="element()"/>
    <xsl:sequence select="$n/ancestor-or-self::*
      [self::tei:div or self::tei:div1 or self::tei:div2 or self::tei:div3
       or self::tei:div4 or self::tei:div5 or self::tei:div6 or self::tei:div7
       or self::tei:front or self::tei:body or self::tei:back][1]"/>
  </xsl:function>

  <!-- La référence d'une citation qui n'est pas biblique (le <ref> d'une
       <cit> sans @type « bible ») est une note de l'éditeur (Varians
       0.9.3.0) ; celle d'une citation biblique (f:biblique) suit la
       citation, entre chevrons. -->
  <xsl:function name="f:ref-en-note" as="xs:boolean">
    <xsl:param name="n" as="element()"/>
    <xsl:sequence select="exists($n/self::tei:ref/parent::tei:cit) and not(f:biblique($n/parent::tei:cit))"/>
  </xsl:function>

  <!-- Les apparats et les notes du texte établi d'une section ; les notes
       comprennent les références en note (f:ref-en-note). -->
  <xsl:function name="f:appels-de-section" as="element()*">
    <xsl:param name="section" as="element()"/>
    <xsl:sequence select="$section/descendant::*[self::tei:app or self::tei:note
                                                 or (self::tei:ref and f:ref-en-note(.)) or f:retire-seul(.) or f:corrige-seul(.) or f:subst-seul(.)]
      [f:section(.) is $section][f:dans-texte-etabli(.)][not(ancestor::tei:note)]"/>
  </xsl:function>

  <!-- Une entrée de l'apparat : un <app>, ou, hors de tout <app>, un <surplus>,
       un <choice> avec <sic> et <corr>, un <subst> ou un <del>. -->
  <xsl:function name="f:critique" as="xs:boolean">
    <xsl:param name="n" as="element()"/>
    <xsl:sequence select="exists($n/(self::tei:app | self::tei:surplus | self::tei:choice | self::tei:subst | self::tei:del))"/>
  </xsl:function>

  <!-- Le repère d'un appel : un chiffre pour l'apparat, une lettre pour une
       note (a… z, aa…). -->
  <xsl:function name="f:repere" as="xs:string">
    <xsl:param name="n" as="element()"/>
    <xsl:variable name="memes" select="f:appels-de-section(f:section($n))
      [f:critique(.) = f:critique($n)]"/>
    <xsl:variable name="rang" select="count($memes[. &lt;&lt; $n]) + 1"/>
    <xsl:sequence select="if (f:critique($n)) then string($rang) else format-integer($rang, 'a')"/>
  </xsl:function>
  <!-- L'adresse d'un <ref> ou d'un <ptr> devient un lien si elle est
       relative, web (http, https), de courriel ou une ancre ; une autre
       (javascript:, data:, file:…) ne l'est pas (Varians 0.9.3.3). Les
       blancs, que le navigateur ôterait, ne la déguisent pas. -->
  <xsl:function name="f:lien" as="xs:boolean">
    <xsl:param name="cible" as="xs:string?"/>
    <xsl:variable name="nue" select="replace(string($cible), '\s', '')"/>
    <xsl:sequence select="$nue != '' and (not(matches($nue, '^[A-Za-z][A-Za-z0-9+.\-]*:'))
                          or matches($nue, '^(https?|mailto):', 'i'))"/>
  </xsl:function>

  <xsl:function name="f:cle-section" as="xs:string">
    <xsl:param name="section" as="element()"/>
    <xsl:sequence select="if ($section/@xml:id) then string($section/@xml:id)
                          else concat(local-name($section), '-', generate-id($section))"/>
  </xsl:function>

  <xsl:function name="f:ancre" as="xs:string">
    <xsl:param name="n" as="element()"/>
    <xsl:sequence select="concat(f:cle-section(f:section($n)), '-', if (f:critique($n)) then '' else 'n', f:repere($n))"/>
  </xsl:function>

  <xsl:template match="/tei:TEI">
    <xsl:call-template name="f:verifier"/>
    <xsl:variable name="titre" select="normalize-space(string((tei:teiHeader/tei:fileDesc/tei:titleStmt/tei:title)[1]))"/>
    <html lang="{$f:langue}">
      <head>
        <meta charset="utf-8"/>
        <meta name="viewport" content="width=device-width, initial-scale=1"/>
        <title><xsl:value-of select="f:libelle('publication.critique.title')"/> — <xsl:value-of select="$titre"/></title>
        <style>
          :root {color-scheme:light; --encre:#29251f; --secondaire:#6d675d; --filet:#c3bcaf;}
          * {box-sizing:border-box;}
          html {background:#e9e6df;}
          body {max-width:930px; margin:2rem auto; padding:3.5rem 4rem; background:#fffdf9;
            color:var(--encre); box-shadow:0 4px 26px #0002;
            font:18px/1.58 'EB Garamond',Garamond,'Palatino Linotype',Georgia,serif;}
          h1,h2,h3,h4 {font-weight:normal;}
          h1 {text-align:center; font-variant:small-caps; letter-spacing:.045em; font-size:2rem;}
          .source {text-align:center; font-style:italic; margin-bottom:1.5em;}
          .chapeau {text-align:center; font-size:.91em; color:var(--secondaire);}
          .temoins {margin:2rem 0; padding:1rem 0; border-top:1px solid var(--filet);
            border-bottom:1px solid var(--filet); text-align:center; font-size:.88em;}
          .temoins h2 {font-size:1.1em; font-variant:small-caps;}
          .temoins dl {margin:.45rem auto;}
          .temoins dt {display:inline; font-style:italic;}
          .temoins dd {display:inline; margin-left:.5em;}
          .temoins dd::after {content:''; display:block;}
          .partie, .division {margin:1.7rem 0 2rem;}
          .division {border:0;}
          .division .division {margin:1.5rem 0 1.5rem 1.2rem;}
          .titre-division {text-align:center; line-height:1.28; font-size:1.36rem;
             letter-spacing:.016em; margin:1.55rem 0 1.1rem; break-after:avoid;}
          .titre-partie {text-align:center; font-size:1.48rem; margin:2rem 0 1.2rem;}
          .titre-interne {text-align:center; font-size:1.13rem; margin:1rem 0 .65rem;
             break-after:avoid;}
          .corps-tei p, .corps-tei .paragraphe {text-align:justify; text-indent:1.35em;
             margin:.35rem 0 .75rem; orphans:3; widows:3; hyphens:auto;}
          .corps-tei p:first-child {text-indent:0;}
          .corps-tei .versification {margin:1.3rem 0; text-align:left;}
          .corps-tei .strophe {margin:.8rem 0 1.35rem; padding:0 0 0 2rem;
             break-inside:avoid;}
          .corps-tei .strophe .strophe {margin:.6rem 0 1rem; padding-left:1.3rem;}
          .versification > .vers {margin-left:2rem;}
          .vers {display:block; position:relative; padding:0; margin:0; text-align:left;
             text-indent:0; white-space:pre-wrap; overflow-wrap:break-word;
             hyphens:none; break-inside:avoid; line-height:1.55;}
          .vers-numero {position:absolute; right:calc(100% + .75em); min-width:2.6em;
             color:var(--secondaire); text-align:right; font: .72em/2.2 Georgia,serif;}
          .vers.retrait {padding-left:2em;}
          .vers.centre {text-align:center;}
          .strophe .titre-strophe {text-align:left; font-size:1rem; font-style:italic;
             margin:0 0 .32rem; break-after:avoid;}
          .cesure {display:inline-block; min-width:1.85em;}
          .citation {font-style:normal;}
          blockquote.citation-bloc {margin:1rem 2rem; font-size:.99em;}
          .italique {font-style:italic;}
          .souligne {text-decoration:underline;}
          .petites-capitales {font-variant:small-caps;}
          .exposant {vertical-align:super; font-size:.75em; line-height:0;}
          .indice {vertical-align:sub; font-size:.75em; line-height:0;}
          .gras {font-weight:bold;}
          .rature {text-decoration:line-through;}
          .ajout {text-decoration:underline dotted;}
          .lacune {font-style:italic; color:var(--secondaire);}
          .scripture-ref {color:var(--secondaire); font-size:.85em;}
          .folio, .jalon {color:var(--secondaire); font-size:.73em; font-style:normal;
             margin:0 .25em; white-space:nowrap;}
          .incertain {text-decoration:underline dotted #947c60; text-underline-offset:3px;}
          .sic {font-style:italic;}
          .liste-tei {padding-left:2.1em; margin:1rem 0;}
          .liste-tei li {margin:.15rem 0;}
          .tableau-tei {width:100%; border-collapse:collapse; margin:1rem 0; font-size:.9em;}
          .tableau-tei td, .tableau-tei th {border-bottom:1px solid var(--filet); padding:.4em .6em; vertical-align:top; text-align:left;}
          .tableau-tei tr:first-child td, .tableau-tei tr:first-child th {border-top:1px solid var(--filet);}
          .tableau-tei th {font-weight:600;}
          .tableau-tei caption {font-weight:600; text-align:left; padding-bottom:.3em;}
          .discours {margin:1rem 0 1rem 1em;}
          .locuteur {font-variant:small-caps; letter-spacing:.035em; margin-right:.55em;}
          .didascalie {font-style:italic; color:var(--secondaire);}
          div.didascalie {margin:.3rem 0 .6rem 1.5em;}
          .illustration {text-align:center; margin:1.2rem auto;}
          .illustration img {max-width:100%; height:auto;}
          .illustration figcaption {font-size:.8em; color:var(--secondaire);}
          sup.appel {font:normal .59em/0 Georgia,serif; vertical-align:super; margin-left:.09em;}
          sup.appel a {text-decoration:none; color:inherit;}
          .appareil {border-top:1px solid var(--filet); margin:1.7rem 0 2.2rem;
             padding-top:.65rem; font-size:.82rem; line-height:1.42;}
          .appareil h3 {text-align:left; font-variant:small-caps; letter-spacing:.04em;
             font-size:1rem; margin:0 0 .45rem;}
          .appareil ol {list-style:none; padding:0; margin:0;}
          .appareil ol + h3 {margin-top:.85rem;}
          .appareil li {display:grid; grid-template-columns:2.2em minmax(0, 1fr); column-gap:.45em;
             margin:.14rem 0; overflow-wrap:anywhere; break-inside:avoid;}
          .repere {font-weight:bold; text-align:right;}
          .temoin {font-variant:normal; font-style:italic; font-weight:normal;}
          .editeur {font-style:italic; font-weight:normal;}
          .separateur {color:var(--secondaire); margin:0 .2em;}
          .commentaire {color:var(--secondaire);}
          .retour {text-decoration:none; font-size:.8em; margin-left:.4em;}
          .groupe-vers-variant {display:inline-block; vertical-align:top; margin:0 .2em;}
          .vers-variant {display:block; white-space:normal;}
          .mention {font-size:.8rem; color:var(--secondaire); text-align:center; margin-top:3rem;}
          .surlignage {text-align:center; font-size:.85em; color:var(--secondaire); margin:-.6em 0 1.5em;}
          .surlignage input {vertical-align:-.1em; margin-right:.4em;}
          .surligner .hors-lemme {background-image:linear-gradient(transparent 60%, #ffd84d 60%);}
          @page {size:A4; margin:22mm 24mm;}
          @media print {
            html {background:white;} body {max-width:none; margin:0; padding:0; box-shadow:none;
              font-size:11.5pt; line-height:1.4;}
            .division {break-before:auto;}
            .appareil {break-before:avoid;}
            .strophe,.vers,.appareil li {break-inside:avoid;}
            .surlignage {display:none;}
          }
          @media (max-width:650px) {
            body {margin:0; padding:1.3rem 1rem; font-size:16px; box-shadow:none;}
            .strophe {padding-left:1.2rem;} .versification > .vers {margin-left:1.2rem;}
            .vers-numero {right:calc(100% + .2em);}
          }
        </style>
      </head>
      <body>
        <xsl:if test="$hors-lemme and $surligner-hors-lemme"><xsl:attribute name="class">surligner</xsl:attribute></xsl:if>
        <header>
          <h1><xsl:value-of select="f:libelle('publication.critique.title')"/></h1>
          <p class="source"><xsl:value-of select="$titre"/></p>
          <p class="chapeau">
            <xsl:choose>
              <xsl:when test="$f:sans-temoin"><xsl:value-of select="f:libelle('publication.critique.lemmas_only')"/></xsl:when>
              <xsl:otherwise>
                <!-- Le sigle du témoin, en italique, à la place de {witness}. -->
                <xsl:variable name="phrase" select="f:libelle('publication.critique.witness')"/>
                <xsl:value-of select="substring-before($phrase, '{witness}')"/>
                <i class="temoin"><xsl:value-of select="if ($f:temoin ne '') then f:sigle($f:temoin)
                  else f:libelle('publication.critique.undefined')"/></i>
                <xsl:value-of select="substring-after($phrase, '{witness}')"/>
              </xsl:otherwise>
            </xsl:choose>
            <xsl:text> </xsl:text><xsl:value-of select="f:libelle('publication.critique.rejected')"/></p>
          <xsl:if test="$hors-lemme">
            <p class="surlignage"><label><input type="checkbox" id="surligner">
              <xsl:if test="$surligner-hors-lemme"><xsl:attribute name="checked">checked</xsl:attribute></xsl:if>
            </input><xsl:value-of select="f:libelle('publication.critique.highlight')"/></label></p>
          </xsl:if>
        </header>
        <xsl:if test="tei:teiHeader//tei:listWit/tei:witness">
          <section class="temoins"><h2><xsl:value-of select="f:libelle('publication.critique.sigla')"/></h2><dl>
            <xsl:for-each select="tei:teiHeader//tei:listWit//tei:witness">
              <!-- Le libellé laisse de côté le sigle : <idno type="siglum">,
                   et tout élément qui ne contient que le sigle ou
                   l'identifiant (<abbr>, <label>…). -->
              <xsl:variable name="sigles" select="f:sigle(string(@xml:id)), string(@xml:id)"/>
              <xsl:variable name="marques" select="descendant::tei:idno[@type = 'siglum']
                                                   | descendant::*[normalize-space() = $sigles]"/>
              <div><dt><xsl:value-of select="$sigles[1]"/></dt>
                <dd><xsl:value-of select="normalize-space(string-join(
                  descendant::text()[empty(ancestor::* intersect $marques)], ''))"/></dd></div>
            </xsl:for-each>
          </dl></section>
        </xsl:if>
        <main class="corps-tei">
          <xsl:if test="tei:text/@xml:lang">
            <xsl:attribute name="lang" select="tei:text/@xml:lang"/>
          </xsl:if>
          <xsl:apply-templates select="tei:text/tei:front | tei:text/tei:body | tei:text/tei:back[* except tei:divGen]" mode="base"/>
        </main>
        <footer class="mention"><xsl:value-of select="f:libelle('publication.critique.footer')"/></footer>
        <xsl:if test="$hors-lemme">
          <script>
            var surligner = document.getElementById('surligner');
            function suivre() { document.body.classList.toggle('surligner', surligner.checked); }
            surligner.addEventListener('change', suivre);
            suivre();
          </script>
        </xsl:if>
      </body>
    </html>
  </xsl:template>

  <!-- Les parties contiennent parfois directement des vers, paragraphes ou notes. -->
  <xsl:template match="tei:front | tei:body | tei:back" mode="base">
    <section class="partie" id="{f:cle-section(.)}">
      <xsl:if test="self::tei:front or self::tei:back">
        <h2 class="titre-partie"><xsl:value-of select="f:libelle(if (self::tei:front) then 'publication.critique.front_matter'
                                                                  else 'publication.critique.back_matter')"/></h2>
      </xsl:if>
      <xsl:apply-templates mode="base"/>
      <xsl:call-template name="imprimer-apparat">
        <xsl:with-param name="section" select="."/>
      </xsl:call-template>
    </section>
  </xsl:template>

  <xsl:template match="tei:div | tei:div1 | tei:div2 | tei:div3 |
                       tei:div4 | tei:div5 | tei:div6 | tei:div7" mode="base">
    <section class="division" id="{f:cle-section(.)}">
      <xsl:if test="@xml:lang"><xsl:attribute name="lang" select="@xml:lang"/></xsl:if>
      <xsl:choose>
        <xsl:when test="tei:head">
          <h2 class="titre-division"><xsl:apply-templates select="tei:head[1]/node()" mode="base"/></h2>
        </xsl:when>
        <!-- Ni @xml:id ni @type : des identifiants, pas des titres. -->
        <xsl:when test="normalize-space(@n) != ''">
          <h2 class="titre-division"><xsl:value-of select="@n"/></h2>
        </xsl:when>
      </xsl:choose>
      <xsl:apply-templates select="node()[not(self::tei:head[1])]" mode="base"/>
      <xsl:call-template name="imprimer-apparat">
        <xsl:with-param name="section" select="."/>
      </xsl:call-template>
    </section>
  </xsl:template>

  <xsl:template match="tei:head[parent::tei:front or parent::tei:body or parent::tei:back]" mode="base">
    <h2 class="titre-partie"><xsl:apply-templates mode="base"/></h2>
  </xsl:template>
  <xsl:template match="tei:head[parent::tei:lg]" mode="base">
    <h3 class="titre-strophe"><xsl:apply-templates mode="base"/></h3>
  </xsl:template>
  <xsl:template match="tei:head" mode="base">
    <h3 class="titre-interne"><xsl:apply-templates mode="base"/></h3>
  </xsl:template>

  <xsl:template match="tei:p | tei:ab" mode="base">
    <p>
      <xsl:if test="@xml:id"><xsl:attribute name="id" select="@xml:id"/></xsl:if>
      <xsl:if test="@xml:lang"><xsl:attribute name="lang" select="@xml:lang"/></xsl:if>
      <xsl:apply-templates mode="base"/>
    </p>
  </xsl:template>

  <!-- Vers : chaque l est un bloc ; chaque lg un groupe ou une strophe.
       Un lb de transcription ne fait pas un vers. -->
  <xsl:template match="tei:lg" mode="base">
    <div class="strophe">
      <xsl:if test="@xml:id"><xsl:attribute name="id" select="@xml:id"/></xsl:if>
      <xsl:if test="@xml:lang"><xsl:attribute name="lang" select="@xml:lang"/></xsl:if>
      <xsl:apply-templates mode="base"/>
    </div>
  </xsl:template>
  <xsl:template match="tei:l" mode="base">
    <div>
      <xsl:attribute name="class" select="concat('vers',
        if (matches(string(@rend), '(^|\s)(indent|retrait)(\s|$)', 'i')) then ' retrait' else '',
        if (matches(string(@rend), '(^|\s)(centre|center)(\s|$)', 'i')) then ' centre' else '')"/>
      <xsl:if test="@xml:id"><xsl:attribute name="id" select="@xml:id"/></xsl:if>
      <xsl:if test="@xml:lang"><xsl:attribute name="lang" select="@xml:lang"/></xsl:if>
      <xsl:if test="$montrer-numeros-de-vers and @n">
        <span class="vers-numero"><xsl:value-of select="@n"/></span>
      </xsl:if>
      <xsl:apply-templates mode="base"/>
    </div>
  </xsl:template>

  <!-- Repères de ligne de l'aperçu (reperes-lignes). -->
  <xsl:function name="f:repere-ligne" as="element()?">
    <xsl:param name="lb" as="element()"/>
    <xsl:if test="$reperes-lignes and $temoin-de-base != '' and $lb/@edRef = concat('#', $temoin-de-base)">
      <a class="tei-line-marker" href="tei-line://base/INDEX">&#x2060;</a>
    </xsl:if>
  </xsl:function>
  <!-- Les <lb> de $e qui ne sont pas rendus dans le texte : hors de $rendus,
       la partie de $e que sa règle rend. -->
  <xsl:function name="f:lb-caches" as="element()*">
    <xsl:param name="e" as="element()"/>
    <xsl:param name="rendus" as="element()*"/>
    <xsl:sequence select="if ($reperes-lignes) then $e//tei:lb except $rendus//tei:lb else ()"/>
  </xsl:function>
  <!-- Leurs repères, avant ($avant) ou après la partie rendue, dans l'ordre
       du document. -->
  <xsl:function name="f:reperes-caches" as="element()*">
    <xsl:param name="e" as="element()"/>
    <xsl:param name="rendus" as="element()*"/>
    <xsl:param name="avant" as="xs:boolean"/>
    <xsl:sequence select="f:lb-caches($e, $rendus)[if ($avant) then exists($rendus) and . &lt;&lt; $rendus[1]
                                                   else empty($rendus) or not(. &lt;&lt; $rendus[1])]
                          ! f:repere-ligne(.)"/>
  </xsl:function>

  <xsl:template match="tei:caesura" mode="base">
    <span class="cesure" aria-label="{f:libelle('publication.caesura')}">&#x2003;</span>
  </xsl:template>

  <xsl:template match="tei:app" mode="base">
    <xsl:variable name="retenue" select="f:choix(.)" as="element()?"/>
    <!-- Les folios du témoin choisi dans les leçons non retenues (Varians
         0.9.3.4) : avant le texte s'ils précèdent tout texte de leur
         leçon, sinon après l'appel. -->
    <xsl:variable name="app" select="."/>
    <xsl:variable name="folios" select="f:folios-ecartes(., $retenue)"/>
    <xsl:apply-templates select="$folios[f:folio-en-tete(., $app)]" mode="base"/>
    <xsl:sequence select="f:reperes-caches(., $retenue, true())"/>
    <xsl:choose>
      <xsl:when test="exists($retenue)">
        <xsl:apply-templates select="$retenue/node()" mode="base"/>
      </xsl:when>
      <xsl:otherwise><span class="incertain"><xsl:value-of select="$f:non-disponible"/></span></xsl:otherwise>
    </xsl:choose>
    <xsl:sequence select="f:reperes-caches(., $retenue, false())"/>
    <xsl:call-template name="appel-de-note"/>
    <xsl:apply-templates select="$folios[not(f:folio-en-tete(., $app))]" mode="base"/>
  </xsl:template>

  <xsl:template match="tei:note" mode="base">
    <xsl:call-template name="appel-de-note"/>
    <xsl:sequence select="f:reperes-caches(., (), false())"/>
  </xsl:template>

  <xsl:template name="appel-de-note">
    <xsl:variable name="ancre" select="f:ancre(.)"/>
    <xsl:variable name="repere" select="f:repere(.)"/>
    <sup class="appel {if (f:critique(.)) then 'appel-apparat' else 'appel-note'}"><a id="ref-{$ancre}"
      href="#note-{$ancre}" aria-label="{f:libelle(if (f:critique(.)) then 'publication.critique.call_apparatus'
                                         else 'publication.critique.call_note', map {'n': $repere})}"><xsl:value-of
      select="$repere"/></a></sup>
  </xsl:template>

  <xsl:template name="imprimer-apparat">
    <xsl:param name="section" as="element()" required="yes"/>
    <xsl:variable name="appels" select="f:appels-de-section($section)"/>
    <xsl:if test="exists($appels)">
      <aside class="appareil" aria-label="{f:libelle('publication.critique.apparatus_notes')}">
        <xsl:if test="$appels[f:critique(.)]">
          <h3><xsl:value-of select="f:libelle('publication.critique.apparatus')"/></h3>
          <ol class="apparat">
            <xsl:for-each select="$appels[f:critique(.)]">
              <xsl:call-template name="entree"/>
            </xsl:for-each>
          </ol>
        </xsl:if>
        <xsl:if test="$appels[not(f:critique(.))]">
          <h3><xsl:value-of select="f:libelle('publication.critique.notes')"/></h3>
          <ol class="notes">
            <xsl:for-each select="$appels[not(f:critique(.))]">
              <xsl:call-template name="entree"/>
            </xsl:for-each>
          </ol>
        </xsl:if>
      </aside>
    </xsl:if>
  </xsl:template>

  <xsl:template name="entree">
    <xsl:variable name="ancre" select="f:ancre(.)"/>
    <li id="note-{$ancre}">
      <span class="repere"><xsl:value-of select="f:repere(.)"/></span>
      <span class="entree">
        <xsl:choose>
          <xsl:when test="self::tei:app">
            <xsl:call-template name="contenu-apparat"><xsl:with-param name="apparat" select="f:apparat(.)"/></xsl:call-template>
          </xsl:when>
          <xsl:when test="self::tei:choice">
            <xsl:call-template name="contenu-apparat"><xsl:with-param name="apparat" select="f:apparat-correction(.)"/></xsl:call-template>
          </xsl:when>
          <xsl:when test="f:subst-seul(.)">
            <xsl:call-template name="contenu-apparat"><xsl:with-param name="apparat" select="f:apparat-subst(.)"/></xsl:call-template>
          </xsl:when>
          <xsl:when test="self::tei:surplus or self::tei:del">
            <xsl:call-template name="contenu-apparat"><xsl:with-param name="apparat" select="f:apparat-surplus(.)"/></xsl:call-template>
          </xsl:when>
          <xsl:when test="self::tei:ref and f:lien(@target)">
            <span class="note-editoriale"><a href="{string(@target)}"><xsl:apply-templates mode="lecture"/></a></span>
          </xsl:when>
          <xsl:otherwise>
            <span class="note-editoriale"><xsl:apply-templates mode="lecture"/></span>
          </xsl:otherwise>
        </xsl:choose>
        <a class="retour" href="#ref-{$ancre}" aria-label="{f:libelle('publication.critique.back')}">↩</a>
      </span>
    </li>
  </xsl:template>

  <!-- « leçon ] variante sigles ; … ». La note d'un lemme, appelée dans le
       texte, n'y est pas répétée (Varians 0.9.3.4). -->
  <xsl:template name="contenu-apparat">
    <xsl:param name="apparat" as="map(*)"/>
    <xsl:if test="$apparat?lemme">
      <span class="lecon-retenue">
        <xsl:choose>
          <xsl:when test="exists($apparat?mot)"><xsl:value-of select="$apparat?mot"/></xsl:when>
          <xsl:when test="exists($apparat?retenue)"><xsl:apply-templates select="$apparat?retenue/node()" mode="lecture"><xsl:with-param name="dans-apparat" tunnel="yes" select="true()"/><xsl:with-param name="lemme" tunnel="yes" select="true()"/></xsl:apply-templates></xsl:when>
          <xsl:otherwise><i class="editeur"><xsl:value-of select="$f:non-disponible"/></i></xsl:otherwise>
        </xsl:choose>
      </span>
      <xsl:if test="array:size($apparat?variantes) gt 0">
        <xsl:text> ] </xsl:text>
        <xsl:if test="$apparat?mention != ''"><i class="editeur"><xsl:value-of select="f:mot-de-mention($apparat?mention)"/></i><span class="separateur"> ; </span></xsl:if>
      </xsl:if>
    </xsl:if>
    <xsl:for-each select="$apparat?variantes?*">
      <xsl:if test="position() gt 1"><span class="separateur"> ; </span></xsl:if>
      <span class="variantes">
        <xsl:choose>
          <xsl:when test="?genre = 'corr'"><xsl:call-template name="corr-ex"><xsl:with-param name="subst" select="?lecon"/></xsl:call-template></xsl:when>
          <xsl:when test="?genre = 'om'"><xsl:if test="not(f:omission-dite(?lecon))"><i class="editeur"><xsl:value-of select="$f:om"/></i></xsl:if><xsl:apply-templates select="?lecon//tei:note" mode="lecture"><xsl:with-param name="dans-apparat" tunnel="yes" select="true()"/><xsl:with-param name="lemme" tunnel="yes" select="false()"/></xsl:apply-templates></xsl:when>
          <xsl:otherwise><xsl:apply-templates select="(?lecon[self::tei:del], ?lecon[not(self::tei:del)]/node())" mode="lecture"><xsl:with-param name="montrer" tunnel="yes" select="?lecon"/><xsl:with-param name="dans-apparat" tunnel="yes" select="true()"/><xsl:with-param name="lemme" tunnel="yes" select="false()"/></xsl:apply-templates></xsl:otherwise>
        </xsl:choose>
      </span>
      <xsl:if test="?genre = 'add' and not(f:rature-seule(?lecon))"><xsl:text> </xsl:text><i class="editeur"><xsl:value-of select="normalize-space($f:add || ' ' || f:lieu-de-lecon(?lecon))"/></i></xsl:if>
      <xsl:if test="?sigles != ''"><xsl:text> </xsl:text><i class="temoin"><xsl:value-of select="?sigles"/></i></xsl:if>
      <xsl:if test="?suppression"><xsl:value-of select="if (?sigles = '') then ' ' else ', '"/><i class="editeur"><xsl:value-of select="$f:delevi"/></i></xsl:if>
    </xsl:for-each>
  </xsl:template>

  <!-- Rendu commun. Un élément TEI inconnu laisse passer son contenu :
       le document reste lisible et ne perd pas silencieusement son texte. -->
  <xsl:template match="tei:*" mode="base lecture" priority="-10">
    <xsl:apply-templates mode="#current"/>
  </xsl:template>
  <xsl:template match="text()" mode="lecture">
    <xsl:param name="montrer" tunnel="yes" as="element()?" select="()"/>
    <xsl:variable name="subst" select="f:subst-a-finir(., $montrer)"/>
    <xsl:variable name="flou" select="f:flou-a-finir(., $montrer)"/>
    <xsl:variable name="coupe" select="if ($subst or $flou) then string-length(f:lettres-de-fin(.)) else 0"/>
    <xsl:value-of select="substring(f:texte-net(.), 1, $coupe)"/>
    <xsl:if test="$subst"><xsl:call-template name="corr-ex"><xsl:with-param name="subst" select="$subst"/></xsl:call-template></xsl:if>
    <xsl:if test="$flou"><xsl:text> </xsl:text><xsl:value-of select="$f:incertain"/></xsl:if>
    <xsl:value-of select="substring(f:texte-net(.), $coupe + 1)"/>
  </xsl:template>
  <!-- <subst> : voir apparat-commun.xsl. -->
  <xsl:template match="tei:subst[f:subst-de-scribe(.)] | tei:del[f:rature-de-mot(.)]" mode="lecture">
    <xsl:param name="montrer" tunnel="yes" as="element()?" select="()"/>
    <xsl:apply-templates select="tei:add/node()" mode="lecture"/>
    <xsl:if test="f:corr-ex-en-ligne(., $montrer) and empty(f:fin-de-mot(.))">
      <xsl:call-template name="corr-ex"><xsl:with-param name="subst" select="."/></xsl:call-template>
    </xsl:if>
  </xsl:template>
  <xsl:template name="corr-ex">
    <xsl:param name="subst" as="element()"/>
    <xsl:if test="exists(f:lecon-de($subst))"><xsl:text> </xsl:text></xsl:if><i class="editeur"><xsl:value-of select="if (f:illisible($subst)) then $f:e-corr else $f:corr-ex"/></i>
    <xsl:if test="not(f:illisible($subst))">
      <xsl:text> </xsl:text><xsl:value-of select="f:debut-de-mot($subst)"/>
      <xsl:apply-templates select="f:avant-correction($subst)/node()" mode="lecture"/>
      <xsl:value-of select="f:lettres-de-fin(f:fin-de-mot($subst))"/>
    </xsl:if>
  </xsl:template>
  <xsl:template match="tei:subst[f:subst-de-scribe(.)] | tei:del[f:rature-de-mot(.)]" mode="base">
    <xsl:sequence select="f:reperes-caches(., tei:add[1], true())"/>
    <xsl:apply-templates select="f:avant-correction(.)//tei:pb | tei:add/node()" mode="base"/>
    <xsl:sequence select="f:reperes-caches(., tei:add[1], false())"/>
    <xsl:if test="f:subst-seul(.) and empty(f:fin-de-mot(.))"><xsl:call-template name="appel-de-note"/></xsl:if>
  </xsl:template>
  <xsl:template match="text()" mode="base">
    <!-- L'appel d'un <subst> dans un mot suit la fin du mot. -->
    <xsl:variable name="subst" select="f:subst-seul-a-finir(.)"/>
    <xsl:variable name="coupe" select="if ($subst) then string-length(f:lettres-de-fin(.)) else 0"/>
    <xsl:value-of select="substring(f:texte-etabli(.), 1, $coupe)"/>
    <xsl:for-each select="$subst"><xsl:call-template name="appel-de-note"/></xsl:for-each>
    <xsl:value-of select="substring(f:texte-etabli(.), $coupe + 1)"/>
  </xsl:template>
  <!-- Le texte d'une leçon retenue hors <lem>, et tout ce qu'elle contient :
       marqué, sans les blancs au bord de la leçon (V0.9.3.1). -->
  <xsl:template match="text()[ancestor::tei:rdg[ancestor::tei:app]]" mode="base">
    <xsl:variable name="s" select="f:texte-etabli(.)"/>
    <xsl:variable name="textes" select="ancestor::tei:rdg[ancestor::tei:app][last()]//text()
      [not(ancestor::tei:note)][f:dans-texte-etabli(.)][normalize-space()]"/>
    <xsl:variable name="debut" select="if (. is $textes[1])
      then string-length($s) - string-length(replace($s, '^\s+', '')) else 0"/>
    <xsl:variable name="fin" select="if (. is $textes[last()])
      then string-length($s) - string-length(replace($s, '\s+$', '')) else 0"/>
    <xsl:choose>
      <xsl:when test="normalize-space($s) = ''"><xsl:value-of select="$s"/></xsl:when>
      <xsl:otherwise>
        <xsl:value-of select="substring($s, 1, $debut)"/>
        <span class="hors-lemme"><xsl:value-of select="substring($s, $debut + 1, string-length($s) - $debut - $fin)"/></span>
        <xsl:value-of select="substring($s, string-length($s) - $fin + 1)"/>
      </xsl:otherwise>
    </xsl:choose>
  </xsl:template>
  <xsl:template match="tei:lem | tei:rdg | tei:rdgGrp | tei:cit | tei:seg | tei:anchor" mode="base lecture">
    <xsl:apply-templates mode="#current"/>
  </xsl:template>
  <xsl:template match="tei:quote | tei:q | tei:said" mode="base">
    <xsl:choose>
      <xsl:when test="tei:p or tei:lg or tei:l or tei:sp">
        <blockquote class="citation-bloc"><xsl:apply-templates mode="base"/></blockquote>
      </xsl:when>
      <xsl:otherwise><span class="citation"><xsl:apply-templates mode="base"/></span></xsl:otherwise>
    </xsl:choose>
  </xsl:template>
  <!-- Dans l'apparat (dans-apparat), une leçon est en romain : l'italique y
       est réservé au texte de l'éditeur (V0.9.3.0). -->
  <xsl:template match="tei:quote | tei:q | tei:said" mode="lecture">
    <xsl:param name="dans-apparat" tunnel="yes" as="xs:boolean" select="false()"/>
    <xsl:choose>
      <xsl:when test="$dans-apparat"><xsl:apply-templates mode="lecture"/></xsl:when>
      <xsl:otherwise><span class="citation"><xsl:apply-templates mode="lecture"/></span></xsl:otherwise>
    </xsl:choose>
  </xsl:template>
  <!-- Les rendus d'un <hi> se cumulent (Varians 0.9.3.4) : italique, gras,
       souligné, petites capitales, exposant, indice. -->
  <xsl:template match="tei:hi | tei:emph" mode="base lecture">
    <xsl:param name="dans-apparat" tunnel="yes" as="xs:boolean" select="false()"/>
    <xsl:variable name="r" select="lower-case(string-join((@rend,@style), ' '))"/>
    <xsl:variable name="mots" select="tokenize($r, '[\s,;:]+')"/>
    <xsl:variable name="classes" as="xs:string*" select="
      (if ((matches($r, 'italic|italique') or self::tei:emph) and not($dans-apparat)) then 'italique' else (),
       if (matches($r, 'bold|gras')) then 'gras' else (),
       if (matches($r, 'underline|souligne')) then 'souligne' else (),
       if (matches($r, 'small-?caps|petites-capitales')) then 'petites-capitales' else (),
       if ($mots = ('sup', 'superscript', 'super', 'exposant')) then 'exposant' else (),
       if ($mots = ('sub', 'subscript', 'indice')) then 'indice' else ())"/>
    <xsl:choose>
      <xsl:when test="empty($classes)"><xsl:apply-templates mode="#current"/></xsl:when>
      <xsl:otherwise>
        <xsl:element name="{if ($classes = 'italique') then 'i' else if ($classes = 'gras') then 'b' else 'span'}">
          <xsl:attribute name="class" select="string-join($classes, ' ')"/>
          <xsl:apply-templates mode="#current"/>
        </xsl:element>
      </xsl:otherwise>
    </xsl:choose>
  </xsl:template>
  <xsl:template match="tei:title | tei:foreign" mode="base lecture">
    <xsl:param name="dans-apparat" tunnel="yes" as="xs:boolean" select="false()"/>
    <xsl:choose>
      <xsl:when test="$dans-apparat"><xsl:apply-templates mode="#current"/></xsl:when>
      <xsl:otherwise><i class="italique"><xsl:apply-templates mode="#current"/></i></xsl:otherwise>
    </xsl:choose>
  </xsl:template>
  <xsl:template match="tei:ref" mode="base lecture">
    <xsl:variable name="biblique" select="exists(parent::tei:cit) and f:biblique(parent::tei:cit)"/>
    <xsl:if test="$biblique"><xsl:text> </xsl:text></xsl:if>
    <span class="scripture-ref">
      <xsl:if test="$biblique">&lt;</xsl:if>
      <xsl:choose>
        <xsl:when test="f:lien(@target)">
          <a href="{string(@target)}"><xsl:apply-templates mode="#current"/></a>
        </xsl:when>
        <xsl:otherwise><xsl:apply-templates mode="#current"/></xsl:otherwise>
      </xsl:choose>
      <xsl:if test="$biblique">&gt;</xsl:if>
    </span>
  </xsl:template>
  <!-- Dans le texte établi, la référence d'une citation non biblique est
       une note : son appel seulement. -->
  <xsl:template match="tei:ref[f:ref-en-note(.)]" mode="base" priority="1">
    <xsl:call-template name="appel-de-note"/>
    <xsl:sequence select="f:reperes-caches(., (), false())"/>
  </xsl:template>
  <xsl:template match="tei:ptr" mode="base lecture">
    <xsl:if test="f:lien(@target)"><a href="{string(@target)}"><xsl:value-of select="f:libelle('publication.reference')"/></a></xsl:if>
  </xsl:template>
  <xsl:template match="tei:add" mode="lecture" priority="1">
    <xsl:param name="montrer" tunnel="yes" as="element()?" select="()"/>
    <xsl:next-match/>
    <xsl:if test="f:ajout-de-scribe(., $montrer)">
      <xsl:text> </xsl:text><i class="editeur"><xsl:value-of select="normalize-space($f:add || ' ' || f:lieu(.))"/></i>
    </xsl:if>
  </xsl:template>
  <xsl:template match="tei:unclear" mode="lecture" priority="1">
    <xsl:param name="montrer" tunnel="yes" as="element()?" select="()"/>
    <xsl:next-match/>
    <xsl:if test="f:flou-ici(., $montrer)"><xsl:text> </xsl:text><xsl:value-of select="$f:incertain"/></xsl:if>
  </xsl:template>
  <xsl:template match="tei:unclear" mode="base lecture">
    <span class="incertain" title="{f:libelle('publication.unclear')}"><xsl:apply-templates mode="#current"/></span>
  </xsl:template>
  <xsl:template match="tei:sic" mode="base lecture">
    <xsl:param name="dans-apparat" tunnel="yes" as="xs:boolean" select="false()"/>
    <xsl:choose>
      <!-- Dans l'apparat : la leçon en romain, suivie de « sic » en italique. -->
      <xsl:when test="$dans-apparat">
        <xsl:apply-templates mode="#current"/><xsl:text> </xsl:text><i class="editeur">sic</i>
      </xsl:when>
      <xsl:otherwise><span class="sic" title="{f:libelle('publication.sic')}"><xsl:apply-templates mode="#current"/></span></xsl:otherwise>
    </xsl:choose>
  </xsl:template>
  <xsl:template match="tei:choice" mode="lecture" priority="1">
    <xsl:param name="montrer" tunnel="yes" as="element()?" select="()"/>
    <xsl:choose>
      <xsl:when test="f:sic-en-ligne(., $montrer)">
        <xsl:apply-templates select="tei:sic[1]/node()" mode="lecture"/><xsl:text> </xsl:text><i class="editeur"><xsl:value-of select="$f:sic-pro"/></i><xsl:text> </xsl:text><xsl:apply-templates select="tei:corr[1]/node()" mode="lecture"/>
      </xsl:when>
      <xsl:otherwise><xsl:next-match/></xsl:otherwise>
    </xsl:choose>
  </xsl:template>
  <xsl:template match="tei:choice" mode="base lecture">
    <xsl:apply-templates select="(tei:corr,tei:reg,tei:expan,tei:sic,tei:orig,tei:abbr,*[1])[1]" mode="#current"/>
  </xsl:template>
  <xsl:template match="tei:choice" mode="base" priority="1">
    <xsl:variable name="forme" select="(tei:corr,tei:reg,tei:expan,tei:sic,tei:orig,tei:abbr,*[1])[1]"/>
    <xsl:sequence select="f:reperes-caches(., $forme, true())"/>
    <xsl:apply-templates select="$forme" mode="base"/>
    <xsl:sequence select="f:reperes-caches(., $forme, false())"/>
    <xsl:if test="f:corrige-seul(.)"><xsl:call-template name="appel-de-note"/></xsl:if>
  </xsl:template>
  <xsl:template match="tei:supplied" mode="base lecture">
    <span class="incertain">[<xsl:apply-templates mode="#current"/>]</span>
  </xsl:template>
  <xsl:template match="tei:gap" mode="base lecture">
    <span class="lacune"><xsl:value-of select="f:texte-gap(.)"/></span>
  </xsl:template>
  <xsl:template match="tei:add" mode="base lecture">
    <span class="ajout"><xsl:apply-templates mode="#current"/></span>
  </xsl:template>
  <!-- <surplus> : voir apparat-commun.xsl. « montrer » : la leçon retenue, quand
       elle est imprimée en entier, comme variante. Ses folios restent. -->
  <xsl:template match="tei:surplus | tei:del[f:rature(.)]" mode="base">
    <xsl:choose>
      <xsl:when test="f:retire(.)">
        <xsl:sequence select="f:reperes-caches(., (), false())"/>
        <xsl:if test="f:retire-seul(.)"><xsl:call-template name="appel-de-note"/></xsl:if>
        <xsl:apply-templates select=".//tei:pb" mode="base"/>
      </xsl:when>
      <xsl:otherwise><xsl:apply-templates mode="base"/></xsl:otherwise>
    </xsl:choose>
  </xsl:template>
  <xsl:template match="tei:surplus" mode="lecture">
    <xsl:param name="montrer" tunnel="yes" as="element()?" select="()"/>
    <xsl:if test="not(f:retire(.)) or f:lecon-de(.) is $montrer"><xsl:apply-templates mode="lecture"/></xsl:if>
  </xsl:template>
  <!-- <del> du scribe : « dux del. ». -->
  <xsl:template match="tei:del[f:rature(.)]" mode="lecture">
    <xsl:param name="montrer" tunnel="yes" as="element()?" select="()"/>
    <xsl:if test="not(f:retire(.)) or . is $montrer or f:lecon-de(.) is $montrer">
      <xsl:apply-templates mode="lecture"/><xsl:text> </xsl:text><i class="editeur"><xsl:value-of select="$f:del"/></i>
    </xsl:if>
  </xsl:template>
  <xsl:template match="tei:del" mode="base lecture">
    <span class="rature"><xsl:apply-templates mode="#current"/></span>
  </xsl:template>
  <xsl:template match="tei:space" mode="base lecture"><xsl:text> </xsl:text></xsl:template>
  <xsl:template match="tei:caesura" mode="lecture"><xsl:text> | </xsl:text></xsl:template>
  <xsl:template match="tei:lg" mode="lecture">
    <span class="groupe-vers-variant"><xsl:apply-templates mode="lecture"/></span>
  </xsl:template>
  <xsl:template match="tei:l" mode="lecture">
    <span class="vers-variant"><xsl:apply-templates mode="lecture"/></span>
  </xsl:template>
  <xsl:template match="tei:head | tei:p | tei:ab" mode="lecture">
    <span><xsl:apply-templates mode="lecture"/></span>
  </xsl:template>
  <!-- Liste (Varians 0.9.2.9) : numérotée si @rend contient « numbered »
       ou si @type vaut « ordered » ou « numbered », comme dans la feuille de
       l'aperçu ; son <head> est placé avant elle, hors de la liste HTML. -->
  <xsl:template match="tei:list" mode="base">
    <xsl:apply-templates select="tei:head" mode="base"/>
    <xsl:choose>
      <xsl:when test="@type = ('ordered', 'numbered') or tokenize(string(@rend)) = 'numbered'">
        <ol class="liste-tei"><xsl:apply-templates select="node() except tei:head" mode="base"/></ol>
      </xsl:when>
      <xsl:otherwise>
        <ul class="liste-tei"><xsl:apply-templates select="node() except tei:head" mode="base"/></ul>
      </xsl:otherwise>
    </xsl:choose>
  </xsl:template>
  <xsl:template match="tei:item" mode="base">
    <li><xsl:apply-templates mode="base"/></li>
  </xsl:template>
  <xsl:template match="tei:label" mode="base"><strong><xsl:apply-templates mode="base"/></strong></xsl:template>
  <!-- Tableau (Varians 0.9.3.0) : son <head> en légende ; une cellule
       @role="label", ou d'une ligne @role="label", en en-tête ; @cols et
       @rows fusionnent les cellules. -->
  <xsl:template match="tei:table" mode="base">
    <table class="tableau-tei">
      <xsl:if test="tei:head"><caption><xsl:apply-templates select="tei:head[1]/node()" mode="base"/></caption></xsl:if>
      <tbody><xsl:apply-templates select="node() except tei:head" mode="base"/></tbody>
    </table>
  </xsl:template>
  <xsl:template match="tei:row" mode="base"><tr><xsl:apply-templates mode="base"/></tr></xsl:template>
  <xsl:template match="tei:cell" mode="base">
    <xsl:element name="{if ((@role, ../@role)[1] = 'label') then 'th' else 'td'}">
      <xsl:if test="number(@cols) gt 1"><xsl:attribute name="colspan" select="normalize-space(@cols)"/></xsl:if>
      <xsl:if test="number(@rows) gt 1"><xsl:attribute name="rowspan" select="normalize-space(@rows)"/></xsl:if>
      <xsl:apply-templates mode="base"/>
    </xsl:element>
  </xsl:template>
  <xsl:template match="tei:sp" mode="base"><div class="discours"><xsl:apply-templates mode="base"/></div></xsl:template>
  <xsl:template match="tei:speaker" mode="base"><span class="locuteur"><xsl:apply-templates mode="base"/></span></xsl:template>
  <xsl:template match="tei:stage" mode="base"><span class="didascalie">(<xsl:apply-templates mode="base"/>)</span></xsl:template>
  <!-- Une didascalie entre deux blocs (répliques, vers…) est un bloc (V0.9.3.1). -->
  <xsl:template match="tei:stage[parent::tei:sp or parent::tei:spGrp or parent::tei:lg or parent::tei:body
                       or parent::tei:front or parent::tei:back or parent::tei:*[matches(local-name(), '^div[1-7]?$')]]"
                mode="base">
    <div class="didascalie">(<xsl:apply-templates mode="base"/>)</div>
  </xsl:template>
  <xsl:template match="tei:figure" mode="base">
    <figure class="illustration"><xsl:apply-templates mode="base"/>
      <xsl:if test="tei:figDesc"><figcaption><xsl:apply-templates select="tei:figDesc/node()" mode="base"/></figcaption></xsl:if>
    </figure>
  </xsl:template>
  <xsl:template match="tei:figDesc" mode="base"/>
  <!-- Une entrée d'index n'est pas du texte ; cette page n'imprime pas d'index. -->
  <xsl:template match="tei:index | tei:divGen" mode="base lecture"/>
  <xsl:template match="tei:graphic[parent::tei:figure]" mode="base">
    <img src="{string(@url)}" alt="{normalize-space(string(../tei:figDesc))}"/>
  </xsl:template>

  <!-- Sauts de ligne : une coupure par groupe de <lb> contigus (voir
       apparat-commun.xsl) ; avec sauts-lb, celle du témoin choisi est un
       saut de ligne. -->
  <xsl:template match="tei:lb" mode="base">
    <xsl:sequence select="f:repere-ligne(.)"/>
    <xsl:variable name="groupe" select="f:lb-groupe(.)"/>
    <xsl:choose>
      <xsl:when test="not(. is $groupe[1]) or $groupe/@break = 'no'"/>
      <xsl:when test="$sauts-lb and exists($groupe[f:folio-montre(.)])"><br class="saut-ligne-manuscrit"/></xsl:when>
      <xsl:otherwise><xsl:text> </xsl:text></xsl:otherwise>
    </xsl:choose>
  </xsl:template>
  <xsl:template match="tei:lb" mode="lecture">
    <xsl:if test="f:lb-espace(.)"><xsl:text> </xsl:text></xsl:if>
  </xsl:template>
  <xsl:template match="tei:pb" mode="base">
    <xsl:if test="$montrer-folios and f:folio-montre(.)">
      <span class="folio" title="{f:libelle('publication.folio')}"><xsl:value-of select="f:folio(.)"/></span>
    </xsl:if>
  </xsl:template>
  <xsl:template match="tei:pb" mode="lecture"/>
  <xsl:template match="tei:milestone" mode="base">
    <span class="jalon">⟨<xsl:value-of select="@unit"/><xsl:if test="@n"> <xsl:value-of select="@n"/></xsl:if>⟩</span>
  </xsl:template>
  <xsl:template match="tei:milestone" mode="lecture"/>

  <!-- Lacunes : rien dans le texte établi ; dans l'apparat, « lacuna
       incipit » ou « lacuna desinit », avec les témoins de la balise s'ils
       ne sont pas ceux de sa leçon. -->
  <xsl:template match="tei:lacunaStart | tei:lacunaEnd" mode="base"/>
  <xsl:template match="tei:lacunaStart | tei:lacunaEnd" mode="lecture">
    <i class="editeur">
      <xsl:value-of select="if (self::tei:lacunaStart) then $f:lacuna-incipit else $f:lacuna-desinit"/>
      <xsl:if test="f:sigles-lacune(.) != ''"><xsl:text> </xsl:text><xsl:value-of select="f:sigles-lacune(.)"/></xsl:if>
    </i>
  </xsl:template>

  <xsl:template match="tei:app" mode="lecture">
    <xsl:param name="dans-apparat" tunnel="yes" as="xs:boolean" select="false()"/>
    <xsl:variable name="retenue" select="f:choix(.)"/>
    <xsl:choose>
      <xsl:when test="exists($retenue)"><xsl:apply-templates select="$retenue/node()" mode="lecture"/></xsl:when>
      <xsl:otherwise><i class="editeur"><xsl:value-of select="$f:non-disponible"/></i></xsl:otherwise>
    </xsl:choose>
    <!-- Dans une note, l'apparat n'a pas d'appel : son entrée suit entre
         crochets, comme dans le DOCX (Varians 0.9.3.4). -->
    <xsl:if test="not($dans-apparat) and ancestor::tei:note">
      <xsl:variable name="apparat" select="f:apparat(.)"/>
      <xsl:if test="array:size($apparat?variantes) gt 0">
        <xsl:text> [</xsl:text>
        <xsl:call-template name="contenu-apparat"><xsl:with-param name="apparat" select="$apparat"/></xsl:call-template>
        <xsl:text>]</xsl:text>
      </xsl:if>
    </xsl:if>
  </xsl:template>
  <!-- Une note dans une leçon : telle quelle, sans parenthèses ; pas dans le lemme d'une
       entrée, où elle a son propre appel. -->
  <xsl:template match="tei:note" mode="lecture">
    <xsl:param name="lemme" tunnel="yes" as="xs:boolean" select="false()"/>
    <xsl:if test="not($lemme)">
      <xsl:choose>
        <xsl:when test="f:note-de-lecon(.)">
          <span class="commentaire"><xsl:text> </xsl:text><xsl:apply-templates mode="lecture"><xsl:with-param name="dans-apparat" tunnel="yes" select="false()"/></xsl:apply-templates><xsl:value-of select="f:apres-note-de-lecon(.)"/></span>
        </xsl:when>
        <xsl:otherwise><span class="commentaire"> (<xsl:apply-templates mode="lecture"><xsl:with-param name="dans-apparat" tunnel="yes" select="false()"/></xsl:apply-templates>)</span></xsl:otherwise>
      </xsl:choose>
    </xsl:if>
  </xsl:template>

</xsl:stylesheet>
