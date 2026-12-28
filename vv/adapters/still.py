"""Zürcher Stillstandsprotokolle des 17. Jahrhunderts (thodel/stillstandsprotokolle, texts of the Staatsarchiv des Kantons Zürich).

The registers there are generated: names found by Claude Opus 5.6 and by our own tagger, unchecked. A person entry stands for one name
in one parish (mentions no more than 25 years apart) and can still be several people. No ids; the linker finds pairs by name and turns
them into edges, never into a merge. Places carry coordinates found by name (swisstopo).
"""
from __future__ import annotations

import json

from ..common import RAW, document, person, place
from ..gittree import one

SITE = "https://thodel.github.io/stillstandsprotokolle/"
OUT = RAW / "still" / "data"


def load():
    P, L, G, wed = (json.loads((OUT / f).read_text()) for f in ("personen.json", "orte.json", "orte_geo.json", "ehen.json"))
    persons = [person("still", i, x["name"], years=x["years"], roles=x["roles"][:3], places=sorted({"ZH", x["parish"], *x["homes"][:3]}),
                      docs=len(x["docs"]), url=f"{SITE}r/personen.html#{i}", note=_note(x),
                      extra={"docs": x["docs"], **({"marriages": [_wedding(x, m) for m in wed[i]]} if i in wed else {})}) for i, x in P.items()]
    places = [place("still", f"ort-{i}", x["name"], forms=x["forms"], years=x["years"], docs=len(x["docs"]), lat=G.get(i, {}).get("lat"),
                    lon=G.get(i, {}).get("lon"), coord_grade=G.get(i, {}).get("rule"), url=f"{SITE}r/orte.html#{i}",
                    extra={"docs": x["docs"]}) for i, x in L.items()]
    return persons, places


def _wedding(x: dict, m: list) -> list:
    """[date, the other one, church, url, grade]: found in the Zürcher Ehedaten by both names (stillstand/ehen.py there)."""
    grade, date, man, wife, parish, url = m
    return [date, wife if x["sex"] == "m" else man, parish, url, grade]


def _note(x: dict) -> str:
    wed = f"; verheiratet mit {', '.join(' '.join(reversed(s.split(', '))) for s in x['spouses'][:3])}" if x["spouses"] else ""
    return f"Kirchgemeinde {x['parish']}{wed}"


def documents():
    for line in one("still", "data/docs.jsonl").decode().splitlines():
        d = json.loads(line)
        organ = "Stillstand" if d["organ"] == "Stillstand" else d["organ"]
        what = f"Protokoll {organ}" if d["kind"] == "Jahresprotokoll" else f"{d['kind']} ({organ})"
        text = "\n".join(p["t"] for p in d["paras"] if p["t"]).replace("<", "").replace(">", "").strip()
        yield document("still", d["id"], f"{what} {d['parish']} {d['year']}", year=d["year"], year_to=d["year_to"], place=d["parish"], lang="de",
                       kind="Akte", text_kind="wortlaut" if text else None, url=f"{SITE}p/{d['id']}.html", extra={"shelfmark": d["shelfmark"]}), text
