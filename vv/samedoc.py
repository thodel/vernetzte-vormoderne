"""The same document in two sources, also without the same wording (issue #4): one list of all evidence, graded.

A document stands in one edition in full and in another as a regest, a reference or a new reading. Evidence, strongest
first, each pair from two sources:

  sicher          the editors call it the same piece (Druck, Regest, gleicher Text; links/verweise), or the same wording
                  (vv.textlinks, `wortlaut`) and dated no more than a year apart
  wahrscheinlich  the same day and content alike: cosine of the `inhalt` vectors at least SAME_DAY_COS
  möglich         each the other's nearest by content from another source, cosine at least vv.docmap.SIMILAR, no more
                  than a year apart (on the map «gleiche Sache?»)

A pair gets the highest grade it reaches and all its evidence. Documents are never merged. Archive signatures are not
yet in the documents of all sources and give no evidence so far.

  python -m vv.samedoc        # -> links/same_documents.csv (ids and figures only)"""
from __future__ import annotations

import argparse
import csv
from collections import Counter, defaultdict
from datetime import date

from vv.common import LINKS
from vv.docmap import NEAR_YEARS, matter
from vv.neighbours import documents, explicit, whole

SAME_DAY_COS = .75      # same day: 24 of 29 sampled pairs above it were the same document (docs/dasselbe.md)
GRADES = ("sicher", "wahrscheinlich", "möglich")
FIELDS = ["a", "b", "stufe", "belege", "tage", "cos"]


def days(a: dict, b: dict) -> int | None:
    try:
        return abs((date.fromisoformat(a["date"]) - date.fromisoformat(b["date"])).days)
    except (TypeError, ValueError):
        return None


def evidence(a: dict, b: dict, *, editors: bool, wortlaut: bool, cos: float | None, mutual: bool) -> list[str]:
    """What speaks for the same document, as short names: herausgeber, wortlaut, tag, inhalt."""
    out = []
    if editors:
        out.append("herausgeber")
    alike = a["year"] and b["year"] and abs(a["year"] - b["year"]) <= NEAR_YEARS
    if wortlaut and alike:
        out.append("wortlaut")
    if days(a, b) == 0 and cos is not None and cos >= SAME_DAY_COS:
        out.append("tag")
    if mutual:
        out.append("inhalt")
    return out


def grade(found: list[str]) -> str | None:
    if {"herausgeber", "wortlaut"} & set(found):
        return "sicher"
    if "tag" in found:
        return "wahrscheinlich"
    return "möglich" if found else None


def pairs() -> list[dict]:
    docs = documents()
    info = {d["id"]: d for d in docs}
    no = {d["id"]: i for i, d in enumerate(docs)}
    editors = {p for p, same in explicit(set(info)).items() if same}
    wortlaut = {tuple(sorted((r["a"], r["b"]))) for r in csv.DictReader((LINKS / "document_edges.csv").open())
                if r["grade"] == "wortlaut"}
    mutual = {(docs[a]["id"], docs[b]["id"]) for a, b in matter(no, docs)}
    mutual = {tuple(sorted(p)) for p in mutual}
    ids, x, _ = whole("inhalt")
    row = {i: n for n, i in enumerate(ids)}

    def cos(a: str, b: str) -> float | None:
        return float(x[row[a]] @ x[row[b]]) if a in row and b in row else None

    same_day = set()
    by_day = defaultdict(list)
    for d in docs:
        if d["date"] and len(d["date"]) == 10:
            by_day[d["date"]].append(d["id"])
    for group in by_day.values():
        for i, a in enumerate(group):
            for b in group[i + 1:]:
                same_day.add(tuple(sorted((a, b))))

    out = []
    for a, b in sorted(editors | wortlaut | mutual | same_day):
        if info[a]["source"] == info[b]["source"]:
            continue
        c = cos(a, b)
        found = evidence(info[a], info[b], editors=(a, b) in editors, wortlaut=(a, b) in wortlaut, cos=c,
                         mutual=(a, b) in mutual)
        if g := grade(found):
            out.append({"a": a, "b": b, "stufe": g, "belege": " ".join(found), "tage": days(info[a], info[b]),
                        "cos": "" if c is None else f"{c:.3f}"})
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(LINKS / "same_documents.csv"))
    args = ap.parse_args()
    rows = pairs()
    with open(args.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "pairs", dict(Counter(r["stufe"] for r in rows)))
    print(dict(Counter(r["belege"] for r in rows).most_common()))


if __name__ == "__main__":
    main()
