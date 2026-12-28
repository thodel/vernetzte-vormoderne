"""Zürcher Ehedaten (Staatsarchiv des Kantons Zürich, doi:10.5281/zenodo.11191059): marriages in the church books, 1524–1800.

Only husbands and wives to whom the Staatsarchiv gives an HLS or GND number become persons here, one for each number, with all
their marriages. Everybody else stays out of the joint index: the names are too common. Measured on 28.12.2026: 7 % of the
persons of the Bernese Turmbücher, who have hardly anything to do with Zurich, find a «marriage» there by name and time
(docs/ehedaten.md). All 296,207 entries can be looked up on site/ehen.html (vv/ehen.py).
"""
from __future__ import annotations

import csv
from collections import Counter, defaultdict

from ..common import RAW, norm_id, person, sources


def rows() -> list[dict]:
    with (RAW / "ehe" / sources()["ehe"]["file"]).open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def name(r: dict, who: str) -> str:
    return f"{r['Nachname_' + who]}, {r['Vorname_' + who]}"


def group(table: list[dict]) -> list[list[tuple[dict, str]]]:
    """Entries of the same person: the same HLS number, or the same GND number."""
    by, of = defaultdict(list), {}
    for r in table:
        for who in ("Mann", "Frau"):
            keys = [(s, v) for s, f in (("hls", "HLS_Artikel_"), ("gnd", "GND_")) if (v := norm_id(s, r[f + who]))]
            if not keys:
                continue
            home = next((of[k] for k in keys if k in of), keys[0])
            for k in keys:
                of.setdefault(k, home)
            by[home].append((r, who))
    return list(by.values())


def load():
    out = []
    for g in group(rows()):
        ids = {}
        for s, f in (("hls", "HLS_Artikel_"), ("gnd", "GND_")):
            vs = Counter(v for r, who in g if (v := norm_id(s, r[f + who])))
            if len(vs) == 1:                                      # two numbers for one person: neither is certain
                ids[s] = next(iter(vs))
        if not ids:
            continue
        g.sort(key=lambda x: x[0]["Datum_Von"])
        names = Counter(name(r, who) for r, who in g)
        ys = [int(r["Datum_Von"][:4]) for r, _ in g] + [int(r["Datum_Bis"][:4]) for r, _ in g]
        out.append(person("ehe", "-".join(next((s, ids[s]) for s in ("hls", "gnd") if s in ids)), names.most_common(1)[0][0], forms=list(names),
                          years=[min(ys), max(ys)], roles=sorted({"Ehemann" if who == "Mann" else "Ehefrau" for _, who in g}),
                          places=sorted({"ZH", *(r["Herkunft_" + who] for r, who in g if r["Herkunft_" + who])}), ids=ids, url=g[0][0]["Webseite"],
                          extra={"marriages": [[r["Datum"], name(r, "Frau" if who == "Mann" else "Mann"), r["Kirchgemeinde"], r["Webseite"]] for r, who in g]}))
    return sorted(out, key=lambda p: p["id"]), []
