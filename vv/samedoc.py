"""The same document in two sources, also without the same wording (issue #4): one list of all evidence, graded.

A document stands in one edition in full and in another as a regest, a reference or a new reading. Evidence, strongest
first, each pair from two sources:

  sicher          the editors call it the same piece (Druck, Regest, gleicher Text; links/verweise; `herausgeber`), or
                  the same wording (vv.textlinks, `wortlaut`) or the same archive signature (vv.signatures,
                  `signatur`), each dated no more than a year apart; the editors' word also stands where a date is missing
  wahrscheinlich  the same day and content alike: cosine of the `inhalt` vectors at least SAME_DAY_COS; or the same
                  signature where one edition gives several pieces under one number (`signatur-teil`)
  möglich         each the other's nearest by content from another source, cosine at least vv.docmap.SIMILAR, no more
                  than a year apart (on the map «gleiche Sache?»); or the editors' reference where the years lie further
                  apart (`herausgeber-fern`): mostly a register, a renewal or a later copy, not the same document

A pair gets the highest grade it reaches and all its evidence. Documents are never merged. Pairs that vv.cases has read (two courts, one
case or not) are no proposals here: they are not the same document. Signatures say where the
piece lies only in the Quellenwerk, the SSRQ and Königsfelden (vv.signatures).

  python -m vv.signatures     # first: -> data/cache/signatures.json

  python -m vv.samedoc        # -> links/same_documents.csv (ids and figures only)
  python -m vv.samedoc --add smr:                  # keep the list, add the certain pairs of new documents: needs no
                                                   # vectors, so `tag` and `inhalt` wait for the next full run"""
from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from datetime import date

from vv.common import LINKS
from vv.docmap import NEAR_YEARS, judged, matter
from vv.neighbours import documents, explicit, whole
from vv.signatures import OUT as SIGNATURES

SAME_DAY_COS = .75      # same day: 24 of 30 read pairs above it were the same document (docs/dasselbe.md)
FIELDS = ["a", "b", "stufe", "belege", "tage", "cos"]
SHARED = 4              # a signature of more documents than this in one source is a fonds or a codex, not a piece
PART = re.compile(r"\(a\)|^a\)\s")   # several pieces under one number: «(a) … (b) …», «a) … b) …»


def days(a: dict, b: dict) -> int | None:
    try:
        return abs((date.fromisoformat(a["date"]) - date.fromisoformat(b["date"])).days)
    except (TypeError, ValueError):
        return None


def several(d: dict) -> bool:
    return bool(PART.search(" ".join(filter(None, (d.get("title"), d.get("regest"))))))


def years_apart(a: dict, b: dict) -> int | None:
    """Years between the two spans of time, 0 where they touch; None where one has no year."""
    if not a["year"] or not b["year"]:
        return None
    return max(0, a["year"] - (b.get("year_to") or b["year"]), b["year"] - (a.get("year_to") or a["year"]))


def evidence(a: dict, b: dict, *, editors: bool, wortlaut: bool, cos: float | None, mutual: bool,
             signature: bool = False) -> list[str]:
    """What speaks for the same document, as short names: herausgeber(-fern), wortlaut, signatur(-teil), tag,
    inhalt."""
    out = []
    if editors:
        out.append("herausgeber" if (years_apart(a, b) or 0) <= NEAR_YEARS else "herausgeber-fern")
    alike = a["year"] and b["year"] and abs(a["year"] - b["year"]) <= NEAR_YEARS
    if wortlaut and alike:
        out.append("wortlaut")
    if signature and alike:
        out.append("signatur-teil" if several(a) or several(b) else "signatur")
    if days(a, b) == 0 and cos is not None and cos >= SAME_DAY_COS:
        out.append("tag")
    if mutual:
        out.append("inhalt")
    return out


def grade(found: list[str]) -> str | None:
    if {"herausgeber", "wortlaut", "signatur"} & set(found):
        return "sicher"
    if {"tag", "signatur-teil"} & set(found):
        return "wahrscheinlich"
    return "möglich" if found else None


def shared_signature(ids: set[str]) -> set[tuple[str, str]]:
    """Pairs from two sources with a signature in common that stands for a piece, not a fonds."""
    if not SIGNATURES.exists():
        print("no data/cache/signatures.json: run python -m vv.signatures")
        return set()
    holders = defaultdict(set)
    for d, sigs in json.loads(SIGNATURES.read_text()).items():
        if d in ids:
            for s in sigs:
                holders[s].add(d)
    out = set()
    for group in holders.values():
        per = Counter(d.split(":")[0] for d in group)
        if max(per.values()) > SHARED or len(per) < 2:
            continue
        group = sorted(group)
        out |= {(a, b) for i, a in enumerate(group) for b in group[i + 1:] if a.split(":")[0] != b.split(":")[0]}
    return out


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

    signature = shared_signature(set(info))
    same_day = set()
    by_day = defaultdict(list)
    for d in docs:
        if d["date"] and len(d["date"]) == 10:
            by_day[d["date"]].append(d["id"])
    for group in by_day.values():
        for i, a in enumerate(group):
            for b in group[i + 1:]:
                same_day.add(tuple(sorted((a, b))))
    same_day -= set(judged())

    out = []
    for a, b in sorted(editors | wortlaut | mutual | same_day | signature):
        if info[a]["source"] == info[b]["source"]:
            continue
        c = cos(a, b)
        found = evidence(info[a], info[b], editors=(a, b) in editors, wortlaut=(a, b) in wortlaut, cos=c,
                         mutual=(a, b) in mutual, signature=(a, b) in signature)
        if g := grade(found):
            out.append({"a": a, "b": b, "stufe": g, "belege": " ".join(found), "tage": days(info[a], info[b]),
                        "cos": "" if c is None else f"{c:.3f}"})
    return out


def certain(prefix: str) -> list[dict]:
    """The pairs of documents whose id begins with `prefix` that are «sicher» without any vectors."""
    info = {d["id"]: d for d in documents()}
    editors = {p for p, same in explicit(set(info)).items() if same}
    wortlaut = {tuple(sorted((r["a"], r["b"]))) for r in csv.DictReader((LINKS / "document_edges.csv").open())
                if r["grade"] == "wortlaut"}
    signature = shared_signature(set(info))
    out = []
    for p in sorted(editors | wortlaut | signature):
        a, b = p
        if not (a.startswith(prefix) or b.startswith(prefix)) or info[a]["source"] == info[b]["source"]:
            continue
        found = evidence(info[a], info[b], editors=p in editors, wortlaut=p in wortlaut, cos=None, mutual=False,
                         signature=p in signature)
        if grade(found) == "sicher":
            out.append({"a": a, "b": b, "stufe": "sicher", "belege": " ".join(found), "tage": days(info[a], info[b]),
                        "cos": ""})
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(LINKS / "same_documents.csv"))
    ap.add_argument("--add", metavar="PREFIX", help="only add the certain pairs of the documents with this prefix")
    args = ap.parse_args()
    if args.add:
        with (LINKS / "same_documents.csv").open() as fh:
            kept = [r for r in csv.DictReader(fh) if not (r["a"].startswith(args.add) or r["b"].startswith(args.add))]
        rows = sorted(kept + certain(args.add), key=lambda r: (r["a"], r["b"]))
    else:
        rows = pairs()
    with open(args.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "pairs", dict(Counter(r["stufe"] for r in rows)))
    print(dict(Counter(r["belege"] for r in rows).most_common()))


if __name__ == "__main__":
    main()
