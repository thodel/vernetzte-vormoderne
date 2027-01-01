"""links/verweise/*.csv -> site/data/verweise/ (the data of site/verweise.html).

netz.json volumes with their place in the drawing, and the counts per pair, kind, level, origin and decade: all
filters of the drawing and the tables run on these von/<vol>.json the references of a volume, with the pieces at both
ends; loaded when a volume or a pair is opened nach/<vol>.json where the references to a volume are: citing volume ->
cited piece -> row numbers in its von/ file. The files of cited works are called werk_<vol>.json (file_name).

python -m vv.refs.site
"""

from __future__ import annotations

import csv
import json
import math
import shutil
from collections import Counter, defaultdict

from ..common import SITE
from ..site import dump
from .collect import OUT
from .pieces import CONFIG, EDITIONS

DATA = SITE / "data" / "verweise"
ARTEN = ["verweis", "druck", "regest", "gleicher Text", "literatur", "artikel", "abschied"]
STUFEN = ["stueck", "seite", "band", "stelle"]
HERKUNFT = ["projekt", "muster"]
CENTRE = {
    "ssrq": (190, 335),
    "ea": (560, 165),
    "qw": (530, 440),
    "qsg": (735, 585),
    "smr": (330, 575),
    "zeitschrift": (925, 195),
    "werk": (930, 455),
}
R_MAX, R_MIN = 17, 3


def rows(name: str) -> list[dict]:
    with (OUT / name).open() as f:
        return list(csv.DictReader(f))


def radius(n: int, top: int) -> float:
    return R_MIN + (R_MAX - R_MIN) * math.sqrt(n / top)


def place(vols: list[dict], degree: Counter) -> dict[str, tuple[float, float]]:
    """Each collection a disc, its most connected volumes in the middle (a sunflower: no chance involved)."""
    top = max(degree.values())
    out = {}
    for coll, (cx, cy) in CENTRE.items():
        area = 0.0
        for i, v in enumerate(
            sorted((v for v in vols if v["sammlung"] == coll), key=lambda v: (-degree[v["id"]], v["id"]))
        ):
            r = radius(degree[v["id"]], top) + 2.5
            d = 0 if i == 0 else 1.5 * math.sqrt(area + r * r / 2)
            area += r * r
            out[v["id"]] = (round(cx + d * math.cos(i * 2.39996), 1), round(cy + d * math.sin(i * 2.39996), 1))
    return out


def file_name(volume: str, collection: str) -> str:
    """Works get a prefix: «justinger» (work) and «JUSTINGER» (edition) would be one and the same file on a Mac."""
    return f"werk_{volume}" if collection == "werk" else volume


def build() -> dict:
    vols = rows("baende.csv")
    coll = {v["id"]: v["sammlung"] for v in vols}
    pieces = {p["id"]: p for p in rows("stuecke.csv")}
    edges = [e for f in sorted(OUT.glob("von_*.csv")) for e in rows(f.name)]
    vol = lambda x: x.split("/")[0]  # noqa: E731

    def year(e: dict) -> int:
        """The time a reference belongs to: that of the citing piece, for an article that of the piece it cites."""
        a, b = pieces.get(e["von"], {}), pieces.get(e["nach"], {})
        y = (a if coll[vol(e["von"])] in EDITIONS else b).get("jahr")
        return int(y) if y else 0

    degree: Counter = Counter()
    agg: Counter = Counter()
    for e in edges:
        a, b = vol(e["von"]), vol(e["nach"])
        e["jahr"] = year(e)
        agg[
            a, b, ARTEN.index(e["art"]), STUFEN.index(e["stufe"]), HERKUNFT.index(e["herkunft"]), e["jahr"] // 10 * 10
        ] += 1
        if a != b:
            degree[a] += 1
            degree[b] += 1
    pos = place(vols, degree)
    order = {v["id"]: i for i, v in enumerate(vols)}
    stand = json.loads((OUT / "stand.json").read_text())

    shutil.rmtree(DATA, ignore_errors=True)
    dump(
        DATA / "netz.json",
        {
            "stand": stand["erzeugt"],
            "anzahl": len(edges),
            "arten": ARTEN,
            "stufen": STUFEN,
            "herkunft": HERKUNFT,
            "rmax": R_MAX,
            "rmin": R_MIN,
            "top": max(degree.values()),
            "seiten": {k: c["site"] for k, c in CONFIG["editionen"].items()},
            "baende": [[v["id"], v["sammlung"], v["kurz"], v["titel"], v["url"], *pos[v["id"]]] for v in vols],
            "zahlen": [[order[a], order[b], *rest, n] for (a, b, *rest), n in sorted(agg.items())],
        },
    )

    def short(x: str) -> list:
        p = pieces[x]
        return [p["nr"], p["titel"], int(p["jahr"] or 0), p["pfad"]]

    out, back = defaultdict(list), defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for e in edges:
        a, b = vol(e["von"]), vol(e["nach"])
        back[b][a][e["nach"].partition("/")[2]].append(len(out[a]))
        out[a].append(e)
    for a, es in out.items():
        used = {x for e in es for x in (e["von"], e["nach"]) if x in pieces}
        dump(
            DATA / "von" / f"{file_name(a, coll[a])}.json",
            {
                "stuecke": {x: short(x) for x in sorted(used)},
                "verweise": [
                    [
                        e["von"],
                        e["nach"],
                        ARTEN.index(e["art"]),
                        STUFEN.index(e["stufe"]),
                        HERKUNFT.index(e["herkunft"]),
                        e["jahr"],
                        e["zitat"],
                        e["seite"],
                        e["anker"],
                        e["von_anker"],
                    ]
                    for e in es
                ],
            },
        )
    for b, m in back.items():
        dump(DATA / "nach" / f"{file_name(b, coll[b])}.json", m)
    return {"verweise": len(edges), "baende": len(vols), "zahlen": len(agg)}


if __name__ == "__main__":
    print(build())
