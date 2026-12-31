<?xml version="1.0" encoding="UTF-8"?>
<!--
  Index des sources bibliques, dans l'ordre de la Vulgate : la table des
  livres et la lecture des références. Incluse par edition-latex.xsl.

  Le principe (une clé de tri par livre, par chapitre et par verset) et l'ordre
  des livres sont ceux de Marjorie Burghart pour la « Summa Guiotina ».

  Une référence est lue :
  - dans les attributs, <bibl type="Rm" subtype="15" n="31"> (livre, chapitre,
    versets) ;
  - sinon dans @cRef, ou dans le texte : « Mt. 22:21, uel Mc. 12:17 »,
    « I Cor. 4, 2 », « Prov. XIX, 3 », « Ps. 84, 2 ; 94, 7 », « Mt 4:3 et 6 ».

  Une liste de livres dans le <sourceDesc> du document, <list><item n="Gn"
  sortKey="01">Genesis</item>…</list>, remplace les noms et l'ordre.
-->
<xsl:stylesheet version="3.0"
  xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
  xmlns:xs="http://www.w3.org/2001/XMLSchema"
  xmlns:map="http://www.w3.org/2005/xpath-functions/map"
  xmlns:tei="http://www.tei-c.org/ns/1.0"
  xmlns:f="urn:varians:apparat"
  exclude-result-prefixes="#all">

  <!-- @formes : le code et les abréviations reconnues, en minuscules, sans
       accent ni point ni espace. @chapitres : au-delà, la référence est
       signalée (Vulgate, ou le nombre le plus grand des usages). -->
  <xsl:variable name="f:livres" as="element(livre)+">
    <livre code="Gn" chapitres="50" la="Genesis" fr="Genèse" en="Genesis"
           formes="gn gen genes ge genese"/>
    <livre code="Ex" chapitres="40" la="Exodus" fr="Exode" en="Exodus"
           formes="ex exo exod exode"/>
    <livre code="Lv" chapitres="27" la="Leviticus" fr="Lévitique" en="Leviticus"
           formes="lv lev levit levitique"/>
    <livre code="Nm" chapitres="36" la="Numeri" fr="Nombres" en="Numbers"
           formes="nm num nu nb nomb nombres numbers"/>
    <livre code="Dt" chapitres="34" la="Deuteronomium" fr="Deutéronome" en="Deuteronomy"
           formes="dt deut deuter deuteronome deuteronomy"/>
    <livre code="Ios" chapitres="24" la="Iosue" fr="Josué" en="Joshua"
           formes="ios iosue jos josue joshua josh"/>
    <livre code="Idc" chapitres="21" la="Iudicum" fr="Juges" en="Judges"
           formes="idc iudic iudicum judic judicum jg juges jdc judg judges"/>
    <livre code="Rt" chapitres="4" la="Ruth" fr="Ruth" en="Ruth"
           formes="rt ru"/>
    <livre code="1Rg" chapitres="31" la="Regum I" fr="1 Samuel (1 Rois)" en="1 Samuel (1 Kings)"
           formes="1rg 1reg 1regum 1sam 1s 1sm 1samuel 1samuelis"/>
    <livre code="2Rg" chapitres="24" la="Regum II" fr="2 Samuel (2 Rois)" en="2 Samuel (2 Kings)"
           formes="2rg 2reg 2regum 2sam 2s 2sm 2samuel 2samuelis"/>
    <livre code="3Rg" chapitres="22" la="Regum III" fr="1 Rois (3 Rois)" en="1 Kings (3 Kings)"
           formes="3rg 3reg 3regum 1r 1rois 1kgs 1kings"/>
    <livre code="4Rg" chapitres="25" la="Regum IV" fr="2 Rois (4 Rois)" en="2 Kings (4 Kings)"
           formes="4rg 4reg 4regum 2r 2rois 2kgs 2kings"/>
    <livre code="1Par" chapitres="29" la="Paralipomenon I" fr="1 Chroniques" en="1 Chronicles"
           formes="1par 1paral 1paralip 1paralipomenon 1ch 1chr 1chron 1chroniques 1chronicles"/>
    <livre code="2Par" chapitres="36" la="Paralipomenon II" fr="2 Chroniques" en="2 Chronicles"
           formes="2par 2paral 2paralip 2paralipomenon 2ch 2chr 2chron 2chroniques 2chronicles"/>
    <livre code="1Esr" chapitres="10" la="Esdrae I" fr="Esdras" en="Ezra"
           formes="1esr 1esd 1esdr 1esdrae 1esdras esd esdr esr esdras ezra"/>
    <livre code="2Esr" chapitres="13" la="Esdrae II (Nehemias)" fr="Néhémie" en="Nehemiah"
           formes="2esr 2esd 2esdr 2esdrae 2esdras ne neh nehem nehemias nehemie nehemiah"/>
    <livre code="3Esr" chapitres="9" la="Esdrae III" fr="3 Esdras" en="3 Esdras"
           formes="3esr 3esd 3esdr 3esdrae 3esdras"/>
    <livre code="4Esr" chapitres="16" la="Esdrae IV" fr="4 Esdras" en="4 Esdras"
           formes="4esr 4esd 4esdr 4esdrae 4esdras"/>
    <livre code="Tb" chapitres="14" la="Tobias" fr="Tobie" en="Tobit"
           formes="tb tob tobias tobie tobit"/>
    <livre code="Idt" chapitres="16" la="Iudith" fr="Judith" en="Judith"
           formes="idt iudith judith jdt judt"/>
    <livre code="Est" chapitres="16" la="Esther" fr="Esther" en="Esther"
           formes="est esth esther"/>
    <livre code="Iob" chapitres="42" la="Iob" fr="Job" en="Job"
           formes="iob job jb"/>
    <livre code="Ps" chapitres="151" la="Psalmi" fr="Psaumes" en="Psalms"
           formes="ps psal psalm psalmus psalmi psalmo psalmos psaume psaumes psalms pss"/>
    <livre code="Prv" chapitres="31" la="Proverbia" fr="Proverbes" en="Proverbs"
           formes="prv pr prov prou prouer prover proverb prouerb proverbia prouerbia proverbes proverbs"/>
    <livre code="Ecl" chapitres="12" la="Ecclesiastes" fr="Ecclésiaste" en="Ecclesiastes"
           formes="ecl eccl eccle eccles ecclesiastes ecclesiaste qo qoh"/>
    <livre code="Ct" chapitres="8" la="Canticum Canticorum" fr="Cantique des cantiques" en="Song of Songs"
           formes="ct cant cantic canticum cantique canticorum cantiques song"/>
    <livre code="Sap" chapitres="19" la="Sapientia" fr="Sagesse" en="Wisdom"
           formes="sap sapient sapientia sg sag sagesse wis wisd wisdom"/>
    <livre code="Eccli" chapitres="52" la="Ecclesiasticus" fr="Siracide (Ecclésiastique)" en="Sirach (Ecclesiasticus)"
           formes="eccli ecclus ecclesiastic ecclesiasticus ecclesiastique sir si siracide sirach"/>
    <livre code="Is" chapitres="66" la="Isaias" fr="Isaïe" en="Isaiah"
           formes="is isa ys ysa ysai isai isaias ysaias isaie isaiah"/>
    <livre code="Ier" chapitres="52" la="Ieremias" fr="Jérémie" en="Jeremiah"
           formes="ier ierem ieremias jer jr jerem jeremias jeremie jeremiah"/>
    <livre code="Lm" chapitres="5" la="Lamentationes" fr="Lamentations" en="Lamentations"
           formes="lm lam lament tren thren lamentationes lamentations"/>
    <livre code="Bar" chapitres="6" la="Baruch" fr="Baruch" en="Baruch"
           formes="bar ba baruc"/>
    <livre code="Ez" chapitres="48" la="Ezechiel" fr="Ézéchiel" en="Ezekiel"
           formes="ez eze ezech ezec ezek ezekiel"/>
    <livre code="Dn" chapitres="14" la="Daniel" fr="Daniel" en="Daniel"
           formes="dn dan"/>
    <livre code="Os" chapitres="14" la="Osee" fr="Osée" en="Hosea"
           formes="os ose hos hosea"/>
    <livre code="Ioel" chapitres="4" la="Ioel" fr="Joël" en="Joel"
           formes="ioel joel jl"/>
    <livre code="Am" chapitres="9" la="Amos" fr="Amos" en="Amos"
           formes="am amo"/>
    <livre code="Abd" chapitres="1" la="Abdias" fr="Abdias" en="Obadiah"
           formes="abd ab abdias ob obad obadiah"/>
    <livre code="Ion" chapitres="4" la="Ionas" fr="Jonas" en="Jonah"
           formes="ion ionas jon jonas jonah"/>
    <livre code="Mich" chapitres="7" la="Micheas" fr="Michée" en="Micah"
           formes="mich mi mic micheas michee micah"/>
    <livre code="Na" chapitres="3" la="Nahum" fr="Nahum" en="Nahum"
           formes="na nah naum"/>
    <livre code="Hab" chapitres="3" la="Habacuc" fr="Habacuc" en="Habakkuk"
           formes="hab ha abac abacuc habac habakkuk"/>
    <livre code="So" chapitres="3" la="Sophonias" fr="Sophonie" en="Zephaniah"
           formes="so soph sophon sophonias sophonie zeph zephaniah"/>
    <livre code="Agg" chapitres="2" la="Aggaeus" fr="Aggée" en="Haggai"
           formes="agg ag aggaeus aggeus aggee hag haggai"/>
    <livre code="Za" chapitres="14" la="Zacharias" fr="Zacharie" en="Zechariah"
           formes="za zac zach zachar zacharias zacharie zech zechariah"/>
    <livre code="Mal" chapitres="4" la="Malachias" fr="Malachie" en="Malachi"
           formes="mal ml malach malachias malachie malachi"/>
    <livre code="1Mcc" chapitres="16" la="Machabaeorum I" fr="1 Maccabées" en="1 Maccabees"
           formes="1mcc 1mac 1mach 1macc 1m 1machabaeorum 1machabeorum 1maccabees"/>
    <livre code="2Mcc" chapitres="15" la="Machabaeorum II" fr="2 Maccabées" en="2 Maccabees"
           formes="2mcc 2mac 2mach 2macc 2m 2machabaeorum 2machabeorum 2maccabees"/>
    <livre code="OrMan" chapitres="1" la="Oratio Manasse" fr="Prière de Manassé" en="Prayer of Manasseh"
           formes="orman"/>
    <livre code="Mt" chapitres="28" la="Matthaeus" fr="Matthieu" en="Matthew"
           formes="mt mat mth matt matth math matthaeus mattheus matheus matthieu matthew"/>
    <livre code="Mc" chapitres="16" la="Marcus" fr="Marc" en="Mark"
           formes="mc mr mar marc marcus mk mark"/>
    <livre code="Lc" chapitres="24" la="Lucas" fr="Luc" en="Luke"
           formes="lc lu luc lucas lk luke"/>
    <livre code="Io" chapitres="21" la="Iohannes" fr="Jean" en="John"
           formes="io ioh ioan iohan ioann iohannes ioannes jo joh joan jn jean john"/>
    <livre code="Act" chapitres="28" la="Actus Apostolorum" fr="Actes des Apôtres" en="Acts of the Apostles"
           formes="act ac acta actus actes acts"/>
    <livre code="Rm" chapitres="16" la="Ad Romanos" fr="Romains" en="Romans"
           formes="rm ro rom roman romanos romains romans"/>
    <livre code="1Cor" chapitres="16" la="Ad Corinthios I" fr="1 Corinthiens" en="1 Corinthians"
           formes="1cor 1co 1corinth 1corinthios 1corinthiens 1corinthians"/>
    <livre code="2Cor" chapitres="13" la="Ad Corinthios II" fr="2 Corinthiens" en="2 Corinthians"
           formes="2cor 2co 2corinth 2corinthios 2corinthiens 2corinthians"/>
    <livre code="Gal" chapitres="6" la="Ad Galatas" fr="Galates" en="Galatians"
           formes="gal ga galat galatas galates galatians"/>
    <livre code="Eph" chapitres="6" la="Ad Ephesios" fr="Éphésiens" en="Ephesians"
           formes="eph ep ephes ephesios ephesiens ephesians"/>
    <livre code="Phlp" chapitres="4" la="Ad Philippenses" fr="Philippiens" en="Philippians"
           formes="phlp phil philip philipp ph php philippenses philippiens philippians"/>
    <livre code="Col" chapitres="4" la="Ad Colossenses" fr="Colossiens" en="Colossians"
           formes="col colos coloss colossenses colossiens colossians"/>
    <livre code="1Thess" chapitres="5" la="Ad Thessalonicenses I" fr="1 Thessaloniciens" en="1 Thessalonians"
           formes="1thess 1th 1thes 1thessal 1thessalonicenses 1thessaloniciens 1thessalonians"/>
    <livre code="2Thess" chapitres="3" la="Ad Thessalonicenses II" fr="2 Thessaloniciens" en="2 Thessalonians"
           formes="2thess 2th 2thes 2thessal 2thessalonicenses 2thessaloniciens 2thessalonians"/>
    <livre code="1Tim" chapitres="6" la="Ad Timotheum I" fr="1 Timothée" en="1 Timothy"
           formes="1tim 1tm 1ti 1timoth 1timotheum 1timothee 1timothy"/>
    <livre code="2Tim" chapitres="4" la="Ad Timotheum II" fr="2 Timothée" en="2 Timothy"
           formes="2tim 2tm 2ti 2timoth 2timotheum 2timothee 2timothy"/>
    <livre code="Tit" chapitres="3" la="Ad Titum" fr="Tite" en="Titus"
           formes="tit tt titum tite titus"/>
    <livre code="Phlm" chapitres="1" la="Ad Philemonem" fr="Philémon" en="Philemon"
           formes="phlm philem phm philemonem philemon"/>
    <livre code="Hbr" chapitres="13" la="Ad Hebraeos" fr="Hébreux" en="Hebrews"
           formes="hbr heb hebr he hebraeos hebreos hebreux hebrews"/>
    <livre code="Iac" chapitres="5" la="Iacobi" fr="Jacques" en="James"
           formes="iac iacob iacobi jac jc jacob jacobi jacques jas james"/>
    <livre code="1Ptr" chapitres="5" la="Petri I" fr="1 Pierre" en="1 Peter"
           formes="1ptr 1pt 1pet 1petr 1petri 1p 1pierre 1peter"/>
    <livre code="2Ptr" chapitres="3" la="Petri II" fr="2 Pierre" en="2 Peter"
           formes="2ptr 2pt 2pet 2petr 2petri 2p 2pierre 2peter"/>
    <livre code="1Io" chapitres="5" la="Iohannis I" fr="1 Jean" en="1 John"
           formes="1io 1ioh 1ioan 1iohan 1iohannis 1ioannis 1jo 1joh 1joan 1jn 1jean 1john"/>
    <livre code="2Io" chapitres="1" la="Iohannis II" fr="2 Jean" en="2 John"
           formes="2io 2ioh 2ioan 2iohan 2iohannis 2ioannis 2jo 2joh 2joan 2jn 2jean 2john"/>
    <livre code="3Io" chapitres="1" la="Iohannis III" fr="3 Jean" en="3 John"
           formes="3io 3ioh 3ioan 3iohan 3iohannis 3ioannis 3jo 3joh 3joan 3jn 3jean 3john"/>
    <livre code="Iud" chapitres="1" la="Iudae" fr="Jude" en="Jude"
           formes="iud iudae iude jud judae jude"/>
    <livre code="Apc" chapitres="22" la="Apocalypsis" fr="Apocalypse" en="Revelation"
           formes="apc ap apo apoc apocal apocalypsis apocalypse rev revelation"/>
  </xsl:variable>
  <xsl:variable name="f:livre-de-forme" as="map(xs:string, element(livre))"
    select="map:merge(for $l in $f:livres, $forme in tokenize($l/@formes) return map {$forme: $l})"/>
  <!-- La liste de livres du document, s'il en a une. -->
  <xsl:variable name="f:livres-du-document" as="element(tei:item)*"
    select="(/tei:TEI | /tei:teiCorpus)/tei:teiHeader/tei:fileDesc/tei:sourceDesc//tei:list/tei:item[@n and @sortKey]"/>

  <xsl:function name="f:forme-de-livre" as="xs:string">
    <xsl:param name="nom" as="xs:string"/>
    <xsl:sequence select="replace(lower-case(replace(normalize-unicode($nom, 'NFD'), '\p{M}', '')), '[\s.]', '')"/>
  </xsl:function>
  <!-- Un chapitre en chiffres romains ou arabes ; 0 sinon. -->
  <xsl:function name="f:nombre" as="xs:integer">
    <xsl:param name="texte" as="xs:string"/>
    <xsl:variable name="valeurs" select="map {'i': 1, 'v': 5, 'x': 10, 'l': 50, 'c': 100}"/>
    <xsl:variable name="v" as="xs:integer*" select="string-to-codepoints(lower-case($texte)) ! $valeurs(codepoints-to-string(.))"/>
    <xsl:sequence select="if (matches($texte, '^\d{1,6}$')) then xs:integer($texte)
      else if (matches($texte, '^[ivxlc]+$', 'i')) then xs:integer(sum(for $i in 1 to count($v) return
        if ($v[$i + 1] > $v[$i] or ($i &lt; count($v) - 1 and $v[$i + 1] = $v[$i] and $v[$i + 2] > $v[$i])) then -$v[$i] else $v[$i]))
      else 0"/>
  </xsl:function>

  <!-- Une référence : le livre (code), le chapitre (0 : aucun), les versets. -->
  <xsl:function name="f:reference" as="map(*)">
    <xsl:param name="code" as="xs:string"/>
    <xsl:param name="chapitre" as="xs:string"/>
    <xsl:param name="versets" as="xs:string"/>
    <xsl:variable name="c" select="translate(normalize-space($chapitre), '–— ', '--')"/>
    <xsl:variable name="v" select="replace(translate(normalize-space($versets), '–— ', '--'), ',', ', ')"/>
    <!-- « Jude 3 » : un livre d'un seul chapitre ; le nombre est un verset. -->
    <xsl:variable name="seul" select="$v = '' and $f:livres[@code = $code]/@chapitres = '1' and matches($c, '^\d') and $c != '1'"/>
    <xsl:sequence select="map {'livre': $code, 'chapitre': if ($seul) then 1 else f:nombre(tokenize($c, '-')[1] || ''),
      'chapitres': if ($seul) then '1' else if (matches($c, '^\d')) then $c else string(f:nombre($c)), 'versets': if ($seul) then $c else $v}"/>
  </xsl:function>

  <!-- Les mots qui n'interrompent pas une référence. -->
  <xsl:variable name="f:liaisons" as="xs:string+" select="'et', 'uel', 'vel', 'seu', 'ou', 'or', 'and', 'und', 'oder', 'cf', 'in', 'sq',
    'sqq', 's', 'ss', 'f', 'ff', 'ad', 'canticorum', 'cantiques', 'apostolorum', 'apostolos', 'des', 'apotres', 'of', 'songs', 'the', 'apostles'"/>
  <xsl:function name="f:livre-du-mot" as="element(livre)?">
    <xsl:param name="m" as="element(m)"/>
    <xsl:variable name="forme" select="f:forme-de-livre($m/@nom)"/>
    <xsl:variable name="rang" select="if ($m/@rang = '') then '' else string(f:nombre($m/@rang))"/>
    <xsl:if test="matches($m/@nom, '^\p{Lu}')"><xsl:sequence select="($f:livre-de-forme($rang || $forme), $f:livre-de-forme($forme))[1]"/></xsl:if>
  </xsl:function>

  <!-- Le texte n'est fait que de références bibliques justes (« Cf. Os. 4:8 ») :
       une citation sans @type est alors biblique. -->
  <xsl:function name="f:tout-biblique" as="xs:boolean">
    <xsl:param name="texte" as="xs:string"/>
    <xsl:variable name="references" select="f:references-du-texte($texte)"/>
    <xsl:sequence select="exists($references) and (every $r in $references satisfies $r?chapitre gt 0 and not(f:hors-du-livre($r)))
      and (every $m in f:morceaux($texte)[@t = 'mot'] satisfies exists(f:livre-du-mot($m)) or f:forme-de-livre($m/@nom) = $f:liaisons
           or matches($m/@nom, '^[IVXLC]+$'))"/>
  </xsl:function>
  <!-- Le livre n'a pas ce chapitre. -->
  <xsl:function name="f:hors-du-livre" as="xs:boolean">
    <xsl:param name="reference" as="map(*)"/>
    <xsl:sequence select="$reference?chapitre gt number(($f:livres[@code = $reference?livre]/@chapitres, 999)[1])"/>
  </xsl:function>

  <xsl:function name="f:morceaux" as="element(m)*">
    <xsl:param name="texte" as="xs:string"/>
    <xsl:analyze-string select="normalize-space($texte)" flags="x" regex="
        (([1-4])\.?\s*|(I{{1,3}}|IV)[\s.]\s*)?(\p{{L}}+)\.?
      | (\d+)\s*[:,]\s*(\d+[a-z]?(\s*[-–—]\s*(\d+\s*[:,]\s*)?\d+[a-z]?)?)
      | (\d+)\.(\d+(\s*[-–—]\s*\d+)?)
      | (\d+(\s*[-–—]\s*\d+)?)
      | ;">
      <xsl:matching-substring>
        <xsl:choose>
          <xsl:when test="regex-group(4) != ''"><m t="mot" rang="{regex-group(2)}{regex-group(3)}" nom="{regex-group(4)}"/></xsl:when>
          <xsl:when test="regex-group(5) != ''"><m t="cv" c="{regex-group(5)}" v="{regex-group(6)}"/></xsl:when>
          <xsl:when test="regex-group(9) != ''"><m t="cv" c="{regex-group(9)}" v="{regex-group(10)}" point="oui"/></xsl:when>
          <xsl:when test="regex-group(12) != ''"><m t="n" v="{regex-group(12)}"/></xsl:when>
          <xsl:otherwise><m t="fin"/></xsl:otherwise>
        </xsl:choose>
      </xsl:matching-substring>
    </xsl:analyze-string>
  </xsl:function>

  <!-- Les références bibliques d'un texte. Le livre vaut pour les chapitres et
       les versets qui suivent, jusqu'à un mot inconnu. -->
  <xsl:function name="f:references-du-texte" as="map(*)*">
    <xsl:param name="texte" as="xs:string"/>
    <xsl:iterate select="f:morceaux($texte)">
      <xsl:param name="livre" as="xs:string" select="''"/>
      <xsl:param name="chapitre" as="xs:string" select="''"/>
      <xsl:param name="attente" as="xs:boolean" select="false()"/>
      <!-- Un livre sans chapitre, en fin de référence : « Sap. ». -->
      <xsl:on-completion select="if ($attente and $chapitre != '') then f:reference($livre, $chapitre, '')
                                 else if ($attente) then f:reference($livre, '', '') else ()"/>
      <xsl:variable name="reste" as="map(*)?" select="if ($attente) then f:reference($livre, $chapitre, '') else ()"/>
      <xsl:choose>
        <xsl:when test="@t = 'mot'">
          <xsl:variable name="forme" select="f:forme-de-livre(@nom)"/>
          <xsl:variable name="trouve" as="element(livre)?" select="f:livre-du-mot(.)"/>
          <!-- Le chapitre en chiffres romains : « Prov. XIX », « Ps. I ». -->
          <xsl:variable name="romain" select="$livre != '' and $chapitre = '' and matches(@nom, '^[IVXLC]+$') and @rang = ''"/>
          <xsl:choose>
            <xsl:when test="$romain">
              <xsl:next-iteration><xsl:with-param name="chapitre" select="string(@nom)"/><xsl:with-param name="attente" select="true()"/></xsl:next-iteration>
            </xsl:when>
            <xsl:when test="exists($trouve)">
              <xsl:sequence select="$reste"/>
              <xsl:next-iteration>
                <xsl:with-param name="livre" select="string($trouve/@code)"/><xsl:with-param name="chapitre" select="''"/>
                <xsl:with-param name="attente" select="true()"/>
              </xsl:next-iteration>
            </xsl:when>
            <xsl:when test="@rang = '' and $forme = $f:liaisons">
              <xsl:next-iteration/>
            </xsl:when>
            <!-- Un chapitre collé au mot qui suit : « Mt. 4 et Mc. 5 ». -->
            <xsl:when test="$attente and @rang != ''">
              <xsl:sequence select="f:reference($livre, string(f:nombre(@rang)), '')"/>
              <xsl:next-iteration><xsl:with-param name="attente" select="false()"/><xsl:with-param name="chapitre" select="string(f:nombre(@rang))"/></xsl:next-iteration>
            </xsl:when>
            <xsl:otherwise>
              <xsl:sequence select="$reste"/>
              <xsl:next-iteration>
                <xsl:with-param name="livre" select="''"/><xsl:with-param name="chapitre" select="''"/><xsl:with-param name="attente" select="false()"/>
              </xsl:next-iteration>
            </xsl:otherwise>
          </xsl:choose>
        </xsl:when>
        <xsl:when test="$livre = ''"><xsl:next-iteration/></xsl:when>
        <!-- « Ps. 84, 2 ; 94 » : après un point-virgule, un nouveau chapitre. -->
        <xsl:when test="@t = 'fin'">
          <xsl:sequence select="$reste"/>
          <xsl:next-iteration><xsl:with-param name="chapitre" select="''"/><xsl:with-param name="attente" select="false()"/></xsl:next-iteration>
        </xsl:when>
        <xsl:when test="@t = 'cv' and not(@point and $chapitre != '')">
          <xsl:choose>
            <!-- « Prov. XIX, 3 » : le chapitre est déjà lu ; « 3, 5 » sont des versets. -->
            <xsl:when test="$attente and $chapitre != ''">
              <xsl:sequence select="(@c, @v) ! f:reference($livre, $chapitre, string(.))"/>
              <xsl:next-iteration><xsl:with-param name="attente" select="false()"/></xsl:next-iteration>
            </xsl:when>
            <xsl:otherwise>
              <xsl:sequence select="f:reference($livre, string(@c), string(@v))"/>
              <xsl:next-iteration><xsl:with-param name="chapitre" select="string(@c)"/><xsl:with-param name="attente" select="false()"/></xsl:next-iteration>
            </xsl:otherwise>
          </xsl:choose>
        </xsl:when>
        <xsl:when test="$chapitre = ''">
          <xsl:sequence select="f:reference($livre, string(@v), '')"/>
          <xsl:next-iteration><xsl:with-param name="attente" select="false()"/><xsl:with-param name="chapitre" select="string(@v)"/></xsl:next-iteration>
        </xsl:when>
        <xsl:otherwise>
          <xsl:sequence select="(@c, @v) ! f:reference($livre, $chapitre, string(.))"/>
          <xsl:next-iteration><xsl:with-param name="attente" select="false()"/></xsl:next-iteration>
        </xsl:otherwise>
      </xsl:choose>
    </xsl:iterate>
  </xsl:function>

  <!-- Le code d'un livre donné par @type, ou une chaîne vide. -->
  <xsl:function name="f:code-de-livre" as="xs:string">
    <xsl:param name="nom" as="xs:string"/>
    <xsl:sequence select="string(($f:livres-du-document[@n = $nom]/@n, $f:livre-de-forme(f:forme-de-livre($nom))/@code)[1])"/>
  </xsl:function>

  <!-- Les références bibliques d'une citation : attributs, @cRef, puis texte. -->
  <xsl:function name="f:references" as="map(*)*">
    <xsl:param name="cit" as="element()"/>
    <xsl:variable name="sources" select="$cit/(tei:ref | tei:bibl | tei:biblStruct)"/>
    <xsl:variable name="notees" select="$sources/descendant-or-self::tei:bibl[@type and (@subtype or @n)][f:code-de-livre(@type) != '']"/>
    <xsl:choose>
      <xsl:when test="exists($notees)">
        <xsl:sequence select="$notees ! f:reference(f:code-de-livre(@type), string(@subtype), string(@n))"/>
      </xsl:when>
      <xsl:otherwise>
        <xsl:sequence select="$sources ! f:references-du-texte(string((descendant-or-self::*/@cRef[normalize-space()] ! translate(., '_', ' '), string(.))[1]))"/>
      </xsl:otherwise>
    </xsl:choose>
  </xsl:function>

  <!-- Une citation biblique : son @type le dit, ou sa source se lit ainsi. -->
  <xsl:function name="f:citation-biblique" as="xs:boolean">
    <xsl:param name="cit" as="element()"/>
    <xsl:variable name="types" select="tokenize(lower-case(string($cit/@type)))"/>
    <xsl:variable name="sources" select="$cit/(tei:ref | tei:bibl | tei:biblStruct)[normalize-space()]"/>
    <xsl:sequence select="$types = ('bible', 'biblia', 'biblical', 'biblique')
      or (empty($types) and exists($sources) and (every $s in $sources satisfies f:tout-biblique(string($s))))"/>
  </xsl:function>

  <!-- Le nom du livre dans l'index, et sa clé de tri. -->
  <xsl:function name="f:nom-du-livre" as="xs:string">
    <xsl:param name="code" as="xs:string"/>
    <xsl:param name="langue" as="xs:string"/>
    <xsl:sequence select="normalize-space(string(($f:livres-du-document[@n = $code], $f:livres[@code = $code]/@*[name() = $langue], $code)[1]))"/>
  </xsl:function>
  <xsl:function name="f:rang-du-livre" as="xs:string">
    <xsl:param name="code" as="xs:string"/>
    <xsl:sequence select="string(($f:livres-du-document[@n = $code]/@sortKey ! f:cle-numerique(.),
      format-integer(index-of($f:livres/@code, $code)[1], '0000'))[1])"/>
  </xsl:function>
  <!-- Une clé où les nombres se trient par leur valeur. -->
  <xsl:function name="f:cle-numerique" as="xs:string">
    <xsl:param name="texte" as="xs:string"/>
    <xsl:variable name="cle" as="xs:string*">
      <xsl:analyze-string select="$texte" regex="\d+">
        <xsl:matching-substring><xsl:sequence select="if (string-length(.) lt 5) then format-integer(xs:integer(.), '0000') else ."/></xsl:matching-substring>
        <xsl:non-matching-substring><xsl:sequence select="string(.)"/></xsl:non-matching-substring>
      </xsl:analyze-string>
    </xsl:variable>
    <xsl:sequence select="string-join($cle)"/>
  </xsl:function>
</xsl:stylesheet>
