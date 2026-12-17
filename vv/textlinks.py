"""Passages that stand in more than one document, word for word: links/document_edges.csv.

1. Every text is folded (spelling, see `fold`) and cut into character shingles of K letters, blanks ignored, so a
   misread letter or a different word division costs little. Every SAMPLE-th shingle is kept, the same in every text.
2. A shingle that stands in more than MAX_DF documents is a formula and proposes nothing. Two documents that share at
   least MIN_SEEDS of the others are a candidate.
3. A candidate is aligned with all its shingles: matches that run in step become passages (`passages`). What is
   reported is the passages, in words of the text, so the place can be shown on both sides.

The texts are read from data/raw/texts/ and are not in the repository; the edges hold numbers, no words."""
from __future__ import annotations

import argparse
import csv
import json
import multiprocessing
import re
import time
import unicodedata
from collections import Counter

import numpy as np

from vv.common import DOC_SOURCES, LINKS, NORM, RAW, read_jsonl

K = 15            # letters per shingle (docs/textstellen.md: the test on machine readings)
SAMPLE = 4        # every 4th shingle finds the candidates
MAX_DF = 12       # a shingle in more documents than this is a formula
MIN_SEEDS = 4     # sampled shingles a candidate must share
GAP, DRIFT = 90, 25   # letters without a match, and letters out of step, inside one passage
MIN_PASSAGE = 60  # letters of the shortest passage reported
SAME = 0.5        # wortlaut: the part of the shorter text that is shared,
COMMON = 8        # at least half of it in shingles of no more than this many documents, and
SAME_WORDS = 12   # at least this many words of that kind
SCARCE = 4        # stelle: shingles of no more than this many documents
OWN_WORDS = 30    # make up at least this many words
OWN_SHARE = 0.3   # and this part of the match
FIELDS = ("a", "b", "grade", "share", "words", "own", "longest", "passages", "a_from", "a_to", "b_from", "b_to")

_SUBST = (("ſ", "s"), ("ß", "ss"), ("æ", "e"), ("œ", "e"), ("ae", "e"), ("w", "uu"), ("v", "u"), ("y", "i"), ("j", "i"),
          ("th", "t"), ("dt", "t"), ("ck", "k"), ("cz", "z"), ("tz", "z"))
_BREAK = re.compile(r"[-¬=⸗]\s*\n\s*")
_WORD = re.compile(r"[^\W\d_]+")
_DOUBLE = re.compile(r"(.)\1+")


def fold(word: str) -> str:
    """One spelling for what scribes and editors write differently: ſ/s, u/v/w, i/j/y, th/t, ck/k, tz/z, doubles."""
    w = "".join(c for c in unicodedata.normalize("NFD", word.lower()) if not unicodedata.combining(c))
    for a, b in _SUBST:
        w = w.replace(a, b)
    return "".join(c for c in _DOUBLE.sub(r"\1", w) if "a" <= c <= "z")


def words(text: str) -> list[str]:
    """The words of a text, broken lines joined. Positions in the edges count these, from 0."""
    return _WORD.findall(_BREAK.sub("", unicodedata.normalize("NFC", text)))


def letters(text: str, cache: dict | None = None) -> tuple[bytes, np.ndarray]:
    """The folded letters of a text without blanks, and the number of the word each letter belongs to."""
    cache = {} if cache is None else cache
    out, lens = [], []
    for w in words(text):
        f = cache.get(w)
        if f is None:
            f = cache[w] = fold(w)
        out.append(f)
        lens.append(len(f))
    return "".join(out).encode(), np.repeat(np.arange(len(lens), dtype=np.int32), lens)


def shingles(s: bytes) -> np.ndarray:
    """A 64-bit number for every run of K letters, in order of their place."""
    a = np.frombuffer(s, np.uint8).astype(np.uint64)
    if len(a) < K:
        return np.empty(0, np.uint64)
    h = np.zeros(len(a) - K + 1, np.uint64)
    for j in range(K):
        h = h * np.uint64(1099511628211) + a[j:j + len(h)]
    h ^= h >> np.uint64(31)
    h *= np.uint64(0x9E3779B97F4A7C15)
    return h ^ (h >> np.uint64(29))


def candidates(hashes: list[np.ndarray]) -> tuple[dict, dict]:
    """(i, j) -> number of shared sampled shingles; and n -> the sorted shingles of more than n documents."""
    keep = [np.unique(h[h % np.uint64(SAMPLE) == 0]) for h in hashes]
    h = np.concatenate(keep)
    d = np.repeat(np.arange(len(keep), dtype=np.int32), [len(k) for k in keep])
    order = np.argsort(h, kind="stable")
    h, d = h[order], d[order]
    start = np.flatnonzero(np.r_[True, h[1:] != h[:-1]])
    size = np.diff(np.r_[start, len(h)])
    above = {n: h[start[size > n]] for n in (COMMON, SCARCE)}
    pairs = []
    for n in range(2, MAX_DF + 1):
        at = start[size == n]
        for x in range(n):
            for y in range(x + 1, n):
                pairs.append(d[at + x].astype(np.int64) << 32 | d[at + y])
    key, count = np.unique(np.concatenate(pairs), return_counts=True)
    good = count >= MIN_SEEDS
    return {(int(k >> 32), int(k & 0xFFFFFFFF)): int(c) for k, c in zip(key[good], count[good], strict=True)}, above


def index(h: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The shingles of a text in order, with their first place."""
    u, at = np.unique(h, return_index=True)
    return u, at.astype(np.int32)


def passages(ia: np.ndarray, pa: np.ndarray, hb: np.ndarray) -> list[tuple[int, int, int, int, int]]:
    """Runs of matching shingles as (a from, a to, b from, b to, matched letters), letters from 0, longest
    first. A shingle that repeats inside a text is taken where the text runs in step."""
    if not len(ia) or not len(hb):
        return []
    at = np.minimum(np.searchsorted(ia, hb), len(ia) - 1)
    jb = np.flatnonzero(ia[at] == hb)
    if not len(jb):
        return []
    ja = pa[at[jb]].astype(np.int64)
    diag = ja - jb
    done = []
    for shift in (0, DRIFT):       # two offset band grids, so no passage is cut by the edge of a band
        order = np.lexsort((jb, (diag + shift) // (2 * DRIFT)))
        a, b, band = ja[order], jb[order], ((diag + shift) // (2 * DRIFT))[order]
        cut = np.flatnonzero((np.diff(band) != 0) | (np.diff(b) > GAP) | (np.abs(np.diff(a)) > GAP)) + 1
        for x, y in zip(np.r_[0, cut], np.r_[cut, len(a)], strict=True):
            aa, bb = a[x:y], b[x:y]
            steps = np.diff(np.unique(bb))
            done.append((int(aa.min()), int(aa.max()) + K, int(bb[0]), int(bb[-1]) + K,
                         int(np.minimum(steps, K).sum()) + K))
    done.sort(key=lambda p: -p[4])
    out = []
    for p in done:                 # greedy: a place belongs to the longest passage that covers it
        if p[4] >= MIN_PASSAGE and all(min(p[1], q[1]) - max(p[0], q[0]) < K and min(p[3], q[3]) - max(p[2], q[2]) < K
                                       for q in out):
            out.append(p)
    return out


def _known(h: np.ndarray, sorted_hashes: np.ndarray) -> np.ndarray:
    """np.isin for a short array against a long sorted one."""
    at = np.minimum(np.searchsorted(sorted_hashes, h), len(sorted_hashes) - 1)
    return sorted_hashes[at] == h


def related(a: dict, b: dict) -> bool:
    """Parts of one document (Nr. 186 and 186a), where the same text is a matter of how the edition is cut."""
    if a["source"] != b["source"]:
        return False
    x, y = sorted((a["local_id"], b["local_id"]), key=len)
    stem = re.sub(r"(?<=\d)[a-z]+$", "", x)
    return y.startswith(x) and not y[len(x)].isdigit() or stem == re.sub(r"(?<=\d)[a-z]+$", "", y) if x != y else True


def grade(share: float, n: int, uncommon: float, scarce: float) -> str | None:
    """wortlaut: most of the shorter text; stelle: a passage with enough words of its own; None: a formula.
    n is the number of matched words, uncommon and scarce the parts of them that stand in few documents.
    Set on samples read by hand (docs/textstellen.md)."""
    if share >= SAME and uncommon >= 0.5 and n * uncommon >= SAME_WORDS:
        return "wortlaut"
    return "stelle" if scarce >= OWN_SHARE and n * scarce >= OWN_WORDS else None


def _align(pair: tuple[int, int]) -> dict | None:
    """One candidate as a row, or None. The longer text is the indexed one: looking up the shorter is quicker."""
    docs, lets, hashes, indexed, above = _STATE
    i, j = pair
    swap = len(hashes[i]) < len(hashes[j])
    long, short = (j, i) if swap else (i, j)
    ps = passages(*indexed[long], hashes[short])
    if not ps:
        return None
    if swap:
        ps = [(p[2], p[3], p[0], p[1], p[4]) for p in ps]
    (sa, wa), (sb, wb) = lets[i], lets[j]
    a0, a1, b0, b1, _ = ps[0]
    own = np.concatenate([hashes[i][p[0]:p[1] - K + 1] for p in ps])
    own = own[own % np.uint64(SAMPLE) == 0]
    uncommon, scarce = (1 - float(_known(own, above[n]).mean()) if len(own) and len(above[n]) else 1.0
                        for n in (COMMON, SCARCE))
    matched = sum(p[4] for p in ps)
    share = min(1.0, matched / min(len(sa), len(sb)))
    n = sum(int(wa[p[1] - 1] - wa[p[0]]) + 1 for p in ps)
    return {"a": docs[i]["id"], "b": docs[j]["id"], "grade": grade(share, n, uncommon, scarce),
            "share": round(share, 3), "words": n, "own": round(n * scarce),
            "longest": int(wa[a1 - 1] - wa[a0]) + 1, "passages": len(ps),
            "a_from": int(wa[a0]), "a_to": int(wa[a1 - 1]), "b_from": int(wb[b0]), "b_to": int(wb[b1 - 1])}


_STATE: tuple = ()     # what _align reads; the worker processes inherit it


def edges(docs: list[dict], texts: dict[str, str], jobs: int = 1, log=lambda *a: None) -> list[dict]:
    global _STATE
    t = time.time()
    cache: dict = {}
    docs = [d for d in docs if texts.get(d["id"])]
    lets = [letters(texts[d["id"]], cache) for d in docs]
    hashes = [shingles(s) for s, _ in lets]
    log(f"{len(docs)} texts, {sum(len(h) for h in hashes) / 1e6:.0f} M shingles, {time.time() - t:.0f} s")
    cand, above = candidates(hashes)
    pairs = [p for p in cand if not related(docs[p[0]], docs[p[1]])]
    log(f"{len(pairs)} candidates, {time.time() - t:.0f} s")
    used = {i for p in pairs for i in p}
    _STATE = docs, lets, hashes, [index(h) if i in used else None for i, h in enumerate(hashes)], above
    log(f"indexed, {time.time() - t:.0f} s")
    if jobs > 1:
        with multiprocessing.get_context("fork").Pool(jobs) as pool:
            rows = pool.map(_align, pairs, chunksize=500)
    else:
        rows = map(_align, pairs)
    rows = [r for r in rows if r]
    log(f"{len(rows)} pairs with passages, {time.time() - t:.0f} s")
    return rows


def load(names=DOC_SOURCES) -> tuple[list[dict], dict[str, str]]:
    docs, texts = [], {}
    for s in names:
        docs += read_jsonl(NORM / s / "documents.jsonl")
        with (RAW / "texts" / f"{s}.jsonl").open() as fh:
            texts.update((r["id"], r["text"]) for r in map(json.loads, fh))
    return docs, texts


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(LINKS / "document_edges.csv"))
    ap.add_argument("--all", action="store_true", help="keep the formulas too, for a check")
    ap.add_argument("--jobs", type=int, default=4)
    args = ap.parse_args()
    docs, texts = load()
    found = edges(docs, texts, args.jobs, lambda m: print(m, flush=True))
    rows = sorted((r for r in found if r["grade"] or args.all), key=lambda r: (r["a"], r["b"]))
    with open(args.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    n = Counter("-".join(sorted((r["a"].split(":")[0], r["b"].split(":")[0]))) for r in rows)
    print(len(rows), "pairs", dict(n.most_common()))


if __name__ == "__main__":
    main()
