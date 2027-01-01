"""The same case before two courts: the Chorgerichtsmanuale and the Turmbücher of Bern.

The Chorgericht hears a couple, hands a person over to the council, and the Turmbuch has the interrogation in prison;
or the other way round, a divorce follows a sentence. Two records of one case, never the same document, so they are
kept apart from vv.samedoc. The names are misread in both, the wording differs, and four in ten entries of the Turmbücher have no day:
no rule is good enough on its own. So this module only proposes, and every proposal is read.

  links/same_cases.csv      a (chor), b (turm), urteil, tage, cos
      fall      the same case: the same people in the same matter, also what led to it or followed from it
      person    the same person, another matter
      unsicher  not to be decided from the two entries
      nein      read and rejected (kept so that nobody reads it again)

Read by Claude Opus 5.6 from date, title and regest, in doubt from the wording; not checked by a person.

  python -m vv.cases          # proposals not read yet -> data/cache/faelle.txt; needs the `inhalt` vectors

A proposal: no more than a year apart (200 days where both have a day), and the names in common weighed by their
rarity together with the cosine of the `inhalt` vectors. Measured with the years moved by 4 and 8: docs/dasselbe.md."""
from __future__ import annotations

import json
import math
import re
from collections import Counter, defaultdict
from datetime import date
from difflib import SequenceMatcher
from functools import lru_cache

from vv.adapters.chor import split
from vv.common import CACHE, RAW
from vv.docmap import JUDGED as OUT
from vv.docmap import judged as read
from vv.neighbours import documents, whole

TODO = CACHE / "faelle.txt"
FIELDS = ["a", "b", "urteil", "tage", "cos"]
VERDICTS = ("fall", "person", "unsicher", "nein")
WINDOW = 200        # days
GIVEN = {"niclaus": "niklaus", "nicolaus": "niklaus", "claus": "niklaus", "klaus": "niklaus", "uli": "ulrich", "ulli": "ulrich",
         "vli": "ulrich", "elsbet": "elisabet", "elsi": "elisabet", "els": "elisabet", "barbli": "barbara", "barbel": "barbara",
         "babi": "barbara", "anni": "ana", "anna": "ana", "margret": "margaret", "margreta": "margaret", "madlen": "magdalena",
         "madleni": "magdalena", "madle": "magdalena", "madlena": "magdalena", "catrin": "katarina", "catri": "katarina", "catrina": "katarina", "cathrin": "katarina",
         "cathrina": "katarina", "catharina": "katarina", "katharina": "katarina", "catryn": "katarina",
         "peter": "peter", "petter": "peter", "jagi": "jakob", "jacob": "jakob", "cristen": "kristian", "cristan": "kristian"}


def even(w: str) -> str:
    """What a scribe or a reader varied without meaning anything."""
    for a, b in (("y", "i"), ("j", "i"), ("tz", "z"), ("ck", "k"), ("c", "k"), ("th", "t"), ("dt", "t"), ("ph", "f"), ("v", "f"), ("w", "u")):
        w = w.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", w)


CALLED = {even(k): even(v) for k, v in GIVEN.items()}


def key(name: str) -> tuple[str, str] | None:
    """(forename, surname without its ending: Müllerin, Müllers → müler)"""
    if not (k := split(name)):
        return None
    first, last = even(k[0][0]), even(k[1])
    for end in ("inen", "ine", "in", "i", "en", "n", "s", "e"):
        if last.endswith(end) and len(last) - len(end) >= 3:
            last = last[:-len(end)]
            break
    return CALLED.get(first, first), last


@lru_cache(None)
def alike(a: str, b: str) -> float:
    return 1. if a == b else SequenceMatcher(None, a, b).ratio() if abs(len(a) - len(b)) < 4 else 0.


def names() -> dict[str, dict]:
    """document -> {key: name as written}"""
    out = defaultdict(dict)
    for source in ("chor", "turm"):
        for e in map(json.loads, (RAW / source / "entries" / "entries.jsonl").open()):
            for p in e.get("personen") or []:
                if k := key(p["name"]):
                    out[f"{source}:{e['id']}"][k] = p["name"]
        marked = RAW / source / "entries" / "namen.jsonl"
        for e in map(json.loads, marked.open()) if marked.exists() else ():
            for n, *_ in e["per"]:
                if k := key(n):
                    out[f"{source}:{e['id']}"].setdefault(k, n)
    for p in json.loads((RAW / "turm" / "register" / "personen_register.json").read_text())["persons"].values():
        for n in (p["name"], *p["forms"][:4]):
            for e in p["entries"] if (k := key(n)) else ():
                out[f"turm:{e}"].setdefault(k, n)
    return out


def day(d: dict) -> int | None:
    try:
        return date.fromisoformat(d["date"]).toordinal()
    except (TypeError, ValueError):         # «31. November 1685»
        return None


def strong(weight: float, cos: float, gap: int | None) -> bool:
    """Fitted to the pairs read on 1.1.2027: 828 proposals with 361 of the 391 cases; years moved: 297 to 477."""
    return weight * (cos - .3) * (1.3 if gap is not None and gap <= 60 else 1) > 1.5


def proposals(shift: int = 0) -> list[dict]:
    """Pairs worth reading; with `shift` the years of the Turmbücher are moved: what chance alone gives."""
    docs = {d["id"]: d for d in documents() if d["source"] in ("chor", "turm") and d["year"]}
    ids, x, _ = whole("inhalt")
    row = {i: n for n, i in enumerate(ids) if i in docs}
    called, days = names(), {i: day(d) for i, d in docs.items()}
    bearers = Counter(s for i in docs for s in {k[1] for k in called.get(i, ())})
    by_year = defaultdict(list)
    for i in row:
        if docs[i]["source"] == "chor":
            by_year[docs[i]["year"]].append(i)
    out = []
    for t in row:
        if docs[t]["source"] != "turm":
            continue
        year, when = docs[t]["year"] + shift, days[t]
        when = None if when is None else when + round(365.25 * shift)
        here = []
        for i in (i for y in (year - 1, year, year + 1) for i in by_year.get(y, ())):
            gap = None if when is None or days[i] is None else abs(days[i] - when)
            if gap <= WINDOW if gap is not None else docs[i]["year"] == year:
                here.append((i, gap))
        if not here:
            continue
        for (i, gap), cos in zip(here, x[[row[i] for i, _ in here]] @ x[row[t]], strict=True):
            weight, loose, shared = 0., 0., []
            for (first, last), a in called.get(i, {}).items():
                best = (0., "")
                for (g, other), b in called.get(t, {}).items():
                    r = alike(last, other)
                    if r < .6 or (r < 1 and min(len(last), len(other)) < 4):
                        continue
                    rare = math.log(len(docs) / math.sqrt(max(bearers[last], 1) * max(bearers[other], 1)))
                    if first == g and r >= .72:
                        best = max(best, (rare * r * r, f"{a} = {b}"))
                    else:               # a badly misread name counts once per pair, not once per name
                        loose = max(loose, rare * r * r * (.8 if alike(first, g) > .6 else .5))
                if best[0]:
                    weight += best[0]
                    shared.append(best[1])
            weight = max(weight, loose)
            if strong(weight, cos, gap):
                out.append({"a": i, "b": t, "tage": gap, "cos": round(float(cos), 3), "weight": round(weight, 1), "names": shared})
    return out


def main() -> None:
    docs, done = {d["id"]: d for d in documents()}, read()
    found = proposals()
    new = [p for p in found if (p["a"], p["b"]) not in done]
    lines = []
    for p in sorted(new, key=lambda p: (docs[p["b"]]["year"], p["b"], -p["weight"])):
        lines.append(f"{p['a']} {p['b']}  {p['tage']} Tage, cos {p['cos']}, Namen {p['weight']}: {'; '.join(p['names'][:4])}")
        for i in (p["b"], p["a"]):
            d = docs[i]
            lines.append(f"    {d['date'] or d['year']} {d['title'] or ''} | {(d['regest'] or '')[:400]}")
    TODO.write_text("\n".join(lines))
    print(len(found), "proposals,", len(new), "not read yet ->", TODO)
    print("read:", dict(Counter(r["urteil"] for r in done.values())))


if __name__ == "__main__":
    main()
