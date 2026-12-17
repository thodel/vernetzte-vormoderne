"""The nearest documents by content, across all sources (issue #5), and how well known pairs are found.

Vectors come from vv.embed. An edition has its own voice, so its documents lie near each other whatever they are about.
`centred` takes the mean of each source (and language, where it has enough documents) off its vectors. `check` compares
both: centred vectors mix the sources more, but known pairs move apart. So the plain vectors are used.

Set `text`: a document is the mean of its sections.

  python -m vv.neighbours check     # known pairs among the first ten, share of neighbours from the same source
  python -m vv.neighbours           # -> data/cache/embed/near_<set>.npz (the TOP nearest of every document)"""
from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter, defaultdict

import numpy as np

from vv.common import DOC_SOURCES, LINKS, NORM, read_jsonl
from vv.embed import OUT

TOP, OTHERS = 10, 10
GROUP = 200         # a source and language with fewer documents is centred with the whole source
BLOCK = 1024
SAME_DOCUMENT = {"druck", "regest", "gleicher Text"}
STRUCTURE = {"artikel", "abschied"}      # how the EA are built, not a reference


def documents() -> list[dict]:
    return [d for s in DOC_SOURCES for d in read_jsonl(NORM / s / "documents.jsonl")]


def vectors(kind: str) -> tuple[list[str], list[str], np.ndarray]:
    """(ids, basis, vectors); in the set `text` an id stands once for each of its sections."""
    meta = json.loads((OUT / f"{kind}.json").read_text())
    return [m[0] for m in meta], [m[1] for m in meta], np.load(OUT / f"{kind}.npy").astype(np.float32)


def whole(kind: str) -> tuple[list[str], np.ndarray, list[tuple]]:
    """(ids, one vector per document, (source, language)); in the set `text` the mean of the sections."""
    ids, _, x = vectors(kind)
    if kind == "text":
        rows = defaultdict(list)
        for k, i in enumerate(ids):
            rows[i].append(k)
        ids, x = list(rows), np.stack([x[r].mean(0) for r in rows.values()])
    info = {d["id"]: (d["source"], d.get("lang")) for d in documents()}
    return ids, unit(x), [info[i] for i in ids]


def unit(x: np.ndarray) -> np.ndarray:
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-9)


def centred(x: np.ndarray, groups: list[tuple]) -> np.ndarray:
    """Each vector less the mean of its group (source, language); small groups take the mean of their source."""
    size = Counter(groups)
    rows = defaultdict(list)
    for i, g in enumerate(groups):
        rows[g if size[g] >= GROUP else (g[0], None)].append(i)
    out = np.empty_like(x)
    for g, r in rows.items():
        whole = r if size[g] >= GROUP else [i for i, h in enumerate(groups) if h[0] == g[0]]
        out[r] = x[r] - x[whole].mean(0)
    return unit(out)


def family(doc_id: str) -> str:
    """Parts of one piece («186», «186a») are no find for each other."""
    return re.sub(r"(?<=\d)[a-z]$", "", doc_id)


def nearest(x: np.ndarray, rows: np.ndarray, top: int, allowed=None):
    """Blocks of (rows, numbers of their `top` nearest, cosines). `allowed(rows)` -> mask of admitted columns."""
    for i in range(0, len(rows), BLOCK):
        r = rows[i:i + BLOCK]
        s = x[r] @ x.T
        s[np.arange(len(r)), r] = -1
        if allowed is not None:
            s[~allowed(r)] = -1
        k = np.argpartition(-s, top, axis=1)[:, :top]
        v = np.take_along_axis(s, k, 1)
        o = np.argsort(-v, axis=1)
        yield r, np.take_along_axis(k, o, 1), np.take_along_axis(v, o, 1)


def near(kind: str) -> None:
    """The TOP nearest documents of every document, and the OTHERS nearest from other sources."""
    ids, v, groups = whole(kind)
    src = np.array([g[0] for g in groups])
    fam = np.unique([family(i) for i in ids], return_inverse=True)[1]
    rows = np.arange(len(ids))
    out = {}
    for name, top, ok in (("near", TOP, lambda r: fam[r][:, None] != fam[None, :]),
                          ("other", OTHERS, lambda r: src[r][:, None] != src[None, :])):
        k, c = np.empty((len(ids), top), np.int32), np.empty((len(ids), top), np.float32)
        for r, kk, cc in nearest(v, rows, top, ok):
            k[r], c[r] = kk, cc
        out[name], out[f"{name}_cos"] = k, c
    np.savez_compressed(OUT / f"near_{kind}.npz", ids=np.array(ids), **out)
    print(f"{kind}: {len(ids)} documents -> near_{kind}.npz")


# ------------------------------------------------------------------ known pairs

def explicit(ids: set[str]) -> dict[tuple[str, str], bool]:
    """Pairs the editors connect by a reference to the piece itself -> True where they call it the same document."""
    def look(ref: str) -> str | None:
        return next((i for s in DOC_SOURCES if (i := f"{s}:{ref.replace('/', '-', 1)}") in ids), None)
    out = {}
    for p in sorted((LINKS / "verweise").glob("von_*.csv")):
        for r in csv.DictReader(p.open()):
            if r["stufe"] == "stueck" and r["art"] not in STRUCTURE and (a := look(r["von"])) \
                    and (b := look(r["nach"])) and a != b:
                pair = tuple(sorted((a, b)))
                out[pair] = out.get(pair, False) or r["art"] in SAME_DOCUMENT
    return out


def known(ids: set[str]) -> dict[str, list[tuple[str, str]]]:
    """Pairs of documents from two sources that the editors or the same wording connect."""
    out = defaultdict(list)
    for (a, b), same in sorted(explicit(ids).items()):
        if a.split(":")[0] != b.split(":")[0]:
            out["Herausgeber: dasselbe" if same else "Herausgeber: vgl."].append((a, b))
    for r in csv.DictReader((LINKS / "document_edges.csv").open()):
        if r["a"].split(":")[0] != r["b"].split(":")[0] and r["a"] in ids and r["b"] in ids:
            out["gleicher Wortlaut" if r["grade"] == "wortlaut" else "gleiche Stelle"].append((r["a"], r["b"]))
    return out


def places(x: np.ndarray, no: dict[str, int], src: np.ndarray, pairs: list[tuple[str, str]]) -> tuple:
    """Rank of b among the neighbours of a, better of both directions: in all, and among those of b's source."""
    a = np.array([no[p[0]] for p in pairs] + [no[p[1]] for p in pairs])
    b = np.array([no[p[1]] for p in pairs] + [no[p[0]] for p in pairs])
    overall, within = np.empty(len(a), int), np.empty(len(a), int)
    for i in range(0, len(a), BLOCK):
        s = x[a[i:i + BLOCK]] @ x.T
        at = np.arange(len(s))
        s[at, a[i:i + BLOCK]] = -1
        more = s > s[at, b[i:i + BLOCK]][:, None]
        overall[i:i + BLOCK] = more.sum(1) + 1
        within[i:i + BLOCK] = (more & (src[None, :] == src[b[i:i + BLOCK]][:, None])).sum(1) + 1
    n = len(pairs)
    return np.minimum(overall[:n], overall[n:]), np.minimum(within[:n], within[n:])


def by_sections(pairs: list[tuple[str, str]]) -> tuple:
    """As `places`, but two documents are as near as their nearest two sections (set `text`)."""
    ids, _, x = vectors("text")
    x = unit(x)
    no = {i: k for k, i in enumerate(dict.fromkeys(ids))}
    owner = np.array([no[i] for i in ids])
    first = np.flatnonzero(np.r_[True, owner[1:] != owner[:-1]])        # sections of a document stand together
    end = np.r_[first[1:], len(ids)]
    src = np.array([i.split(":")[0] for i in no])
    overall, within = [], []
    for pair in pairs:
        o, w = [], []
        for a, b in (pair, pair[::-1]):
            a, b = no[a], no[b]
            s = np.maximum.reduceat((x[first[a]:end[a]] @ x.T).max(0), first)
            s[a] = -1
            more = s > s[b]
            o.append(more.sum() + 1)
            w.append((more & (src == src[b])).sum() + 1)
        overall.append(min(o))
        within.append(min(w))
    return np.array(overall), np.array(within)


def check_sections(most: int = 600) -> None:
    rng = np.random.default_rng(1)
    print("\n== text, nächste zwei Abschnitte")
    for what, p in known(set(vectors("text")[0])).items():
        p = [p[k] for k in sorted(rng.permutation(len(p))[:most])]
        o, w = by_sections(p)
        print(f"   {what:24} {len(p):5} Paare: unter den ersten 10 {np.mean(o <= 10):.0%}, "
              f"der anderen Quelle {np.mean(w <= 10):.0%}, zuvorderst dort {np.mean(w == 1):.0%}")


def check(kind: str) -> None:
    info = {d["id"]: d for d in documents()}
    ids, x, groups = whole(kind)
    no = {i: k for k, i in enumerate(ids)}
    src = np.array([i.split(":")[0] for i in ids])
    share = Counter(src.tolist())
    by_chance = sum((n / len(ids)) ** 2 for n in share.values())
    rng = np.random.default_rng(1)
    some = np.sort(np.concatenate([rng.choice(np.where(src == s)[0], min(1500, n), replace=False)
                                   for s, n in share.items()]))
    pairs = known(set(ids))
    for name, v in (("roh", unit(x)), ("je Quelle zentriert", centred(x, groups))):
        print(f"\n== {kind}, {name}: {len(ids)} Dokumente (zufällig gleiche Quelle: {by_chance:.0%})")
        same = defaultdict(list)
        for r, k, _ in nearest(v, some, 10):
            for i, row in zip(r, k, strict=True):
                same[src[i]].append((src[row] == src[i]).mean())
        print("   Nachbarn aus derselben Quelle:", {s: f"{np.mean(q):.0%} (Anteil {share[s] / len(ids):.0%})"
                                                   for s, q in same.items()})
        for what, p in pairs.items():
            o, w = places(v, no, src, p)
            print(f"   {what:24} {len(p):5} Paare: unter den ersten 10 {np.mean(o <= 10):.0%}, "
                  f"der anderen Quelle {np.mean(w <= 10):.0%}, zuvorderst dort {np.mean(w == 1):.0%}")
            if what == "Herausgeber: dasselbe":
                two = defaultdict(list)
                for (a, b), ok in zip(p, w <= 10, strict=True):
                    langs = sorted(str(info[z].get("lang")) for z in (a, b))
                    two[f"{a.split(':')[0]}-{b.split(':')[0]}", *langs].append(ok)
                print("       ", {"/".join(map(str, g)): f"{sum(q)}/{len(q)}" for g, q in sorted(two.items())})


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("what", nargs="?", choices=["check", "near"], default="near")
    ap.add_argument("--set", choices=["inhalt", "text"], action="append")
    a = ap.parse_args()
    for kind in a.set or ["inhalt", "text"]:
        (check if a.what == "check" else near)(kind)
        if a.what == "check" and kind == "text":
            check_sections()


if __name__ == "__main__":
    main()
