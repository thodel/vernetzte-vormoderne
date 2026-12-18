"""StATG-Signaturen gegen den Archivplan auflösen (config/archivplaene/statg.tsv).

Aufruf: python3 tools/siglen/statg.py config/archivplaene/statg.tsv $SIGLEN_WORK/siglen_rows.pkl docs/statg-aufloesung.tsv
"""

# ruff: noqa: E501, SIM115, E741, E701, E702
import collections
import csv
import pickle
import re
import sys

plan = {r["signatur"]: r for r in csv.DictReader(open(sys.argv[1]), delimiter="\t")}
RX = re.compile(r"⟦(\d+)⟧((?:\s?['’]\s?\d+(?:-[A-C])?)*)(?:,\s?([IVXL]+|\d+[ab]?)\b)?")


def norm(head):
    return re.sub(r"\s", "", head).replace("’", "'")


def resolve(head, nr):
    s = norm(head)
    p = s.split("'")
    # Mandate 0'01'2 (A/B/C nach Nummernbereich), 0'01'0/1 mit Stücknummer
    if nr and s in ("0'01'0", "0'01'1"):
        k = f"{s}, {nr}"
        if k in plan:
            return k, "Stück"
    if nr and s == "0'01'2" and re.fullmatch(r"\d+", nr):
        n = int(nr)
        x = "A" if n <= 150 else "B" if n <= 200 else "C"
        k = f"0'01'2-{x}, {n}"
        if k in plan:
            return k, "Stück"
        return f"0'01'2-{x}", "Band"
    if s == "0'7" and nr is not None and f"0'7, {nr}" in plan:
        return f"0'7, {nr}", "Serie"
    for i in range(len(p), 0, -1):
        k = "'".join(p[:i])
        for c in (k, k + "-A"):
            if c in plan:
                lvl = {1: "Abteilung", 2: "Bestand", 3: "Band"}.get(i, "Band")
                if c.startswith("0'0") and i == 2:
                    lvl = "Serie"
                if re.fullmatch(r"0'[1-7]", c):
                    lvl = "Bestand"
                if re.fullmatch(r"0'[1-6]\d", c):
                    lvl = "Serie"
                return c, lvl
    return None, "–"


rows = pickle.load(open(sys.argv[2], "rb"))
out = []
stat = collections.Counter()
per = collections.Counter()
for r in rows:
    if not (r[3] and "StATG" in r[3]):
        continue
    m = RX.search(r[6])
    if not m:
        stat["kein Muster"] += 1
        continue
    head = m.group(1) + (m.group(2) or "")
    nr = m.group(3)
    k, lvl = resolve(head, nr)
    stat[lvl] += 1
    if k:
        per[(norm(head).split("'")[0])] += 1
    t = plan[k] if k else {}
    out.append(
        [
            r[0],
            r[1],
            r[2],
            norm(head) + (f", {nr}" if nr else ""),
            k or "",
            lvl,
            t.get("titel", ""),
            t.get("datierung", ""),
        ]
    )
w = csv.writer(open(sys.argv[3], "w", newline=""), delimiter="\t", lineterminator="\n")
w.writerow(["edition", "band", "stueck", "zitierte_signatur", "aufgeloest_bis", "ebene", "titel", "datierung"])
w.writerows(out)
print(len(out), dict(stat))
abt = collections.Counter()
deep = collections.Counter()
for o in out:
    a = o[3].split("'")[0].split(",")[0]
    abt[a] += 1
    if o[5] in ("Stück", "Band", "Serie"):
        deep[a] += 1
print("nach Abteilung (alle / bis Serie oder tiefer):", [(a, abt[a], deep[a]) for a, _ in abt.most_common(8)])
