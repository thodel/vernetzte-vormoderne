"""Berner Chorgerichtsmanuale (DHBern/chorgericht-data): minutes of the Oberchorgericht, 30 volumes between 1544 and
1751.

The persons come from the descriptions of the entries (name, role, origin, occupation, by Claude Opus 5.6) and from
the names marked on the pages (Claude Opus 5.6 and our own tagger); all of it is generated and unchecked. The
project's own register groups mentions by name form over two centuries, so it is not read here. Here a person is one
name with one origin, mentions no more than GAP years apart; it can still be several people, and one person can be
several records. No ids; the linker makes edges, never a merge (court_pair).

Left out: names without a forename or without a surname («Präses Kilchberger», «sein Weib Anna»). Places as in the
Turmbücher: matched to swisstopo by name and a rule, so the municipality number is a guess about the name and not
passed on as an id.

Two people named together in an entry of the Turmbücher and, within TOGETHER years, together in one here: proposals
(``cands``) to those two records. Measured on 1.1.2027: 84 pairs of entries, with the years moved by 50 or 70
between 0 and 5.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict

from ..common import RAW, document, fold, person, place
from ..gittree import one
from ..texts import cut, guess_lang
from . import turm

SITE = "https://dhbern.github.io/chorgericht-data/"
GAP = 15
TOGETHER = 5
CROWD = 6           # more shared names than that are the lists of a year's judges
NO_ENTRY = {"register", "titel", "leer"}
KIND = {"protokoll": "Akte", "citation": "Akte", "schreiben": "Brief", "anderes": "Andere"}
DIR = RAW / "chor"
HANS = {fold(w) for w in ("Hans", "Hanns", "Hanß", "Johann", "Johannes", "Joh", "Jean")}
TITLES = {fold(w) for w in ("Herr", "Herrn", "Hr", "Hl", "H", "Jkr", "Jr", "Junker", "Meister", "Mr", "Frau", "Fr", "Jungfrau", "Jfr", "Jgfr", "Predikant",
                            "Pfarrer", "Landvogt", "Vogt", "Venner", "Schultheiss", "Ammann", "Weibel", "Grossweibel", "Hauptmann", "Dr", "Doctor",
                            "Ratsherr", "Witwe", "Wittwe")}
SMALL = {"von", "vom", "zum", "zur", "der", "de", "du", "le", "la", "des", "im", "am", "ab", "zu", "und", "et", "dit", "genannt", "alias"}
#: a word of these in a name: no name of one person but a description
NO_NAME = {fold(w) for w in ("Frau", "Weib", "Tochter", "Sohn", "Witwe", "Magd", "Knecht", "Mutter", "Vater", "Bruder", "Schwester", "Kind",
                             "Ehefrau", "Ehemann", "Wirt", "Müller's", "NN", "N", "Unbekannt", "geb", "geborene", "sein", "seine", "ihr", "dessen", "deren")}


def split(name: str) -> tuple[tuple[str, ...], str] | None:
    """(folded forenames, folded surname); None where one of them is missing."""
    name = re.sub(r"\(.*?\)", " ", name).strip()
    if "," in name:
        last, first = name.split(",", 1)
        name = f"{first} {last}"
    ws = [w for w in re.split(r"[\s.]+", name) if w and not any(c.isdigit() for c in w)]
    while ws and fold(ws[0]) in TITLES:
        ws = ws[1:]
    if {fold(w) for w in ws} & NO_NAME:
        return None
    ws = [w for w in ws if w.lower() not in SMALL]
    fs = [f for w in ws for f in fold(w).split()]
    if len(fs) < 2 or len(ws[-1]) < 3 or len(fs[-1]) < 2 or len(fs[0]) < 3:       # «Ott» folds to «ot»
        return None
    return tuple("hans" if f in HANS else f for f in fs[:-1]), fs[-1]


def mentions():
    """(entry id, year, name, role, origin, occupation)"""
    more = {r["id"]: r for r in map(json.loads, (DIR / "entries" / "namen.jsonl").open())}
    for line in (DIR / "entries" / "entries.jsonl").open():
        e = json.loads(line)
        if not e.get("year") or e["kind"] in NO_ENTRY:
            continue
        seen = set()
        for p in e.get("personen") or []:
            if k := split(p["name"]):
                seen.add((k[0][0], k[1]))
                yield e["id"], e["year"], p["name"], p["rolle"], p.get("herkunft") or "", p.get("beruf") or ""
        for name, origin in more.get(e["id"], {}).get("per", []):
            if (k := split(name)) and (k[0][0], k[1]) not in seen:
                seen.add((k[0][0], k[1]))
                yield e["id"], e["year"], name, "genannt", origin or "", ""


def together(ms: list) -> dict:
    """{(entry, name key): {record of the Turmbücher: (its name, whom they are named with)}}"""
    raw = RAW / "turm"
    years = {e["id"]: e["year"] for e in map(json.loads, (raw / "entries" / "entries.jsonl").open())
             if e.get("year") and e["kind"] not in NO_ENTRY}
    register = json.loads((raw / "register" / "personen_register.json").read_text())["persons"]
    bearers, entries = defaultdict(set), {}
    for p in turm.load()[0]:
        entries[p["local_id"]] = [x for x in register[p["local_id"]].get("entries") or [] if x in years]
        for f in p["forms"]:
            if k := split(f):
                bearers[k].add((p["local_id"], p["name"]))
    by_entry = defaultdict(list)
    for m in ms:
        by_entry[m[0], m[1]].append(m)
    out = defaultdict(dict)
    for (entry, year), here in by_entry.items():
        met = defaultdict(list)
        for m in here:
            k = split(m[2])
            for pid, name in bearers.get(k, ()):
                for x in entries[pid]:
                    if abs(years[x] - year) <= TOGETHER:
                        met[x].append((k, m[2], pid, name))
        for hits in met.values():
            if len({h[2] for h in hits}) < 2 or not 2 <= len({h[0] for h in hits}) <= CROWD:
                continue
            for k, _, pid, name in hits:
                other = next((h[1] for h in hits if h[0] != k and h[2] != pid), None)
                if other:
                    out[entry, k].setdefault(pid, (name, other))
    return out


def load():
    groups = defaultdict(list)
    ms_all = list(mentions())
    shared = together(ms_all)
    for m in ms_all:
        groups[split(m[2]), fold(m[4])].append(m)
    persons, used = [], set()
    for (key, origin), ms in sorted(groups.items()):
        ms.sort(key=lambda m: (m[1], m[0]))
        runs = [[ms[0]]]
        for m in ms[1:]:
            (runs[-1].append(m) if m[1] - runs[-1][-1][1] <= GAP else runs.append([m]))
        for run in runs:
            pid = "cg-" + hashlib.sha1(f"{' '.join(key[0])}|{key[1]}|{origin}|{run[0][0]}".encode()).hexdigest()[:12]
            assert pid not in used
            used.add(pid)
            forms, roles, jobs = (Counter(m[i] for m in run if m[i]) for i in (2, 3, 5))
            docs = sorted({m[0] for m in run})
            known = {t: v for m in run for t, v in shared.get((m[0], key), {}).items()}
            persons.append(person("chor", pid, forms.most_common(1)[0][0], forms=list(forms), years=[run[0][1], run[-1][1]],
                                  roles=[r for r, _ in roles.most_common(4)], places=sorted({m[4] for m in run if m[4]}),
                                  occupation=", ".join(j for j, _ in jobs.most_common(3)) or None, docs=len(docs),
                                  cands=[{"record": f"turm:{t}", "record_name": n, "ids": {}, "grade": "wahrscheinlich",
                                          "rule": f"name+jahre+zusammen mit {o}"} for t, (n, o) in sorted(known.items())],
                                  url=f"{SITE}#/e/{docs[0]}/1", extra={"docs": docs}))
    orte = json.loads((DIR / "register" / "orte.json").read_text())
    named = Counter(i for _, a, b in orte["entries"] for i in {*a, *b})
    places = [place("chor", p["id"].replace(":", "-"), p["name"], forms=list(p["names"]), lat=p["lat"], lon=p["lon"],
                    kind="Gemeinde" if p["id"].startswith("gg25") else "Siedlung", coord_grade=p["rule"], docs=named[i],
                    url=f"{SITE}#/register/orte")
              for i, p in enumerate(orte["places"])]
    return persons, places


def documents():
    """The entries, without the volumes' indexes and title pages. Text: the reading by Claude Opus 5.6, unchecked."""
    def rows(path):
        return (json.loads(x) for x in one("chor", path).decode().splitlines() if x.strip())
    read = {r["key"]: r["text"].split("\n") for r in rows("readings/claude-opus-5-6.jsonl")}
    for e in rows("entries/entries.jsonl"):
        if e["kind"] in NO_ENTRY:
            continue
        text = "\n".join(x for key, a, b in e["spans"] for x in read.get(key, [])[a:b + 1]).strip()
        full = e.get("date") if re.fullmatch(r"\d{4}-\d\d-\d\d", e.get("date") or "") else None
        if full and int(full[:4]) != e.get("year"):
            full = None
        yield document("chor", e["id"], e.get("title"), date=full, year=e.get("year"), regest=cut(e.get("regest")), lang=guess_lang(text),
                       kind=KIND[e["kind"]], text_kind="wortlaut" if text else None, machine=["title", "date", "year", "regest", "text"],
                       url=f"{SITE}#/e/{e['id']}/1", extra={"volume": e["volume"], "no": e["nr"]}), text
