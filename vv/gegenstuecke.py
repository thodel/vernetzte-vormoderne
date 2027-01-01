"""Counterparts of every piece, one file per edition (issue #8): links/gegenstuecke/<source>.csv.

An edition reads its own file when it builds its pages and shows a box «Derselbe Text in …» on the page of the piece.
Each pair stands in the files of both its documents. Listed are

  - pairs with shared wording (links/document_edges.csv), with their kind by vv.arten; formulas are left out
  - pairs that vv.samedoc grades the same document, «sicher» or «wahrscheinlich», also without shared wording

Columns:
  stueck, stueck_url          the piece of this edition (id without the source, as in its own files) and its page
  quelle, gegenstueck, titel, datum, url   the counterpart: source, id, title, date (or year), page
  art                         what the shared wording is (vv.arten.ARTEN), empty without shared wording
  anteil                      share of the shorter text in %, empty without shared wording
  dasselbe                    the grade of vv.samedoc, empty if not listed there
  belege                      the evidence of vv.samedoc (herausgeber, wortlaut, signatur, signatur-teil, tag, inhalt)
  herausgeber                 1 = the editors refer to the counterpart themselves; else found by machine

Only ids, titles, dates, figures and links: no text. Titles and dates are those of documents.jsonl.

  python -m vv.gegenstuecke   (after vv.textlinks and vv.samedoc)"""
from __future__ import annotations

import csv
import shutil

from vv.arten import ARTEN, FORMULA, art
from vv.common import LINKS
from vv.docmap import judged
from vv.neighbours import documents, explicit

OUT = LINKS / "gegenstuecke"
SAME = LINKS / "same_documents.csv"
KEEP = ("sicher", "wahrscheinlich")
FIELDS = ["stueck", "stueck_url", "quelle", "gegenstueck", "titel", "datum", "url", "art", "anteil", "dasselbe",
          "belege", "herausgeber"]


def pairs(docs: dict[str, dict]) -> dict[tuple[str, str], dict]:
    """(a, b) sorted -> what is known of the pair."""
    said = explicit(set(docs))
    out = {}
    for r in csv.DictReader((LINKS / "document_edges.csv").open()):
        a, b = sorted((r["a"], r["b"]))
        k = art(r, docs[r["a"]], docs[r["b"]])
        if k != FORMULA:
            out[a, b] = {"art": ARTEN[k], "anteil": round(float(r["share"]) * 100)}
    for r in csv.DictReader(SAME.open()):
        a, b = sorted((r["a"], r["b"]))
        if r["stufe"] in KEEP:
            out.setdefault((a, b), {}).update(dasselbe=r["stufe"], belege=r["belege"])
    for p, r in judged().items():
        if r["urteil"] == "fall" and p[0] in docs and p[1] in docs:
            x = out.setdefault(tuple(sorted(p)), {})
            x["belege"] = f"{x.get('belege', '')} fall".strip()        # no grade: a case is not a document
    for p, x in out.items():
        x["herausgeber"] = int(p in said)
    return out


def rows(docs: dict[str, dict]) -> dict[str, list[dict]]:
    by = {}
    for (a, b), x in pairs(docs).items():
        for here, there in ((a, b), (b, a)):
            d, o = docs[here], docs[there]
            by.setdefault(d["source"], []).append({
                "stueck": d["local_id"], "stueck_url": d["url"], "quelle": o["source"], "gegenstueck": o["local_id"],
                "titel": o["title"] or "", "datum": o["date"] or o["year"] or "", "url": o["url"],
                "art": x.get("art", ""), "anteil": x.get("anteil", ""), "dasselbe": x.get("dasselbe", ""),
                "belege": x.get("belege", ""), "herausgeber": x["herausgeber"]})
    for got in by.values():
        got.sort(key=lambda r: (r["stueck"], r["quelle"], r["gegenstueck"]))
    return by


def main() -> None:
    docs = {d["id"]: d for d in documents()}
    by = rows(docs)
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    for source, got in sorted(by.items()):
        with (OUT / f"{source}.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, FIELDS)
            w.writeheader()
            w.writerows(got)
        print(f"{source}: {len(got)} counterparts of {len({r['stueck'] for r in got})} pieces")


if __name__ == "__main__":
    main()
