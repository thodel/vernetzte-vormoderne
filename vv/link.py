"""The joint index: combine the sources' persons (and places) by certainty.

Rule (docs/verknuepfung.md, decided 18.11.2026):
  * «sicher» — the records share an authority id: one the source itself asserts (SSRQ register id per…,
    HLS, GND, Wikidata, Bullinger id, …), or one a concordance adds (Metagrid, the Bestandsgraph's
    owl:sameAs through QLever). These records are MERGED into one joint person.
  * «wahrscheinlich» / «möglich» — a graded proposal (the Thun register's candidates) or a name match
    (same folded surname and forename, compatible years, a shared place). These stay TWO persons, joined
    by an edge «möglicherweise dieselbe Person», shown with its evidence.
A merge that would give one joint person two different values of the same scheme (two HLS articles, two
GND numbers, two SSRQ ids) is refused: the edge becomes «Konflikt» and both persons stay apart.

  python -m vv.link [--kind persons|places]   -> links/{persons,places}.jsonl, links/{person,place}_edges.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter, defaultdict
from itertools import combinations

from .common import LINKS, NORM, ROOT, SOURCES, fold, name_key, read_jsonl

#: schemes that identify a person or place; one value per joint entity
SCHEMES = ("hls", "gnd", "wikidata", "ssrq", "bullinger", "dodis", "histhub", "viaf", "geonames")
UNIQUE = ("hls", "gnd", "wikidata", "ssrq", "bullinger", "dodis", "geonames")
#: the order a joint id is taken from: the most widely shared authority first
JID_ORDER = ("hls", "gnd", "wikidata", "ssrq", "bullinger", "geonames")
GRADES = ("sicher", "wahrscheinlich", "möglich", "Konflikt")
BLOCK_MAX = 150          # a name block larger than this is too common to compare pairwise (counted, skipped)
PAIRS = ROOT / "config" / "paare_geprueft.tsv"   # pairs read by hand (checked_pairs)
YEAR_SLACK = 30          # years between two attestation spans that still fit one life


class Joint:
    """Union-find over record ids that refuses a union giving one entity two values of a unique scheme."""

    def __init__(self, records: dict):
        self.parent = {r: r for r in records}
        self.ids = {r: {s: {v} for s, v in rec["ids"].items() if s in UNIQUE} for r, rec in records.items()}

    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a, b) -> bool | None:
        """True merged, None already one, False refused (conflict)."""
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return None
        ia, ib = self.ids[ra], self.ids[rb]
        if any(ia.get(s) and ib.get(s) and ia[s] != ib[s] for s in UNIQUE):
            return False
        self.parent[rb] = ra
        for s, v in ib.items():
            ia.setdefault(s, set()).update(v)
        return True


def extra_ids() -> dict:
    """Concordance ids keyed by «scheme:value»: Metagrid and QLever (vv.metagrid, vv.qlever)."""
    out = defaultdict(dict)
    for name in ("metagrid", "qlever"):
        for row in read_jsonl(LINKS / f"{name}.jsonl"):
            for s, v in row["ids"].items():
                if s in SCHEMES and v:
                    out[row["key"]].setdefault(s, (v, name))
    return out


def years_fit(a, b, slack=YEAR_SLACK) -> bool | None:
    if not a or not b:
        return None
    return a[0] - slack <= b[1] and b[0] - slack <= a[1]


def km(a, b) -> float | None:
    if None in (a.get("lat"), a.get("lon"), b.get("lat"), b.get("lon")):
        return None
    p1, p2 = math.radians(a["lat"]), math.radians(b["lat"])
    dl = math.radians(b["lon"] - a["lon"])
    return 6371 * math.acos(min(1, math.sin(p1) * math.sin(p2) + math.cos(p1) * math.cos(p2) * math.cos(dl)))


#: offices of the city and the state of Zurich: whoever holds one is known beyond the parish (folded beginnings of words)
OFFICES = tuple(fold(w) for w in (
    "Bürgermeister", "Statthalter", "Säckelmeister", "Seckelmeister", "Zunftmeister", "Ratsherr", "Rat", "Räte", "Landvogt",
    "Obervogt", "Stadtschreiber", "Landschreiber", "Antistes", "Pfarrer", "Dekan", "Kammerer", "Obmann", "Junker", "Hauptmann"))
NOWHERE = {fold(w) for w in ("ZH", "Zürich", "Kloster", "Breite", "Berg", "Hof", "Eich", "Burg", "Tal", "Rohr", "Oberdorf", "Unterdorf")}


def about(r) -> str:
    return f" {fold(' '.join([*(r.get('roles') or []), r.get('occupation') or '', r.get('note') or '', *(r.get('places') or [])]))} "


def offices(r) -> set[str]:
    words = fold(" ".join([*(r.get("roles") or []), r.get("occupation") or "", r.get("note") or ""])).split()
    return {o for o in OFFICES if any(w == o or (len(o) > 5 and w.startswith(o)) for w in words)}


def forenames(r) -> set[tuple[str, ...]]:
    """«Johann Kaspar», «Hans Caspar» -> (hans, kaspar)."""
    out = set()
    for f in {r["name"], *r["forms"]}:
        last, comma, first = f.partition(",")
        ws = fold(first).split() if comma else fold(last).split()[:-1]
        out.add(tuple("hans" if w in HANS else w for w in ws))
    return out


HANS = {fold(w) for w in ("Hans", "Hanns", "Johann", "Johannes", "Joh", "Hanß")}


def local_pair(a, b) -> tuple[str, str] | None:
    """A person known only by a common name in one parish (Stillstandsprotokolle). The name says nothing by itself: of 41
    pairs graded by name, year and canton, hardly one was more than a namesake (28.12.2026). It takes the parish or home in
    what the other source says, or an office known beyond the parish, held in Zurich."""
    if a["source"] != "still":
        a, b = b, a
    if not years_fit(a.get("years"), b.get("years")):
        return None
    pairs = [(x, y) for x in forenames(a) for y in forenames(b) if x and y]
    full = any(x == y for x, y in pairs)
    if not any(x[:len(y)] == y[:len(x)] for x, y in pairs):      # Hans Jakob is not Hans Kaspar
        return None
    other = about(b)
    home = next((p for p in a["places"] if len(f := fold(p)) > 3 and f not in NOWHERE and f" {f} " in other), None)
    if home:
        return "wahrscheinlich" if full else "möglich", f"name+jahre+ort {home}"
    zurich = f" {fold('ZH')} " in other or f" {fold('Zürich')}" in other
    if zurich and (mine := offices(a)):
        same = mine & offices(b)
        near = max(a["years"][0], b["years"][0]) - min(a["years"][1], b["years"][1]) <= 10
        if same or b["ids"].get("hls"):
            return ("wahrscheinlich" if same and near and full else "möglich"), "name+jahre+Zürich" + ("+amt" if same else "")
    return None


RANKS = tuple(fold(w) for w in ("Schultheiss", "Untervogt", "Ammann", "Bischof", "Komtur", "Abt", "Propst", "Ritter", "Graf"))
CITIES = {fold(w) for w in ("Zürich", "Bern", "Luzern", "Basel", "Schaffhausen", "Freiburg", "Solothurn", "Konstanz", "Uri", "Schwyz",
                            "Unterwalden", "Zug", "Glarus")}
#: a surname borne with this many different forenames in the whole index says little («Hans Meier»)
COMMON = 12


def common_surnames(records) -> set[str]:
    """Folded surnames that many people bear, counted over every source."""
    names = defaultdict(set)
    for r in records:
        for s, f in {name_key(x) for x in r["forms"]}:
            if s and f:
                names[s].add(f)
    return {s for s, f in names.items() if len(f) >= COMMON}


def charter_pair(a, b, common=frozenset()) -> tuple[str, str] | None:
    """A person of a cartulary (Diplomatarium Wettingense). Nothing without a year on both sides: the volume's register and
    its rent lists carry none, and their names met people of 1650. A canton code is no shared place. For a surname that many bear
    it takes the town or an office in what the other source says; without them the years have to be close, and it stays «möglich»."""
    if a["source"] != "wett":
        a, b = b, a
    if not years_fit(a.get("years"), b.get("years")):
        return None
    gap = max(a["years"][0], b["years"][0]) - min(a["years"][1], b["years"][1])
    full = bool({tuple(sorted(fold(f).split())) for f in a["forms"]} & {tuple(sorted(fold(f).split())) for f in b["forms"]})
    other = about(b)
    here = {fold(p) for p in a["places"] if len(p) > 2}
    elsewhere = here and not here & CITIES & set(other.split()) and CITIES & set(other.split())     # Ammann of Schwyz, councillor of Zurich
    home = next((p for p in a["places"] if len(f := fold(p)) > 3 and f" {f} " in other), None)
    mine = f" {fold(a.get('occupation') or '')} "
    office = (offices(a) & offices(b)) or {w for w in RANKS if f" {w} " in mine and f" {w} " in other}
    if full and gap <= 15 and (home or office and not elsewhere):
        return "wahrscheinlich", "name+jahre" + (f"+ort {home}" if home else "") + ("+amt" if office else "")
    if {name_key(f)[0] for f in a["forms"]} & common:
        return ("möglich", "name+jahre") if gap <= 10 else None
    return ("wahrscheinlich" if full and gap <= 10 and not elsewhere else "möglich"), "name+jahre"


#: places that say nothing in the minutes of Bern
ANYWHERE = NOWHERE | {fold(w) for w in ("Bern", "Stadt", "Matte", "Schweiz", "Wald")}


def court_pair(a, b, common=frozenset()) -> tuple[str, str] | None:
    """A person of the minutes of the Oberchorgericht of Bern (Chorgerichtsmanuale), one name in one volume or two. Measured on
    1.1.2027 by moving the years of the minutes by 70: with name and years alone about half of the pairs remain, so those are
    namesakes. Name and home: one in eight remains, name and office: one in six. A rare surname tells something only
    against the Turmbücher (one in seven remains), which are from the same town and years; against the other sources nothing."""
    if a["source"] != "chor":
        a, b = b, a
    if not a.get("years") or not b.get("years"):
        return None
    gap = max(a["years"][0], b["years"][0]) - min(a["years"][1], b["years"][1])
    pairs = [(x, y) for x in forenames(a) for y in forenames(b) if x and y]
    full = any(x == y for x, y in pairs)
    if gap > YEAR_SLACK or not any(x[:len(y)] == y[:len(x)] for x, y in pairs):
        return None
    other = about(b)
    home = next((p for p in a["places"] if len(f := fold(p)) > 3 and f not in ANYWHERE and f" {f} " in other), None)
    office = offices(a) & offices(b)
    if home or office and full:
        why = "name+jahre" + (f"+ort {home}" if home else "") + ("+amt" if office else "")
        return ("wahrscheinlich" if full and gap <= 10 else "möglich"), why
    rare = not {name_key(f)[0] for f in a["forms"]} & common
    return ("möglich", "name+jahre, seltener Nachname") if rare and full and gap <= 10 and b["source"] == "turm" else None


def person_pair(a, b, common=frozenset()) -> tuple[str, str] | None:
    """Grade a name match between two persons of different sources, or None."""
    if "chor" in (a["source"], b["source"]):
        return court_pair(a, b, common)
    if "still" in (a["source"], b["source"]):
        return local_pair(a, b)
    if "wett" in (a["source"], b["source"]):
        return charter_pair(a, b, common)
    fit = years_fit(a.get("years"), b.get("years"))
    if fit is False:
        return None
    full_a = {fold(f) for f in a["forms"]}
    full_b = {fold(f) for f in b["forms"]}
    same_full = bool(full_a & full_b)
    shared_place = bool({fold(p) for p in a.get("places") or []} & {fold(p) for p in b.get("places") or []})
    if same_full and fit and (shared_place or (a.get("years") and b.get("years")
                                               and abs(a["years"][0] - b["years"][0]) <= 10)):
        return "wahrscheinlich", "name+jahre" + ("+ort" if shared_place else "")
    return "möglich", "name" + ("+jahre" if fit else "")


def place_pair(a, b) -> tuple[str, str] | None:
    d = km(a, b)
    if d is not None and d > 15:
        return None
    if d is not None and d <= 3:
        return "wahrscheinlich", f"name+{d:.1f} km"
    return "möglich", "name" + (f"+{d:.0f} km" if d is not None else "")


def blocked(records: dict, path=ROOT / "config" / "id_sperren.tsv") -> dict:
    """Ids that a source or a concordance gives to the wrong person, found by reading: record id -> schemes to
    ignore. The name has to agree: record numbers of a regenerated register can move on to somebody else."""
    out = {}
    with path.open() as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            if (r := records.get(row["record"])) is None:
                continue
            if r["name"] != row["name"]:
                print(f"id_sperren.tsv: {row['record']} heisst jetzt «{r['name']}», "
                      f"nicht «{row['name']}»: Zeile prüfen")
                continue
            out[row["record"]] = set(row["schemes"].split())
    return out


def checked_pairs(records: dict, path=None) -> dict:
    """Pairs read by hand: frozenset of two record ids -> (verdict, reason). «gleich» merges them, «verschieden»
    drops their edge, «zurückgestellt» keeps the edge and says it was read. Both names have to agree, as in
    id_sperren.tsv: record numbers of a regenerated register can move on to somebody else."""
    out, path = {}, path or PAIRS
    if not path.exists():
        return out
    with path.open() as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            ra, rb = records.get(row["record_a"]), records.get(row["record_b"])
            if ra is None or rb is None:
                continue
            if ra["name"] != row["name_a"] or rb["name"] != row["name_b"]:
                print(f"paare_geprueft.tsv: {row['record_a']} / {row['record_b']} heissen jetzt «{ra['name']}» / "
                      f"«{rb['name']}»: Zeile prüfen")
                continue
            out[frozenset((row["record_a"], row["record_b"]))] = (row["urteil"], row["grund"])
    return out


def joint_ids(groups, records: dict) -> dict[tuple, str]:
    """One distinct joint id per group. A group takes its id from the first scheme of JID_ORDER it has, else
    from its first record. Two groups can hold the same value when a merge was refused (one HLS article, two
    GND numbers): the group with the most sources and records keeps it, the others take their next own id
    that no group has as its first choice, else their first record."""
    cands = {}
    for members in groups:
        members = tuple(members)        # record order: the fallback id stays what it was
        ids = {}
        for m in members:
            for s, v in records[m]["ids"].items():
                ids.setdefault(s, v)
        cands[members] = [f"{s}-{ids[s]}" for s in JID_ORDER if s in ids] + [members[0].replace(":", "-")]
    first = Counter(c[0] for c in cands.values())
    taken, out = set(), {}

    def rank(members):
        return (-len({records[m]["source"] for m in members}), -len(members), sorted(members))
    for members in sorted(cands, key=rank):
        c = cands[members]
        jid = c[0] if c[0] not in taken else next(
            (x for x in c[1:] if x not in taken and x not in first), c[-1])
        taken.add(jid)
        out[members] = jid
    return out


def build(kind: str = "persons") -> dict:
    records = {}
    for s in SOURCES:
        for r in read_jsonl(NORM / s / f"{kind}.jsonl"):
            records[r["id"]] = r
    extra, stop = extra_ids(), blocked(records)
    checked = checked_pairs(records) if kind == "persons" else {}
    for r in records.values():  # concordance ids: added to the record, with where they came from
        r["via"] = {}
        no = stop.get(r["id"], set())
        r["ids"] = {s: v for s, v in r["ids"].items() if s not in no}
        for s, v in list(r["ids"].items()):
            for s2, (v2, by) in extra.get(f"{s}:{v}", {}).items():
                if s2 not in r["ids"] and s2 not in no:
                    r["ids"][s2], r["via"][s2] = v2, by
    joint = Joint(records)
    edges, st = [], Counter()

    # 1. sicher: shared ids. The records' own ids before the concordances', so a concordance cannot pull
    #    apart what a source asserts.
    own, conc = defaultdict(list), defaultdict(list)
    for rid, r in records.items():
        for s_, v in r["ids"].items():
            if s_ in SCHEMES:
                (conc if s_ in r["via"] else own)[(s_, v)].append(rid)

    def merge(rids, tag, key):
        for other in rids[1:]:
            res = joint.union(rids[0], other)
            if res is False:
                edges.append((rids[0], other, "Konflikt", f"{key[0]}:{key[1]}"))
                st["Konflikt"] += 1
            elif res:
                st[tag] += 1
    for key, rids in own.items():
        merge(rids, "sicher", key)
    for key, rids in conc.items():
        merge(own.get(key, [])[:1] + rids, "sicher (Konkordanz)", key)
    for pair, (verdict, _why) in sorted(checked.items(), key=lambda p: sorted(p[0])):  # read by hand
        if verdict == "gleich":
            merge(sorted(pair), "sicher (von Hand)", ("hand", "paare_geprueft"))

    def add_edge(a, b, grade, why):
        verdict = checked.get(frozenset((a, b)), ("",))[0]
        if verdict == "verschieden":
            st["verschieden (von Hand)"] += 1
            return
        edges.append((a, b, grade, why + ("; zurückgestellt (von Hand)" if verdict == "zurückgestellt" else "")))

    # 2. proposals of a source (Thun): to whatever holds the proposed id, as an edge only
    holder = {k: rids[0] for k, rids in [*conc.items(), *own.items()]}
    for rid, r in records.items():
        for c in r.get("cands") or []:
            if c.get("record"):     # a proposal that names the record itself; the name has to agree, as in checked_pairs
                other = c["record"]
                if other not in records or records[other]["name"] != c["record_name"]:
                    print(f"Vorschlag von {rid}: {other} «{c['record_name']}» gibt es so nicht mehr")
                elif joint.find(other) != joint.find(rid):
                    add_edge(rid, other, c["grade"] if c["grade"] in GRADES else "möglich",
                             f"{r['source']}-kandidat:{c.get('rule') or ''}:{other}")
                    st["kandidat " + c["grade"]] += 1
                continue
            for s, v in c["ids"].items():
                other = holder.get((s, v))
                if other and joint.find(other) != joint.find(rid):
                    add_edge(rid, other, c["grade"] if c["grade"] in GRADES else "möglich",
                             f"{r['source']}-kandidat:{c.get('rule') or ''}:{s}:{v}")
                    st["kandidat " + c["grade"]] += 1
                    break

    # 3. name matches across sources: blocked by folded surname (persons) or name (places)
    blocks = defaultdict(list)
    for rid, r in records.items():
        keys = {name_key(f) for f in r["forms"]} if kind == "persons" else {(fold(f), "") for f in r["forms"]}
        for k in keys:
            if k[0] and (kind == "places" or k[1]):
                blocks[k].append(rid)
    # The minutes of Bern name 46 000 people by name alone: they do not decide which names count as common
    common = common_surnames(r for r in records.values() if r["source"] != "chor") if kind == "persons" else frozenset()
    seen = set()
    for rids in blocks.values():
        rids = sorted(set(rids))
        if sum(records[r]["source"] != "chor" for r in rids) > BLOCK_MAX:
            st["Block zu gross (übersprungen)"] += 1
            continue
        for a, b in combinations(rids, 2):
            ra, rb = records[a], records[b]
            if ra["source"] == rb["source"] or joint.find(a) == joint.find(b) or (a, b) in seen:
                continue
            seen.add((a, b))
            g = person_pair(ra, rb, common) if kind == "persons" else place_pair(ra, rb)
            if g:
                add_edge(a, b, g[0], g[1])
                st[g[0]] += 1

    # joint entities
    groups = defaultdict(list)
    for rid in records:
        groups[joint.find(rid)].append(rid)
    out, jid_of = [], {}
    for members, jid in joint_ids(groups.values(), records).items():
        recs = [records[m] for m in members]
        ids = {}
        for r in recs:
            for s, v in r["ids"].items():
                ids.setdefault(s, v)
        for m in members:
            jid_of[m] = jid
        best = max(recs, key=lambda r: ("hls" in r["ids"], r["docs"], -len(r["name"])))
        ys = [y for r in recs if r.get("years") for y in r["years"]]
        out.append({"jid": jid, "label": best["name"], "members": sorted(members),
                    "sources": sorted({r["source"] for r in recs}), "ids": ids,
                    "years": [min(ys), max(ys)] if ys else None,
                    **({"lat": next((r["lat"] for r in recs if r.get("lat") is not None), None),
                        "lon": next((r["lon"] for r in recs if r.get("lon") is not None), None)}
                       if kind == "places" else {})})
    uniq = {}
    for a, b, g, why in edges:
        ja, jb = jid_of[a], jid_of[b]
        if ja == jb:
            continue
        key = tuple(sorted((ja, jb)))
        if key not in uniq or GRADES.index(g) < GRADES.index(uniq[key][2]):
            uniq[key] = (a, b, g, why)
    LINKS.mkdir(exist_ok=True)
    with (LINKS / f"{kind}.jsonl").open("w") as fh:
        for e in sorted(out, key=lambda e: e["jid"]):
            fh.write(json.dumps(e, ensure_ascii=False, sort_keys=True) + "\n")
    with (LINKS / f"{kind[:-1]}_edges.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["a", "b", "record_a", "record_b", "grade", "evidence"])
        for (ja, jb), (a, b, g, why) in sorted(uniq.items()):
            w.writerow([ja, jb, a, b, g, why])
    multi = sum(len(e["sources"]) > 1 for e in out)
    summary = {"records": len(records), "joint": len(out), "joint_several_sources": multi,
               "edges": dict(Counter(v[2] for v in uniq.values())), "steps": dict(st)}
    (LINKS / f"{kind}_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1))
    return summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", choices=["persons", "places"], nargs="*", default=["persons", "places"])
    a = ap.parse_args()
    for k in a.kind:
        print(k, json.dumps(build(k), ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
