<?xml version="1.0" encoding="UTF-8"?>
<!-- La page HTML de la documentation de TEI4Print, tirée de l'ODD (packaging/tei4print.py). -->
<xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" xmlns:tei="http://www.tei-c.org/ns/1.0"
  xmlns:ex="http://www.tei-c.org/ns/Examples" xmlns="http://www.w3.org/1999/xhtml" exclude-result-prefixes="#all">
  <xsl:output method="html" html-version="5" encoding="UTF-8" indent="no"/>
  <xsl:strip-space elements="tei:body tei:div tei:list tei:elementSpec tei:attList"/>

  <xsl:template match="/">
    <html lang="fr">
      <head>
        <meta charset="utf-8"/><meta name="viewport" content="width=device-width, initial-scale=1"/>
        <title>TEI4Print</title>
        <style>
:root{--fond:#fff;--texte:#1d2329;--doux:#5b6670;--trait:#d9dee3;--code:#f4f6f8;--accent:#1f5f8b;--refus:#a4262c;--balise:#1f5f8b;--valeur:#8a4b08}
@media(prefers-color-scheme:dark){:root{--fond:#15191d;--texte:#e3e7ea;--doux:#9aa5ae;--trait:#333b43;--code:#1e242a;--accent:#7fbce6;--refus:#f08a8a;--balise:#7fbce6;--valeur:#e0aa6a}}
body{margin:0 auto;max-width:48rem;padding:2rem 1rem 5rem;background:var(--fond);color:var(--texte);font:1rem/1.6 system-ui,sans-serif;overflow-wrap:break-word}
h1{margin:0;font-size:2rem}h1+p{margin-top:.2rem;color:var(--doux)}h2{margin:3.5rem 0 1rem;padding-top:1rem;border-top:2px solid var(--trait);font-size:1.5rem}h3{margin:2.4rem 0 .4rem;font-size:1.1rem}
a{color:var(--accent)}nav ul{columns:2;padding-left:1.1rem;margin:.2rem 0 1rem}nav strong{display:block;margin-top:.6rem}@media(max-width:34rem){nav ul{columns:1}}
code{font:.88em/1.5 ui-monospace,Consolas,monospace}pre{margin:1rem 0 0;padding:.7rem .9rem;background:var(--code);border-radius:6px 6px 0 0;white-space:pre-wrap}pre code{font-size:.84rem}
.b{color:var(--balise)}.v{color:var(--valeur)}
.rendu{margin:0 0 1rem;padding:.6rem .9rem;border:1px solid var(--trait);border-top:0;border-radius:0 0 6px 6px;font-family:Georgia,'Times New Roman',serif}
.rendu p{margin:.15rem 0}.rendu span{display:inline-block;min-width:5.2rem;font:.78rem system-ui,sans-serif;color:var(--doux)}
.refus{margin:0 0 1rem;padding:.5rem .9rem;border:1px solid var(--trait);border-top:0;border-radius:0 0 6px 6px;font-size:.92rem}.refus strong{color:var(--refus)}
.table{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:.92rem}td,th{padding:.4rem .6rem .4rem 0;border-bottom:1px solid var(--trait);text-align:left;vertical-align:top}
        </style>
      </head>
      <body>
        <h1>TEI4Print</h1>
        <p><xsl:value-of select="//tei:titleStmt/tei:title[2]"/> · <xsl:value-of select="//tei:edition"/></p>
        <nav>
          <xsl:for-each select="//tei:body/tei:div[tei:div]">
            <strong><xsl:value-of select="tei:head"/></strong>
            <ul><xsl:for-each select="tei:div"><li><a href="#{@xml:id}"><xsl:value-of select="tei:head"/></a></li></xsl:for-each></ul>
          </xsl:for-each>
          <strong><a href="#schema">Le schéma</a></strong>
        </nav>
        <xsl:apply-templates select="//tei:body/tei:div"/>
      </body>
    </html>
  </xsl:template>

  <xsl:template match="tei:div"><section id="{@xml:id}"><xsl:apply-templates/></section></xsl:template>
  <xsl:template match="tei:body/tei:div/tei:head"><h2><xsl:apply-templates/></h2></xsl:template>
  <xsl:template match="tei:div/tei:div/tei:head"><h3><xsl:apply-templates/></h3></xsl:template>
  <xsl:template match="tei:p"><p><xsl:apply-templates/></p></xsl:template>
  <xsl:template match="tei:hi"><em><xsl:apply-templates/></em></xsl:template>
  <xsl:template match="tei:gi | tei:tag"><code>&lt;<xsl:value-of select="."/>&gt;</code></xsl:template>
  <xsl:template match="tei:att"><code>@<xsl:value-of select="."/></code></xsl:template>
  <xsl:template match="tei:val | tei:code"><code><xsl:value-of select="."/></code></xsl:template>

  <xsl:template match="ex:egXML"><pre><code><xsl:apply-templates mode="exemple"/></code></pre></xsl:template>
  <xsl:template match="ex:egXML/text()[1][not(preceding-sibling::*)]" mode="exemple"><xsl:value-of select="replace(., '^\n', '')"/></xsl:template>
  <xsl:template match="ex:*" mode="exemple">
    <span class="b">&lt;<xsl:value-of select="local-name()"/></span>
    <xsl:for-each select="@*"><xsl:text> </xsl:text><xsl:value-of select="name()"/>=<span class="v">"<xsl:value-of select="."/>"</span></xsl:for-each>
    <xsl:choose>
      <xsl:when test="node()"><span class="b">&gt;</span><xsl:apply-templates mode="exemple"/><span class="b">&lt;/<xsl:value-of select="local-name()"/>&gt;</span></xsl:when>
      <xsl:otherwise><span class="b">/&gt;</span></xsl:otherwise>
    </xsl:choose>
  </xsl:template>
  <xsl:template match="tei:list[@type = 'rendu']">
    <div class="rendu"><xsl:for-each select="tei:item"><p><span><xsl:value-of select="upper-case(substring(@n, 1, 1)) || substring(@n, 2)"/></span><xsl:apply-templates/></p></xsl:for-each></div>
  </xsl:template>
  <xsl:template match="tei:note">
    <div class="refus"><strong><xsl:value-of select="if (@type = 'alerte') then 'Avertissement. ' else 'Refusé. '"/></strong><xsl:apply-templates/><xsl:if test="not(ends-with(., '.'))">.</xsl:if></div>
  </xsl:template>

  <xsl:template match="tei:schemaSpec">
    <div class="table"><table>
      <thead><tr><th>Élément</th><th>Sens</th><th>Attributs</th></tr></thead>
      <tbody>
        <xsl:for-each select="tei:elementSpec">
          <xsl:sort select="@ident" lang="fr"/>
          <tr><td><code>&lt;<xsl:value-of select="@ident"/>&gt;</code></td><td><xsl:value-of select="tei:desc"/></td>
            <td><xsl:for-each select="tei:attList/tei:attDef[not(@mode = 'delete')]">
              <xsl:if test="position() > 1"><br/></xsl:if><code>@<xsl:value-of select="@ident"/></code><xsl:if test="@usage = 'req'"> (obligatoire)</xsl:if>
              <xsl:text> : </xsl:text><xsl:value-of select="tei:desc"/>
              <xsl:if test="tei:valList"><xsl:text> </xsl:text><xsl:for-each select="tei:valList/tei:valItem"><xsl:if test="position() > 1">, </xsl:if><code><xsl:value-of select="@ident"/></code></xsl:for-each></xsl:if>
            </xsl:for-each></td></tr>
        </xsl:for-each>
      </tbody>
    </table></div>
  </xsl:template>
</xsl:stylesheet>
