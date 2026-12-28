"""The Zürcher Ehedaten to look up: every entry, by the surname of the husband and of the wife.

  python -m vv.ehen   -> site/data/ehen/idx.json, site/data/ehen/<prefix>.json

A file holds the entries whose folded surname begins with its prefix; a prefix with more than MAX rows is split by the next
letter. Row: [surname, forename, origin, m|f, surname, forename, origin of the other, date, year, number of the parish, id]."""
from __future__ import annotations

import shutil
from collections import defaultdict
from functools import lru_cache

from .adapters.ehe import rows
from .common import SITE, fold
from .site import dump

MAX, LONGEST = 6000, 8
OUT = SITE / "data" / "ehen"


def shards(items: list[tuple[str, list]], prefix: str = "") -> dict[str, list]:
    if prefix and (len(items) <= MAX or len(prefix) == LONGEST):
        return {prefix: [r for _, r in items]}
    by, out = defaultdict(list), {}
    for key, r in items:
        by[(key + "_")[:len(prefix) + 1] if key != prefix else prefix + "_"].append((key, r))
    for p, sub in by.items():
        out |= {p: [r for _, r in sub]} if p.endswith("_") else shards(sub, p)
    return out


def build() -> dict:
    key = lru_cache(None)(lambda s: fold(s).replace(" ", "") or "_")
    table = rows()
    parishes = sorted({r["Kirchgemeinde"] for r in table})
    no = {p: i for i, p in enumerate(parishes)}
    items = []
    for r in table:
        man, wife = ([r[f"{f}_{who}"] for f in ("Nachname", "Vorname", "Herkunft")] for who in ("Mann", "Frau"))
        tail = [r["Datum"], int(r["Datum_Von"][:4]), no[r["Kirchgemeinde"]], int(r["ID"])]
        items += [(key(man[0]), [*man, "m", *wife, *tail]), (key(wife[0]), [*wife, "f", *man, *tail])]
    if OUT.exists():
        shutil.rmtree(OUT)
    parts = shards(items)
    for p, rs in parts.items():
        dump(OUT / f"{p}.json", sorted(rs, key=lambda r: (r[8], r[7], r[10])))
    dump(OUT / "idx.json", {"n": len(table), "years": [min(r[1][8] for r in items), max(r[1][8] for r in items)], "parishes": parishes, "files": sorted(parts)})
    return {"marriages": len(table), "files": len(parts), "largest": max(map(len, parts.values()))}


if __name__ == "__main__":
    print(f"ehen: {build()}")
