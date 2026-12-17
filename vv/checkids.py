"""HLS numbers that cannot belong to a person: the register entry ends before the birth or begins long after the death.

Needs the HLS database (VV_HLS_DB, on tei). Not every hit is an error: the registers count the years of the printed
piece, also when only its commentary names somebody (a historian of the 19th century under a charter of 1387). Each hit
is read: a wrong link goes to config/id_sperren.tsv, a right or an undecided one to config/id_geprueft.tsv. What is in
neither file is printed here.

  python -m vv.checkids
"""
from __future__ import annotations

import csv

from . import hls
from .bio import load_index, year
from .common import ROOT

AFTER = 60      # years after the death from which an entry counts as impossible (commentary and copies run on)


def impossible(years, birth: int | None, death: int | None) -> str | None:
    if not years:
        return None
    if birth and years[1] < birth:
        return f"endet {birth - years[1]} Jahre vor der Geburt"
    if death and years[0] > death + AFTER:
        return f"beginnt {years[0] - death} Jahre nach dem Tod"
    return None


def main():
    recs, joint = load_index()
    with (ROOT / "config" / "id_geprueft.tsv").open() as fh:
        read = {(r["record"], r["hls"]) for r in csv.DictReader(fh, delimiter="\t")}
    n = new = 0
    for j in joint.values():
        art = hls.article(j["ids"].get("hls"))
        if not art or not art["person"]:
            continue
        for m in j["members"]:
            if why := impossible(recs[m].get("years"), year(art["birth"]), year(art["death"])):
                n += 1
                if (m, j["ids"]["hls"]) not in read:
                    new += 1
                    print(f"{m}\t{recs[m]['name']}\t{recs[m]['years']}\tHLS {art['id']} {art['title']} "
                          f"({art['birth']}–{art['death']})\t{why}")
    print(f"{n} Einträge mit unmöglichen Jahren, davon {new} ungelesen")


if __name__ == "__main__":
    main()
