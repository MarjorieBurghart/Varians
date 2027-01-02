// Un InDesign factice, pour essayer varians-apparat.jsx sans InDesign : juste
// ce que le script emploie, avec une police à chasse fixe.
// node indesign_factice.js script.jsx document.json → le résultat, en JSON.
"use strict";
const fs = require("fs"), vm = require("vm");
const source = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
const PAS = source.interligne, LARGEUR = source.corps * 0.45;

const suite = (elements, plus = {}) => new Proxy(elements, {
    get(t, nom) {
        if (nom in plus) return plus[nom];
        if (typeof nom === "string" && /^-\d+$/.test(nom)) return t[t.length + Number(nom)];
        if (nom === "everyItem") return () => new Proxy({}, { get: (_x, p) => t.map((e) => e[p]) });
        return t[nom];
    } });
const point = (index) => suite([{ index }]);

class Calque {
    constructor(name) { this.name = name; this.isValid = true; this.cadres = []; }
    get pageItems() { return suite(this.cadres.slice()); }
}
class Texte {                       // un <Story> : des caractères, des paragraphes
    constructor(signes, paras) { this.signes = signes; this.paras = paras; this.blocs = []; this.sale = true; this.styles = []; }
    composer() {
        if (!this.sale) return;
        this.sale = false;
        let i = 0;
        for (const bloc of this.blocs) {
            const [haut, gauche, bas, droite] = bloc.bornes, colonnes = Math.floor((droite - gauche) / LARGEUR);
            bloc.lignes = []; let y = haut, notes = 0;
            while (i < this.signes.length) {
                let j = i, c = 0, coupe = -1;
                while (j < this.signes.length && this.signes[j].c !== "\r") {
                    if (this.signes[j].c === " ") coupe = j;
                    c += this.signes[j].large === undefined ? 1 : this.signes[j].large;
                    if (c > colonnes) break;
                    j++;
                }
                if (j < this.signes.length && this.signes[j].c !== "\r") j = coupe > i ? coupe : j - 1;
                const appels = this.signes.slice(i, j + 1).reduce((s, x) => s + (x.note || 0), 0) * PAS * 0.8;
                if (y + PAS + notes + appels > bas + 0.01) break;
                y += PAS; notes += appels;
                bloc.lignes.push({ index: i, baseline: y - PAS * 0.25, insertionPoints: point(i) });
                i = j + 1;
            }
            bloc.fin = i; bloc.y = y + notes;
        }
        this.overflows_ = i < this.signes.length;
    }
    get overflows() { this.composer(); return this.overflows_; }
    get contents() { return this.signes.map((s) => s.c).join(""); }
    get textContainers() { return this.blocs.slice(); }
    get paragraphs() {
        return suite(this.paras.map((p) => ({ index: p.index, insertionPoints: point(p.index), appliedParagraphStyle: { name: p.style } })));
    }
    get notes() {
        return suite(this.signes.flatMap((s, index) => s.repere ? [{ texts: [{ contents: s.repere }], storyOffset: { index } }] : []));
    }
    get characters() { return suite(this.signes.map((s) => ({ contents: s.c })), { itemByRange: (a, b) => ({ applyCharacterStyle: (s) => {
        if (a > b || b >= this.signes.length) throw Error(`plage ${a}-${b} hors du texte`);
        this.styles.push([a, b, s.name]); } }) }); }
}
class Bloc {
    constructor(page, calque, texte) {
        this.parentPage = page; this.itemLayer = calque; this.parentStory = texte; this.textFramePreferences = {}; this.isValid = true;
        this.lignes = []; texte.blocs.push(this); page.blocs.push(this); calque.cadres.push(this);
    }
    get geometricBounds() { return this.bornes.slice(); }
    set geometricBounds(b) { if (b.some((x) => !Number.isFinite(x)) || b[2] <= b[0]) throw Error("bornes " + b); this.bornes = b; this.parentStory.sale = true; }
    set contents(t) {
        const signes = [...t].map((c) => ({ c })), paras = [{ index: 0 }];
        signes.forEach((s, i) => { if (s.c === "\r") paras.push({ index: i + 1 }); });
        Object.assign(this.parentStory, { signes, paras, sale: true, styles: [] });
    }
    get contents() { return this.parentStory.signes.map((s) => s.c).join(""); }
    recompose() { this.parentStory.composer(); }
    get lines() { this.recompose(); return suite(this.lignes); }
    get characters() {
        this.recompose();
        return this.lignes.length ? suite([{ index: this.lignes[0].index }, { index: this.fin - 1 }]) : suite([]);
    }
    get paragraphs() { return suite(this.parentStory.paras.map((p) => ({ applyParagraphStyle: (s) => { p.style = s.name; } }))); }
    get nextTextFrame() { const b = this.parentStory.blocs; return b[b.indexOf(this) + 1] || null; }
    set nextTextFrame(autre) { autre.parentStory = this.parentStory; this.parentStory.blocs.push(autre); this.parentStory.sale = true; }
    remove() {
        for (const liste of [this.parentPage.blocs, this.itemLayer.cadres, this.parentStory.blocs]) liste.splice(liste.indexOf(this), 1);
        this.parentStory.sale = true;
    }
}
const [haut, interieur, bas, exterieur] = source.marges;
class Page {
    constructor() { this.blocs = []; this.marginPreferences = { top: haut, left: interieur, bottom: bas, right: exterieur }; }
    get name() { return String(pages.indexOf(this) + 1); }
    get side() { return pages.indexOf(this) % 2 ? "gauche" : "droite"; }
    get pageItems() { return suite(this.blocs); }
    get textFrames() { return { add: (calque, _a, _b, plus) => { const b = new Bloc(this, calque, new Texte([], [])); Object.assign(b, plus); return b; } }; }
    remove() { pages.splice(pages.indexOf(this), 1); }
}
const pages = [], calques = [new Calque("Texte")];
const signes = [], paras = [];
for (const p of source.paragraphes) {
    paras.push({ index: signes.length, style: p.style });
    for (const m of p.morceaux) {
        if (m.t) signes.push(...[...m.t].map((c) => ({ c })));
        else if (m.repere) signes.push({ c: "\uFEFF", large: 0, repere: m.repere });
        else signes.push({ c: "*", note: 1 });
    }
    signes.push({ c: "\r" });
}
signes.pop();
const texte = new Texte(signes, paras);
for (let i = 0; i < source.pages; i++) {
    const page = new Page(); pages.push(page);
    const gauche = page.side === "gauche" ? exterieur : interieur;
    new Bloc(page, calques[0], texte).geometricBounds = [haut, gauche, source.hauteur - bas, gauche + source.largeur - interieur - exterieur];
}
const parNom = (corps) => ({ itemByName: (name) => ({ name, pointSize: corps }) }), messages = [];
const doc = {
    stories: [texte], extractLabel: () => source.reglages, viewPreferences: {}, textPreferences: {}, zeroPoint: [0, 0],
    documentPreferences: { pageHeight: source.hauteur, pageWidth: source.largeur },
    paragraphStyles: parNom(source.corps), characterStyles: parNom(0),
    layers: { itemByName: (n) => calques.find((c) => c.name === n) || { isValid: false }, add: ({ name }) => { const c = new Calque(name); calques.push(c); return c; } },
    pages: { add: () => { const p = new Page(); pages.push(p); return p; } } };
const enumeration = new Proxy({}, { get: (_t, n) => n });
const contexte = { app: { activeDocument: doc, documents: [doc], scriptPreferences: {}, doScript: (f) => f() }, alert: (m) => messages.push(m),
    PageSideOptions: { LEFT_HAND: "gauche", RIGHT_HAND: "droite" }, RulerOrigin: enumeration, MeasurementUnits: enumeration,
    ScriptLanguage: enumeration, UndoModes: enumeration, LocationOptions: enumeration, FirstBaseline: enumeration, Justification: enumeration };
const script = fs.readFileSync(process.argv[2], "utf8").replace(/^\uFEFF?#target.*/, "");
const passes = [];
for (let tour = 0; tour < 2; tour++) {               // relancé : le même résultat
    vm.runInNewContext(script, contexte);
    texte.sale = true; texte.composer();
    passes.push(pages.map((page) => {
        const sur = (nom) => page.blocs.filter((b) => b.itemLayer.name === nom), bloc = sur("Texte")[0], cadre = sur("Varians, apparat")[0];
        return { page: page.name, lignes: bloc.lignes.map((l, i) => signes.slice(l.index, (bloc.lignes[i + 1] || { index: bloc.fin }).index).map((s) => s.repere ? "" : s.c).join("")),
            styles: bloc.lignes.map((l) => paras.filter((p) => p.index <= l.index).pop().style),
            bas: bloc.bornes[2], libre: bloc.bornes[2] - bloc.y, apparat: cadre ? cadre.contents : "", haut: cadre ? cadre.bornes[0] : null,
            exposants: cadre ? cadre.parentStory.styles.filter((s) => s[2] === "Exposant").map((s) => s.slice(0, 2)) : [],
            etages: cadre ? cadre.parentStory.paras.map((p) => p.style) : [], deborde: cadre ? cadre.parentStory.overflows : false,
            numeros: sur("Varians, numéros de ligne").map((b) => b.contents) };
    }));
}
process.stdout.write(JSON.stringify({ messages, passes, reste: texte.overflows }));
