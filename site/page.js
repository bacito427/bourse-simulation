"use strict";
const NOMS = ["Claude", "Robot", "Toutes les actions de la liste", "ETF Monde"];
const couleur = nom => nom === "Argent versé" ? "var(--gris)" : `var(--s${NOMS.indexOf(nom)})`;
const nombre = (x, d) => x.toLocaleString("fr-FR", { minimumFractionDigits: d, maximumFractionDigits: d });
const euros = (x, d = 2) => nombre(x, d) + " €";
const pourcent = (x, d = 1) => (x > 0 ? "+" : "") + nombre(x, d) + " %";
const date = (iso, options = { day: "numeric", month: "long", year: "numeric" }) =>
  new Date(iso + "T12:00:00Z").toLocaleDateString("fr-FR", { ...options, timeZone: "UTC" });
const $ = id => document.getElementById(id);

// Tout le texte passe par textContent : rien n'est interprété comme du HTML.
function el(nom, texte, classe) {
  const e = document.createElement(nom);
  if (texte !== undefined) e.textContent = texte;
  if (classe) e.className = classe;
  return e;
}
function svg(nom, attributs, texte) {
  const e = document.createElementNS("http://www.w3.org/2000/svg", nom);
  for (const [k, v] of Object.entries(attributs)) e.setAttribute(k, v);
  if (texte !== undefined) e.textContent = texte;
  return e;
}
function etiquette(nom) {
  const e = el("span", undefined, "nom"), trait = el("span", undefined, "trait");
  trait.style.setProperty("--c", couleur(nom));
  e.append(trait, nom);
  return e;
}
function graduations(min, max) {
  const brut = (max - min) / 4 || 1, p = 10 ** Math.floor(Math.log10(brut));
  const pas = [1, 2, 5, 10].find(k => k * p >= brut) * p, r = [];
  for (let k = Math.ceil(min / pas); k * pas <= max + pas * 1e-9; k++) r.push(k * pas || 0);
  return r;
}

function tracer(boite, dates, series, unite, hauteur, achat) {
  boite.replaceChildren();
  const L = Math.max(boite.clientWidth - 18, 240), H = hauteur, g = 62, d = 14, h = 12, b = 26;
  const valeurs = Object.values(series).flat().filter(v => v !== null);
  let min = Math.min(...valeurs), max = Math.max(...valeurs);
  const marge = (max - min || Math.abs(max) || 1) * 0.08;
  min -= marge; max += marge;
  const n = dates.length;
  const x = i => n > 1 ? g + (L - g - d) * i / (n - 1) : (g + L - d) / 2;
  const y = v => h + (H - h - b) * (max - v) / (max - min);
  const s = svg("svg", { viewBox: `0 0 ${L} ${H}`, height: H, role: "img",
    "aria-label": Object.entries(series).map(([k, v]) => `${k} : ${unite(v[n - 1])}`).join(", ") });
  const traits = graduations(min, max);
  const decimales = traits.some(v => Math.abs(v - Math.round(v)) > 1e-6) ? 1 : 0;
  for (const v of traits) {
    s.append(svg("line", { x1: g, x2: L - d, y1: y(v), y2: y(v), stroke: "var(--grille)" }),
      svg("text", { x: g - 8, y: y(v) + 4, "text-anchor": "end" }, unite(v, decimales)));
  }
  s.append(svg("line", { x1: g, x2: L - d, y1: H - b, y2: H - b, stroke: "var(--axe)" }));
  const duree = (new Date(dates[n - 1]) - new Date(dates[0])) / 864e5;
  const options = duree > 150 ? { month: "short", year: "numeric" } : { day: "numeric", month: "short" };
  const reperes = Math.min(n, L < 520 ? 3 : 5);
  for (let k = 0; k < reperes; k++) {
    const i = reperes > 1 ? Math.round(k * (n - 1) / (reperes - 1)) : 0;
    const ancre = reperes === 1 ? "middle" : k === 0 ? "start" : k === reperes - 1 ? "end" : "middle";
    s.append(svg("text", { x: x(i), y: H - 7, "text-anchor": ancre }, date(dates[i], options)));
  }
  for (const [nom, v] of Object.entries(series)) {
    const c = nom === "Argent versé" || NOMS.includes(nom) ? couleur(nom) : "var(--s0)";
    let trace = "", pose = false;
    v.forEach((p, i) => { if (p === null) { pose = false; return; } trace += `${pose ? "L" : "M"}${x(i).toFixed(1)},${y(p).toFixed(1)}`; pose = true; });
    s.append(svg("path", { d: trace, fill: "none", stroke: c, "stroke-width": 2, "stroke-linejoin": "round",
      "stroke-dasharray": nom === "Argent versé" ? "5 4" : "none" }));
    if (n < 10) v.forEach((p, i) => p !== null && s.append(svg("circle", { cx: x(i), cy: y(p), r: 4, fill: c, stroke: "var(--surface)", "stroke-width": 1.5 })));
  }
  const iAchat = achat ? dates.indexOf(achat.date) : -1;
  if (iAchat >= 0) {
    const v = Object.values(series)[0][iAchat], gauche = iAchat > n / 2;
    s.append(svg("circle", { cx: x(iAchat), cy: y(v), r: 5, fill: "var(--surface)", stroke: "var(--encre)", "stroke-width": 2 }),
      svg("text", { x: x(iAchat) + (gauche ? -10 : 10), y: y(v) + (y(v) < H / 2 ? 18 : -10), "text-anchor": gauche ? "end" : "start", class: "achat" }, "Achat"));
  }
  const curseur = svg("line", { y1: h, y2: H - b, stroke: "var(--axe)", visibility: "hidden" });
  s.append(curseur);
  const bulle = el("div", undefined, "bulle");
  bulle.hidden = true;
  boite.append(s, bulle);
  boite.tabIndex = 0;
  let courant = n - 1;
  function montrer(i) {
    courant = Math.max(0, Math.min(n - 1, i));
    curseur.setAttribute("x1", x(courant)); curseur.setAttribute("x2", x(courant));
    curseur.setAttribute("visibility", "visible");
    bulle.replaceChildren(el("div", date(dates[courant])));
    for (const [nom, v] of Object.entries(series).sort((p, q) => q[1][courant] - p[1][courant])) {
      if (v[courant] === null) continue;
      const ligne = el("div");
      ligne.append(NOMS.includes(nom) || nom === "Argent versé" ? etiquette(nom) : nom, el("b", unite(v[courant])));
      bulle.append(ligne);
    }
    bulle.hidden = false;
    const place = x(courant) + 8, w = bulle.offsetWidth;
    bulle.style.left = Math.max(4, place + w + 16 > L ? place - w - 12 : place + 12) + "px";
  }
  function cacher() { bulle.hidden = true; curseur.setAttribute("visibility", "hidden"); }
  s.addEventListener("pointermove", e => montrer(Math.round((e.clientX - s.getBoundingClientRect().left - g) / (L - g - d) * (n - 1))));
  s.addEventListener("pointerdown", e => montrer(Math.round((e.clientX - s.getBoundingClientRect().left - g) / (L - g - d) * (n - 1))));
  s.addEventListener("pointerleave", cacher);
  boite.onblur = cacher;
  boite.onkeydown = e => {
    const pas = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
    if (pas) { e.preventDefault(); montrer(bulle.hidden ? n - 1 : courant + pas); }
  };
}

let donnees, periode = "direct";

function courbe() {
  const b = donnees[periode], direct = periode === "direct";
  $("titre-courbe").textContent = direct ? "Qui gagne ?" : "Test sur le passé";
  $("note-courbe").textContent = direct
    ? "Performance de chaque portefeuille, sans l'effet des versements."
    : "Valeur en euros avec 10 € par mois. Résultat embelli : la liste d'actions a été choisie en connaissant déjà la suite. Claude n'y figure pas pour la même raison.";
  $("legende").replaceChildren();
  if (!b.dates.length) {
    $("courbe").replaceChildren(el("p", `La course commence avec les cours du ${date(donnees.debut)}.`, "vide"));
    $("courbe").removeAttribute("tabindex");
    return;
  }
  const series = Object.fromEntries(Object.entries(b.portefeuilles).map(([k, v]) => [k, direct ? v.performance : v.valeur]));
  if (!direct) series["Argent versé"] = b.verse;
  tracer($("courbe"), b.dates, series, direct ? pourcent : euros, 340);
  $("legende").append(...Object.keys(series).map(etiquette));
}

function cartes() {
  const b = donnees.direct, fin = b.dates.length - 1;
  $("cartes").replaceChildren(...(fin < 0 ? [] : Object.entries(b.portefeuilles).map(([nom, p]) => {
    const c = el("div", undefined, "carte"), gain = p.valeur[fin] - b.verse[fin];
    c.append(etiquette(nom), el("strong", euros(p.valeur[fin])),
      el("span", `${gain > 0 ? "+" : ""}${euros(gain)} pour ${euros(b.verse[fin], 0)} versés`, "gris"));
    return c;
  })));
}

function choix() {
  const decision = donnees.decisions[0];
  $("choix").replaceChildren();
  if (!decision) { $("resume").textContent = "Aucune décision pour l'instant."; return; }
  $("resume").textContent = `${date(decision.date)} : ${decision.resume}`;
  const aTracer = [];
  const { positions: tenues, achats } = donnees.direct.portefeuilles.Claude;
  for (const [t, c] of Object.entries(decision.choix)) {
    const v = donnees.cours.actions[t], connus = v.filter(p => p !== null), bloc = el("article");
    const evolution = connus.length ? ` · Cours : ${euros(connus.at(-1))}, ${pourcent((connus.at(-1) / connus[0] - 1) * 100, 0)} en 6 mois` : "";
    const boite = el("div", undefined, "graphe");
    const a = t in tenues ? achats[t] : null;
    let ligne = "Pas encore achetée : achat à la clôture du prochain jour de bourse, vers 22 h.";
    if (a) {
      const gain = connus.length ? ` Gain ou perte : ${pourcent((connus.at(-1) / a.prix - 1) * 100)}.` : "";
      ligne = a.premier === a.prix
        ? `Achetée le ${date(a.date)} vers 22 h, à ${euros(a.prix)} l'action.${gain}`
        : `Premier achat le ${date(a.date)} vers 22 h, à ${euros(a.premier)} l'action. Prix moyen avec les achats suivants : ${euros(a.prix)}.${gain}`;
    }
    bloc.append(el("h3", `${t} · ${nombre(c.part * 100, 0)} %`), el("p", ligne),
      el("span", (t in tenues ? `${euros(tenues[t])} en portefeuille` : "Pas encore en portefeuille") + evolution, "gris"),
      boite, el("p", c.raison));
    $("choix").append(bloc);
    if (connus.length) aTracer.push([boite, { [t]: v }, a]);
  }
  // Une fois tous les blocs en place, leur largeur est la bonne.
  for (const [boite, serie, a] of aTracer) tracer(boite, donnees.cours.dates, serie, euros, 170, a);
}

function mouvements() {
  const lignes = ["Claude", "Robot"].flatMap(nom => donnees.direct.portefeuilles[nom].mouvements.flatMap(m => m.ordres.map(o => ({ nom, date: m.date, ...o }))))
    .sort((a, b) => b.date.localeCompare(a.date));
  if (!lignes.length) { $("mouvements").replaceChildren(el("p", "Aucun achat pour l'instant.", "gris")); return; }
  const table = el("table"), tete = el("tr");
  tete.append(...["Date", "Qui", "Sens", "Action", "Prix de l'action", "Montant"].map(t => el("th", t)));
  table.append(tete);
  for (const m of lignes) {
    const r = el("tr");
    r.append(...[date(m.date), m.nom, m.sens, m.action, euros(m.cours), euros(m.montant)].map(t => el("td", t)));
    table.append(r);
  }
  $("mouvements").replaceChildren(table);
}

function historique() {
  const anciennes = donnees.decisions.slice(1);
  $("historique").replaceChildren(...(anciennes.length ? anciennes.map(d => {
    const bloc = el("details"), liste = el("ul");
    liste.append(...Object.entries(d.choix).map(([t, c]) => el("li", `${t} (${nombre(c.part * 100, 0)} %) : ${c.raison}`)));
    bloc.append(el("summary", date(d.date)), el("p", d.resume), liste);
    return bloc;
  }) : [el("p", "C'est la première, il n'y en a pas encore d'autre.", "gris")]));
}

function dessiner() { courbe(); choix(); }

document.querySelectorAll("[data-periode]").forEach(b => b.addEventListener("click", () => {
  periode = b.dataset.periode;
  document.querySelectorAll("[data-periode]").forEach(c => c.setAttribute("aria-pressed", c === b));
  courbe();
}));

fetch("donnees.json", { cache: "no-cache" }).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); }).then(d => {
  donnees = d;
  $("maj").textContent = `Derniers cours : ${date(d.cours_du)}. Mise à jour chaque nuit après un jour de bourse.`;
  cartes(); mouvements(); historique(); dessiner();
  let largeur = innerWidth, attente;
  addEventListener("resize", () => { if (innerWidth !== largeur) { largeur = innerWidth; clearTimeout(attente); attente = setTimeout(dessiner, 150); } });
}).catch(() => { $("maj").textContent = "Les données n'ont pas pu être chargées. Réessaie dans quelques minutes."; });
