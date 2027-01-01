// Vernetzte Vormoderne — shared helpers, search, person page, map. No build step.
const SRC = { ssrq: "SSRQ", kf: "Königsfelden", sg: "SG Missiven", thun: "Thun Missiven", bullinger: "Bullinger", turm: "Berner Turmbücher", qsg: "QSG", smr: "Steck/Tobler", ehe: "Ehedaten Zürich", still: "Stillstandsprotokolle", scha: "Schuldenbuch Scharnachtal", wett: "Wettingen (Diplomatarium)", chor: "Chorgerichtsmanuale Bern" };
const ORDER = ["ssrq", "kf", "sg", "thun", "bullinger", "turm", "chor", "qsg", "smr", "ehe", "still", "scha", "wett"];
const ID_URL = {
  hls: (v) => `https://hls-dhs-dss.ch/de/articles/${v}/`,
  gnd: (v) => `https://d-nb.info/gnd/${v}`,
  wikidata: (v) => `https://www.wikidata.org/wiki/${v}`,
  ssrq: (v) => `https://www.ssrq-sds-fds.ch/persons-db-edit/?query=${v}`,
  bullinger: (v) => `https://www.bullinger-digital.ch/persons/${v}`,
  dodis: (v) => `https://dodis.ch/${v}`,
  histhub: (v) => `https://data.histhub.ch/person/${v}`,
  viaf: (v) => `https://viaf.org/viaf/${v}`,
  geonames: (v) => `https://www.geonames.org/${v}`,
};
const $ = (s, el = document) => el.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const years = (y) => (!y ? "" : y[0] === y[1] ? `${y[0]}` : `${y[0]}–${y[1]}`);
const chips = (srcs) => srcs.map((s) => `<span class="chip ${s}" title="${SRC[s] || s}">${esc((SRC[s] || s).split(" ")[0])}</span>`).join("");

// the same folding as vv/common.py fold(): the index files are keyed by its first letter
function fold(s) {
  s = (s || "").replace(/ſ/g, "s").replace(/ß/g, "ss").normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase();
  s = s.replace(/[^a-z ]+/g, " ");
  for (const [a, b] of [["tz", "z"], ["th", "t"], ["ck", "k"], ["dt", "t"], ["ph", "f"], ["y", "i"], ["j", "i"], ["v", "u"],
    ["w", "u"], ["z", "s"], ["c", "k"]]) s = s.split(a).join(b);
  return s.replace(/(.)\1+/g, "$1").replace(/\s+/g, " ").trim();
}
async function json(path) {
  const r = await fetch(path);
  if (!r.ok) throw new Error(`${path}: ${r.status}`);
  return r.json();
}

// ------------------------------------------------------------------ start page: stats and search
async function startPage() {
  const st = await json("data/stats.json");
  const p = st.persons;
  $("#tiles").innerHTML = [
    [p.joint.toLocaleString("de-CH"), "Personen im gemeinsamen Index"],
    [p.joint_several_sources.toLocaleString("de-CH"), "davon in mehreren Quellen"],
    ...(st.bios ? [[st.bios.toLocaleString("de-CH"), "Kurzbiografien"]] : []),
    [st.map_places.toLocaleString("de-CH"), "Orte auf der Karte"],
  ].map(([n, t]) => `<div class="tile"><b>${n}</b><span>${t}</span></div>`).join("");
  $("#sources").innerHTML = ORDER.map((k) => {
    const s = st.sources[k];
    return `<li>${chips([k])} <a href="${esc(s.site)}">${esc(s.title)}</a> <span class="small">· ${(st.persons_by_source[k] || 0).toLocaleString("de-CH")} Personen · ${esc(s.license)}</span></li>`;
  }).join("");
  $("#filters").innerHTML = ORDER.map((k) => `<label><input type="checkbox" name="src" value="${k}" checked> ${SRC[k]}</label>`).join("")
    + `<label><input type="checkbox" id="multi"> nur in mehreren Quellen</label>`
    + (st.bios ? `<label><input type="checkbox" id="withbio"> mit Biografie</label>` : "");
  const cache = {};
  const q = $("#q");
  let timer;
  async function search() {
    const term = fold(q.value);
    const out = $("#results");
    if (term.length < 2) { out.innerHTML = ""; $("#count").textContent = ""; return; }
    const letter = /[a-z]/.test(term[0]) ? term[0] : "_";
    cache[letter] ??= await json(`data/index/${letter}.json`).catch(() => []);
    const want = new Set([...document.querySelectorAll("input[name=src]:checked")].map((x) => x.value));
    const multi = $("#multi").checked, bio = $("#withbio")?.checked;
    const words = term.split(" ");
    const hits = cache[letter].filter((r) => {
      const f = fold(r[1]);
      return words.every((w) => f.includes(w)) && r[3].some((s) => want.has(s)) && (!multi || r[3].length > 1) && (!bio || r[4]);
    });
    hits.sort((a, b) => (fold(a[1]).startsWith(term) ? 0 : 1) - (fold(b[1]).startsWith(term) ? 0 : 1) || b[3].length - a[3].length);
    $("#count").textContent = `${hits.length.toLocaleString("de-CH")} Treffer${hits.length > 300 ? " (die ersten 300)" : ""}`;
    out.innerHTML = hits.slice(0, 300).map((r) => `<li>${chips(r[3])} <a href="person.html#${encodeURIComponent(r[0])}">${esc(r[1])}</a>
      <span class="small">${years(r[2])}${r[4] ? " · Biografie" : ""}${r[5] ? ` · ${r[5]} mögliche Entsprechung${r[5] > 1 ? "en" : ""}` : ""}</span></li>`).join("");
  }
  q.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(search, 200); });
  $("#filters").addEventListener("change", search);
  const pre = new URLSearchParams(location.search).get("q");
  if (pre) { q.value = pre; search(); }
}

// ------------------------------------------------------------------ person page
async function sha1hex2(s) {
  const buf = await crypto.subtle.digest("SHA-1", new TextEncoder().encode(s));
  return [...new Uint8Array(buf)].slice(0, 1).map((b) => b.toString(16).padStart(2, "0")).join("");
}
function bioHtml(text) {
  return esc(text).replace(/\[(HLS|HBLS|SSRQ|KF|SG|Thun|Bullinger|Graph)\]/g, '<span class="tag">[$1]</span>');
}
async function personPage() {
  const jid = decodeURIComponent(location.hash.slice(1));
  if (!jid) { $("#person").innerHTML = "<p>Keine Person angegeben.</p>"; return; }
  const pages = await json(`data/p/${await sha1hex2(jid)}.json`);
  const p = pages[jid];
  if (!p) { $("#person").innerHTML = `<p>Person ${esc(jid)} nicht gefunden.</p>`; return; }
  document.title = `${p.label} · Vernetzte Vormoderne`;
  const ids = Object.entries(p.ids).map(([k, v]) => ID_URL[k] ? `<a href="${ID_URL[k](v)}">${k.toUpperCase()} ${esc(v)}</a>` : `${k} ${esc(v)}`).join(" · ");
  let h = `<p class="kicker">Person</p><h1>${esc(p.label)} <span class="muted">${years(p.years)}</span></h1><p>${chips(p.sources)}</p><p class="small sans">${ids}</p>`;
  if (p.bio && p.bio.bio) {
    const hlsNote = p.bio.hls ? ` Grundlage u. a.: <a href="${esc(p.bio.hls.url)}">HLS-Artikel</a> von ${esc(p.bio.hls.author || "?")} (Version ${esc(p.bio.hls.version || "?")}), ${esc(p.bio.hls.licence)}.` : "";
    h += `<div class="card"><div class="bio">${bioHtml(p.bio.bio)}</div>
      ${(p.bio.unsicher || []).length ? `<p class="note">Unsicher: ${p.bio.unsicher.map(esc).join("; ")}</p>` : ""}
      <p class="small">Maschinell erstellt (${esc(p.bio.model)}, ${esc(p.bio.generated)}) aus den unten aufgeführten Belegen; nicht redigiert.${hlsNote}</p></div>`;
  } else if (p.steckbrief) {
    h += `<div class="card"><p>${esc(p.steckbrief)}</p><p class="small">Steckbrief, automatisch aus den Belegen zusammengestellt.</p></div>`;
  }
  h += `<p class="small sans" id="aufkarte" hidden></p>`;
  h += `<h3>Belege in den Quellen</h3><table><thead><tr><th>Quelle</th><th>Name</th><th>Jahre</th><th>Angaben</th></tr></thead><tbody>`;
  for (const m of p.members) {
    const extra = [m.occupation, m.birth && `* ${m.birth}`, m.death && `† ${m.death}`, (m.roles || []).join(", "),
      m.docs ? `${m.docs} Dok.` : "", m.note && `<span class="muted">${esc(m.note.slice(0, 200))}</span>`,
      Object.keys(m.via || {}).length ? `<span class="small">Ids über ${esc([...new Set(Object.values(m.via))].join(", "))}</span>` : ""].filter(Boolean).join(" · ");
    const forms = (m.forms || []).filter((f) => f !== m.name).slice(0, 6);
    h += `<tr><td>${chips([m.source])}</td><td>${m.url ? `<a href="${esc(m.url)}">${esc(m.name)}</a>` : esc(m.name)}${forms.length ? `<br><span class="small">${forms.map(esc).join(", ")}</span>` : ""}</td>
      <td>${years(m.years)}</td><td>${extra}</td></tr>`;
  }
  h += "</tbody></table>";
  const ehen = p.members.flatMap((m) => m.marriages || []);
  if (ehen.length) {
    h += `<h3>Ehen</h3><ul>${ehen.map(([d, who, par, url, grade]) => `<li>${esc(ehDate(d))} mit ${esc(who.split(", ").reverse().join(" "))} <span class="small">· ${esc(par)} · <a href="${esc(url)}">Archivkatalog</a>${grade ? ` · über die Namen des Paars gefunden, ${esc(grade)}` : ""}</span></li>`).join("")}</ul>
      <p class="small">Aus den <a href="https://opendata.swiss/de/dataset/ehedaten-kanton-zurich-16-bis-18-jahrhundert">Ehedaten des Kantons Zürich</a>, Staatsarchiv des Kantons Zürich, CC BY 4.0. Dieselbe Ehe kann in zwei Gemeinden oder als Verkündung und Trauung eingetragen sein.</p>`;
  } else if (p.years && p.years[1] >= 1524 && p.years[0] <= 1800 && p.label.includes(", ") && p.members.some((m) => (m.places || []).some((x) => /^ZH$|Zürich/.test(x)))) {
    h += `<p class="small sans"><a href="ehen.html?n=${encodeURIComponent(p.label.split(", ")[0])}&v=${encodeURIComponent(p.label.split(", ")[1])}">Gleiche Namen in den Zürcher Ehedaten</a> (nicht geprüft, ob es dieselbe Person ist)</p>`;
  }
  if (p.edges.length) {
    h += `<h3>Möglicherweise dieselbe Person</h3><p class="small">Nicht zusammengeführt: die Übereinstimmung ist nicht sicher (docs/verknuepfung.md).</p><ul>`;
    for (const [o, lab, g, why] of p.edges) {
      h += `<li><a href="person.html#${encodeURIComponent(o)}">${esc(lab)}</a> <span class="grade ${esc(g)}">${esc(g)}</span> <span class="small">${esc(why.replace(/^\w+-kandidat:(.*?):\w+:[^:;]+/, "Vorschlag: $1"))}</span></li>`;
    }
    h += "</ul>";
  }
  $("#person").innerHTML = h;
  // Nennen Register Dokumente der Dokumentkarte? (site/data/dok/e, vv/docmap.py entities)
  json(`data/dok/e/${await sha1hex2(jid)}.json`).then((e) => {
    if (!e[jid]) return;
    const n = e[jid][2].length, eins = e[jid][3] ?? n, el = $("#aufkarte");
    const doppelt = n - eins ? ` <span class="small">(${eins.toLocaleString("de-CH")} verschiedene: ${(n - eins).toLocaleString("de-CH")} ${n - eins === 1 ? "steht" : "stehen"} als dasselbe Dokument auch in einer anderen Edition, maschinell bestimmt)</span>` : "";
    el.innerHTML = `<a href="dokumente.html#e=${encodeURIComponent(jid)}">${n === 1 ? "Das Dokument" : `Die ${n.toLocaleString("de-CH")} Dokumente`}, ${n === 1 ? "das" : "die"} diese Person ${n === 1 ? "nennt" : "nennen"}, auf der Karte aller Dokumente</a>${doppelt}`;
    el.hidden = false;
  }).catch(() => {});
}

// ------------------------------------------------------------------ marriages (vv/ehen.py)
const MON = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"];
function ehDate(d) {
  const m = /^(\d{4})(?:\.(\d\d))?(?:\.(\d\d))?$/.exec(d);
  return !m ? d : [m[3] && `${+m[3]}.`, m[2] && MON[+m[2] - 1], m[1]].filter(Boolean).join(" ");
}
// the files for a folded surname: `exact` the ones that can hold it, otherwise also longer names that begin with it
function ehFiles(files, t, exact) {
  return files.filter((f) => f === `${t}_` || (!f.endsWith("_") && t.startsWith(f)) || (!exact && f.startsWith(t)));
}
async function ehenPage() {
  const idx = await json("data/ehen/idx.json");
  const key = (s) => fold(s).replace(/ /g, "");
  $("#ehpar").insertAdjacentHTML("beforeend", idx.parishes.map((p, i) => `<option value="${i}">${esc(p)}</option>`).join(""));
  const cache = {}, get = (f) => (cache[f] ??= json(`data/ehen/${f}.json`));
  let run = 0;
  async function search() {
    const me = ++run, t = key($("#ehname").value), out = $("#ehres"), count = $("#ehcount");
    out.innerHTML = "";
    if (t.length < 2) { count.textContent = "Bitte mindestens zwei Buchstaben des Familiennamens eingeben."; return; }
    count.textContent = "Suche läuft …";
    const vor = fold($("#ehvor").value).split(" ").filter(Boolean), par = $("#ehpar").value, von = +$("#ehvon").value || 0, bis = +$("#ehbis").value || 9999;
    const ok = (r) => vor.every((v) => fold(r[1]).split(" ").some((w) => w.startsWith(v))) && (par === "" || r[9] === +par) && r[8] >= von && r[8] <= bis;
    const load = async (names, exact) => {
      const files = [...new Set(names.flatMap((n) => ehFiles(idx.files, n, exact)))].slice(0, 40);
      const rows = (await Promise.all(files.map(get))).flat();
      return rows.filter((r) => { const k = key(r[0]); return names.some((n) => (exact ? k === n : k.startsWith(n))) && ok(r); });
    };
    let rows = await load([t, `uon${t}`], true), longer = false;
    if (!rows.length) { rows = await load([t], false); longer = true; }
    if (me !== run) return;
    rows = [...new Map(rows.map((r) => [r[10], r])).values()].sort((a, b) => a[8] - b[8] || (a[7] < b[7] ? -1 : 1));
    count.textContent = !rows.length ? "Keine Einträge." : `${rows.length.toLocaleString("de-CH")} ${rows.length === 1 ? "Eintrag" : "Einträge"}${longer ? ", Familiennamen, die so beginnen" : ""}${rows.length > 300 ? " (die ersten 300; mit Vorname, Gemeinde oder Jahren eingrenzen)" : ""}`;
    if (!rows.length) return;
    const who = (n, v, o) => `${esc(v)} <b>${esc(n)}</b>${o ? `<br><span class="small">${esc(o)}</span>` : ""}`;
    out.innerHTML = `<table><thead><tr><th>Datum</th><th>Mann</th><th>Frau</th><th>Kirchgemeinde</th><th></th></tr></thead><tbody>${rows.slice(0, 300).map((r) => {
      const a = who(r[0], r[1], r[2]), b = who(r[4], r[5], r[6]);
      return `<tr><td>${esc(ehDate(r[7]))}</td><td>${r[3] === "m" ? a : b}</td><td>${r[3] === "m" ? b : a}</td><td>${esc(idx.parishes[r[9]])}</td><td><a href="https://suche.staatsarchiv.djiktzh.ch/detail.aspx?ID=${r[10]}">Archivkatalog</a></td></tr>`;
    }).join("")}</tbody></table>`;
  }
  $("#ehform").addEventListener("submit", (e) => { e.preventDefault(); search(); });
  const u = new URLSearchParams(location.search);
  if (u.get("n")) { $("#ehname").value = u.get("n"); $("#ehvor").value = u.get("v") || ""; search(); }
}

// ------------------------------------------------------------------ map
async function mapPage() {
  const css = getComputedStyle(document.documentElement);
  const color = (srcs) => css.getPropertyValue(srcs.length > 1 ? "--multi" : `--${srcs[0]}`).trim();
  const places = await json("data/places.json");
  const map = L.map("map", { preferCanvas: true }).setView([46.9, 8.2], 8);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 18, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
  }).addTo(map);
  const layer = L.markerClusterGroup({ chunkedLoading: true, maxClusterRadius: 40 });
  map.addLayer(layer);
  $("#legend").innerHTML = ORDER.map((k) => `<label><input type="checkbox" name="src" value="${k}" checked> <span class="dot" style="background:${color([k])}"></span>${SRC[k]}</label>`).join("")
    + `<span><span class="dot" style="background:${color(["a", "b"])}"></span>in mehreren Quellen</span>
       <label><input type="checkbox" id="multi"> nur in mehreren Quellen</label>`;
  function draw() {
    const want = new Set([...document.querySelectorAll("#legend input[name=src]:checked")].map((x) => x.value));
    const multi = $("#multi").checked;
    layer.clearLayers();
    const ms = [];
    for (const [jid, label, lat, lon, srcs, docs, members, book] of places) {
      if (!srcs.some((s) => want.has(s)) || (multi && srcs.length < 2)) continue;
      const m = L.circleMarker([lat, lon], { radius: Math.min(4 + Math.log2(1 + docs), 12), color: color(srcs), weight: 1, fillOpacity: 0.7 });
      m.bindPopup(() => `<b>${esc(label)}</b><br>${chips(srcs)}<br>${members.map(([s, n, u]) => `${SRC[s] || s}: ${u ? `<a href="${esc(u)}">${esc(n)}</a>` : esc(n)}`).join("<br>")}`
        + (book ? `<br><a href="${esc(book[3])}">${esc(book[0])}</a> ${esc(book[1])}: ${esc(book[2])}${book[4] ? ` · ${book[4]} Gerichtseinträge nennen den Ort` : ""}` : ""));
      ms.push(m);
    }
    layer.addLayers(ms);
    $("#mapcount").textContent = `${ms.length.toLocaleString("de-CH")} Orte`;
  }
  $("#legend").addEventListener("change", draw);
  draw();
}

document.addEventListener("DOMContentLoaded", () => {
  const page = document.body.dataset.page;
  ({ start: startPage, person: personPage, map: mapPage, ehen: ehenPage, refs: () => refsPage() })[page]?.().catch((e) => {
    document.querySelector("main").insertAdjacentHTML("beforeend", `<p class="note">Fehler: ${esc(e.message)}</p>`);
  });
  if (document.body.dataset.page === "person") window.addEventListener("hashchange", personPage);
});
