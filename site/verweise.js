// Verweisnetz: Filter, Zeichnung, Tabellen, einzelne Verweise. Alle Zahlen kommen aus data/verweise/netz.json;
// die einzelnen Verweise werden erst geladen, wenn ein Band, ein Paar oder ein Stück gewählt ist.
const COLL = { ssrq: "SSRQ", ea: "EA", qw: "QW", qsg: "QSG", smr: "Hidber, Justinger, Anshelm, Steck/Tobler", zeitschrift: "Zeitschriften", werk: "weitere Werke" };
const ART = { verweis: "Verweis", druck: "Druck", regest: "Regest", "gleicher Text": "gleicher Text", literatur: "Literatur", artikel: "Sachartikel → Abschied", abschied: "Abschied → Sachartikel" };
const STUFE = { stueck: "Stück", seite: "Seite", band: "Band", stelle: "Stelle" };
const ZEIGE = 400, SEITE = 100;
const num = (n) => n.toLocaleString("de-CH");
const SVG = "http://www.w3.org/2000/svg";
const el = (tag, attrs = {}, text) => {
  const e = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (text !== undefined) e.textContent = text;
  return e;
};
const farbe = (c) => getComputedStyle(document.documentElement).getPropertyValue(`--v-${c}`).trim();

async function refsPage() {
  const D = await json("data/verweise/netz.json");
  const B = D.baende.map(([id, coll, kurz, titel, url, x, y]) => ({ id, coll, kurz, titel, url, x, y }));
  const byId = new Map(B.map((b, i) => [b.id, i]));
  const form = $("#filter");
  const colls = Object.keys(COLL);
  const boxes = (name, only) => colls.filter((c) => only(c)).map((c) => `<label><input type="checkbox" name="${name}" value="${c}" checked> ${COLL[c]}</label>`).join("");
  const von = new Set(D.zahlen.map((z) => B[z[0]].coll)), nach = new Set(D.zahlen.map((z) => B[z[1]].coll));
  $("#f-von").innerHTML = boxes("von", (c) => von.has(c));
  $("#f-nach").innerHTML = boxes("nach", (c) => nach.has(c));
  $("#baende").innerHTML = B.map((b) => `<option value="${esc(b.kurz)}">${esc(b.titel === b.kurz ? "" : b.titel)}</option>`).join("");
  $("#legende").innerHTML = colls.map((c) => `<span><svg class="form" viewBox="-6 -6 12 12" aria-hidden="true">${forme(c, 5)}</svg>${COLL[c]}</span>`).join("");

  let paar = null, stueck = null, zeilen = [], gezeigt = 0, lauf = 0;
  const sel = {};                                  // the filter as read from the form

  function forme(c, r) {
    if (c === "werk") return `<rect x="${-r * 0.9}" y="${-r * 0.9}" width="${r * 1.8}" height="${r * 1.8}" fill="${farbe(c)}"/>`;
    if (c === "zeitschrift") return `<path d="M0 ${-r * 1.15}L${r * 1.15} 0L0 ${r * 1.15}L${-r * 1.15} 0Z" fill="${farbe(c)}"/>`;
    return `<circle r="${r}" fill="${farbe(c)}"/>`;
  }
  function lies() {
    const f = new FormData(form);
    const menge = (name, all) => { const s = new Set((f.get(name) || "").split(",").filter(Boolean).map((v) => all.indexOf(v))); return s.size ? s : null; };
    sel.von = new Set(f.getAll("von")); sel.nach = new Set(f.getAll("nach"));
    sel.art = f.get("art") === "*" ? null : menge("art", D.arten) || new Set(D.arten.map((a, i) => (["artikel", "abschied"].includes(a) ? -1 : i))); sel.stufe = menge("stufe", D.stufen); sel.herkunft = menge("herkunft", D.herkunft);
    sel.ab = parseInt(f.get("ab"), 10) || 0; sel.bis = parseInt(f.get("bis"), 10) || 0;
    sel.innen = !!f.get("innen"); sel.reihe = !!f.get("reihe");
    const name = (f.get("band") || "").trim().toLowerCase();
    const i = name ? B.findIndex((b) => b.kurz.toLowerCase() === name || b.id.toLowerCase() === name) : -1;
    sel.band = i >= 0 ? i : null; sel.unbekannt = name && i < 0;
    form.elements.band.setAttribute("aria-invalid", sel.unbekannt ? "true" : "false");
  }
  // one reference or one count: from, to, kind, level, origin, year
  function passt(a, b, art, stufe, herk, jahr) {
    if (!sel.von.has(B[a].coll) || !sel.nach.has(B[b].coll)) return false;
    if (a === b ? !sel.innen : !sel.reihe && B[a].coll === B[b].coll) return false;
    if (sel.art && !sel.art.has(art) || sel.stufe && !sel.stufe.has(stufe) || sel.herkunft && !sel.herkunft.has(herk)) return false;
    if ((sel.ab || sel.bis) && !jahr) return false;
    const z = Math.floor(jahr / 10) * 10;
    if (sel.ab && z < Math.floor(sel.ab / 10) * 10 || sel.bis && z > Math.floor(sel.bis / 10) * 10) return false;
    return sel.band === null || a === sel.band || b === sel.band;
  }

  function zeichne() {
    lies();
    const paare = new Map(), aus = new Array(B.length).fill(0), ein = new Array(B.length).fill(0), m = {};
    let summe = 0;
    for (const [a, b, art, stufe, herk, jahr, n] of D.zahlen) {
      if (!passt(a, b, art, stufe, herk, jahr)) continue;
      summe += n;
      const k = a * 1000 + b;
      paare.set(k, (paare.get(k) || 0) + n);
      aus[a] += n; if (a !== b) ein[b] += n;
      const c = `${B[a].coll}>${B[b].coll}`;
      m[c] = (m[c] || 0) + n;
    }
    const liste = [...paare].map(([k, n]) => [Math.floor(k / 1000), k % 1000, n]).sort((x, y) => y[2] - x[2]);
    const zitiert = new Set(liste.map((p) => p[1])).size;
    $("#summe").innerHTML = sel.unbekannt ? "Diesen Band gibt es nicht; die Vorschläge erscheinen beim Tippen."
      : `<b>${num(summe)}</b> von ${num(D.anzahl)} Verweisen · ${num(new Set(liste.map((p) => p[0])).size)} verweisende, ${num(zitiert)} zitierte Bände und Werke`;
    netz(liste, aus, ein);
    matrix(m);
    $("#paare tbody").innerHTML = liste.slice(0, 40).map(([a, b, n]) => `<tr><td>${esc(B[a].kurz)}</td><td>${esc(B[b].kurz)}</td><td class="zahl"><button type="button" data-a="${a}" data-b="${b}">${num(n)}</button></td></tr>`).join("")
      || '<tr><td colspan="3">Keine Verweise mit diesen Filtern.</td></tr>';
    merke();
    einzeln();
  }

  function netz(liste, aus, ein) {
    const svg = $("#netz");
    svg.replaceChildren();
    const linien = el("g"), punkte = el("g"), schrift = el("g");
    const quer = liste.filter(([a, b]) => a !== b), oben = quer.slice(0, ZEIGE), max = quer.length ? quer[0][2] : 1;
    const F = Object.fromEntries(colls.map((c) => [c, farbe(c)]));
    for (const [a, b, n] of oben.reverse()) {
      const p = B[a], q = B[b], mx = (p.x + q.x) / 2, my = (p.y + q.y) / 2, dx = q.x - p.x, dy = q.y - p.y;
      const l = el("path", { class: "linie", d: `M${p.x} ${p.y}Q${mx - dy * 0.14} ${my + dx * 0.14} ${q.x} ${q.y}`, stroke: F[p.coll],
        "stroke-width": (1 + 7 * Math.sqrt(n / max)).toFixed(1), "stroke-opacity": (0.16 + 0.34 * Math.sqrt(n / max)).toFixed(2), "data-a": a, "data-b": b, "data-n": n });
      if (paar && paar[0] === a && paar[1] === b) l.classList.add("an");
      linien.append(l);
    }
    const namen = {};
    B.forEach((b, i) => {
      const n = aus[i] + ein[i], r = n ? Math.min(D.rmax, D.rmin + (D.rmax - D.rmin) * Math.sqrt(n / D.top)) : D.rmin;
      const g = el("g", { transform: `translate(${b.x} ${b.y})` });
      g.innerHTML = forme(b.coll, r);
      const f = g.firstChild;
      f.setAttribute("class", `punkt${n ? "" : " leer"}${sel.band === i ? " an" : ""}`);
      f.dataset.i = i; f.dataset.aus = aus[i]; f.dataset.ein = ein[i];
      punkte.append(g);
      if (n) (namen[b.coll] ??= []).push([n, r, b]);
    });
    for (const [c, l] of Object.entries(namen)) {
      const belegt = [];
      for (const [, r, b] of l.sort((x, y) => y[0] - x[0]).slice(0, c === "ssrq" ? 14 : 9)) {   // names that would cover each other are left to the tooltip
        const t = b.kurz.replace(/^(SSRQ|EA|QW|QSG Bd\.) /, ""), w = t.length * 6, y = b.y + r + 11;
        if (belegt.some(([x0, y0, w0]) => Math.abs(b.x - x0) < (w + w0) / 2 + 2 && Math.abs(y - y0) < 12)) continue;
        belegt.push([b.x, y, w]);
        schrift.append(el("text", { x: b.x, y, "text-anchor": "middle" }, t));
      }
    }
    for (const c of colls) {
      const l = B.filter((b) => b.coll === c);
      if (l.length) schrift.append(el("text", { class: "gruppe", x: l.reduce((s, b) => s + b.x, 0) / l.length, y: Math.min(...l.map((b) => b.y)) - 24, "text-anchor": "middle" }, COLL[c]));
    }
    svg.append(linien, punkte, schrift);
    $("#netzhinweis").textContent = quer.length > ZEIGE ? `Gezeichnet sind die ${ZEIGE} stärksten von ${num(quer.length)} Verbindungen; gezählt sind alle.` : `${num(quer.length)} Verbindungen zwischen Bänden und Werken.`;
  }

  function matrix(m) {
    const zeilen = colls.filter((c) => von.has(c)), spalten = colls.filter((c) => nach.has(c));
    const top = Math.max(1, ...Object.values(m));
    $("#matrix").innerHTML = `<thead><tr><th></th>${spalten.map((c) => `<th>${COLL[c]}</th>`).join("")}</tr></thead><tbody>${zeilen.map((z) => `<tr><th>${COLL[z]}</th>${spalten.map((s) => {
      const n = m[`${z}>${s}`] || 0;
      return `<td${n ? ` style="background:rgba(47,110,165,${(0.05 + 0.3 * Math.sqrt(n / top)).toFixed(2)})"` : ""}>${n ? num(n) : "–"}</td>`;
    }).join("")}</tr>`).join("")}</tbody>`;
  }

  // ---------------------------------------------------------------- tooltip
  const tip = $("#tip"), rahmen = $(".netzrahmen");
  $("#netz").addEventListener("pointermove", (ev) => {
    const t = ev.target, d = t.dataset || {};
    tip.hidden = !(d.i || d.n);
    if (tip.hidden) return;
    if (d.i) {
      const b = B[d.i];
      tip.innerHTML = `<b>${esc(b.kurz)}</b><br>${b.titel !== b.kurz ? `${esc(b.titel)}<br>` : ""}verweist ${num(+d.aus)}-mal, wird ${num(+d.ein)}-mal zitiert`;
    } else tip.innerHTML = `<b>${num(+d.n)}</b> ${+d.n === 1 ? "Verweis" : "Verweise"}<br>${esc(B[d.a].kurz)} → ${esc(B[d.b].kurz)}`;
    const r = rahmen.getBoundingClientRect(), x = ev.clientX - r.left, w = tip.offsetWidth;
    tip.style.left = `${(x + w + 24 > r.width ? Math.max(4, x - w - 14) : x + 14) + rahmen.scrollLeft}px`;
    tip.style.top = `${ev.clientY - r.top + 12}px`;
    for (const l of $("#netz").querySelectorAll(".linie")) l.classList.toggle("fern", !!d.i && l.dataset.a !== d.i && l.dataset.b !== d.i);
  });
  $("#netz").addEventListener("pointerleave", () => { tip.hidden = true; $("#netz").querySelectorAll(".fern").forEach((l) => l.classList.remove("fern")); });
  $("#netz").addEventListener("click", (ev) => {
    const d = ev.target.dataset || {};
    if (d.i) { paar = null; stueck = null; form.elements.band.value = B[d.i].kurz; zeichne(); }
    else if (d.n) waehle(+d.a, +d.b);
  });
  $("#paare").addEventListener("click", (ev) => { const d = ev.target.dataset; if (d.a) waehle(+d.a, +d.b); });
  function waehle(a, b) { paar = [a, b]; stueck = null; merke(); einzeln().then(() => $("#liste").scrollIntoView({ block: "start" })); }

  // ---------------------------------------------------------------- the references themselves
  const lager = {};
  const datei = (v) => (B[byId.get(v)].coll === "werk" ? `werk_${v}` : v);      // wie file_name in vv/refs/site.py
  const hole = (art, v) => (lager[`${art}/${v}`] ??= json(`data/verweise/${art}/${datei(v)}.json`));
  async function einzeln() {
    const meins = ++lauf;
    const offen = stueck || paar || sel.band !== null;
    $("#liste").hidden = !offen;
    if (!offen) return;
    const titel = $("#listentitel");
    if (!$("#suche")) $("#listenkopf").innerHTML = '<label>In der Liste suchen <input type="search" id="suche" placeholder="Wort oder Nummer"></label><span id="listenzahl" aria-live="polite"></span><button type="button" id="zu">Auswahl aufheben</button>';
    let raus = [];                                  // [file, row]
    const nimm = async (v, nur) => { const f = await hole("von", v); for (const [i, r] of f.verweise.entries()) if (!nur || nur(r, i)) raus.push([f, r]); };
    const rein = async (v, slug, ohne) => {
      const m = await hole("nach", v).catch(() => ({}));
      await Promise.all(Object.entries(m).filter(([a]) => a !== ohne && sel.von.has(B[byId.get(a)].coll)).map(([a, s]) => {
        const want = new Set(slug === null ? Object.values(s).flat() : s[slug] || []);
        return want.size ? nimm(a, (r, i) => want.has(i)) : null;
      }));
    };
    if (stueck) {
      const [v, slug] = [stueck.split("/")[0], stueck.split("/").slice(1).join("/")];
      await Promise.all([nimm(v, (r) => r[0] === stueck).catch(() => {}), rein(v, slug, null)]);
      const p = raus.map(([f]) => f.stuecke[stueck]).find(Boolean);
      titel.textContent = `${name(stueck, p)}: Verweise von diesem Stück und auf dieses Stück`;
    } else if (paar) {
      await nimm(B[paar[0]].id, (r) => r[1].split("/")[0] === B[paar[1]].id);
      titel.textContent = `${B[paar[0]].kurz} → ${B[paar[1]].kurz}`;
    } else {
      const v = B[sel.band].id;
      await Promise.all([nimm(v).catch(() => {}), rein(v, null, v)]);
      titel.textContent = `${B[sel.band].kurz}: Verweise von hier und hierher`;
    }
    if (meins !== lauf) return;
    const vol = (x) => byId.get(x.split("/")[0]);
    // a chosen piece shows all its references, also those within its volume
    zeilen = raus.filter(([, r]) => stueck || passt(vol(r[0]), vol(r[1]), r[2], r[3], r[4], r[5]) || (paar && paar[0] === paar[1]));
    zeilen.sort(([f, a], [g, b]) => (a[5] || 9999) - (b[5] || 9999));
    gezeigt = SEITE;
    tabelle();
  }
  function name(x, p) {
    const b = B[byId.get(x.split("/")[0])];
    if (!p) return b.kurz;
    return b.coll === "zeitschrift" ? `${b.kurz}${p[0] ? ` ${p[0]}` : ""} (${p[2]})` : `${b.kurz} Nr. ${p[0]}`;
  }
  function ende(f, x, anker, seite, stufe) {
    const b = B[byId.get(x.split("/")[0])], p = f.stuecke[x], basis = D.seiten[b.coll] || "";
    let url = b.url, zusatz = "";
    if (p) url = p[3].startsWith("http") ? p[3] : basis + p[3] + (anker ? `#${anker}` : "");
    else if (stufe === "seite" && anker) url = `${basis}v/${b.id}/p.html#${anker}`;
    else if (stufe === "stelle" && anker) url = anker;
    if (stufe === "seite" && seite) zusatz = `, S. ${seite}`;
    const text = esc(name(x, p) + zusatz);
    return `${url ? `<a href="${esc(url)}">${text}</a>` : text}${p ? `<span class="small">${p[2] && b.coll !== "zeitschrift" && !p[1].includes(p[2]) ? `${p[2]} · ` : ""}${esc(p[1])}</span>` : ""}`
      + (p && x !== stueck ? `<button type="button" class="link small" data-stueck="${esc(x)}">alle Verweise dieses Stücks</button>` : "");
  }
  function tabelle() {
    const q = ($("#suche")?.value || "").trim().toLowerCase();
    const l = !q ? zeilen : zeilen.filter(([f, r]) => [r[6], r[0], r[1], ...(f.stuecke[r[0]] || []), ...(f.stuecke[r[1]] || [])].join(" ").toLowerCase().includes(q));
    $("#listenzahl").textContent = `${num(l.length)} Verweise${l.length > gezeigt ? `, die ersten ${gezeigt}` : ""}`;
    $("#zeilen").innerHTML = l.slice(0, gezeigt).map(([f, r]) => `<tr><td>${ende(f, r[0], r[9], null, "")}</td><td>${esc(r[6])}</td><td>${ende(f, r[1], r[8], r[7], D.stufen[r[3]])}</td>
      <td>${ART[D.arten[r[2]]]}<span class="small">genau auf: ${STUFE[D.stufen[r[3]]]}${D.herkunft[r[4]] === "muster" ? " · hier gelesen" : ""}</span></td></tr>`).join("")
      || '<tr><td colspan="4">Keine Verweise mit diesen Filtern.</td></tr>';
    $("#mehr").hidden = l.length <= gezeigt;
  }
  $("#mehr").addEventListener("click", () => { gezeigt += SEITE; tabelle(); });
  $("#liste").addEventListener("input", () => { gezeigt = SEITE; tabelle(); });
  $("#liste").addEventListener("click", (ev) => {
    if (ev.target.id === "zu") { paar = null; stueck = null; form.elements.band.value = ""; zeichne(); }
    const s = ev.target.dataset.stueck;
    if (s) { stueck = s; paar = null; $("#suche").value = ""; merke(); einzeln().then(() => $("#liste").scrollIntoView({ block: "start" })); }
  });

  // ---------------------------------------------------------------- the state is in the address, so a view can be linked
  function merke() {
    const u = new URLSearchParams();
    for (const k of ["ab", "bis", "art", "stufe", "herkunft", "band"]) if (form.elements[k].value) u.set(k, form.elements[k].value);
    for (const k of ["von", "nach"]) { const b = [...form.querySelectorAll(`[name=${k}]`)], an = b.filter((x) => x.checked); if (an.length < b.length) u.set(k, an.map((x) => x.value).join(",")); }
    if (form.elements.innen.checked) u.set("innen", "1");
    if (!form.elements.reihe.checked) u.set("reihe", "0");
    if (paar) u.set("paar", `${B[paar[0]].id}>${B[paar[1]].id}`);
    if (stueck) u.set("stueck", stueck);
    history.replaceState(null, "", `${location.pathname}${[...u].length ? `?${u}` : ""}`);
  }
  function stelle() {
    const u = new URLSearchParams(location.search);
    for (const k of ["ab", "bis", "art", "stufe", "herkunft", "band"]) if (u.has(k)) form.elements[k].value = u.get(k);
    for (const k of ["von", "nach"]) if (u.has(k)) { const s = new Set(u.get(k).split(",")); form.querySelectorAll(`[name=${k}]`).forEach((x) => { x.checked = s.has(x.value); }); }
    form.elements.innen.checked = u.get("innen") === "1";
    form.elements.reihe.checked = u.get("reihe") !== "0";
    const [a, b] = (u.get("paar") || "").split(">").map((x) => byId.get(x));
    paar = a !== undefined && b !== undefined ? [a, b] : null;
    const s = u.get("stueck");
    stueck = s && byId.has(s.split("/")[0]) ? s : null;
  }
  let takt;
  form.addEventListener("input", () => { clearTimeout(takt); takt = setTimeout(() => { if (document.activeElement === form.elements.band) { paar = null; stueck = null; } zeichne(); }, 180); });
  form.addEventListener("submit", (ev) => ev.preventDefault());
  form.addEventListener("reset", () => setTimeout(() => { paar = null; stueck = null; zeichne(); }, 0));
  stelle();
  zeichne();
}
