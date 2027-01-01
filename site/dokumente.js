// Karte aller Dokumente: Punkte und Linien in WebGL2, ohne Bibliothek. Die Daten schreibt vv/docmap.py (Aufbau siehe dort).
// Zuerst kommen nur Zahlen (Ort, Quelle, Jahr, Art, Sprache); Titel und Nachbarn werden je 1000 Dokumente nachgeladen.
const DOK = "data/dok/";
const num = (n) => n.toLocaleString("de-CH");
const FORM = { ssrq: 0, ea: 0, qw: 0, qsg: 0, kf: 2, sg: 3, thun: 3, bullinger: 1, turm: 2, still: 1, chor: 3, smr: 0 };   // Kreis, Quadrat, Dreieck, Raute
const REIHE = ["#d21938", "#2f6ea5", "#0f9a78", "#c98a00", "#520a6a", "#e282e2", "#0a0a0a", "#9ae20a"], REST = "#9a9a9a";
const JH = ["#c6dbe9", "#9fc3dc", "#74a7cd", "#4c88b8", "#2f6ea5", "#1c4f80", "#0c2f55", "#04162b"];   // ein Ton, hell bis dunkel
const SPRACHE = { de: "Deutsch", la: "Latein", fr: "Französisch", it: "Italienisch", el: "Griechisch", "": "nicht bestimmt" };
// Arten der Linien wie vv/docmap.py KINDS: dasselbe Stück, gleicher Text, gleiche Textstelle, Verweis der Herausgeber, gleiche Sache?, gleicher Tag, gleiche Signatur, derselbe Fall;
// danach die Stufen von vv/samedoc.py (dasselbe Dokument: sicher, wahrscheinlich, möglich), wenn die Linien danach gewählt sind
const LINIE = [[0.05, 0.05, 0.05], [0.25, 0.25, 0.4], [0.45, 0.45, 0.6], [0.65, 0.32, 0.02], [0.05, 0.5, 0.42], [0.18, 0.43, 0.65], [0.5, 0.18, 0.55], [0.75, 0.1, 0.18]];
const STUFE = [[0.05, 0.05, 0.05], [0.18, 0.43, 0.65], [0.05, 0.5, 0.42]];
const BELEGT = [0, 1, 2, 3, 6], VORSCHLAG = 4, TAG = 5, SIGNATUR = 6, FALL = 7;
const hex = (c) => `#${c.map((v) => Math.round(v * 255).toString(16).padStart(2, "0")).join("")}`;
const BASIS = { r: "Regest", t: "Titel", ta: "Titel und Textanfang", a: "Textanfang" };
const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
const form = (f, c) => `<svg viewBox="-6 -6 12 12" aria-hidden="true">${[`<circle r="5"`, `<rect x="-4.5" y="-4.5" width="9" height="9"`, `<path d="M0 -5.5L5.5 5H-5.5Z"`, `<path d="M0 -6L6 0L0 6L-6 0Z"`][f]} fill="${c}"/></svg>`;

async function docPage() {
  const S = await fetch(`${DOK}stand.json`, { cache: "no-cache" }).then((r) => r.json());
  const V = `?v=${S.stand}`;                 // ein neuer Stand darf sich nicht mit alten Blöcken mischen
  const N = S.n, src = S.sources;
  const bin = async (f) => { const r = await fetch(DOK + f + V); if (!r.ok) throw new Error(`${f}: ${r.status}`); return r.arrayBuffer(); };
  const [pb, lb] = await Promise.all([bin("punkte.bin"), bin("linien.bin")]);
  const P8 = new Uint8Array(pb), P16 = new Int16Array(pb);
  const quelle = (i) => P8[i * 6], art = (i) => P8[i * 6 + 1], sprache = (i) => P8[i * 6 + 2], jahr = (i) => P16[i * 3 + 2];
  const L32 = new Uint32Array(lb), L8 = new Uint8Array(lb), LN = L32.length / 4;   // 16 Bytes je Linie (vv/docmap.py)
  const farbe = (id) => getComputedStyle(document.documentElement).getPropertyValue(`--d-${id}`).trim();
  const marke = (i) => { const s = src[quelle(i)]; return `<span class="qm">${form(FORM[s.id], farbe(s.id))}${esc(s.short)}</span>`; };

  const st = { satz: "inhalt", sicht: "2d", farbe: "quelle", linien: "0", zwischen: true, neu: false, von: null, bis: null, q: "" };
  const ARTEN = S.lineKinds;
  let nennt = null, genannt = null;          // Person oder Ort: Uint8Array der Dokumente, [jid, Name, Art]
  const wahl = { quelle: new Set(), jh: new Set(), art: new Set(), sprache: new Set(), gruppe: new Set() };
  const lage = {};                           // geladene Karten: Satz -> Uint16Array (6 je Dokument)
  let D = null, sichtbar = new Uint8Array(N), treffer = null, gewaehlt = -1, anzahl = 0, bezug = [];

  // ── Titel, Datum, Nachbarn: je Block nachgeladen ──
  const bloecke = new Map();
  const hole = async (pfad, mal = 3) => { for (;;) try { return await json(pfad); } catch (e) { if (!--mal) throw e; await new Promise((r) => setTimeout(r, 400)); } };
  const block = (b) => {
    if (!bloecke.has(b)) { const p = hole(`${DOK}t/${b}.json${V}`); bloecke.set(b, p); p.catch(() => bloecke.delete(b)); }
    return bloecke.get(b);
  };
  const dok = async (i) => { const [titel, ort, datum, url, basis, nah] = (await block(Math.floor(i / S.chunk)))[i % S.chunk]; return { titel, ort, datum, url: src[quelle(i)].url + url, rest: url, basis, nah }; };

  // ── Belege: was eine Linie sagt, als Text. f = [anderes Dokument, Art, Anteil, Herausgeber, Stufe, Art des gemeinsamen Texts] ──
  const beleg = (f) => {
    const auch = f[3] ? "; auch von den Herausgebern verwiesen" : "";
    const dasselbe = f[4] ? `Dasselbe Dokument: ${S.grades[f[4] - 1]} (maschinell). ` : "";
    if (f[1] === 3) return dasselbe + ARTEN[3];
    if (f[1] === FALL) return `${ARTEN[7]} vor einem anderen Gericht${f[2] < 255 ? (f[2] ? `, ${f[2]} ${f[2] === 1 ? "Tag" : "Tage"} auseinander` : ", gleicher Tag") : ""}: maschinell gefunden und von einem Sprachmodell (Claude Opus 5.6) gelesen, von niemandem geprüft`;
    if (f[1] === VORSCHLAG) return `${dasselbe}${ARTEN[4]} Vorschlag: gegenseitig am ähnlichsten und gleich datiert, nicht geprüft${auch}`;
    if (f[1] === SIGNATUR) return `${dasselbe}Gleiche Archivsignatur in den Angaben zur Überlieferung${f[2] ? "; die eine Edition fasst unter ihrer Nummer mehrere Stücke zusammen" : ""}${auch}`;
    if (f[1] === TAG) return `${dasselbe}Gleiches Tagesdatum, inhaltlich ähnlich (Kosinus 0,${String(f[2]).padStart(2, "0")}), nicht geprüft${auch}`;
    const was = f[5] ? `: ${S.arten[f[5] - 1]}` : "";
    return `${dasselbe}${ARTEN[f[1]]}${was}, ${f[2] < 1 ? "unter 1" : f[2]} % des kürzeren Texts gleich, maschinell gefunden${auch}`;
  };
  const linie = (n, von) => { const a = L32[n * 4], b = L32[n * 4 + 1], o = n * 16; return [a === von ? b : a, L8[o + 8], L8[o + 9], L8[o + 10], L8[o + 11], L8[o + 12]]; };
  const zeile = (i, d, mehr = "") => `<li>${marke(i)} <span class="small">${esc(d.datum || jahr(i) || "ohne Jahr")}${d.ort ? ", " + esc(d.ort) : ""}${mehr}</span><br><button type="button" data-i="${i}">${esc(d.titel || d.rest)}</button> <a href="${esc(d.url)}" aria-label="In der Edition öffnen" title="In der Edition öffnen">↗</a></li>`;

  // ── Verweise zwischen den Quellen: Jede Zahl der Tabelle öffnet die Liste ihrer Dokumentpaare ──
  const SEITE = 50;
  let paar = null, paare = [], gezeigt = 0, paarLauf = 0, karte = false;      // paar = [Quelle, Quelle, Zählung]; karte: Punkte lassen sich wählen
  const nummer = (id) => src.findIndex((s) => s.id === id);
  function zaehlt(n, w) {                     // dieselbe Zählung wie «matrix» in vv/docmap.py
    const k = L8[n * 16 + 8], e = L8[n * 16 + 10], g = L8[n * 16 + 11];
    return w === "neu" ? ![3, VORSCHLAG, TAG, FALL].includes(k) && !e : w === "belegt" ? BELEGT.includes(k) : w[0] === "d" ? g === +w[1] : k === +w;
  }
  function matrix() {
    const z = (a, b) => S.matrix[[a, b].sort((p, q) => nummer(p) - nummer(q)).join("|")] || Array(ARTEN.length + S.grades.length + 1).fill(0);
    const w = $("#dmart").value, wert = (m) => (w === "neu" ? m[m.length - 1] : w === "belegt" ? BELEGT.reduce((x, k) => x + m[k], 0) : w[0] === "d" ? m[ARTEN.length + +w[1] - 1] : m[+w]);
    const gr = Math.max(1, ...src.flatMap((a) => src.filter((b) => b !== a).map((b) => wert(z(a.id, b.id)))));
    $("#dmatrix").innerHTML = `<thead><tr><th></th>${src.map((s) => `<th scope="col">${esc(s.short)}</th>`).join("")}</tr></thead><tbody>${src.map((a) => `<tr><th scope="row">${esc(a.short)}</th>${src.map((b) => {
      const v = wert(z(a.id, b.id)), an = paar && paar[0] === a.id && paar[1] === b.id;
      return `<td${a === b ? ' class="small"' : ` style="background:rgba(47,110,165,${(0.5 * Math.sqrt(v / gr)).toFixed(2)})"`}>${v ? `<button type="button" data-a="${a.id}" data-b="${b.id}" aria-pressed="${!!an}" aria-label="${num(v)} Paare ${esc(a.short)} und ${esc(b.short)} zeigen">${num(v)}</button>` : "·"}</td>`;
    }).join("")}</tr>`).join("")}</tbody>`;
  }
  async function zeigePaare(a, b) {
    paar = [a, b, $("#dmart").value]; paare = []; gezeigt = 0;
    const qa = nummer(a), qb = nummer(b);
    for (let n = 0; n < LN; n++) {
      if (!zaehlt(n, paar[2])) continue;
      const x = L32[n * 4], y = L32[n * 4 + 1];
      if (quelle(x) === qa && quelle(y) === qb) paare.push([x, n]); else if (quelle(y) === qa && quelle(x) === qb) paare.push([y, n]);
    }
    paare.sort((p, q) => p[0] - q[0] || p[1] - q[1]);      // in der Folge der Edition: So liegen die Titel in wenigen Blöcken
    $("#dpaare").hidden = false; $("#dpaartitel").textContent = `${src[qa].short} und ${src[qb].short}: ${$("#dmart").selectedOptions[0].textContent}`;
    $("#dpaarzeilen").innerHTML = "";
    matrix(); await weiter();
  }
  async function weiter() {
    const mein = ++paarLauf, teil = paare.slice(gezeigt, gezeigt + SEITE), zahl = $("#dpaarzahl");
    zahl.textContent = "wird geladen …";
    let T;
    try { T = await Promise.all(teil.map(([x, n]) => Promise.all([dok(x), dok(linie(n, x)[0])]))); } catch (e) {
      if (mein === paarLauf) { zahl.textContent = "Die Titel konnten nicht geladen werden."; $("#dpaarmehr").hidden = false; }
      return;
    }
    if (mein !== paarLauf) return;
    gezeigt += teil.length;
    const seite = (i, d) => `<td>${marke(i)} <span class="small">${esc(d.datum || jahr(i) || "ohne Jahr")}</span><br><a href="${esc(d.url)}">${esc(d.titel || d.rest)}</a>${karte ? ` <button type="button" class="link small" data-i="${i}">auf der Karte</button>` : ""}</td>`;
    $("#dpaarzeilen").insertAdjacentHTML("beforeend", teil.map(([x, n], k) => { const f = linie(n, x); return `<tr>${seite(x, T[k][0])}${seite(f[0], T[k][1])}<td class="small">${esc(beleg(f))}</td></tr>`; }).join(""));
    zahl.textContent = `${num(paare.length)} Paare${gezeigt < paare.length ? `, die ersten ${num(gezeigt)}` : ""}`;
    $("#dpaarmehr").hidden = gezeigt >= paare.length;
  }
  function schliessePaare() { paar = null; paarLauf++; $("#dpaare").hidden = true; matrix(); }
  $("#dmatrix").addEventListener("click", (ev) => {
    const b = ev.target.closest("[data-a]");
    if (b) { zeigePaare(b.dataset.a, b.dataset.b); merkePaar(); $("#dpaare").scrollIntoView({ block: "start" }); $("#dpaartitel").focus({ preventScroll: true }); }
  });
  $("#dpaarmehr").addEventListener("click", weiter);
  $("#dpaarzu").addEventListener("click", () => { schliessePaare(); merkePaar(); });
  $("#dmart").addEventListener("change", () => { if (paar) { zeigePaare(paar[0], paar[1]); merkePaar(); } else matrix(); });
  const merkePaar = () => history.replaceState(null, "", paar ? `#paar=${paar.join(",")}` : location.pathname + location.search);
  const ausAdresse = location.hash.startsWith("#paar=") ? location.hash.slice(6).split(",") : null;
  if (ausAdresse && nummer(ausAdresse[0]) >= 0 && nummer(ausAdresse[1]) >= 0 && [...$("#dmart").options].some((o) => o.value === ausAdresse[2])) {
    $("#dmart").value = ausAdresse[2]; zeigePaare(ausAdresse[0], ausAdresse[1]).then(() => $("#dpaare").scrollIntoView({ block: "start" }));
  } else matrix();

  // ── Gedruckte Verweise des Stücks aus dem Verweisnetz (data/verweise, Aufbau siehe vv/refs/site.py) ──
  const netzdatei = {};
  const netz = (p) => (netzdatei[p] ??= hole(`data/verweise/${p}.json`).catch((e) => { delete netzdatei[p]; throw e; }));
  async function verweise(url) {
    const m = decodeURIComponent(url).match(/\/v\/([^/]+)\/d\/([^/]+)\.html$/);
    if (!m) return "";
    const G = await netz("netz"), B = new Map(G.baende.map((b) => [b[0], b])), ich = `${m[1]}/${m[2]}`;
    if (!B.has(m[1])) return "";
    // ein Band ohne Verweise von hier oder hierher hat keine Datei
    const nr = G.baende.findIndex((b) => b[0] === m[1]);
    const [von, nach] = await Promise.all(["von", "nach"].map((w, k) => (G.zahlen.some((z) => z[k] === nr) ? netz(`${w}/${m[1]}`) : null)));
    const raus = von ? von.verweise.filter((r) => r[0] === ich) : [];
    const rein = Object.entries(nach || {}).map(([b, s]) => [b, (s[m[2]] || []).length]).filter(([, n]) => n);
    if (!raus.length && !rein.length) return "";
    const alle = `verweise.html?stueck=${encodeURIComponent(ich)}`;
    const ziel = (r) => {
      const [, coll, kurz, , burl] = B.get(r[1].split("/")[0]), p = von.stuecke[r[1]], stufe = G.stufen[r[3]], basis = G.seiten[coll] || "";
      const u = p ? (p[3].startsWith("http") ? p[3] : basis + p[3] + (r[8] ? `#${r[8]}` : "")) : stufe === "seite" && r[8] ? `${basis}v/${r[1]}/p.html#${r[8]}` : stufe === "stelle" && r[8] ? r[8] : burl;
      const text = esc(`${kurz}${p ? ` Nr. ${p[0]}` : ""}${stufe === "seite" && r[7] ? `, S. ${r[7]}` : ""}`);
      return `<li>«${esc(r[6])}»<br>→ ${u ? `<a href="${esc(u)}">${text}</a>` : text}${p && p[1] ? ` <span class="small">${esc(p[1])}</span>` : ""}</li>`;
    };
    return `<h3>Gedruckte Verweise</h3>${raus.length ? `<ul>${raus.slice(0, 20).map(ziel).join("")}</ul>` : ""}
      ${rein.length ? `<p class="small">Hierher verweisen: ${rein.map(([b, n]) => `<a href="${alle}">${esc(B.get(b)[2])}${n > 1 ? ` (${n})` : ""}</a>`).join(", ")}</p>` : ""}
      <p class="small"><a href="${alle}">${raus.length > 20 ? `Alle ${num(raus.length)} Verweise` : "Dieses Stück"} im Verweisnetz</a></p>`;
  }

  // ── Farben und Legende ──
  const jh = (i) => { const y = jahr(i); return y ? Math.min(8, Math.max(1, Math.floor((y - 1) / 100) - 10)) : 0; };   // 1: bis 12. Jh. … 8: ab 19. Jh.
  const haupt = S.kinds.slice(0, 7);
  const MASS = {
    quelle: { key: quelle, n: src.length, name: (k) => src[k].short, col: (k) => farbe(src[k].id), form: (k) => FORM[src[k].id] },
    jh: { key: jh, n: 9, name: (k) => (k === 0 ? "ohne Jahr" : k === 1 ? "bis 12. Jh." : k === 8 ? "ab 19. Jh." : `${k + 11}. Jh.`), col: (k) => (k ? JH[k - 1] : "#e6a15c"), form: () => 0 },
    art: { key: (i) => Math.min(7, art(i)), n: 8, name: (k) => (k < 7 ? haupt[k] : "übrige"), col: (k) => (k < 7 ? REIHE[k] : REST), form: () => 0 },
    sprache: { key: (i) => { const l = S.langs[sprache(i)]; const k = ["de", "la", "fr", "it"].indexOf(l); return k < 0 ? 4 : k; }, n: 5, name: (k) => (k < 4 ? SPRACHE[["de", "la", "fr", "it"][k]] : "andere oder nicht bestimmt"), col: (k) => (k < 4 ? REIHE[k] : REST), form: () => 0 },
  };

  // ── WebGL ──
  const buehne = $("#buehne"), cv = $("#buehne canvas"), tip = $(".dtip");
  const gl = cv.getContext("webgl2", { antialias: true, alpha: false });
  if (!gl) { $("#dzahl").textContent = "Die Karte braucht WebGL 2, das dieser Browser nicht anbietet. Die Tabelle darunter geht auch ohne."; return; }
  karte = true;
  const prog = (vs, fs) => {
    const p = gl.createProgram();
    for (const [t, s] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
      const h = gl.createShader(t); gl.shaderSource(h, `#version 300 es\nprecision highp float;\n${s}`); gl.compileShader(h);
      if (!gl.getShaderParameter(h, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(h));
      gl.attachShader(p, h);
    }
    gl.linkProgram(p); return p;
  };
  const punkte = prog(`in vec3 p; in vec4 c; in float f; uniform mat4 m; uniform float s; uniform float tief; out vec4 vc; flat out int vf;
    void main() { gl_Position = m * vec4(p, 1.0); if (f > 7.5) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
      gl_PointSize = c.a < 0.5 ? max(1.0, s * 0.45) : (tief > 0.0 ? clamp(s * tief / gl_Position.w, 1.5, 40.0) : s); vc = c; vf = int(f); }`,
  `in vec4 vc; flat in int vf; out vec4 o;
    void main() { vec2 q = gl_PointCoord * 2.0 - 1.0; float d = vf == 0 ? length(q) : vf == 1 ? max(abs(q.x), abs(q.y)) * 1.15 : vf == 2 ? max(q.y * 1.05, abs(q.x) * 1.1 - q.y * 0.55 + 0.45) : abs(q.x) + abs(q.y);
      if (d > 1.0) discard; o = vec4(vc.rgb, vc.a < 0.5 ? 0.35 : 0.85); }`);
  const striche = prog(`in vec3 p; uniform mat4 m; void main() { gl_Position = m * vec4(p, 1.0); }`, `uniform vec4 c; out vec4 o; void main() { o = c; }`);
  const U = (p, n) => gl.getUniformLocation(p, n);
  const buf = { p: gl.createBuffer(), c: gl.createBuffer(), f: gl.createBuffer(), i: gl.createBuffer(), l: gl.createBuffer(), w: gl.createBuffer() };
  const folge = new Uint32Array(N).map((_, i) => i);      // zufällige Reihenfolge, damit keine Quelle die andere zudeckt
  for (let i = N - 1, z = 1; i > 0; i--) { z = (z * 48271) % 2147483647; const j = z % (i + 1); [folge[i], folge[j]] = [folge[j], folge[i]]; }
  let pos = new Float32Array(N * 3), lz = [0, 0, 0], wz = 0, zeichne = false;
  const fuelle = (b, data, ziel = gl.ARRAY_BUFFER) => { gl.bindBuffer(ziel, b); gl.bufferData(ziel, data, gl.DYNAMIC_DRAW); };
  const auf = (i) => D[i * 6] !== 65535;
  const kl = (u) => u / 32500 - 1;

  function orte() {
    let y0 = 9999, y1 = 0;
    if (st.sicht === "zeit") for (let i = 0; i < N; i++) { const y = jahr(i); if (y > 1000) { y0 = Math.min(y0, y); y1 = Math.max(y1, y); } }
    for (let i = 0; i < N; i++) {
      const k = i * 6, o = i * 3;
      if (st.sicht === "3d") { pos[o] = kl(D[k + 2]); pos[o + 1] = kl(D[k + 3]); pos[o + 2] = kl(D[k + 4]); }
      else if (st.sicht === "zeit") { const y = jahr(i); pos[o] = kl(D[k]); pos[o + 1] = y ? Math.max(-1, (y - y0) / (y1 - y0) * 2 - 1) : -1.15; pos[o + 2] = kl(D[k + 1]); }
      else { pos[o] = kl(D[k]); pos[o + 1] = kl(D[k + 1]); pos[o + 2] = 0; }
    }
    if (st.sicht !== "2d") mitte(st.sicht === "zeit" ? [0, 2] : [0, 1, 2]);
    fuelle(buf.p, pos);
    $("#achse").textContent = st.sicht === "zeit" ? `Höhe = Zeit: unten ${y0}, oben ${y1}; ganz unten ohne Jahr` : "";
  }
  // Im Raum: die Wolke in die Mitte rücken (Mitte zwischen 1. und 99. Perzentil je Achse) und so gross machen, dass 98 % der Dokumente in der Kugel mit Radius 1 liegen.
  function mitte(achsen) {
    const da = []; for (let i = 0; i < N; i++) if (auf(i)) da.push(i);
    const med = achsen.map((c) => { const v = Float32Array.from(da, (i) => pos[i * 3 + c]).sort(); return (v[Math.floor(v.length * 0.01)] + v[Math.floor(v.length * 0.99)]) / 2; });
    const r = Float32Array.from(da, (i) => Math.hypot(...achsen.map((c, n) => pos[i * 3 + c] - med[n]))).sort()[Math.floor(da.length * 0.98)] || 1;
    for (let i = 0; i < N; i++) achsen.forEach((c, n) => { pos[i * 3 + c] = (pos[i * 3 + c] - med[n]) / r; });
  }
  function faerbe() {
    const m = MASS[st.farbe], cols = Array.from({ length: m.n }, (_, k) => rgb(m.col(k)));
    const c = new Uint8Array(N * 4), f = new Uint8Array(N);
    for (let i = 0; i < N; i++) {
      const [r, g, b] = sichtbar[i] ? cols[m.key(i)] : [205, 205, 205];
      c.set([r, g, b, sichtbar[i] ? 255 : 0], i * 4);
      f[i] = auf(i) ? FORM[src[quelle(i)].id] : 9;
    }
    fuelle(buf.c, c); fuelle(buf.f, f);
  }
  let gezogen = [];                           // Nummern der Linien, die zu sehen sind
  function ziehe() {
    gezogen = [];
    const art3 = [...ARTEN, ...S.grades].map(() => []);
    const stufe = st.linien[0] === "d" ? (st.linien === "d" ? [1, 2, 3] : [+st.linien[1]]) : null;   // dasselbe Dokument nach Stufe
    const will = st.linien === "aus" || stufe ? [] : st.linien === "belegt" ? BELEGT : st.linien === "alle" ? [...BELEGT, VORSCHLAG, TAG, FALL] : [+st.linien];
    for (let i = 0; i < LN; i++) {
      const a = L32[i * 4], b = L32[i * 4 + 1], k = L8[i * 16 + 8], e = L8[i * 16 + 10], g = L8[i * 16 + 11];
      if (!(stufe ? stufe.includes(g) : will.includes(k)) || !sichtbar[a] || !sichtbar[b]) continue;
      if ((st.zwischen && quelle(a) === quelle(b)) || (st.neu && e)) continue;
      art3[stufe ? ARTEN.length + g - 1 : k].push(a, b); gezogen.push(i);
    }
    lz = art3.map((l) => l.length);
    const alle = lz.reduce((x, y) => x + y, 0), v = new Float32Array(alle * 3);
    art3.flat().forEach((i, n) => v.set(pos.subarray(i * 3, i * 3 + 3), n * 3));
    fuelle(buf.l, v);
    const w = bezug.filter((j) => auf(j)).flatMap((j) => [...pos.subarray(gewaehlt * 3, gewaehlt * 3 + 3), ...pos.subarray(j * 3, j * 3 + 3)]);
    wz = gewaehlt >= 0 && auf(gewaehlt) ? w.length / 3 : 0; fuelle(buf.w, new Float32Array(w));
    $("#dlinien").innerHTML = st.linien === "aus" ? "" : ` · ${num(alle / 2)} Linien` + (stufe
      ? `: ${stufe.map((g) => `<span class="lst"><i style="background:${hex(STUFE[g - 1])}"></i>${esc(S.grades[g - 1])} ${num(lz[ARTEN.length + g - 1] / 2)}</span>`).join(" ")}` : "");
  }

  // ── Blick: 2D verschieben und zoomen, 3D drehen ──
  const blick = { x: 0, y: 0, k: 1, a: 0.7, n: 0.45, d: 3.4 };
  let W = 1, H = 1, M = new Float32Array(16);
  const flach = () => st.sicht === "2d";
  const skala = () => (Math.min(W, H) / 2) * 0.94 * blick.k;
  function matrixM() {
    if (flach()) { const s = skala(); M = new Float32Array([2 * s / W, 0, 0, 0, 0, 2 * s / H, 0, 0, 0, 0, 1, 0, -blick.x * 2 * s / W, -blick.y * 2 * s / H, 0, 1]); return; }
    const ca = Math.cos(blick.a), sa = Math.sin(blick.a), cn = Math.cos(blick.n), sn = Math.sin(blick.n), f = 1.9 * Math.min(1, W / H), ay = W / H;
    // Kamera im Abstand d, Blick auf die Mitte; Zeilen: rechts, oben, nach hinten
    const R = [ca, 0, -sa], O = [-sa * sn, cn, -ca * sn], B = [sa * cn, sn, ca * cn], nah = 0.05, fern = 20, C = (fern + nah) / (nah - fern);
    const sp = (j) => [f / ay * R[j], f * O[j], C * B[j], -B[j]];
    M = new Float32Array([...sp(0), ...sp(1), ...sp(2), 0, 0, -C * blick.d + 2 * nah * fern / (nah - fern), blick.d]);
  }
  const bild = (i) => { const x = pos[i * 3], y = pos[i * 3 + 1], z = pos[i * 3 + 2], w = M[3] * x + M[7] * y + M[11] * z + M[15];
    return w <= 0 ? null : [((M[0] * x + M[4] * y + M[8] * z + M[12]) / w + 1) * W / 2, (1 - (M[1] * x + M[5] * y + M[9] * z + M[13]) / w) * H / 2, w]; };
  const dpr = () => Math.min(2, window.devicePixelRatio || 1);
  const wenig = () => (anzahl < 1500 ? 2.2 : anzahl < 12000 ? 1.5 : 1);     // wenige Punkte grösser zeichnen
  const groesse = () => (flach() ? Math.max(2, Math.min(12, 2.1 * wenig() * Math.sqrt(blick.k))) : 2.4 * wenig());
  function male() {
    zeichne = false;
    if (!D) return;
    matrixM();
    gl.viewport(0, 0, cv.width, cv.height); gl.clearColor(1, 1, 1, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    if (flach()) gl.disable(gl.DEPTH_TEST); else gl.enable(gl.DEPTH_TEST);
    gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    gl.useProgram(punkte); gl.uniformMatrix4fv(U(punkte, "m"), false, M);
    gl.uniform1f(U(punkte, "s"), groesse() * dpr()); gl.uniform1f(U(punkte, "tief"), flach() ? 0 : 3.4);
    const attr = (p, name, b, n, typ, norm) => { const a = gl.getAttribLocation(p, name); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a, n, typ, norm, 0, 0); return a; };
    attr(punkte, "p", buf.p, 3, gl.FLOAT, false); const ac = attr(punkte, "c", buf.c, 4, gl.UNSIGNED_BYTE, true), af = attr(punkte, "f", buf.f, 1, gl.UNSIGNED_BYTE, false);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, buf.i); gl.drawElements(gl.POINTS, N, gl.UNSIGNED_INT, 0);
    gl.disableVertexAttribArray(ac); gl.disableVertexAttribArray(af);
    gl.useProgram(striche); gl.uniformMatrix4fv(U(striche, "m"), false, M);
    attr(striche, "p", buf.l, 3, gl.FLOAT, false);
    const dicht = Math.max(0.12, Math.min(0.8, 9 / Math.sqrt(1 + lz.reduce((x, y) => x + y, 0))));      // viele Linien blasser
    lz.reduce((ab, n, k) => { if (n) { gl.uniform4fv(U(striche, "c"), [...(LINIE[k] || STUFE[k - LINIE.length]), dicht]); gl.drawArrays(gl.LINES, ab, n); } return ab + n; }, 0);
    if (wz) { attr(striche, "p", buf.w, 3, gl.FLOAT, false); gl.uniform4fv(U(striche, "c"), [0, 0, 0, 0.9]); gl.drawArrays(gl.LINES, 0, wz); }
    beschrifte();
  }
  const neu = () => { if (!zeichne) { zeichne = true; requestAnimationFrame(male); } };
  function masse() { W = buehne.clientWidth; H = buehne.clientHeight; cv.width = Math.round(W * dpr()); cv.height = Math.round(H * dpr()); neu(); }

  // ── Namen der Gruppen (nur 2D) und Ring um das gewählte Dokument ──
  let mitten = [];
  function gruppen() {
    const g = S.sets[st.satz].groups, xs = g.map(() => []), ys = g.map(() => []);
    for (let i = 0; i < N; i++) { const k = D[i * 6 + 5]; if (auf(i) && k < g.length) { xs[k].push(D[i * 6]); ys[k].push(D[i * 6 + 1]); } }
    const med = (a) => a.sort((p, q) => p - q)[a.length >> 1];
    mitten = g.map((name, k) => ({ k, name, n: xs[k].length, x: kl(med(xs[k])), y: kl(med(ys[k])) })).sort((a, b) => b.n - a.n);
  }
  function beschrifte() {
    const box = $("#namen"), da = [];
    let h = "";
    if (flach() && $("#mitnamen").checked) {
      const s = skala(), most = W < 600 ? 12 : 34;
      for (const m of mitten) {
        if (da.length >= most) break;
        if (wahl.gruppe.size && !wahl.gruppe.has(m.k)) continue;
        const x = W / 2 + (m.x - blick.x) * s, y = H / 2 - (m.y - blick.y) * s, b = Math.min(95, m.name.length * 3.3), hh = m.name.length > 28 ? 17 : 10;
        if (x < b || y < hh || x > W - b || y > H - hh || da.some((o) => Math.abs(o[0] - x) < o[2] + b && Math.abs(o[1] - y) < o[3] + hh)) continue;
        da.push([x, y, b, hh]);
        h += `<button type="button" data-g="${m.k}" aria-pressed="${wahl.gruppe.has(m.k)}" title="${num(m.n)} Dokumente: nur diese Gruppe zeigen" style="left:${x}px;top:${y}px">${esc(m.name)}</button>`;
      }
    }
    const p = gewaehlt >= 0 && auf(gewaehlt) && bild(gewaehlt);
    if (p) h += `<svg style="position:absolute;left:${p[0] - 12}px;top:${p[1] - 12}px" width="24" height="24"><circle cx="12" cy="12" r="9" fill="none" stroke="#000" stroke-width="2.5"/></svg>`;
    box.innerHTML = h;
  }
  $("#namen").addEventListener("click", (ev) => {
    const b = ev.target.closest("[data-g]");
    if (!b) return;
    ev.stopPropagation();
    if (performance.now() - fingerZuletzt < 800) return;   // mit dem Finger entscheidet los(), ob es ein Antippen war
    schalte("gruppe", +b.dataset.g);
  });

  // ── Filter ──
  function filtere() {
    const aktiv = Object.entries(wahl).filter(([, s]) => s.size);
    anzahl = 0; let da = 0;
    for (let i = 0; i < N; i++) {
      let ok = auf(i); da += ok;
      if (ok && (st.von || st.bis)) { const y = jahr(i); ok = y !== 0 && y >= (st.von || -9999) && y <= (st.bis || 9999); }
      if (ok && treffer) ok = treffer[i] === 1;
      if (ok && nennt) ok = nennt[i] === 1;
      for (const [m, s] of aktiv) if (ok) ok = s.has(m === "gruppe" ? D[i * 6 + 5] : MASS[m].key(i));
      sichtbar[i] = ok ? 1 : 0; anzahl += ok;
    }
    $("#dpunkte").textContent = `${num(anzahl)} von ${num(da)} Dokumenten`;
    $("#dzurueck").hidden = !(aktiv.length || st.von || st.bis || treffer || nennt);
    const m = MASS[st.farbe], n = new Array(m.n).fill(0);
    for (let i = 0; i < N; i++) if (auf(i)) n[m.key(i)]++;
    $("#dlegende").innerHTML = n.map((c, k) => (c ? `<button type="button" data-k="${k}" aria-pressed="${wahl[st.farbe].has(k)}">${form(m.form(k), m.col(k))}${esc(m.name(k))} <small>${num(c)}</small></button>` : "")).join("");
    faerbe(); ziehe(); neu();
  }
  function schalte(m, k) { const s = wahl[m]; if (s.has(k)) s.delete(k); else s.add(k); filtere(); }
  $("#dlegende").addEventListener("click", (ev) => { const b = ev.target.closest("[data-k]"); if (b) { const k = b.dataset.k; schalte(st.farbe, +k); $(`#dlegende [data-k="${k}"]`)?.focus(); } });

  let lauf = 0;
  async function suche() {
    const q = st.q.trim().toLowerCase(), mein = ++lauf;
    if (q.length < 2) { if (treffer) { treffer = null; filtere(); } return; }
    const worte = q.split(/\s+/), t = new Uint8Array(N), bl = Math.ceil(N / S.chunk);
    for (let b = 0; b < bl; b += 8) {
      let teile;
      try { teile = await Promise.all(Array.from({ length: Math.min(8, bl - b) }, (_, j) => block(b + j))); } catch (e) {
        if (mein === lauf) $("#dpunkte").textContent = "Die Suche ist abgebrochen, weil Daten nicht geladen wurden. Bitte nochmals suchen.";
        return;
      }
      if (mein !== lauf) return;
      teile.forEach((rows, j) => rows.forEach((r, n) => { const h = `${r[0]} ${r[1]}`.toLowerCase(); if (worte.every((w) => h.includes(w))) t[(b + j) * S.chunk + n] = 1; }));
      $("#dpunkte").textContent = `Suche … ${Math.round((b + 8) / bl * 100)} %`;
    }
    treffer = t; filtere();
  }

  // ── Wählen ──
  function finde(x, y) {
    let best = -1, d0 = 196, w0 = 1e9;          // höchstens 14 Pixel daneben; bei gleichem Abstand das vordere
    for (let i = 0, o = 0; i < N; i++, o += 3) {
      if (!sichtbar[i]) continue;
      const a = pos[o], b = pos[o + 1], c = pos[o + 2], w = M[3] * a + M[7] * b + M[11] * c + M[15];
      if (w <= 0) continue;
      const dx = ((M[0] * a + M[4] * b + M[8] * c + M[12]) / w + 1) * W / 2 - x;
      if (dx > 14 || dx < -14) continue;
      const dy = (1 - (M[1] * a + M[5] * b + M[9] * c + M[13]) / w) * H / 2 - y, d = dx * dx + dy * dy;
      if (d < d0 - 9 || (d < d0 + 9 && d < 196 && w < w0 - 0.01)) { best = i; d0 = d; w0 = w; }
    }
    return best;
  }
  function findeLinie(x, y) {                // die nächste sichtbare Linie, höchstens 4 Pixel daneben
    let best = -1, d0 = 16;
    for (const n of gezogen) {
      const a = bild(L32[n * 4]), b = bild(L32[n * 4 + 1]);
      if (!a || !b) continue;
      const vx = b[0] - a[0], vy = b[1] - a[1], t = Math.max(0, Math.min(1, ((x - a[0]) * vx + (y - a[1]) * vy) / (vx * vx + vy * vy || 1)));
      const dx = a[0] + t * vx - x, dy = a[1] + t * vy - y, d = dx * dx + dy * dy;
      if (d < d0) { d0 = d; best = n; }
    }
    return best;
  }
  // [Dokument, Linie], eines davon -1: direkt auf einem Punkt der Punkt, sonst eine Linie darunter, sonst der Punkt in der Nähe
  function getroffen(x, y) {
    const i = finde(x, y), b = i >= 0 && bild(i);
    if (b && Math.hypot(b[0] - x, b[1] - y) <= Math.max(5, groesse())) return [i, -1];
    const n = findeLinie(x, y);
    return n >= 0 ? [-1, n] : [i, -1];
  }
  async function waehleLinie(n) {
    const a = L32[n * 4], f = linie(n, a), mein = (gewaehlt = -2 - n);
    const [x, y] = await Promise.all([dok(a), dok(f[0])]);
    if (gewaehlt !== mein) return;
    setzeHash();
    gewaehlt = a; bezug = [f[0]];              // die Linie hervorheben, ohne ein Dokument zu öffnen
    $("#blatt").innerHTML = `<h2>Verbindung zweier Dokumente</h2><p class="small">${esc(beleg(f))}</p><ul>${zeile(a, x)}${zeile(f[0], y)}</ul>`;
    ziehe(); neu();
  }
  async function waehle(i, hin = false) {
    gewaehlt = i; bezug = [];
    const blatt = $("#blatt");
    if (i < 0) { blatt.innerHTML = LEER; history.replaceState(null, "", location.pathname + location.search); setzeHash(); ziehe(); neu(); return; }
    const d = await dok(i), fest = [];
    if (gewaehlt !== i) return;
    for (let n = 0; n < LN; n++) if (L32[n * 4] === i || L32[n * 4 + 1] === i) fest.push(linie(n, i));
    fest.sort((p, q) => (p[4] || 9) - (q[4] || 9) || p[1] - q[1] || q[2] - p[2]);
    const schon = new Set(fest.map((f) => f[0])), nah = d.nah.filter((j) => !schon.has(j));
    const F = await Promise.all(fest.slice(0, 30).map((f) => dok(f[0]))), A = await Promise.all(nah.map(dok));
    if (gewaehlt !== i) return;
    bezug = [...schon, ...nah];
    blatt.innerHTML = `${marke(i)}<h2>${esc(d.titel || d.rest)}</h2><p class="small">${[d.datum || jahr(i) || "ohne Jahr", d.ort, S.kinds[art(i)], SPRACHE[S.langs[sprache(i)]] && S.langs[sprache(i)] ? SPRACHE[S.langs[sprache(i)]] : ""].filter(Boolean).map(esc).join(" · ")}</p>
      <p><a href="${esc(d.url)}">In der Edition öffnen</a></p>${auf(i) ? "" : "<p class=small>Auf dieser Karte ohne Platz: Dafür fehlt der Text.</p>"}
      ${fest.length ? `<h3>Gegenstücke</h3><ul>${F.map((x, n) => zeile(fest[n][0], x, "<br>" + esc(beleg(fest[n])))).join("")}</ul>${fest.length > 30 ? `<p><button type="button" id="dfestmehr">und ${fest.length - 30} weitere zeigen</button></p>` : ""}` : ""}
      <div id="dgedruckt"></div>
      ${nah.length ? `<h3>Inhaltlich am nächsten</h3><p class="small">Maschinell nach ${esc(BASIS[d.basis] || "Text")}, ungeprüft. Zuerst aus allen Quellen, dann aus anderen.</p><ul>${A.map((x, n) => zeile(nah[n], x)).join("")}</ul>` : ""}`;
    $("#dfestmehr")?.addEventListener("click", async (ev) => {
      const knopf = ev.target, ul = knopf.parentNode.previousElementSibling; knopf.disabled = true;
      try { const R = await Promise.all(fest.slice(30).map((f) => dok(f[0]))); ul.insertAdjacentHTML("beforeend", R.map((x, n) => zeile(fest[n + 30][0], x, "<br>" + esc(beleg(fest[n + 30])))).join("")); knopf.parentNode.remove(); } catch (e) { knopf.disabled = false; }
    });
    verweise(d.url).then((h) => { if (gewaehlt === i) $("#dgedruckt").innerHTML = h; }).catch((e) => { if (gewaehlt === i) $("#dgedruckt").innerHTML = '<p class="small">Die gedruckten Verweise konnten nicht geladen werden.</p>'; console.error(e); });
    history.replaceState(null, "", `#${src[quelle(i)].id}/${encodeURIComponent(d.rest)}`);
    if (hin && flach() && auf(i)) { blick.x = pos[i * 3]; blick.y = pos[i * 3 + 1]; blick.k = Math.max(blick.k, 6); }
    ziehe(); neu();
  }
  const LEER = $("#blatt").innerHTML;
  $("#blatt").addEventListener("click", (ev) => { const b = ev.target.closest("[data-i]"); if (b) waehle(+b.dataset.i, true); });
  $("#dpaarzeilen").addEventListener("click", (ev) => { const b = ev.target.closest("[data-i]"); if (b && D) { waehle(+b.dataset.i, true); buehne.scrollIntoView({ block: "start" }); } });

  // ── Maus, Finger, Tasten ──
  // Ein Finger auf einer Beschriftung gehört zur Geste auf der Karte (zwei Finger zoomen auch dort);
  // nur ein einzelnes Antippen wählt die Gruppe.
  const finger = new Map(); let weg = 0, spreiz = 0, aufName = -1, fingerZuletzt = -1e9;
  const zoome = (f, x = W / 2, y = H / 2) => {
    if (!flach()) { blick.d = Math.max(0.6, Math.min(8, blick.d / f)); return neu(); }
    const s = skala(), k = Math.max(0.7, Math.min(120, blick.k * f)), r = k / blick.k, dx = (x - W / 2) / s, dy = -(y - H / 2) / s;
    blick.x += dx * (1 - 1 / r); blick.y += dy * (1 - 1 / r); blick.k = k; neu();
  };
  const ort = (ev) => { const r = buehne.getBoundingClientRect(); return [ev.clientX - r.left - buehne.clientLeft, ev.clientY - r.top - buehne.clientTop]; };
  const drauf = (ev, name = -1) => {
    cv.setPointerCapture(ev.pointerId);
    aufName = finger.size ? -1 : name;
    finger.set(ev.pointerId, ort(ev)); weg = 0; spreiz = 0; tip.hidden = true;
  };
  cv.addEventListener("pointerdown", (ev) => drauf(ev));
  $("#namen").addEventListener("pointerdown", (ev) => {
    const b = ev.target.closest("[data-g]");
    if (b && ev.pointerType === "touch") { ev.preventDefault(); drauf(ev, +b.dataset.g); }
  });
  let schwebe = -1;
  cv.addEventListener("pointermove", (ev) => {
    const p = ort(ev), v = finger.get(ev.pointerId);
    if (!v) {
      if (ev.pointerType === "touch") return;      // kein Schweben mit dem Finger: der Hinweis bliebe nach dem Zoomen stehen
      const [i, n] = D ? getroffen(...p) : [-1, -1]; schwebe = i;
      cv.style.cursor = i >= 0 || n >= 0 ? "pointer" : "";
      if (i < 0) { tip.hidden = true; return; }
      tip.style.left = `${Math.min(p[0] + 14, W - 300 > 0 ? W - 300 : 0)}px`; tip.style.top = `${p[1] + 14}px`;
      dok(i).then((d) => { if (schwebe === i && !finger.size) { tip.innerHTML = `${marke(i)} <span class="small">${esc(d.datum || jahr(i) || "ohne Jahr")}</span><br>${esc(d.titel || d.rest)}`; tip.hidden = false; } });
      return;
    }
    const dx = p[0] - v[0], dy = p[1] - v[1]; finger.set(ev.pointerId, p); weg += Math.abs(dx) + Math.abs(dy);
    if (finger.size === 2) {
      const [a, b] = [...finger.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]);
      if (spreiz) zoome(d / spreiz, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2);
      spreiz = d; return;
    }
    if (flach()) { blick.x -= dx / skala(); blick.y += dy / skala(); } else { blick.a -= dx * 0.006; blick.n = Math.max(-1.5, Math.min(1.5, blick.n + dy * 0.006)); }
    neu();
  });
  const los = (ev) => {
    const war = finger.delete(ev.pointerId), tipp = war && ev.type === "pointerup" && weg < 6 && !finger.size;
    spreiz = 0;
    if (ev.pointerType === "touch") fingerZuletzt = performance.now();
    if (tipp && aufName >= 0) schalte("gruppe", aufName); else if (tipp) { const [i, n] = getroffen(...ort(ev)); if (n >= 0) waehleLinie(n); else waehle(i); }
    if (!finger.size) aufName = -1;
  };
  cv.addEventListener("pointerup", los); cv.addEventListener("pointercancel", los);
  cv.addEventListener("pointerleave", () => { schwebe = -1; tip.hidden = true; });
  cv.addEventListener("wheel", (ev) => { ev.preventDefault(); zoome(Math.exp(-ev.deltaY * (ev.ctrlKey ? 0.01 : 0.0016)), ...ort(ev)); }, { passive: false });
  buehne.addEventListener("keydown", (ev) => {
    const t = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }[ev.key];
    if (t) { if (flach()) { blick.x += t[0] * 60 / skala(); blick.y += t[1] * 60 / skala(); } else { blick.a += t[0] * 0.12; blick.n += t[1] * 0.12; } neu(); ev.preventDefault(); }
    else if (ev.key === "+") zoome(1.4); else if (ev.key === "-") zoome(1 / 1.4);
  });
  // Startansicht: Mitte und Zoom so, dass je Richtung 99 % der Dokumente hineinpassen; einzelne Inseln liegen ausserhalb.
  const ganz = () => {
    const spanne = (c) => { const v = Float32Array.from({ length: N }, (_, i) => (auf(i) ? pos[i * 3 + c] : NaN)).filter((x) => x === x).sort(); return [v[Math.floor(v.length * 0.005)], v[Math.floor(v.length * 0.995)]]; };
    const [x0, x1] = spanne(0), [y0, y1] = spanne(1), gut = flach() && x1 > x0 && y1 > y0;
    const k = gut ? Math.max(1, Math.min(2.5, Math.min(W / (x1 - x0), H / (y1 - y0)) * 2 / Math.min(W, H) * 0.96)) : 1;
    Object.assign(blick, { x: gut ? (x0 + x1) / 2 : 0, y: gut ? (y0 + y1) / 2 : 0, k, a: 0.7, n: 0.45, d: st.sicht === "zeit" ? 2.8 : 2.2 }); neu();
  };
  $("#zoom").addEventListener("click", (ev) => { const z = ev.target.dataset.z; if (z === "0") ganz(); else if (z) zoome(+z); });

  // ── Steuerung ──
  async function lade() {
    $("#dpunkte").textContent = "Karte wird geladen …";
    lage[st.satz] ??= new Uint16Array(await bin(`${st.satz}.bin`));
    D = lage[st.satz]; orte(); ganz(); gruppen(); filtere();
  }
  const ctl = $("#dctl");
  let warte, warteJahr;
  ctl.addEventListener("submit", (ev) => ev.preventDefault());
  ctl.addEventListener("input", (ev) => {
    const e = ev.target, n = e.name;
    if (n === "namen") return neu();
    if (n === "wer") return;
    if (n === "q") { st.q = e.value; clearTimeout(warte); warte = setTimeout(suche, 300); return; }
    if (n === "von" || n === "bis") { st[n] = e.value ? +e.value : null; clearTimeout(warteJahr); warteJahr = setTimeout(filtere, 250); return; }
    st[n] = e.type === "checkbox" ? e.checked : e.value;
    if (n === "satz") { wahl.gruppe.clear(); lade(); } else if (n === "sicht") { orte(); ganz(); ziehe(); } else if (n === "farbe") filtere(); else { ziehe(); neu(); }
  });
  $("#dzurueck").addEventListener("click", () => { Object.values(wahl).forEach((s) => s.clear()); lauf++; treffer = null; st.von = st.bis = null; st.q = ""; for (const n of ["von", "bis", "q"]) ctl.elements[n].value = ""; waehleWer(null); });

  // ── Person oder Ort aus dem gemeinsamen Index ──
  const namen = {}, wer = ctl.elements.wer, liste = $("#wervorschlag");
  let werLauf = 0, vorschlag = [];
  async function schlage() {
    const q = fold(wer.value), mein = ++werLauf;
    if (q.length < 2) { liste.hidden = true; return; }
    const b = /[a-z]/.test(q[0]) ? q[0] : "_";
    namen[b] ??= hole(`${DOK}n/${b}.json${V}`).catch(() => []);
    const rows = await namen[b];
    if (mein !== werLauf) return;
    const worte = q.split(" ");
    vorschlag = rows.filter((r) => { const f = fold(r[1]); return worte.every((w) => f.includes(w)); })
      .sort((x, y) => (fold(x[1]).startsWith(q) ? 0 : 1) - (fold(y[1]).startsWith(q) ? 0 : 1) || y[4] - x[4]).slice(0, 12);
    liste.innerHTML = vorschlag.length ? vorschlag.map((r, k) => `<li><button type="button" data-w="${k}">${esc(r[1])} <small>${r[3] === "p" ? "Person" : "Ort"}${r[2] ? ", " + esc(years(r[2])) : ""} · ${esc(r[5].map((q) => src.find((x) => x.id === q)?.short || q).join(", "))} · ${num(r[4])} Dok.</small></button></li>`).join("")
      : `<li class="small">Keine Person und kein Ort dieses Namens in den Registern.</li>`;
    liste.hidden = false; wer.setAttribute("aria-expanded", "true");
  }
  async function waehleWer(jid) {
    liste.hidden = true; wer.setAttribute("aria-expanded", "false");
    if (!jid) { nennt = genannt = null; wer.value = ""; $("#dwer").hidden = true; filtere(); setzeHash(); return; }
    const teil = await hole(`${DOK}e/${await sha1hex2(jid)}.json${V}`), e = teil[jid];
    if (!e) { $("#dwer").hidden = false; $("#dwername").textContent = "Für diesen Eintrag des Index nennt kein Register ein Dokument der Karte."; return; }
    const [name, art, nr, eins] = e;
    nennt = new Uint8Array(N); for (const i of nr) nennt[i] = 1;
    genannt = [jid, name, art]; wer.value = name;
    $("#dwer").hidden = false;
    $("#dwername").innerHTML = `${art === "p" ? "Person" : "Ort"}: <a href="${art === "p" ? `person.html#${encodeURIComponent(jid)}` : "karte.html"}">${esc(name)}</a>, in ${num(nr.length)} Dokumenten genannt${eins < nr.length ? ` (${num(eins)} verschiedene: ${num(nr.length - eins)} ${nr.length - eins === 1 ? "steht" : "stehen"} als dasselbe Dokument auch in einer anderen Edition)` : ""}`;
    filtere(); setzeHash();
  }
  function setzeHash() { if (gewaehlt < 0) history.replaceState(null, "", genannt ? `#e=${encodeURIComponent(genannt[0])}` : paar ? `#paar=${paar.join(",")}` : location.pathname + location.search); }
  let warteWer;
  wer.addEventListener("input", () => { clearTimeout(warteWer); warteWer = setTimeout(schlage, 250); });
  wer.addEventListener("keydown", (ev) => { if (ev.key === "Enter" && vorschlag.length) { ev.preventDefault(); waehleWer(vorschlag[0][0]); } else if (ev.key === "Escape") liste.hidden = true; });
  liste.addEventListener("click", (ev) => { const b = ev.target.closest("[data-w]"); if (b) waehleWer(vorschlag[+b.dataset.w][0]); });
  $("#dwerweg").addEventListener("click", () => waehleWer(null));

  fuelle(buf.i, folge, gl.ELEMENT_ARRAY_BUFFER);
  for (const e of ctl.elements) if (e.name in st && st[e.name] !== null) { if (e.type === "checkbox") e.checked = st[e.name]; else e.value = st[e.name]; }
  new ResizeObserver(masse).observe(buehne); masse();
  await lade();
  if (location.hash.startsWith("#e=")) await waehleWer(decodeURIComponent(location.hash.slice(3)));
  const h = location.hash.slice(1).split("/"), s = src.findIndex((x) => x.id === h[0]);
  if (s >= 0) {
    const rest = decodeURIComponent(h.slice(1).join("/"));
    const ab = src.slice(0, s).reduce((n, x) => n + x.n, 0);
    for (let b = Math.floor(ab / S.chunk); b <= Math.floor((ab + src[s].n - 1) / S.chunk); b++) {
      const k = (await block(b)).findIndex((r, n) => r[3] === rest && quelle(b * S.chunk + n) === s);
      if (k >= 0) { waehle(b * S.chunk + k, true); break; }
    }
  }
}
docPage().catch((e) => { $("#dpunkte").textContent = `Die Karte konnte nicht geladen werden (${e.message}).`; console.error(e); });
