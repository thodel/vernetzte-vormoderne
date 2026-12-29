"""Diplomatarium Wettingense (Staatsarchiv Aargau, AA/3116; thodel/wettingen): the great cartulary of the abbey of Wettingen, about 1490,
charters of the 13th to 16th centuries.

Reading, names and register are made by a language model (Claude Opus 5.6), compared with our own tagger, and unchecked. Mentions are grouped
only where the volume ties them together (one piece; or the same full name with the same home, office or toponymic byname within 25
years). No ids: the linker finds pairs by name and turns them into edges, never into a merge.

Persons known by a forename and an office only («Albrecht, Abt von Wettingen») are passed on, but match nobody: they carry no surname.
Coordinates come from swisstopo by whole name and canton; places outside Switzerland have none.
"""
from __future__ import annotations

import json

from ..common import RAW, fold, person, place

SITE = "https://thodel.github.io/wettingen/"


def load():
    reg = json.loads((RAW / "wett" / "data" / "register.json").read_text())
    canton = {fold(o["name"]): o["land"] for o in reg["places"] if o.get("lat") and len(o.get("land") or "") == 2}
    persons = []
    for p in reg["persons"]:
        homes = p.get("homes") or []
        full = p.get("full")
        persons.append(person("wett", p["id"], p["norm"] if full else p["name"], forms=[f for f in p["f"] if full and len(f.split()) > 1],
                              years=p.get("y"), roles=p.get("part"), occupation=", ".join((p.get("roles") or [])[:3]) or None,
                              places=sorted({*homes, *(canton[fold(h)] for h in homes if fold(h) in canton)}),
                              note="; ".join((p.get("kin") or [])[:3]) or None, docs=p["pieces"], url=f"{SITE}#/person/{p['id']}"))
    places = [place("wett", o["id"], o["name"], forms=o["f"], lat=o.get("lat"), lon=o.get("lon"), kind=o.get("kind"), coord_grade=o.get("rule"),
                    years=o.get("y"), docs=o["pieces"], url=f"{SITE}#/ort/{o['id']}")
              for o in reg["places"] if o.get("kind") in ("Siedlung", "Region", "Gewässer", "Land", "Bistum")]
    return persons, places
