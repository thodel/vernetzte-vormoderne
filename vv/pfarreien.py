"""Court entries that name a parish whose church books have been read: Turmbücher and Chorgerichtsmanuale -> links/orte_pfarrei.csv.

    python -m vv.pfarreien --turm DIR --chor DIR

Places only, never persons: a row says that an entry names the place, not that somebody there is in the church books
(docs/pfarreien.md). Three ways to a row:

* the name of the parish or its village, which one place bears: «sicher»;
* a name several places bear («Niederried»), decided entry by entry in the court project (taxonomy/orte_eintrag.tsv),
  with the grade and the evidence given there; undecided ones get no row;
* a farm (config/pfarreien/siedlungen.tsv), named together with the parish or a neighbour, and only if swisstopo
  knows no other place of that name: «wahrscheinlich». Otherwise, and only with the parish named: «möglich»,
  which the sites do not show.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import time
import unicodedata
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONF = ROOT / "config" / "pfarreien"
OUT = ROOT / "links" / "orte_pfarrei.csv"
SITES = {"turm": "https://dhbern.github.io/turmbuecher-data/", "chor": "https://dhbern.github.io/chorgericht-data/"}
FIELDS = ["pfarrei", "quelle", "eintrag", "jahr", "ort_id", "ort", "wortlaut", "stufe", "regel", "beleg", "titel", "url"]
MANY = 15      # an entry with more places than this is an itinerary: a neighbour among them supports no farm
GRADES = ["sicher", "wahrscheinlich", "möglich"]
PART = re.compile(r"^(obere?[rsn]?|untere?[rsn]?|vordere?[rsn]?|hintere?[rsn]?|hinder|mittlere?[rsn]?|gross|klein|inner|usser|äusser)[ -]", re.I)


def key(s: str) -> str:
    """A name without the freedoms of spelling: «Breytäbnit» and «Breitäbnit»."""
    s = s.lower().replace("ß", "ss").replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ÿ", "y")
    s = "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c))
    s = re.sub(r"[^a-z]", "", s).replace("th", "t").replace("y", "i").replace("ck", "k").replace("dt", "t").replace("tz", "z")
    return re.sub(r"(.)\1", r"\1", s)


def base(name: str) -> str:
    return key(PART.sub("", name))


def lines(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()] if path.exists() else []


def table(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE))


def namesakes(home: set[str]) -> dict[str, set[str]]:
    """Settlements outside ``home`` that bear the name of a farm (config/pfarreien/gleichnamige.json, from --ask)."""
    asked = json.loads((CONF / "gleichnamige.json").read_text(encoding="utf-8")) if (CONF / "gleichnamige.json").exists() else {}
    return {b: {x for x in hits if x.rsplit(" - ", 1)[-1] not in home} for b, hits in asked.items()}


def ask(names: dict[str, str]) -> None:
    """What swisstopo knows by these names anywhere in Switzerland; keeps the answers of earlier runs."""
    path = CONF / "gleichnamige.json"
    have = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for b, n in sorted(names.items()):
        if b in have:
            continue
        q = urllib.parse.urlencode({"searchText": n, "type": "locations", "origins": "gg25,gazetteer", "limit": "50"})
        req = urllib.request.Request("https://api3.geo.admin.ch/rest/services/api/SearchServer?" + q, headers={"User-Agent": "vv-pfarreien"})
        with urllib.request.urlopen(req, timeout=30) as r:
            hits = [x["attrs"] for x in json.loads(r.read())["results"]]
        good = set()
        for h in hits:
            label = re.sub(r"<.*?>", "", h["label"])
            name = re.sub(r"^(Ort|Quartier|Quartierteil) ", "", label.split(" (")[0])
            if (h["origin"] == "gg25" or h.get("objectclass") == "TLM_SIEDLUNGSNAME") and base(name) == b:
                good.add(label)
        have[b] = sorted(good)
        time.sleep(0.15)
    path.write_text(json.dumps(have, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def named(e: dict, more: dict) -> set[str]:
    got = set(e.get("orte") or []) | set((more.get(e["id"]) or {}).get("orte", []))
    return {x.strip() for x in got | {p.get("herkunft") or "" for p in e.get("personen") or []} if x.strip()}


def collect(source: str, root: Path, conf: dict, farms: list[dict]) -> list[dict]:
    entries = lines(root / "entries" / "entries.jsonl")
    more = {r["id"]: r for r in lines(root / "entries" / "namen.jsonl")}
    single = {(r["eintrag"], r["name"]): r for r in table(root / "taxonomy" / "orte_eintrag.tsv")}
    many = {n for _, n in single}
    rows = []
    for pk, p in conf.items():
        plain = {key(n): i for i, n in p["orte"].items() if n not in many}
        skip = {key(n) for n in [*p["orte"].values(), *p.get("nicht", []), *p["gemeinden"]]}
        mine = defaultdict(list)
        for f in farms:
            if f["gemeinde"] in p["gemeinden"] and base(f["name"]) not in skip and key(f["name"]) not in skip:
                mine[base(f["name"])].append(f)
        near = {key(n) for n in p["nachbarn"]}
        other = namesakes(set(p["gemeinden"]))
        for e in entries:
            if not e.get("regest"):
                continue
            found: dict[str, dict] = {}
            names = sorted(named(e, more))
            keys = {key(n) for n in names}

            def add(ort_id, ort, word, grade, rule, why):
                old = found.get(ort_id)
                if not old or GRADES.index(grade) < GRADES.index(old["stufe"]):
                    found[ort_id] = {"pfarrei": pk, "quelle": source, "eintrag": e["id"], "jahr": e.get("year") or "", "ort_id": ort_id,
                                     "ort": ort, "wortlaut": word, "stufe": grade, "regel": rule, "beleg": why,
                                     "titel": e.get("title") or "", "url": f"{SITES[source]}#/e/{e['id']}/1"}
            for n in names:
                if (e["id"], n) in single:
                    r = single[e["id"], n]
                    if r["ort"] in p["orte"]:
                        add(r["ort"], p["orte"][r["ort"]], n, r["stufe"], "einzeln zugeordnet", r["beleg"])
                elif key(n) in plain:
                    i = plain[key(n)]
                    add(i, p["orte"][i], n, "sicher", "Name nur einmal vergeben", "")
            for n in names:
                b = base(n)
                if b not in mine or len(b) < 4:
                    continue
                home = bool(keys & set(plain))
                by = sorted(x for x in names if key(x) in near and key(x) != key(n))
                if not home and not by:
                    continue
                places = mine[b]
                exact = [f for f in places if key(f["name"]) == key(n)]
                f = exact[0] if len(exact) == 1 else places[0]
                label = f["name"] if exact or len(places) == 1 else PART.sub("", f["name"])
                where = f["gemeinde"]
                i = f"hof:{where.lower()}-{key(label)}"
                why = f"mit {p['name'] if home else ', '.join(by[:4])}"
                if b in other and not other[b] and (home or len(keys) <= MANY):
                    add(i, f"{label} ({where})", n, "wahrscheinlich", "Hof, Name sonst nicht vergeben", why)
                elif b in other and not other[b]:
                    add(i, f"{label} ({where})", n, "möglich", "Hof, in langer Aufzählung von Orten", why)
                elif home or b not in other:
                    add(i, f"{label} ({where})", n, "möglich", "Hof, Name auch anderswo" if b in other else "Hof, noch nicht gegengeprüft", why)
            rows += found.values()
    return rows


def books(sites: dict, conf: dict) -> dict[str, list]:
    """Joint places (members) -> church books, for the map: [[title, years, what is read, url, court entries], ...]."""
    with OUT.open(encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if r["stufe"] != "möglich"]
    out = {}
    for k, p in conf.items():
        n = len({(r["quelle"], r["eintrag"]) for r in rows if r["pfarrei"] == k})
        row = [f"Kirchenbücher {p['name']}", p["jahre"], p["umfang"], f"https://thodel.github.io/{p['repo']}/#/places/{p['seite']}", n]
        for i in [*(f"{s}:{o.replace(':', '-', 1)}" for s in sites for o in p["orte"]), *([f"hls-{p['hls']}"] if p.get("hls") else []), *p.get("vv", [])]:
            out[i] = row
    return out


def parishes() -> dict:
    return {k: v for k, v in json.loads((CONF / "pfarreien.json").read_text(encoding="utf-8")).items() if k != "_"}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--turm", type=Path, required=True)
    ap.add_argument("--chor", type=Path, required=True)
    ap.add_argument("--ask", action="store_true", help="first look up the farms' names in all of Switzerland (swisstopo)")
    args = ap.parse_args()
    conf = parishes()
    farms = table(CONF / "siedlungen.tsv")
    rows = [r for s, d in (("turm", args.turm), ("chor", args.chor)) for r in collect(s, d, conf, farms)]
    if args.ask:
        ask({base(r["ort"].split(" (")[0]): PART.sub("", r["ort"].split(" (")[0]) for r in rows if r["ort_id"].startswith("hof:")})
        rows = [r for s, d in (("turm", args.turm), ("chor", args.chor)) for r in collect(s, d, conf, farms)]
    rows.sort(key=lambda r: (r["pfarrei"], r["quelle"] != "turm", r["jahr"] or 9999, r["eintrag"], r["ort_id"]))
    with OUT.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    n = defaultdict(int)
    for r in rows:
        n[r["pfarrei"], r["quelle"], r["stufe"]] += 1
    print(len(rows), "rows,", len({(r["pfarrei"], r["eintrag"]) for r in rows}), "entries", dict(n))


if __name__ == "__main__":
    main()
