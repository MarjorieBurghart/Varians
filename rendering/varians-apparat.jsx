#target indesign
/*
  Varians : apparat critique par numéros de ligne, dans InDesign.

  À lancer sur un document ouvert depuis un IDML de Varians, une fois la mise
  en page faite, puis de nouveau après chaque changement. Le script :
  1. relit les repères que Varians a mis dans le texte (des notes d'InDesign,
     invisibles à l'impression : début et fin de chaque passage) ;
  2. page après page, cherche la ligne de chaque repère, écrit l'apparat et
     les sources au bas de la page, raccourcit d'autant le bloc de texte, et
     recommence jusqu'à ce que rien ne bouge. Un lemme qui est plusieurs fois
     sur sa ligne reçoit en exposant son numéro d'ordre ;
  3. écrit les numéros de ligne en marge.
  Il refait entièrement les calques « Varians, apparat » et « Varians,
  numéros de ligne » : ce qu'on y change à la main est perdu. Pour corriger une
  entrée, corriger la note dans le texte. Un seul « Annuler » défait le tout.

  ExtendScript est un JavaScript ancien (ES3) : ni let, ni JSON, ni trim. Il
  ne lit les accents de ce fichier que grâce à sa marque d'ordre (BOM) : la
  garder.
*/
(function () {
    var CALQUE_APPARAT = "Varians, apparat";
    var CALQUE_NUMEROS = "Varians, numéros de ligne";
    var HORS_NUMEROTATION = { "Titre de l'édition": 1, "Auteur": 1, "Titre des sigles": 1, "Sigles": 1,
        "Index, titre": 1, "Index, niveau 1": 1, "Index, niveau 2": 1, "Index, niveau 3": 1 };
    var ETAGES = [["A", "Apparat"], ["C", "Étage biblique"], ["B", "Étage des sources"]];
    var BALISES = { i: "it", b: "gras", c: "sc", e: "sup", n: "sub", u: "soul", s: "rature", g: "chevron" };
    var STYLES = [["sc", "Petites capitales"], ["sup", "Exposant"], ["sub", "Indice"], ["soul", "Souligné"], ["rature", "Barré"], ["chevron", "Chevron"]];

    // ---- Ce qui ne dépend pas d'InDesign ----

    function tableau(valeur) {
        return valeur !== null && typeof valeur === "object" && typeof valeur.length === "number" ? valeur : [valeur];
    }

    /* Un caractère hors du plan de base compte pour un dans InDesign, deux ici. */
    function longueur(texte) { return texte.replace(/[\uD800-\uDBFF][\uDC00-\uDFFF]/g, "x").length; }

    /* « v|A|12|D » ouvre le passage 12 ; « v|A|12|F|texte » le ferme. */
    function lireRepere(contenu) {
        var m = /^v\|([ABC])\|(\d+)\|([DF])(?:\|([\s\S]*))?$/.exec(contenu);
        return m ? { etage: m[1], id: m[2], debut: m[3] === "D", texte: m[4] || "" } : null;
    }

    function nomDeStyle(ouverts) {
        if (ouverts.it && ouverts.gras) { return "Italique gras"; }
        if (ouverts.it) { return "Italique"; }
        if (ouverts.gras) { return "Gras"; }
        for (var i = 0; i < STYLES.length; i++) { if (ouverts[STYLES[i][0]]) { return STYLES[i][1]; } }
        return "";
    }

    /* Ajoute à sortie {texte, plages} le texte balisé « ego <i>om.</i> ». */
    function ajouterBalise(sortie, balise) {
        var ouverts = {}, motif = /<(\/?)([ibcenusg])>|&(lt|gt|amp);|[^<&]+|[<&]/g, m;
        while ((m = motif.exec(balise)) !== null) {
            if (m[2]) {
                ouverts[BALISES[m[2]]] = (ouverts[BALISES[m[2]]] || 0) + (m[1] ? -1 : 1);
            } else {
                ajouter(sortie, m[3] ? { lt: "<", gt: ">", amp: "&" }[m[3]] : m[0], nomDeStyle(ouverts));
            }
        }
    }

    function ajouter(sortie, texte, style) {
        var debut = longueur(sortie.texte);
        sortie.texte += texte;
        if (style && texte) { sortie.plages.push([debut, longueur(sortie.texte) - 1, style]); }
    }

    /* Le rang du dernier élément de la suite croissante qui ne dépasse pas x. */
    function rang(suite, x) {
        var bas = 0, haut = suite.length - 1, milieu;
        if (haut < 0 || x < suite[0]) { return -1; }
        while (bas < haut) {
            milieu = Math.ceil((bas + haut) / 2);
            if (suite[milieu] <= x) { bas = milieu; } else { haut = milieu - 1; }
        }
        return bas;
    }

    /* Les mots d'un texte, en minuscules, et la place de leur premier caractère.
       Ce qui ne se voit pas (repères, tirets conditionnels) et les folios ou
       références entre chevrons ne coupent pas un mot et n'en sont pas. */
    function decouper(texte) {
        var s = texte.replace(/[\uD800-\uDBFF]([\uDC00-\uDFFF])/g, "$1"), m, mot, avant;
        s = s.replace(/[\u27E8\u2039][^\u27E8\u27E9\u2039\u203A]*[0-9][^\u27E8\u27E9\u2039\u203A]*[\u27E9\u203A]/g, function (x) { return x.replace(/[\s\S]/g, "\uFEFF"); });
        var mots = [], places = [];
        // Ni lettre, ni chiffre : sans \s, qui prend ou non le repère selon les moteurs.
        var motif = /[^\u0000-\u002F\u003A-\u0040\u005B-\u0060\u007B-\u00A9\u00AB\u00AC\u00AE-\u00B1\u00B4\u00B6-\u00B8\u00BB\u00BF\u2000-\u206F\u2329\u232A\u27E6-\u27EF\u3000-\u3011]+/g;
        while ((m = motif.exec(s)) !== null) {
            mot = m[0].replace(/[\uFEFF\u00AD]/g, "");
            if (!mot) { continue; }
            avant = /^[\uFEFF\u00AD]*/.exec(m[0])[0].length;
            mots.push(mot.toLowerCase());
            places.push(m.index + avant);
        }
        return { mots: mots, places: places, texte: s };
    }

    /* Les mots de « suite » sont-ils dans le texte à partir du mot k ? */
    function estLa(mots, k, suite) {
        if (k < 0 || k + suite.length > mots.length) { return false; }
        for (var i = 0; i < suite.length; i++) { if (mots[k + i] !== suite[i]) { return false; } }
        return true;
    }

    /* Le mot du texte où commence le lemme d'une entrée, ou -1 : un lemme abrégé,
       ou écrit par l'éditeur, n'est pas dans le texte. */
    function trouverLemme(entree, decoupe) {
        var bout = entree.texte.indexOf("<r/>");
        entree.lemme = [];
        if (bout < 0) { return -1; }
        var lemme = entree.texte.substring(0, bout);
        if (lemme.indexOf("[...]") >= 0) { return -1; }
        lemme = lemme.replace(/<[^>]*>/g, "").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&");
        var suite = entree.lemme = decouper(lemme).mots, k;
        if (!suite.length) { return -1; }
        if (entree.vide >= 0) {                        // une addition : le mot d'avant, ou celui d'après
            k = rang(decoupe.places, entree.vide);
            var memeParagraphe = k >= 0 && decoupe.texte.substring(decoupe.places[k], entree.vide + 1).indexOf("\r") < 0;
            if (memeParagraphe && estLa(decoupe.mots, k - suite.length + 1, suite)) { return k - suite.length + 1; }
            return estLa(decoupe.mots, k + 1, suite) ? k + 1 : -1;
        }
        k = rang(decoupe.places, entree.debut);
        if (k < 0 || decoupe.places[k] < entree.debut) { k++; }
        return estLa(decoupe.mots, k, suite) ? k : -1;
    }

    /* Le numéro d'ordre du lemme parmi les mêmes mots qui commencent à sa ligne ;
       « » s'il y est seul. « debuts » : le premier caractère de chaque ligne. */
    function ordre(entree, decoupe, debuts, fin) {
        if (!decoupe || entree.mot < 0) { return ""; }
        var place = decoupe.places[entree.mot], ligne = rang(debuts, place), avant = 0, apres = 0, k;
        if (ligne < 0 || place > fin) { return ""; }
        var limite = ligne + 1 < debuts.length ? debuts[ligne + 1] : fin + 1;
        for (k = entree.mot - 1; k >= 0 && decoupe.places[k] >= debuts[ligne]; k--) {
            if (estLa(decoupe.mots, k, entree.lemme)) { avant++; }
        }
        for (k = entree.mot + 1; k < decoupe.mots.length && decoupe.places[k] < limite; k++) {
            if (estLa(decoupe.mots, k, entree.lemme)) { apres++; }
        }
        return avant + apres ? String(avant + 1) : "";
    }

    function lireReglages(etiquette) {
        var r = { numerotation: "page", pas: "5", premier: "0", marge: "exterieure", unique: "true", separateur: "", gras: "true",
            ecart: "8" };
        var paires = etiquette.split("\n");
        for (var i = 0; i < paires.length; i++) {
            var signe = paires[i].indexOf("=");
            if (signe > 0) { r[paires[i].substring(0, signe)] = paires[i].substring(signe + 1); }
        }
        return r;
    }

    /* Le contenu du bas d'une page : pour chaque étage, ses entrées à la suite.
       numero(x) rend le numéro de la ligne du caractère x, « » s'il est
       hors de la page, et autre(x) ce qu'on écrit alors ; exposant(entree), le
       numéro d'ordre de son lemme. */
    function composer(entrees, reglages, numero, autre, exposant) {
        var sortie = { texte: "", plages: [], paragraphes: [] };
        for (var e = 0; e < ETAGES.length; e++) {
            var dernier = "", premiere = true;
            for (var i = 0; i < entrees.length; i++) {
                var entree = entrees[i];
                if (entree.etage !== ETAGES[e][0]) { continue; }
                if (premiere) {
                    if (sortie.texte) { sortie.texte += "\r"; }
                    sortie.paragraphes.push(ETAGES[e][1]);
                }
                var d = numero(entree.debut), f = numero(entree.fin) || autre(entree.fin);
                var lignes = d === f ? d : d + "\u2013" + f;
                if (lignes === dernier && reglages.unique === "true") {
                    ajouter(sortie, "\u2003" + (reglages.separateur ? reglages.separateur + " " : ""), "");
                } else {
                    if (!premiere) { ajouter(sortie, "\u2003", ""); }
                    ajouter(sortie, lignes, reglages.gras === "true" ? "Gras" : "");
                    ajouter(sortie, "\u00A0", "");
                }
                var bout = entree.texte.indexOf("<r/>");
                if (bout >= 0) {
                    ajouterBalise(sortie, entree.texte.substring(0, bout));
                    ajouter(sortie, exposant(entree), "Exposant");
                }
                ajouterBalise(sortie, bout < 0 ? entree.texte : entree.texte.substring(bout + 4));
                dernier = lignes;
                premiere = false;
            }
        }
        return sortie;
    }

    // ---- InDesign ----

    function trouverTexte(doc) {
        for (var i = 0; i < doc.stories.length; i++) {
            var notes = doc.stories[i].notes;
            for (var j = 0; j < notes.length; j++) {
                if (lireRepere(notes[j].texts[0].contents)) { return doc.stories[i]; }
            }
        }
        return null;
    }

    function lireEntrees(texte) {
        var par = {}, liste = [], incompletes = 0, reperes = {};
        for (var i = 0; i < texte.notes.length; i++) {
            var note = texte.notes[i], r = lireRepere(note.texts[0].contents);
            if (!r) { continue; }
            var place = note.storyOffset.index;
            reperes[place] = true;
            if (!par[r.id]) { par[r.id] = { etage: r.etage, id: r.id, debut: -1, fin: -1, texte: "" }; liste.push(par[r.id]); }
            // Le repère est lui-même un caractère : le passage est entre les deux.
            if (r.debut) { par[r.id].debut = place + 1; } else { par[r.id].fin = place - 1; par[r.id].texte = r.texte; }
        }
        var gardees = [];
        for (i = 0; i < liste.length; i++) {
            var e = liste[i];
            if (e.fin < 0) { incompletes++; continue; }       // la fin porte le texte
            if (e.debut < 0) { e.debut = e.fin; }
            while (reperes[e.debut] && e.debut <= e.fin) { e.debut++; }
            e.vide = -1;
            if (e.debut > e.fin) {
                e.vide = e.fin;
                // Passage vide (une addition) : la ligne est celle du mot qui précède.
                while (e.fin > 0 && (reperes[e.fin] || /^[ \u00A0\u202F]$/.test(String(texte.characters[e.fin].contents)))) { e.fin--; }
                e.debut = e.fin;
            }
            gardees.push(e);
        }
        gardees.sort(function (a, b) { return a.debut - b.debut || a.fin - b.fin || Number(a.id) - Number(b.id); });
        gardees.incompletes = incompletes;
        return gardees;
    }

    function premiers(collection) {
        var trouves = tableau(collection.everyItem().index), sur = trouves.length === collection.length;
        for (var i = 1; sur && i < trouves.length; i++) { sur = trouves[i] > trouves[i - 1]; }
        if (sur && trouves.length && trouves[0] === collection[0].insertionPoints[0].index) { return trouves; }
        trouves = [];
        for (i = 0; i < collection.length; i++) { trouves.push(collection[i].insertionPoints[0].index); }
        return trouves;
    }

    function calque(doc, nom) {
        var c = doc.layers.itemByName(nom);
        if (!c.isValid) { c = doc.layers.add({ name: nom }); }
        c.locked = false;
        for (var i = c.pageItems.length - 1; i >= 0; i--) { c.pageItems[i].remove(); }
        return c;
    }

    function executer() {
        var doc = app.activeDocument, texte = trouverTexte(doc);
        if (!texte) {
            alert("Ce document n'a pas les repères de Varians.\nIl faut un IDML fait avec l'apparat par numéros de ligne.");
            return;
        }
        var reglages = lireReglages(doc.extractLabel("varians"));
        var entrees = lireEntrees(texte);
        // Les mots du texte, pour les numéros d'ordre ; leurs places sont celles des caractères.
        var contenuDuTexte = String(texte.contents);
        var decoupe = longueur(contenuDuTexte) === texte.characters.length ? decouper(contenuDuTexte) : null;
        for (var q = 0; q < entrees.length; q++) {
            entrees[q].mot = decoupe ? trouverLemme(entrees[q], decoupe) : -1;
            // Une addition en tête de paragraphe a la ligne du mot qui la suit.
            if (entrees[q].vide >= 0 && entrees[q].mot >= 0 && decoupe.places[entrees[q].mot] > entrees[q].vide) {
                entrees[q].debut = entrees[q].fin = decoupe.places[entrees[q].mot];
            }
        }
        var calqueTexte = texte.textContainers[0].itemLayer;
        var calqueApparat = calque(doc, CALQUE_APPARAT), calqueNumeros = calque(doc, CALQUE_NUMEROS);
        var hauteurPage = Number(doc.documentPreferences.pageHeight);
        var ecart = Number(reglages.ecart), corps = Number(doc.paragraphStyles.itemByName("Apparat").pointSize);

        // Les paragraphes ne changent pas de place dans le texte : lus une fois.
        var paragraphes = premiers(texte.paragraphs), nomme = [];
        var styles = tableau(texte.paragraphs.everyItem().appliedParagraphStyle);
        for (var i = 0; i < paragraphes.length; i++) {
            nomme.push((styles.length === paragraphes.length ? styles[i] : texte.paragraphs[i].appliedParagraphStyle).name);
            // « Indices », le titre que l'index fait dans InDesign, n'est pas une ligne du texte.
            if (i && nomme[i - 1] === "Titre" && nomme[i].indexOf("Index, ") === 0) { nomme[i - 1] = "Index, titre"; }
        }

        function bas(bloc) { return hauteurPage - Number(bloc.parentPage.marginPreferences.bottom); }
        function etirer(bloc, fin) { var b = bloc.geometricBounds; bloc.geometricBounds = [b[0], b[1], fin, b[3]]; }

        /* Les lignes d'une page : premier caractère, ligne de base, numéro. */
        function lireLignes(bloc, depart) {
            var t = { debuts: [], bases: [], numeros: [], dernier: depart, fin: -1, page: bloc.parentPage.name };
            if (bloc.characters.length === 0) { return t; }
            t.debuts = premiers(bloc.lines);
            t.bases = tableau(bloc.lines.everyItem().baseline);
            t.fin = bloc.characters[-1].index;
            var n = reglages.numerotation === "page" ? 0 : depart;
            for (var k = 0; k < t.debuts.length; k++) {
                var p = rang(paragraphes, t.debuts[k]);
                if (HORS_NUMEROTATION[nomme[p]]) { t.numeros.push(0); continue; }
                if (reglages.numerotation === "paragraphe" && t.debuts[k] === paragraphes[p]) { n = 0; }
                t.numeros.push(++n);
            }
            t.dernier = n;
            return t;
        }
        function numeroDans(t) {
            return function (x) {
                if (t.fin < 0 || x < t.debuts[0] || x > t.fin) { return ""; }
                return String(t.numeros[rang(t.debuts, x)]);
            };
        }

        function ecrireBas(cadre, contenu) {
            cadre.contents = contenu.texte;
            for (var k = 0; k < contenu.paragraphes.length; k++) {
                cadre.paragraphs[k].applyParagraphStyle(doc.paragraphStyles.itemByName(contenu.paragraphes[k]), true);
            }
            for (k = 0; k < contenu.plages.length; k++) {
                var p = contenu.plages[k];
                cadre.parentStory.characters.itemByRange(p[0], p[1]).applyCharacterStyle(doc.characterStyles.itemByName(p[2]));
            }
        }
        /* Cale le cadre au bas de la page ; rend sa hauteur. */
        function caler(cadre, modele, fin) {
            var haut = Number(cadre.parentPage.marginPreferences.top);
            cadre.geometricBounds = [haut, modele[1], fin, modele[3]];
            cadre.recompose();
            var hauteur = Math.min(Number(cadre.lines[-1].baseline) + corps * 0.3 - haut, fin - haut);
            cadre.geometricBounds = [fin - hauteur, modele[1], fin, modele[3]];
            cadre.recompose();
            // Les jambages dépendent de la police : on agrandit tant que la dernière ligne ne tient pas.
            while (cadre.parentStory.overflows && hauteur < fin - haut) {
                hauteur = Math.min(hauteur + 1, fin - haut);
                cadre.geometricBounds = [fin - hauteur, modele[1], fin, modele[3]];
                cadre.recompose();
            }
            return hauteur;
        }

        var blocs = texte.textContainers, pages = [], trop = [];
        for (i = 0; i < blocs.length; i++) { etirer(blocs[i], bas(blocs[i])); }

        /* Une page : son bloc de texte et le cadre de son apparat. */
        function Feuille(bloc, depart) {
            this.bloc = bloc;
            this.depart = depart;
            this.fin = bas(bloc);
            this.bornes = bloc.geometricBounds;
            this.haut = Number(bloc.parentPage.marginPreferences.top);
            this.place = this.fin - this.haut - ecart - 4 * corps;        // toujours quelques lignes de texte
            this.cadre = null;
            this.ecrit = null;
        }
        /* Laisse la place « reserve » à l'apparat ; rend celle qu'il lui faut alors. */
        Feuille.prototype.essayer = function (reserve) {
            etirer(this.bloc, reserve > 0 ? this.fin - reserve - ecart : this.fin);
            this.bloc.recompose();
            var lignes = this.lignes = lireLignes(this.bloc, this.depart);
            this.entrees = [];
            for (var i = 0; i < entrees.length; i++) {
                if (lignes.fin >= 0 && entrees[i].debut >= lignes.debuts[0] && entrees[i].debut <= lignes.fin) { this.entrees.push(entrees[i]); }
            }
            // Une fin à une autre page : sa ligne n'est connue qu'à la fin ; on garde sa place.
            return this.ecrire(function () { return reglages.numerotation === "page" ? lignes.page + ".00" : "000"; });
        };
        Feuille.prototype.ecrire = function (autre) {
            if (!this.entrees.length) {
                if (this.cadre) { this.cadre.remove(); }
                this.cadre = this.ecrit = null;
                return 0;
            }
            var lignes = this.lignes, contenu = composer(this.entrees, reglages, numeroDans(this.lignes), autre, function (entree) {
                return ordre(entree, decoupe, lignes.debuts, lignes.fin);
            });
            if (!this.cadre) {
                this.cadre = this.bloc.parentPage.textFrames.add(calqueApparat, undefined, undefined, {
                    geometricBounds: [this.haut, this.bornes[1], this.fin, this.bornes[3]] });
                this.cadre.textFramePreferences.insetSpacing = [0, 0, 0, 0];
                this.cadre.textFramePreferences.ignoreWrap = true;
            }
            if (contenu.texte !== this.ecrit) {
                ecrireBas(this.cadre, contenu);
                this.ecrit = contenu.texte;
                this.hauteur = caler(this.cadre, this.bornes, this.fin);
            }
            return this.hauteur;
        };

        var depart = 0, bloc = blocs[0], garde = 0, vides = 0;
        while (bloc && garde++ < 5000) {
            var page = new Feuille(bloc, depart);
            var plein = page.essayer(0);                      // le bloc entier : il faut au plus cette place
            if (plein > 0) {
                // La plus petite place qui suffit à l'apparat du texte qu'elle laisse : avec plus de
                // place pour l'apparat, moins de texte, donc moins d'entrées.
                var insuffisant = 0, suffit = Math.min(plein, page.place), essai = page.essayer(suffit);
                if (essai > suffit + 0.01) { trop.push(page.lignes.page); }
                while (suffit - insuffisant > corps) {
                    var r = essai > insuffisant + corps / 2 && essai < suffit - corps / 2 ? essai : (suffit + insuffisant) / 2;
                    essai = page.essayer(r);
                    if (essai <= r + 0.01) { suffit = r; } else { insuffisant = r; essai = 0; }
                }
                page.essayer(suffit);
            }
            pages.push(page);
            depart = page.lignes.dernier;
            vides = page.lignes.fin < 0 ? vides + 1 : 0;
            var suivant = bloc.nextTextFrame;
            if (suivant && suivant.isValid) {
                bloc = suivant;
            } else if (texte.overflows && vides < 3) {        // une page peut rester blanche avant un titre
                bloc = nouvellePage(bloc);
            } else {
                bloc = null;
            }
        }

        function nouvellePage(avant) {
            var modele = avant.parentPage.appliedMaster;
            var page = doc.pages.add(LocationOptions.AT_END);
            page.appliedMaster = modele;
            var m = page.marginPreferences, gauche = page.side === PageSideOptions.LEFT_HAND;
            var x = Number(gauche ? m.right : m.left), largeur = Number(doc.documentPreferences.pageWidth);
            var ajoute = page.textFrames.add(calqueTexte, undefined, undefined, { geometricBounds: [Number(m.top), x,
                hauteurPage - Number(m.bottom), x + largeur - Number(m.left) - Number(m.right)] });
            avant.nextTextFrame = ajoute;
            return ajoute;
        }

        // Les passages qui finissent à une autre page : tous les numéros sont connus.
        function partout(x) {
            for (var k = 0; k < pages.length; k++) {
                var n = numeroDans(pages[k].lignes)(x);
                if (n) { return reglages.numerotation === "page" ? pages[k].lignes.page + "." + n : n; }
            }
            return "?";
        }
        for (i = 0; i < pages.length; i++) {
            if (pages[i].cadre) { pages[i].ecrire(partout); }
        }

        // Les numéros en marge.
        var pas = Number(reglages.pas), premier = Number(reglages.premier) || pas;
        var styleNumero = doc.paragraphStyles.itemByName("Numéro de ligne");
        for (i = 0; pas > 0 && i < pages.length; i++) {
            var t = pages[i].lignes, b = pages[i].bornes, surGauche = pages[i].bloc.parentPage.side === PageSideOptions.LEFT_HAND;
            var aGauche = reglages.marge === "gauche" || (reglages.marge === "exterieure" && surGauche)
                || (reglages.marge === "interieure" && !surGauche);
            for (var k = 0; k < t.numeros.length; k++) {
                var n = t.numeros[k];
                if (n < premier || (n - premier) % pas !== 0) { continue; }
                var bord = aGauche ? Number(b[1]) - 34 : Number(b[3]) + 10, base = Number(t.bases[k]);
                var numero = pages[i].bloc.parentPage.textFrames.add(calqueNumeros, undefined, undefined, {
                    geometricBounds: [base - 12, bord, base + 6, bord + 24], contents: String(n) });
                numero.textFramePreferences.insetSpacing = [0, 0, 0, 0];
                numero.textFramePreferences.firstBaselineOffset = FirstBaseline.FIXED_HEIGHT;
                numero.textFramePreferences.minimumFirstBaselineOffset = 12;
                numero.paragraphs[0].applyParagraphStyle(styleNumero, true);
                numero.paragraphs[0].justification = aGauche ? Justification.RIGHT_ALIGN : Justification.LEFT_ALIGN;
            }
        }

        // Les pages vides de la fin : seulement si elles n'ont que leur bloc de texte.
        for (i = pages.length - 1; i > 0 && pages[i].bloc.characters.length === 0; i--) {
            var vide = pages[i].bloc.parentPage;
            if (vide.pageItems.length > 1) { break; }
            pages[i].bloc.remove();
            vide.remove();
        }
        doc.activeLayer = calqueTexte;

        var bilan = "Apparat terminé : " + entrees.length + " entrées.";
        if (texte.overflows) { bilan += "\nIl reste du texte en excès à la dernière page."; }
        if (entrees.incompletes) { bilan += "\nRepères sans fin, laissés de côté : " + entrees.incompletes + "."; }
        if (!decoupe) { bilan += "\nLes mots répétés sur une ligne n'ont pas pu être numérotés."; }
        if (trop.length) { bilan += "\nApparat trop long pour la page : " + trop.join(", ") + "."; }
        alert(bilan);
    }

    function lancer() {
        var doc = app.activeDocument, vues = doc.viewPreferences, reglage = doc.textPreferences;
        var avant = { origine: vues.rulerOrigin, zero: doc.zeroPoint, unite: app.scriptPreferences.measurementUnit,
            dessin: app.scriptPreferences.enableRedraw, fil: reglage.smartTextReflow };
        try {
            vues.rulerOrigin = RulerOrigin.PAGE_ORIGIN;
            doc.zeroPoint = [0, 0];
            app.scriptPreferences.measurementUnit = MeasurementUnits.POINTS;
            app.scriptPreferences.enableRedraw = false;
            reglage.smartTextReflow = false;                  // le script ajoute et ôte les pages lui-même
            executer();
        } finally {
            reglage.smartTextReflow = avant.fil;
            app.scriptPreferences.enableRedraw = avant.dessin;
            app.scriptPreferences.measurementUnit = avant.unite;
            doc.zeroPoint = avant.zero;
            vues.rulerOrigin = avant.origine;
        }
    }

    if (app.documents.length === 0) { alert("Ouvrez d'abord le document."); return; }
    try {
        app.doScript(lancer, ScriptLanguage.JAVASCRIPT, [], UndoModes.ENTIRE_SCRIPT, "Varians : apparat par lignes");
    } catch (erreur) {
        alert("Varians : " + erreur.message + "\nLigne " + erreur.line + " du script.");
    }
}());
