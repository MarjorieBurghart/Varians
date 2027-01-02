<?xml version="1.0" encoding="UTF-8"?>
<!--
  Édition pour InDesign : le document intermédiaire dont idml.py fait
  un fichier IDML. Scénario Saxon, XSLT 3.0.

  Cette feuille importe edition-latex.xsl et s'arrête avant sa passe 3 : même
  texte établi, mêmes conventions d'apparat, mêmes index, mêmes paramètres.
  Seule l'écriture change. InDesign ne sait pas renvoyer à une ligne : idml.py
  met au début (debut) et à la fin (note) d'un passage annoté des repères que
  lit varians-apparat.jsx, ou fait de chaque entrée une note de bas de page.

  Les textes en attributs (@tex, @lemme, @entree) gardent les quelques
  commandes LaTeX de edition-latex.xsl ; idml.py les lit.
-->
<xsl:stylesheet version="3.0"
  xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
  xmlns:xs="http://www.w3.org/2001/XMLSchema"
  xmlns:tei="http://www.tei-c.org/ns/1.0"
  xmlns:f="urn:varians:apparat"
  exclude-result-prefixes="#all">

  <xsl:import href="edition-latex.xsl"/>
  <xsl:output method="xml" encoding="UTF-8" indent="no"/>

  <!-- Un folio en marge serait un bloc ancré : il est dans le texte. -->
  <xsl:param name="folios" as="xs:string" select="'texte'"/>
  <xsl:param name="police" as="xs:string" select="'Minion Pro'"/>
  <!-- L'apparat et les sources : lignes (repères pour varians-apparat.jsx) ou
       notes (notes de bas de page d'InDesign). -->
  <xsl:param name="apparat-indesign" as="xs:string" select="'lignes'"/>

  <xsl:template match="/">
    <xsl:call-template name="f:verifier"/>
    <xsl:call-template name="f:verifier-index"/>
    <xsl:variable name="plat" as="element()*">
      <xsl:apply-templates select="/tei:TEI/tei:text | /tei:teiCorpus//tei:TEI/tei:text" mode="plat"/>
    </xsl:variable>
    <xsl:variable name="mesures" select="tokenize($f:format, 'x')"/>
    <edition titre="{$f:titre}" langue="{$f:code-langue}" police="{$police}"
      largeur="{$mesures[1]}" hauteur="{$mesures[2]}" recto-verso="{$recto-verso}"
      marge-interieure="{$marge-interieure + $marge-reliure}" marge-exterieure="{$marge-exterieure}"
      marge-haut="{$marge-haut}" marge-bas="{$marge-bas}" corps="{$corps}" interligne="{$interligne}"
      premiere-page="{$premiere-page}" notes-par-page="{$notes-par-page}"
      style-titres="{$style-titres}" taille-titres="{$taille-titres}" alignement-titres="{$alignement-titres}"
      espace-avant-titres="{$espace-avant-titres}" espace-apres-titres="{$espace-apres-titres}"
      espace-paragraphes="{$espace-paragraphes}" taille-titre="{$taille-titre}" style-titre="{$style-titre}" apparat="{$apparat-indesign}"
      numerotation-lignes="{$numerotation-lignes}" pas-lignes="{$pas-lignes}" premier-numero-ligne="{$premier-numero-ligne}"
      marge-lignes="{$marge-lignes}" numero-ligne-unique="{$numero-ligne-unique}" numeros-gras="{$numeros-gras}"
      separateur-entrees="{$separateur-entrees}" espace-avant-apparat="{$espace-avant-apparat}"
      espace-avant-sources="{$espace-avant-sources}" appels-notes="{$appels-notes}"
      separateur-lemme="{(map {'crochet': '&#xA0;]', 'deux-points': ':', 'aucun': ''}($separateur-lemme), '&#xA0;' || $separateur-lemme)[1]}">
      <xsl:if test="$imprimer-titre and $f:titre != ''">
        <titre><xsl:value-of select="if ($style-titre = 'capitales') then upper-case($f:titre) else $f:titre"/></titre>
        <xsl:for-each select="/*/tei:teiHeader/tei:fileDesc/tei:titleStmt/(tei:author | tei:editor)[normalize-space()]">
          <auteur><xsl:value-of select="normalize-space(.)"/></auteur>
        </xsl:for-each>
      </xsl:if>
      <xsl:variable name="temoins" select="/*/tei:teiHeader//tei:listWit//tei:witness[@xml:id]"/>
      <xsl:if test="$liste-temoins and exists($temoins)">
        <temoins titre="{f:libelle('publication.critique.sigla')}">
          <xsl:for-each select="$temoins">
            <xsl:variable name="sigles" select="f:sigle(string(@xml:id)), string(@xml:id)"/>
            <xsl:variable name="marques" select="descendant::tei:idno[@type = 'siglum'] | descendant::*[normalize-space() = $sigles]"/>
            <temoin sigle="{$sigles[1]}"><xsl:value-of select="normalize-space(string-join(
              descendant::text()[empty(ancestor::* intersect $marques)], ''))"/></temoin>
          </xsl:for-each>
        </temoins>
      </xsl:if>
      <xsl:for-each select="$f:index"><index nom="{?nom}" titre="{?titre}"/></xsl:for-each>
      <xsl:apply-templates select="f:blocs($plat)" mode="idml"/>
    </edition>
  </xsl:template>

  <xsl:mode name="idml" on-no-match="shallow-skip"/>
  <xsl:template match="f:bloc" mode="idml">
    <bloc type="{@type}" groupe="{@groupe}" avant="{@avant}"><xsl:apply-templates mode="idml"/></bloc>
  </xsl:template>
  <xsl:template match="f:t" mode="idml"><t s="{@s}"><xsl:value-of select="."/></t></xsl:template>
  <xsl:template match="f:o" mode="idml"><o><xsl:value-of select="."/></o></xsl:template>
  <xsl:template match="f:x" mode="idml"><x tex="{@tex}" colle="{exists(@colle)}"/></xsl:template>
  <xsl:template match="f:n" mode="idml"><note genre="editeur" tex="{@tex}"/></xsl:template>
  <xsl:template match="f:i" mode="idml"><i index="{@index}" tex="{(@tex, f:tex-index(.))[1]}"/></xsl:template>
  <xsl:template match="f:d" mode="idml"><debut n="{@n}"/></xsl:template>
  <!-- Le mot voisin d'une addition : comme f:tex-bloc. -->
  <xsl:template match="f:f" mode="idml">
    <xsl:variable name="addition" select="@addition = 'true'"/>
    <xsl:variable name="precedent" select="if ($addition) then f:mots(string-join(preceding-sibling::f:t/@m, ''))[last()] else ()"/>
    <xsl:variable name="suivant" select="if ($addition and empty($precedent)) then f:mots(string-join(following-sibling::f:t/@m, ''))[1] else ()"/>
    <note genre="{map {'A': 'apparat', 'B': 'source', 'C': 'bible'}(string(@etage))}" n="{@n}"
          lemme="{if ($addition) then f:tex(($precedent, $suivant)[1]) else @lemme}"
          tex="{if (exists($suivant)) then @avant else @entree}"/>
  </xsl:template>
</xsl:stylesheet>
