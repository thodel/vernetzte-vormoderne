"""Schuldenbuch Scharnachtal (StABE DQ 336 and DQ 337, 1416–1428): register of the persons and places it names.

Reading, entries and register are made by a language model (Claude Opus 5.6) and unchecked. The register proposes who
a person is elsewhere, graded «sicher» / «wahrscheinlich» / «möglich». As with Thun, only a «sicher» candidate becomes an
id of the record; the others stay proposals (`cands`), which the linker turns into edges, never into a merge.

Persons known only by a forename, an occupation or an office («Hensli», «der Schuhmacher») are passed on with
their name but match nobody: they carry no surname.
"""
from __future__ import annotations

import json

from ..common import RAW, norm_id, person, place

SITE = "https://dhbern.github.io/scharnachtal-schuldenbuch/"
SCHEMES = ("hls", "ssrq", "gnd", "wikidata")


def _split(links: list) -> tuple[dict, list]:
    ids, rest = {}, []
    for c in links or []:
        if c.get("fam"):        # the HLS article on the family is not the person
            continue
        cid = {s: norm_id(s, str(v)) for s, v in (c.get("ids") or {}).items() if s in SCHEMES}
        cid = {k: v for k, v in cid.items() if v}
        if c["grade"] == "sicher" and cid and not ids:
            ids = cid
        elif cid or c.get("rec"):
            # «sicher» without an authority id stays an edge: a model's judgement alone merges nobody
            rest.append({"ids": cid, "grade": "wahrscheinlich" if c["grade"] == "sicher" else c["grade"],
                         "rule": "opus-5.6", "label": c.get("label"),
                         **({"record": c["rec"], "record_name": c["recname"]} if c.get("rec") else {})})
    return ids, rest


def load():
    reg = json.loads((RAW / "scha" / "data" / "register.json").read_text())
    persons, places = [], []
    for p in reg["persons"]:
        if p.get("art") == "gruppe":
            continue
        ids, cands = _split(p.get("links"))
        persons.append(person("scha", p["id"], p.get("sort") or p["name"], forms=[p["name"], *p.get("f", [])],
                              years=p.get("y"), occupation=p.get("taetigkeit"), places=[p["ort"]] if p.get("ort") else [],
                              note=p.get("notiz"), ids=ids, cands=cands, docs=p["n"], url=f"{SITE}#/person/{p['id']}"))
    for o in reg["places"]:
        ids, cands = _split(o.get("links"))
        sure = o.get("sicher") == "sicher"
        places.append(place("scha", o["id"], o["name"], forms=o.get("f"), lat=o.get("lat") if sure else None,
                            lon=o.get("lon") if sure else None, kind=o.get("art"), ids=ids, cands=cands, docs=o["n"],
                            years=o.get("y"), url=f"{SITE}#/ort/{o['id']}"))
    return persons, places
