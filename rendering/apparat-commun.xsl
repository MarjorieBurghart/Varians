<?xml version="1.0" encoding="UTF-8"?>
<!--
  Règles communes de l'apparat critique (Varians 0.9.2.7), incluses par
  edition-critique.xsl (édition HTML) et apparat-en-notes.xsl (pré-passage
  des scénarios DOCX et ODT), d'après la feuille du kit « Édition critique ».

  - Leçon retenue : le <lem>, s'il existe (un <lem/> vide est une omission
    établie), sinon la leçon du témoin choisi par le paramètre
    temoin-de-base (« A » ou « #A ») ; sans valeur, le premier <witness> de
    <listWit>. La valeur « aucun » suit les seuls <lem>, et demande un <lem>
    dans chaque <app>.
  - Leçons d'un <app> : ses <lem> et <rdg>, y compris ceux d'un <rdgGrp>.
  - Si le texte établi omet le passage, les autres leçons sont des additions
    (« add. ») ; une leçon vide est une omission (« om. ») ; une leçon qui
    ne contient qu'un début ou une fin de lacune (<lacunaStart/>,
    <lacunaEnd/>) donne « lacuna incipit » ou « lacuna desinit ».
  - Folios : seuls les <pb> du témoin choisi, ou sans @edRef ; avec
    « aucun », tous.
  - Sauts de ligne : des <lb> contigus (de plusieurs témoins), même
    séparés par des blancs, sont une seule coupure, qui soude un mot si
    l'un d'eux porte break="no".
  - Sigles (Varians 0.9.2.8.2) : celui du <idno type="siglum"> du témoin
    dans <listWit>, sinon son identifiant ; une leçon sans témoin est
    « éd. », dans la langue demandée (Varians 0.9.3.4).
  - Folios d'une leçon non retenue (Varians 0.9.3.4) : ceux du témoin
    choisi sont gardés (f:folios-ecartes).
  - <surplus>, texte que l'éditeur juge superflu : jamais barré (le lecteur
    croirait à une cancellation du scribe). Dans une leçon non retenue, il
    en est le texte, sans plus. Dans la leçon retenue, il quitte le texte
    établi : la leçon complète de ses témoins devient une variante. Hors
    d'un apparat, il quitte le texte et donne une entrée (f:apparat-surplus),
    « trois ] quatre delevi », sans sigle : rien ne dit quels témoins le
    portent. De même une leçon retenue sans @wit.
  - <sic>/<corr> d'un <choice> : une correction de l'éditeur. Hors d'un
    apparat, une entrée (f:apparat-correction), « rex ] correxi, res », sans
    sigle. Dans une leçon, pas d'entrée dans l'entrée : « ress sic pro res A ».
    Dans la leçon retenue, le texte donne <corr>, et la leçon complète de ses
    témoins devient une variante, comme pour <surplus>.
  - <subst> (<del> et <add>) dans une leçon : une correction du scribe,
    « rex ] lex corr. ex dux B », avec le mot entier si une partie seule est
    corrigée ; « lex e corr. B » si le premier état est illisible (<del> n'a
    pas de texte, mais un <gap/>). Dans la leçon retenue, le texte donne <add>, et la leçon de ses
    témoins devient une variante, comme pour <sic>/<corr>.
  - Hors d'un apparat, ni <subst> ni <del> ne paraissent dans le texte : une
    entrée, « rex ] corr. ex dux », ou « trois ] quatre del. », sans sigle. Un
    <del> dans un mot (« re<del>g</del>x ») est traité comme un <subst>. Dans
    une leçon, un <del> seul : « rex dux del. B ».
  - La main (@hand d'un <add>, d'un <subst>, d'un <del> ou de la leçon) : en
    exposant du sigle, « rex ] lex corr. ex dux B² » (f:sigles).
  - Une <note> dans une leçon : telle quelle, à sa place, sans parenthèses,
    donc avant le sigle, « et cetera ] om. post dixit transp. B ». Toute note
    de l'apparat est en romain : l'éditeur met lui-même l'italique, par <hi>.
  - <unclear> dans une leçon : « lex (?) B » ; dans la leçon retenue, la
    leçon de ses témoins devient une variante, « rex ] rex (?) A ».
    Chaque feuille déclare $avec-marques (faux pour DOCX et ODT).
  - <add> seul (hors d'un <subst>) dans une leçon : « locum add. B », et la
    place donnée par @place, « locum add. in marg. B ».
  - Origine d'une leçon sans témoin (f:mention, f:sigles) : @source, « rex ]
    Migne, … » ; @resp d'un <lem>, « rex ] scripsi, … » si c'est l'éditeur.

  Les deux feuilles mettent en forme ce que donne f:apparat (une map) :
  retenue (la leçon retenue, ou rien), lemme (montrer « leçon ] »),
  mention (l'origine du lemme, avant les variantes : un nom, ou $f:editeur pour « scripsi »,
  ou $f:correcteur pour « correxi »),
  variantes (un tableau de maps : lecon, genre om|lacune|add|lecon, sigles,
  suppression : ajouter « delevi »).

  Textes (Varians 0.9.3.1) : f:libelle lit la clé dans le catalogue i18n de
  Varians de la langue demandée (paramètres langue et catalogues, que
  Varians passe : la langue de l'interface, sauf si le scénario en fixe
  une) ; sans catalogue, ou sans la clé, le français ci-dessous
  (f:textes-fr, identique au catalogue français). Les abréviations de
  l'apparat (om., add., lacuna incipit, lacuna desinit, sic) sont latines.
-->
<xsl:stylesheet version="3.0"
  xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
  xmlns:xs="http://www.w3.org/2001/XMLSchema"
  xmlns:tei="http://www.tei-c.org/ns/1.0"
  xmlns:f="urn:varians:apparat"
  xmlns:map="http://www.w3.org/2005/xpath-functions/map"
  exclude-result-prefixes="#all">

  <xsl:param name="temoin-de-base" as="xs:string" select="''"/>
  <!-- Langue des textes (fr, en, de…) et adresse des catalogues i18n
       (« file:…/i18n/ »). -->
  <xsl:param name="langue" as="xs:string" select="'fr'"/>
  <!-- Chaque feuille déclare $forme-main, la main d'une correction : exposant
       (B²) ou mot (B m. 2). -->
  <xsl:param name="catalogues" as="xs:string" select="''"/>

  <xsl:variable name="f:catalogue" as="element()*"
    select="let $uri := $catalogues || $langue || '.xml'
            return if ($catalogues != '' and doc-available($uri)) then doc($uri)/translations/string else ()"/>
  <!-- La langue des textes produits : le français sans catalogue. -->
  <xsl:variable name="f:langue" as="xs:string" select="if (exists($f:catalogue)) then $langue else 'fr'"/>
  <xsl:variable name="f:textes-fr" as="element()*">
    <string key="publication.critique.title">Édition critique</string>
    <string key="publication.critique.lemmas_only">Texte établi à partir des lemmes explicites, sans témoin choisi.</string>
    <string key="publication.critique.witness">Leçon explicite prioritaire, sinon lecture du témoin {witness}.</string>
    <string key="publication.critique.undefined">non défini</string>
    <string key="publication.critique.rejected">Les variantes rejetées figurent dans l’apparat.</string>
    <string key="publication.critique.highlight">Surligner les leçons hors &lt;lem&gt;</string>
    <string key="publication.critique.sigla">Sigles des témoins</string>
    <string key="publication.critique.footer">Édition produite à partir d’un document TEI · Apparat par division</string>
    <string key="publication.critique.apparatus">Apparat critique</string>
    <string key="publication.critique.notes">Notes</string>
    <string key="publication.critique.apparatus_notes">Apparat critique et notes</string>
    <string key="publication.critique.call_apparatus">Apparat {n}</string>
    <string key="publication.critique.call_note">Note {n}</string>
    <string key="publication.critique.back">Retour au texte</string>
    <string key="publication.critique.front_matter">Préliminaires</string>
    <string key="publication.critique.back_matter">Annexes</string>
    <string key="publication.editor_siglum">éd.</string>
    <string key="publication.reference">[référence]</string>
    <string key="publication.caesura">Césure</string>
    <string key="publication.unclear">Lecture incertaine</string>
    <string key="publication.sic">Leçon transmise (sic)</string>
    <string key="publication.folio">Changement de folio ou de page</string>
    <string key="publication.gap">[lacune]</string>
    <string key="publication.gap.extent">[lacune : {extent}]</string>
    <string key="publication.not_available">[lecture du témoin non disponible]</string>
    <string key="publication.error.no_lemma">temoin-de-base=aucun : apparats sans lemme (lem) : {count}. Ajoutez un lemme à chacun, ou choisissez un témoin.</string>
    <string key="publication.error.unknown_witness">Témoin inconnu : {witness} (témoins déclarés : {witnesses}).</string>
  </xsl:variable>

  <!-- Le texte d'une clé, dans la langue demandée, sinon en français. -->
  <xsl:function name="f:libelle" as="xs:string">
    <xsl:param name="cle" as="xs:string"/>
    <xsl:sequence select="string(($f:catalogue[@key = $cle], $f:textes-fr[@key = $cle])[1])"/>
  </xsl:function>
  <!-- Le même, ses variables ({n}, {witness}…) remplacées. -->
  <xsl:function name="f:libelle" as="xs:string">
    <xsl:param name="cle" as="xs:string"/>
    <xsl:param name="valeurs" as="map(xs:string, xs:anyAtomicType)"/>
    <xsl:sequence select="fold-left(map:keys($valeurs), f:libelle($cle),
      function($texte, $nom) { replace($texte, '{' || $nom || '}', string($valeurs($nom)), 'q') })"/>
  </xsl:function>

  <xsl:variable name="f:temoins" as="xs:string*"
    select="(/*/tei:teiHeader//tei:listWit//tei:witness/@xml:id) ! string()"/>
  <xsl:variable name="f:sans-temoin" as="xs:boolean"
    select="lower-case(normalize-space($temoin-de-base)) = 'aucun'"/>
  <xsl:variable name="f:temoin" as="xs:string"
    select="if ($f:sans-temoin) then ''
            else if (normalize-space($temoin-de-base) = '') then string($f:temoins[1])
            else replace(normalize-space($temoin-de-base), '^#', '')"/>

  <!-- Mots de l'apparat. -->
  <xsl:variable name="f:om" select="'om.'"/>
  <xsl:variable name="f:add" select="'add.'"/>
  <xsl:variable name="f:delevi" select="'delevi'"/>
  <xsl:variable name="f:del" select="'del.'"/>
  <xsl:variable name="f:scripsi" select="'scripsi'"/>
  <xsl:variable name="f:correxi" select="'correxi'"/>
  <xsl:variable name="f:sic-pro" select="'sic pro'"/>
  <xsl:variable name="f:corr-ex" select="'corr. ex'"/>
  <xsl:variable name="f:e-corr" select="'e corr.'"/>
  <xsl:variable name="f:incertain" select="'(?)'"/>
  <!-- La mention d'une conjecture de l'éditeur, et d'une de ses corrections
       (<corr>) : chaque feuille a ses mots. -->
  <xsl:variable name="f:editeur" select="'#editeur'"/>
  <xsl:variable name="f:correcteur" select="'#correcteur'"/>
  <xsl:function name="f:mot-de-mention" as="xs:string">
    <xsl:param name="mention" as="xs:string"/>
    <xsl:sequence select="if ($mention = $f:editeur) then $f:scripsi
                          else if ($mention = $f:correcteur) then $f:correxi else $mention"/>
  </xsl:function>
  <xsl:variable name="f:lacuna-incipit" select="'lacuna incipit'"/>
  <xsl:variable name="f:lacuna-desinit" select="'lacuna desinit'"/>
  <xsl:variable name="f:non-disponible" select="f:libelle('publication.not_available')"/>

  <!-- Arrêt si le témoin choisi n'est pas déclaré, ou si « aucun » laisse
       un apparat sans lemme. -->
  <xsl:template name="f:verifier">
    <xsl:if test="$f:sans-temoin and exists(/*//tei:text//tei:app[not(tei:lem or tei:rdgGrp//tei:lem)])">
      <xsl:message terminate="yes"><xsl:value-of select="f:libelle('publication.error.no_lemma',
        map {'count': count(/*//tei:text//tei:app[not(tei:lem or tei:rdgGrp//tei:lem)])})"/></xsl:message>
    </xsl:if>
    <xsl:if test="not($f:sans-temoin) and exists($f:temoins) and not($f:temoin = $f:temoins)">
      <xsl:message terminate="yes"><xsl:value-of select="f:libelle('publication.error.unknown_witness',
        map {'witness': $f:temoin, 'witnesses': string-join($f:temoins, ', ')})"/></xsl:message>
    </xsl:if>
  </xsl:template>

  <!-- Le sigle d'un témoin : son <idno type="siglum"> dans <listWit>, sinon
       son identifiant (« _1760 » pour le sigle « 1760 »). -->
  <xsl:variable name="f:racine" select="/"/>
  <xsl:function name="f:sigle" as="xs:string">
    <xsl:param name="id" as="xs:string"/>
    <xsl:sequence select="string(($f:racine/*/tei:teiHeader//tei:listWit//tei:witness[@xml:id = $id]
                                   /tei:idno[@type = 'siglum'][normalize-space()], $id)[1]) => normalize-space()"/>
  </xsl:function>

  <!-- Les témoins d'une leçon : son @wit, sinon celui de son <rdgGrp>. -->
  <xsl:function name="f:wit" as="xs:string*">
    <xsl:param name="lecon" as="element()?"/>
    <xsl:sequence select="tokenize(normalize-space(string(($lecon/@wit, $lecon/ancestor::tei:rdgGrp[@wit][1]/@wit)[1])), '\s+')
                          ! replace(., '^.*#', '')"/>
  </xsl:function>

  <!-- Comparaison par jetons : « #A #B » contient A, « #AA » non. -->
  <xsl:function name="f:porte-temoin" as="xs:boolean">
    <xsl:param name="lecon" as="element()?"/>
    <xsl:param name="sigle" as="xs:string"/>
    <xsl:sequence select="exists($lecon) and replace(normalize-space($sigle), '^.*#', '') = f:wit($lecon)"/>
  </xsl:function>

  <!-- Les leçons de l'apparat : ses <lem> et <rdg>, ceux d'un <rdgGrp>
       compris, mais pas ceux d'un apparat imbriqué. -->
  <xsl:function name="f:lecons" as="element()*">
    <xsl:param name="a" as="element(tei:app)"/>
    <xsl:sequence select="$a//(tei:lem | tei:rdg)[ancestor::tei:app[1] is $a]"/>
  </xsl:function>

  <!-- La leçon retenue : le lemme, sinon la première leçon du témoin choisi. -->
  <xsl:function name="f:choix" as="element()?">
    <xsl:param name="a" as="element(tei:app)"/>
    <xsl:variable name="lecons" select="f:lecons($a)"/>
    <xsl:sequence select="if (exists($lecons[self::tei:lem])) then $lecons[self::tei:lem][1]
                          else if ($f:sans-temoin) then ()
                          else $lecons[f:porte-temoin(., $f:temoin)][1]"/>
  </xsl:function>

  <!-- Le nœud est-il dans le texte établi (dans la leçon retenue de chaque
       apparat qui l'englobe, et pas dans un <surplus>) ? -->
  <xsl:function name="f:dans-texte-etabli" as="xs:boolean">
    <xsl:param name="n" as="node()"/>
    <xsl:sequence select="empty($n/(ancestor::tei:surplus | ancestor::tei:del)) and (
                          every $r in $n/ancestor-or-self::*[self::tei:lem or self::tei:rdg][ancestor::tei:app]
                          satisfies ($r is f:choix($r/ancestor::tei:app[1])))"/>
  </xsl:function>

  <!-- La leçon la plus proche qui contient le nœud. -->
  <xsl:function name="f:lecon-de" as="element()?">
    <xsl:param name="n" as="node()"/>
    <xsl:sequence select="$n/ancestor::*[self::tei:lem or self::tei:rdg][ancestor::tei:app][1]"/>
  </xsl:function>
  <!-- Un <surplus>, ou un <del> du scribe, ôté du texte : hors d'un apparat, ou dans la leçon retenue
       du sien. Dans une note, une référence, un autre <surplus> ou la forme
       écartée d'un <choice>, ce n'est que du texte. -->
  <xsl:function name="f:retire" as="xs:boolean">
    <xsl:param name="n" as="node()?"/>
    <xsl:variable name="lecon" select="$n/(self::tei:surplus | self::tei:del)/f:lecon-de(.)"/>
    <xsl:sequence select="(exists($n/self::tei:surplus) or f:rature($n)) and f:courant($n)
      and (empty($lecon) or $lecon is f:choix($lecon/ancestor::tei:app[1]))"/>
  </xsl:function>
  <!-- Ni dans une note, ni dans une référence, ni dans une forme écartée. -->
  <xsl:function name="f:courant" as="xs:boolean">
    <xsl:param name="n" as="node()"/>
    <xsl:sequence select="empty($n/(ancestor::tei:note | ancestor::tei:ref | ancestor::tei:bibl | ancestor::tei:figDesc
        | ancestor::tei:surplus | ancestor::tei:del))
      and (every $c in $n/ancestor::tei:choice satisfies
           exists($n/ancestor::* intersect $c/(tei:corr, tei:reg, tei:expan, tei:sic, tei:orig, tei:abbr, *[1])[1]))"/>
  </xsl:function>
  <!-- Un <del> seul, de mots entiers. -->
  <xsl:function name="f:rature" as="xs:boolean">
    <xsl:param name="n" as="node()?"/>
    <xsl:sequence select="exists($n/self::tei:del[not(parent::tei:subst[tei:add])]) and f:hors-note($n) and not(f:rature-de-mot($n))"/>
  </xsl:function>
  <!-- Un <del> dans un mot : « re<del>g</del>x ». -->
  <xsl:function name="f:rature-de-mot" as="xs:boolean">
    <xsl:param name="n" as="node()?"/>
    <xsl:sequence select="exists($n/self::tei:del[not(parent::tei:subst[tei:add])]) and f:hors-note($n)
      and ((matches($n, '^' || $f:lettres) and f:debut-de-mot($n) != '')
           or (matches($n, $f:lettres || '$') and exists(f:fin-de-mot($n))))"/>
  </xsl:function>
  <!-- Hors d'une note ou d'une référence ; dans une leçon, de cette leçon. -->
  <xsl:function name="f:hors-note" as="xs:boolean">
    <xsl:param name="n" as="node()"/>
    <xsl:variable name="lecon" select="f:lecon-de($n)"/>
    <xsl:variable name="notes" select="$n/(ancestor::tei:note | ancestor::tei:ref | ancestor::tei:bibl)"/>
    <xsl:sequence select="empty(if ($lecon) then $notes intersect $lecon/descendant::* else $notes)"/>
  </xsl:function>

  <!-- <choice> avec <sic> et <corr>. -->
  <xsl:function name="f:correction" as="xs:boolean">
    <xsl:param name="n" as="node()?"/>
    <xsl:sequence select="exists($n/self::tei:choice[tei:sic][tei:corr])"/>
  </xsl:function>
  <!-- Dans une leçon imprimée comme variante : « ress sic pro res ». $montrer :
       la leçon retenue, quand elle est imprimée en entier. -->
  <xsl:function name="f:sic-en-ligne" as="xs:boolean">
    <xsl:param name="n" as="element()"/>
    <xsl:param name="montrer" as="element()?"/>
    <xsl:sequence select="f:correction($n) and f:en-entier($n, $montrer)"/>
  </xsl:function>
  <!-- Le nœud est-il dans une leçon imprimée comme variante ? -->
  <xsl:function name="f:en-entier" as="xs:boolean">
    <xsl:param name="n" as="element()"/>
    <xsl:param name="montrer" as="element()?"/>
    <xsl:variable name="lecon" select="f:lecon-de($n)"/>
    <xsl:sequence select="exists($lecon)
      and empty($n/(ancestor::tei:note | ancestor::tei:ref | ancestor::tei:bibl) intersect $lecon/descendant::*)
      and ($lecon is $montrer or not($lecon is f:choix($lecon/ancestor::tei:app[1])))"/>
  </xsl:function>

  <!-- <subst> (ou <del> dans un mot) : le texte donne <add> ; f:corr-ex-en-ligne dit
       s'il faut ajouter « corr. ex dux ». -->
  <xsl:function name="f:subst-de-scribe" as="xs:boolean">
    <xsl:param name="n" as="node()?"/>
    <xsl:sequence select="(exists($n/self::tei:subst[tei:del][tei:add]) and f:hors-note($n)) or f:rature-de-mot($n)"/>
  </xsl:function>
  <!-- Hors de tout apparat : il donne sa propre entrée. -->
  <xsl:function name="f:subst-seul" as="xs:boolean">
    <xsl:param name="n" as="node()?"/>
    <xsl:sequence select="f:subst-de-scribe($n) and empty(f:lecon-de($n)) and f:courant($n)"/>
  </xsl:function>
  <!-- L'état d'avant la correction. -->
  <xsl:function name="f:avant-correction" as="element()*">
    <xsl:param name="s" as="element()"/>
    <xsl:sequence select="if ($s/self::tei:del) then $s else $s/tei:del"/>
  </xsl:function>
  <xsl:function name="f:corr-ex-en-ligne" as="xs:boolean">
    <xsl:param name="n" as="element()"/>
    <xsl:param name="montrer" as="element()?"/>
    <xsl:sequence select="f:subst-de-scribe($n) and f:en-entier($n, $montrer)"/>
  </xsl:function>
  <!-- Le premier état est illisible : rien à citer. -->
  <xsl:function name="f:illisible" as="xs:boolean">
    <xsl:param name="s" as="element()"/>
    <xsl:sequence select="normalize-space(string-join(f:avant-correction($s))) = ''"/>
  </xsl:function>
  <!-- Une correction dans un mot : le début et la fin de ce mot, pour dire
       « regem corr. ex regis » ; la mention vient après la fin du mot. -->
  <xsl:function name="f:textes-de-lecon" as="node()*">
    <xsl:param name="s" as="element()"/>
    <xsl:variable name="lecon" select="f:lecon-de($s)"/>
    <xsl:variable name="portee" select="if ($lecon) then $lecon else $s/ancestor::*[self::tei:p or self::tei:ab or self::tei:l
      or self::tei:head or self::tei:item or self::tei:cell or self::tei:stage or self::tei:speaker or self::tei:div or self::tei:body][1]"/>
    <xsl:sequence select="$portee/descendant::node()[self::text() or self::tei:lb]
      [empty(ancestor::tei:note | ancestor::tei:del | ancestor::tei:sic | ancestor::tei:abbr | ancestor::tei:orig)]
      [not(parent::tei:subst)][empty(ancestor::* intersect $s)][exists($lecon) or f:dans-texte-etabli(.)]"/>
  </xsl:function>
  <xsl:function name="f:debut-de-mot" as="xs:string">
    <xsl:param name="s" as="element()"/>
    <xsl:variable name="avant" select="string-join(f:textes-de-lecon($s)[. &lt;&lt; $s]
      ! (if (self::text()) then f:texte-net(.) else if (f:lb-espace(.)) then ' ' else ''))"/>
    <xsl:sequence select="if (matches($avant, $f:lettres || '$')) then replace($avant, '^.*?(' || $f:lettres || ')$', '$1', 's') else ''"/>
  </xsl:function>
  <xsl:variable name="f:lettres" as="xs:string">[\p{L}\p{M}\p{N}'’\-]+</xsl:variable>
  <!-- Le texte qui finit le mot, s'il y en a un. -->
  <xsl:function name="f:fin-de-mot" as="text()?">
    <xsl:param name="s" as="element()"/>
    <xsl:variable name="apres" select="f:textes-de-lecon($s)[. &gt;&gt; $s][not(self::tei:lb[not(f:lb-espace(.))])][1]"/>
    <xsl:sequence select="$apres/self::text()[matches(f:texte-net(.), '^' || $f:lettres)]"/>
  </xsl:function>
  <xsl:function name="f:lettres-de-fin" as="xs:string">
    <xsl:param name="t" as="text()?"/>
    <xsl:sequence select="if (empty($t)) then '' else replace(f:texte-net($t), '^(' || $f:lettres || ').*$', '$1', 's')"/>
  </xsl:function>
  <!-- La correction dont ce texte finit le mot : sa mention y est à écrire. -->
  <xsl:function name="f:subst-a-finir" as="element()?">
    <xsl:param name="t" as="text()"/>
    <xsl:param name="montrer" as="element()?"/>
    <xsl:sequence select="f:lecon-de($t)/descendant::*[self::tei:subst or self::tei:del[not(parent::tei:subst)]][. &lt;&lt; $t][last()][f:corr-ex-en-ligne(., $montrer)][f:fin-de-mot(.) is $t]"/>
  </xsl:function>
  <!-- <unclear> dans une leçon imprimée comme variante. La mention vient une
       fois, à la fin du mot : après l'élément, ou dans le texte qui le suit. -->
  <xsl:function name="f:flou" as="xs:boolean">
    <xsl:param name="n" as="node()?"/>
    <xsl:param name="montrer" as="element()?"/>
    <xsl:sequence select="$avec-marques and exists($n/self::tei:unclear[empty(ancestor::tei:unclear)]) and f:en-entier($n, $montrer)"/>
  </xsl:function>
  <!-- <sic> sans <choice> dans la leçon retenue : « remanent ] remanent sic A »,
       si elle nomme ses témoins. Dans une autre leçon, sa mention suffit. -->
  <xsl:function name="f:sic-seul" as="xs:boolean">
    <xsl:param name="n" as="element()"/>
    <xsl:param name="montrer" as="element()?"/>
    <xsl:sequence select="$avec-marques and exists($n/self::tei:sic[not(parent::tei:choice)][normalize-space()])
      and exists(f:wit($montrer)) and f:en-entier($n, $montrer)"/>
  </xsl:function>
  <xsl:function name="f:flou-ici" as="xs:boolean">
    <xsl:param name="n" as="element()"/>
    <xsl:param name="montrer" as="element()?"/>
    <xsl:variable name="suivant" select="$n/following-sibling::node()[1]"/>
    <xsl:sequence select="f:flou($n, $montrer) and empty($suivant[self::tei:unclear or self::text()[matches(., '^' || $f:lettres)]])"/>
  </xsl:function>
  <xsl:function name="f:flou-a-finir" as="xs:boolean">
    <xsl:param name="t" as="text()"/>
    <xsl:param name="montrer" as="element()?"/>
    <xsl:sequence select="matches($t, '^' || $f:lettres) and f:flou($t/preceding-sibling::node()[1], $montrer)
      and not(matches($t, '^' || $f:lettres || '$') and $t/following-sibling::node()[1][self::tei:unclear])"/>
  </xsl:function>
  <!-- <add> hors d'un <subst>, dans une leçon imprimée comme variante : un ajout
       du scribe. Des lettres ajoutées dans un mot ne sont pas signalées (« regem
       add. » dirait que le mot entier l'est), ni une leçon qui est déjà une
       addition (voir f:lieu-de-lecon). -->
  <xsl:function name="f:ajout-de-scribe" as="xs:boolean">
    <xsl:param name="n" as="element(tei:add)"/>
    <xsl:param name="montrer" as="element()?"/>
    <xsl:sequence select="$avec-marques and empty($n/(ancestor::tei:subst | ancestor::tei:add)) and normalize-space($n) != ''
      and f:en-entier($n, $montrer)
      and not(f:omission(f:choix(f:lecon-de($n)/ancestor::tei:app[1])))
      and not(matches(string($n/preceding-sibling::node()[1]), $f:lettres || '$') and matches($n, '^' || $f:lettres))
      and not(matches(string($n/following-sibling::node()[1]), '^' || $f:lettres) and matches($n, $f:lettres || '$'))"/>
  </xsl:function>
  <!-- @place : « interl. », « in marg. »… ; une valeur inconnue telle quelle. -->
  <xsl:function name="f:lieu" as="xs:string">
    <xsl:param name="add" as="element()?"/>
    <xsl:sequence select="string-join(distinct-values(tokenize($add/@place) ! (
      if (. = ('above', 'below', 'interlinear', 'supralinear', 'infralinear')) then 'interl.'
      else if (matches(., '^margin|margin$')) then 'in marg.'
      else if (. = 'top') then 'in marg. sup.' else if (. = 'bottom') then 'in marg. inf.'
      else if (. = 'inline') then () else .)), ', ')"/>
  </xsl:function>
  <!-- La place d'une leçon tout entière dans un <add>. -->
  <xsl:function name="f:lieu-de-lecon" as="xs:string">
    <xsl:param name="lecon" as="element()?"/>
    <xsl:variable name="add" select="$lecon/tei:add"/>
    <xsl:sequence select="if (count($add) = 1 and empty($lecon/node()[not(self::tei:add)][normalize-space()])) then f:lieu($add) else ''"/>
  </xsl:function>
  <!-- De même, pour l'appel d'une entrée hors de tout apparat. -->
  <xsl:function name="f:subst-seul-a-finir" as="element()?">
    <xsl:param name="t" as="text()"/>
    <xsl:sequence select="$t/preceding-sibling::node()[1][self::tei:subst or self::tei:del][f:subst-seul(.)][f:fin-de-mot(.) is $t]"/>
  </xsl:function>
  <!-- Hors de tout apparat : elle donne sa propre entrée. -->
  <xsl:function name="f:corrige-seul" as="xs:boolean">
    <xsl:param name="n" as="node()?"/>
    <xsl:sequence select="f:correction($n) and empty(f:lecon-de($n))
      and empty($n/(ancestor::tei:note | ancestor::tei:ref | ancestor::tei:bibl | ancestor::tei:figDesc | ancestor::tei:surplus))
      and (every $c in $n/ancestor::tei:choice satisfies
           exists($n/ancestor::* intersect $c/(tei:corr, tei:reg, tei:expan, tei:sic, tei:orig, tei:abbr, *[1])[1]))"/>
  </xsl:function>
  <!-- Hors de tout apparat : il donne sa propre entrée. -->
  <xsl:function name="f:retire-seul" as="xs:boolean">
    <xsl:param name="n" as="node()?"/>
    <xsl:sequence select="f:retire($n) and empty(f:lecon-de($n))"/>
  </xsl:function>
  <!-- Le texte du texte établi : sans l'espace qui précédait un <surplus>
       ôté, devant une ponctuation, une autre espace ou la fin. -->
  <xsl:function name="f:texte-etabli" as="xs:string">
    <xsl:param name="t" as="text()"/>
    <xsl:variable name="suivant" select="$t/following-sibling::node()[1]"/>
    <xsl:variable name="apres" select="$suivant/following-sibling::node()[1]"/>
    <xsl:sequence select="if (f:retire($suivant) and (empty($apres) or ($apres instance of text() and matches($apres, '^[\s,.;:!?)\]]'))))
      then replace(f:texte-net($t), '\s+$', '') else f:texte-net($t)"/>
  </xsl:function>

  <xsl:function name="f:sigles" as="xs:string">
    <xsl:param name="lecon" as="element()?"/>
    <xsl:variable name="sigles" select="f:wit($lecon)"/>
    <xsl:variable name="mention" select="if (empty($sigles) and exists($lecon)) then f:mention($lecon) else ''"/>
    <xsl:variable name="mains" select="$lecon ! f:mains(.)"/>
    <xsl:variable name="numero" select="if (count($sigles) = 1 and count($mains) = 1 and $forme-main != 'mot') then f:numero-de-main($mains) else ''"/>
    <xsl:sequence select="if (exists($sigles)) then string-join($sigles ! f:sigle(.), ' ')
                            || (if (empty($mains)) then ''
                                else if ($numero != '') then translate($numero, '0123456789', '⁰¹²³⁴⁵⁶⁷⁸⁹')
                                else if (count($sigles) = 1) then ' ' || f:nom-des-mains($mains)
                                else ' (' || f:nom-des-mains($mains) || ')')
                          else if ($mention = ('', $f:editeur)) then f:libelle('publication.editor_siglum') else $mention"/>
  </xsl:function>

  <!-- Les mains d'une leçon, ou d'une correction hors d'un apparat. Celle du
       <del> d'un <subst> ne compte pas : c'est l'<add> qui corrige. -->
  <xsl:function name="f:mains" as="xs:string*">
    <xsl:param name="e" as="element()"/>
    <xsl:variable name="lecon" select="$e[self::tei:lem or self::tei:rdg]"/>
    <xsl:sequence select="distinct-values(($e/@hand, $e/descendant::*[self::tei:add or self::tei:subst or self::tei:del[not(parent::tei:subst)]]
      [empty($lecon) or f:lecon-de(.) is $lecon]/@hand) ! tokenize(.))"/>
  </xsl:function>
  <!-- Le numéro d'une main : @n de sa fiche, sinon la fin de l'identifiant (« m2 »). -->
  <xsl:function name="f:numero-de-main" as="xs:string">
    <xsl:param name="main" as="xs:string"/>
    <xsl:variable name="n" select="string(f:fiche($main)/@n)"/>
    <xsl:sequence select="if (matches($n, '^[0-9]+$')) then $n else if (matches($main, '[0-9]$')) then replace($main, '^.*?0*([0-9]+)$', '$1') else ''"/>
  </xsl:function>
  <!-- « m. 2 », ou l'identifiant d'une main sans numéro. -->
  <xsl:function name="f:nom-des-mains" as="xs:string">
    <xsl:param name="mains" as="xs:string*"/>
    <xsl:sequence select="string-join(for $m in $mains return
      if (f:numero-de-main($m) != '') then 'm. ' || f:numero-de-main($m) else replace($m, '^.*#', ''), ', ')"/>
  </xsl:function>

  <!-- D'où vient une leçon sans témoin : ses sources (@source), sinon son
       auteur (@resp) ; $f:editeur s'il est nommé dans <titleStmt> ou
       <editionStmt>. Un renvoi sans fiche y est l'éditeur seulement si ces
       éléments ne donnent aucun identifiant ; sinon, son nom est imprimé. Avec un témoin, rien : @resp y dit qui a choisi, pas qui a écrit. -->
  <xsl:function name="f:mention" as="xs:string">
    <xsl:param name="e" as="element()"/>
    <xsl:variable name="sources" select="tokenize($e/@source)[contains(., '#') or not(contains(., ':'))]"/>
    <xsl:variable name="auteurs" select="tokenize($e/@resp)"/>
    <xsl:variable name="editeurs" select="$f:racine//tei:teiHeader/tei:fileDesc/(tei:titleStmt | tei:editionStmt)//@xml:id ! ('#' || .)"/>
    <xsl:variable name="autres" select="$auteurs[not(. = $editeurs)][exists($editeurs) or exists(f:fiche(.))]"/>
    <xsl:sequence select="if (exists(f:wit($e))) then ''
      else if (exists($sources)) then string-join($sources ! f:nom-de-source(.), ' ')
      else if (empty($auteurs)) then ''
      else if (exists($autres)) then string-join($auteurs ! f:nom-de-source(.), ' ') else $f:editeur"/>
  </xsl:function>
  <xsl:function name="f:fiche" as="element()?">
    <xsl:param name="renvoi" as="xs:string"/>
    <xsl:sequence select="if (starts-with($renvoi, '#')) then ($f:racine//*[@xml:id = substring($renvoi, 2)])[1] else ()"/>
  </xsl:function>
  <!-- Le nom court d'une source : son sigle, son titre abrégé, sinon son
       identifiant. -->
  <xsl:function name="f:nom-de-source" as="xs:string">
    <xsl:param name="renvoi" as="xs:string"/>
    <xsl:variable name="fiche" select="f:fiche($renvoi)"/>
    <xsl:sequence select="normalize-space(string(($fiche/tei:idno[@type = 'siglum'][normalize-space()],
      $fiche//tei:title[@type = ('short', 'abbr', 'abbreviated')][normalize-space()], replace($renvoi, '^.*#', ''))[1]))"/>
  </xsl:function>

  <!-- Le texte d'une leçon, hors des notes qu'elle contient (elle peut
       elle-même être dans une note). -->
  <xsl:function name="f:texte" as="xs:string">
    <xsl:param name="lecon" as="element()?"/>
    <xsl:variable name="notes" select="$lecon/descendant::tei:note"/>
    <xsl:sequence select="normalize-space(string-join($lecon/descendant::text()[empty(ancestor::tei:note intersect $notes)], ''))"/>
  </xsl:function>

  <!-- Le même, sans les <surplus> ôtés du texte ni les formes écartées d'un
       <choice>. -->
  <xsl:function name="f:texte-retenu" as="xs:string">
    <xsl:param name="lecon" as="element()"/>
    <xsl:variable name="hors" select="$lecon/descendant::tei:note | $lecon/descendant::*[self::tei:surplus or self::tei:del][f:retire(.)]
      | $lecon/descendant::tei:choice/(* except (tei:corr, tei:reg, tei:expan, tei:sic, tei:orig, tei:abbr, *[1])[1])
      | $lecon/descendant::tei:subst[f:subst-de-scribe(.)]/(node() except tei:add)
      | $lecon/descendant::tei:del[f:rature-de-mot(.)]"/>
    <xsl:sequence select="normalize-space(string-join($lecon/descendant::text()[empty(ancestor-or-self::node() intersect $hors)], ''))"/>
  </xsl:function>

  <!-- Une note écrite dans une leçon, et non dans une autre note. -->
  <xsl:function name="f:note-de-lecon" as="xs:boolean">
    <xsl:param name="n" as="element(tei:note)"/>
    <xsl:variable name="lecon" select="f:lecon-de($n)"/>
    <xsl:sequence select="exists($lecon) and empty($n/ancestor::tei:note intersect $lecon/descendant::*)"/>
  </xsl:function>
  <!-- L'espace après cette note, si un mot la touche. -->
  <xsl:function name="f:apres-note-de-lecon" as="xs:string">
    <xsl:param name="n" as="element(tei:note)"/>
    <xsl:sequence select="if (matches(string($n/following-sibling::node()[1]), '^[\p{L}\p{N}]')) then ' ' else ''"/>
  </xsl:function>
  <!-- La note d'une leçon vide dit déjà l'omission (« om. per hom. ») : ne pas
       répéter « om. ». -->
  <xsl:function name="f:omission-dite" as="xs:boolean">
    <xsl:param name="lecon" as="element()"/>
    <xsl:sequence select="matches(normalize-space(string($lecon/descendant::tei:note[1])), '^(om\.|omis|omit|deest|desunt)', 'i')"/>
  </xsl:function>

  <!-- Une leçon que le scribe a entièrement barrée : « debet del. B », sans « add. ». -->
  <xsl:function name="f:rature-seule" as="xs:boolean">
    <xsl:param name="lecon" as="element()?"/>
    <xsl:sequence select="exists($lecon//tei:del) and empty($lecon//text()[normalize-space()][empty(ancestor::tei:del | ancestor::tei:note)])"/>
  </xsl:function>

  <!-- Une omission : ni texte, ni lacune, ni rien qui ait valeur de leçon. -->
  <xsl:function name="f:omission" as="xs:boolean">
    <xsl:param name="lecon" as="element()?"/>
    <xsl:sequence select="exists($lecon) and f:texte($lecon) = ''
      and empty($lecon/descendant::*[self::tei:gap or self::tei:space or self::tei:app or self::tei:graphic
                                     or self::tei:lacunaStart or self::tei:lacunaEnd])"/>
  </xsl:function>

  <!-- Une leçon qui n'est qu'un début ou une fin de lacune. -->
  <xsl:function name="f:lacune" as="xs:boolean">
    <xsl:param name="lecon" as="element()?"/>
    <xsl:sequence select="exists($lecon/descendant::*[self::tei:lacunaStart or self::tei:lacunaEnd])
                          and f:texte($lecon) = ''"/>
  </xsl:function>

  <!-- Les témoins d'une balise de lacune, s'ils diffèrent de ceux de sa
       leçon (att.rdgPart) : à nommer après « lacuna incipit ». -->
  <xsl:function name="f:sigles-lacune" as="xs:string">
    <xsl:param name="balise" as="element()"/>
    <xsl:variable name="propres" select="tokenize(normalize-space(string($balise/@wit)), '\s+') ! replace(., '^.*#', '')"/>
    <xsl:variable name="lecon" select="$balise/ancestor::*[self::tei:lem or self::tei:rdg][1]"/>
    <xsl:sequence select="if (empty($propres) or (exists($lecon) and deep-equal(sort($propres), sort(f:wit($lecon)))))
                          then '' else string-join($propres ! f:sigle(.), ' ')"/>
  </xsl:function>

  <xsl:function name="f:apparat" as="map(*)">
    <xsl:param name="a" as="element(tei:app)"/>
    <xsl:variable name="retenue" select="f:choix($a)"/>
    <xsl:variable name="surplus" select="$retenue/descendant::*[self::tei:surplus or self::tei:del][f:lecon-de(.) is $retenue][f:retire(.)]"/>
    <xsl:variable name="corrections" select="$retenue/descendant::tei:choice[f:lecon-de(.) is $retenue][f:sic-en-ligne(., $retenue)]
      | $retenue/descendant::*[self::tei:subst or self::tei:del][f:lecon-de(.) is $retenue][f:corr-ex-en-ligne(., $retenue)]
      | $retenue/descendant::tei:unclear[f:lecon-de(.) is $retenue][f:flou(., $retenue)]
      | $retenue/descendant::tei:sic[f:lecon-de(.) is $retenue][f:sic-seul(., $retenue)]
      | $retenue/descendant::tei:add[f:lecon-de(.) is $retenue][f:ajout-de-scribe(., $retenue)]"/>
    <xsl:variable name="signes" select="$retenue/descendant::*[self::tei:gap or self::tei:space or self::tei:app or self::tei:graphic
      or self::tei:lacunaStart or self::tei:lacunaEnd][empty(ancestor::* intersect ($surplus, $corrections))]"/>
    <xsl:variable name="ajouts" select="exists($retenue) and (f:omission($retenue)
      or (exists(($surplus, $corrections)) and empty($signes) and f:texte-retenu($retenue) = ''))"/>
    <xsl:variable name="autres" select="f:lecons($a)[not(. is $retenue)]"/>
    <!-- Les témoins de la leçon retenue portent plus que le texte établi ;
         une leçon égale à ce texte n'est plus une variante. -->
    <xsl:variable name="complete" as="map(*)?">
      <xsl:if test="exists(($surplus, $corrections))">
        <xsl:variable name="sigles" select="if (exists(f:wit($retenue))) then f:sigles($retenue) else ''"/>
        <xsl:sequence select="map {'lecon': $retenue, 'genre': if ($ajouts and $sigles != '') then 'add' else 'lecon',
          'sigles': $sigles, 'suppression': $sigles = '' and exists($surplus[self::tei:surplus])}"/>
      </xsl:if>
    </xsl:variable>
    <xsl:variable name="variantes" select="if (empty(($surplus, $corrections)) or exists($signes)) then $autres
      else $autres[exists(descendant::*[not(self::tei:hi)]) or f:texte(.) != f:texte-retenu($retenue)]"/>
    <xsl:variable name="mention" select="if (exists($retenue/self::tei:lem)) then f:mention($retenue) else ''"/>
    <xsl:sequence select="map {
      'retenue': $retenue,
      'lemme': not($ajouts),
      'mention': if ($ajouts) then '' else $mention,
      'variantes': array { $complete, $variantes ! map {
          'lecon': .,
          'genre': if (f:omission(.)) then 'om' else if (f:lacune(.)) then 'lacune'
                   else if ($ajouts) then 'add' else 'lecon',
          'sigles': f:sigles(.),
          'suppression': $ajouts and $mention = $f:editeur and . is $variantes[last()] } } }"/>
  </xsl:function>
  <!-- L'entrée d'un <surplus> hors de tout apparat : « quatre delevi » ; d'un
       <del> : « quatre del. ». -->
  <xsl:function name="f:apparat-surplus" as="map(*)">
    <xsl:param name="s" as="element()"/>
    <xsl:sequence select="map {
      'retenue': (),
      'lemme': false(),
      'mention': '',
      'variantes': [ map {
          'lecon': $s,
          'genre': 'lecon',
          'sigles': if ($s/self::tei:del) then f:nom-des-mains(f:mains($s)) else '',
          'suppression': exists($s/self::tei:surplus) } ] }"/>
  </xsl:function>
  <!-- L'entrée d'un <subst> hors de tout apparat : « rex ] corr. ex dux ». Le
       lemme est le mot entier. -->
  <xsl:function name="f:apparat-subst" as="map(*)">
    <xsl:param name="s" as="element()"/>
    <xsl:variable name="mot" select="normalize-space(f:debut-de-mot($s) || string-join($s/tei:add//text()[empty(ancestor::tei:note | ancestor::tei:del)] ! f:texte-net(.))
      || f:lettres-de-fin(f:fin-de-mot($s)))"/>
    <xsl:sequence select="map {
      'retenue': $s/tei:add[1],
      'mot': $mot,
      'lemme': $mot != '',
      'mention': '',
      'variantes': [ map {
          'lecon': $s,
          'genre': 'corr',
          'sigles': f:nom-des-mains(f:mains($s)),
          'suppression': false() } ] }"/>
  </xsl:function>
  <!-- L'entrée d'un <sic>/<corr> hors de tout apparat : « rex ] correxi, res »,
       ou, si <corr> est vide, « quatre delevi ». -->
  <xsl:function name="f:apparat-correction" as="map(*)">
    <xsl:param name="c" as="element(tei:choice)"/>
    <xsl:variable name="corr" select="$c/tei:corr[1]"/>
    <xsl:variable name="ote" select="f:omission($corr)"/>
    <xsl:variable name="mention" select="(f:mention($corr), f:mention($c))[not(. = ('', $f:editeur))][1]"/>
    <xsl:sequence select="map {
      'retenue': $corr,
      'lemme': not($ote),
      'mention': if ($ote) then '' else ($mention, $f:correcteur)[1],
      'variantes': [ map {
          'lecon': $c/tei:sic[1],
          'genre': if (f:omission($c/tei:sic[1])) then 'om' else 'lecon',
          'sigles': '',
          'suppression': $ote } ] }"/>
  </xsl:function>

  <!-- Un <pb> à montrer : du témoin choisi, ou sans @edRef ; tous avec « aucun ». -->
  <xsl:function name="f:folio-montre" as="xs:boolean">
    <xsl:param name="pb" as="element()"/>
    <xsl:sequence select="$f:sans-temoin or normalize-space($pb/@edRef) = ''
      or $f:temoin = (tokenize(normalize-space($pb/@edRef), '\s+') ! replace(., '^.*#', ''))"/>
  </xsl:function>

  <!-- Une citation biblique : son @type contient « bible ». -->
  <xsl:function name="f:biblique" as="xs:boolean">
    <xsl:param name="cit" as="element()?"/>
    <xsl:sequence select="tokenize(normalize-space(string($cit/@type)), ' ') = 'bible'"/>
  </xsl:function>

  <!-- Le texte d'un <gap> : « [lacune] », ou « [lacune : étendue] ». -->
  <xsl:function name="f:texte-gap" as="xs:string">
    <xsl:param name="gap" as="element()"/>
    <xsl:sequence select="if ($gap/@extent) then f:libelle('publication.gap.extent', map {'extent': string($gap/@extent)})
                          else f:libelle('publication.gap')"/>
  </xsl:function>

  <!-- Les <pb> à montrer des leçons non retenues d'un apparat (red team 2) :
       ceux du témoin choisi (par @edRef, sinon par les témoins de leur
       leçon) ; tous avec « aucun ». Ils ne sont pas perdus avec leur leçon. -->
  <xsl:function name="f:folios-ecartes" as="element()*">
    <xsl:param name="a" as="element(tei:app)"/>
    <xsl:param name="retenue" as="element()?"/>
    <xsl:sequence select="f:lecons($a)[not(. is $retenue)]//tei:pb[$f:sans-temoin
      or (if (normalize-space(@edRef) != '')
          then $f:temoin = (tokenize(normalize-space(@edRef), '\s+') ! replace(., '^.*#', ''))
          else f:porte-temoin(ancestor::*[self::tei:lem or self::tei:rdg][1], $f:temoin))]"/>
  </xsl:function>
  <!-- Un tel <pb> précède-t-il tout texte de sa leçon ? Son folio est alors
       placé avant le texte de l'apparat, sinon après. -->
  <xsl:function name="f:folio-en-tete" as="xs:boolean">
    <xsl:param name="pb" as="element()"/>
    <xsl:param name="a" as="element(tei:app)"/>
    <xsl:variable name="lecon" select="$pb/ancestor::*[(self::tei:lem or self::tei:rdg) and ancestor::tei:app[1] is $a]"/>
    <xsl:sequence select="empty($lecon//text()[. &lt;&lt; $pb][normalize-space()][not(ancestor::tei:note)])"/>
  </xsl:function>

  <xsl:function name="f:folio" as="xs:string">
    <xsl:param name="pb" as="element()"/>
    <xsl:sequence select="concat('⟨', if ($f:sans-temoin and normalize-space($pb/@edRef) != '')
      then concat(replace(normalize-space($pb/@edRef), '(^|\s)#', '$1'), ' : ') else '', $pb/@n, '⟩')"/>
  </xsl:function>

  <!-- Sauts de ligne. Les <lb> contigus de plusieurs témoins (« fu <lb
       edRef="#A" break="no"/><lb edRef="#B"/>it ») sont une seule coupure :
       un mot coupé si l'un d'eux porte break="no", sinon une espace. Des
       blancs entre eux (un <lb> par ligne du fichier) n'y changent rien
       (Varians 0.9.3.4). -->
  <xsl:function name="f:lb-avant" as="element()*">
    <xsl:param name="n" as="node()"/>
    <xsl:variable name="debut" select="$n/preceding-sibling::node()[not(self::tei:lb or self::text()[not(normalize-space())])][1]"/>
    <xsl:sequence select="$n/preceding-sibling::tei:lb[empty($debut) or . &gt;&gt; $debut]"/>
  </xsl:function>
  <xsl:function name="f:lb-apres" as="element()*">
    <xsl:param name="n" as="node()"/>
    <xsl:variable name="fin" select="$n/following-sibling::node()[not(self::tei:lb or self::text()[not(normalize-space())])][1]"/>
    <xsl:sequence select="$n/following-sibling::tei:lb[empty($fin) or . &lt;&lt; $fin]"/>
  </xsl:function>
  <xsl:function name="f:lb-groupe" as="element()*">
    <xsl:param name="lb" as="element()"/>
    <xsl:sequence select="f:lb-avant($lb) | $lb | f:lb-apres($lb)"/>
  </xsl:function>
  <!-- Le <lb> qui donne l'espace de sa coupure : le premier du groupe, si
       aucun ne porte break="no". -->
  <xsl:function name="f:lb-espace" as="xs:boolean">
    <xsl:param name="lb" as="element()"/>
    <xsl:variable name="groupe" select="f:lb-groupe($lb)"/>
    <xsl:sequence select="not($groupe/@break = 'no') and $lb is $groupe[1]"/>
  </xsl:function>

  <!-- Espaces : les retours de ligne deviennent des espaces ; une coupure
       break="no" soude les segments d'un mot. -->
  <xsl:function name="f:texte-net" as="xs:string">
    <xsl:param name="t" as="text()"/>
    <xsl:variable name="s" select="if ($t/ancestor::*[@xml:space][1]/@xml:space = 'preserve')
      then string($t) else replace(string($t), '\s+', ' ')"/>
    <!-- Le premier et le dernier texte d'une didascalie touchent ses parenthèses (V0.9.3.1). -->
    <xsl:variable name="didascalie" select="$t/ancestor::tei:stage[1]//text()"/>
    <xsl:variable name="a" select="if (f:lb-avant($t)/@break = 'no' or $t is $didascalie[1])
      then replace($s, '^\s+', '') else $s"/>
    <xsl:sequence select="if (f:lb-apres($t)/@break = 'no' or $t is $didascalie[last()])
      then replace($a, '\s+$', '') else $a"/>
  </xsl:function>

</xsl:stylesheet>
