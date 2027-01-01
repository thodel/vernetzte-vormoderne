"""The map of all documents (issue #7): layout by UMAP, regions by k-means, data files for site/dokumente.html.

  python -m vv.docmap layout    # needs umap-learn and scikit-learn -> data/cache/embed/layout_<set>.npz
  python -m vv.docmap place     # new documents into the existing layout, which keeps its regions and their names
  python -m vv.docmap names     # GPUStack -> config/kartengebiete.json
  python -m vv.docmap site      # -> site/data/dok/

site/data/dok/ (numbers little-endian, documents always in the order of vv.neighbours.documents):
  stand.json    sources, kinds, languages, names of the groups, matrix of the links, figures of the check
  punkte.bin    6 bytes per document: source, kind, language, 0 (uint8 each), year (int16, 0 = none)
  <set>.bin     12 bytes per document: x, y (map), x, y, z (space), group (uint16 each; x = 65535: not on this map)
  linien.bin    16 bytes per link: a, b (uint32), kind (uint8, KINDS), share of the shorter text in % (uint8; for
                «gleicher Tag» the cosine in %, for «gleiche Signatur» 1 = one edition gives several pieces under
                this number; for «derselbe Fall» the days between, 255 = not known or more), 1 = the editors refer to it as well (uint8),
                the same document by vv.samedoc (uint8, 1 + index in GRADES, 0 = not listed),
                what the shared wording is by vv.arten (uint8, 1 + index in ARTEN, 0 = no shared wording), 3 × 0
  n/<letter>.json  persons and places of the joint index that documents name:
                [jid, label, years, "p"/"o", number of documents, sources]
  e/<xx>.json   {jid: [label, "p"/"o", [numbers of the documents], distinct documents]}, xx = the first two hex digits
                of sha1(jid), as on the person pages; distinct: the same document in several editions counts once
                (vv.samedoc «sicher»)
  t/<n>.json    CHUNK documents each: [title, place, date, url without the common beginning, basis, [near …]]"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import re
import shutil
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from vv.arten import ARTEN, art
from vv.common import CACHE, CONFIG, LINKS, SITE, UA, fold, read_jsonl, sources
from vv.embed import OUT, items
from vv.neighbours import centred, documents, explicit, whole

DEST = SITE / "data" / "dok"
NAMES = CONFIG.parent / "kartengebiete.json"
MENTIONS = CACHE / "mentions.json"
SETS = ("inhalt", "text")
CHUNK = 1000
TITLE = 140
PLACE_K = 10        # a document set into an existing layout goes to the mean of so many nearest
BLOCK = 2048
REGIONS = 80        # the flat map is cut into so many regions, each named by its typical words
CORE, PULL = .95, .6
LIFT = 1.9          # a word names a group only if it is this much more frequent there
#: kinds of lines, in the order of the site (docs/aehnlichkeit.md, «Arten der Linien»)
KINDS = ("dasselbe Stück", "gleicher Text", "gleiche Textstelle", "Verweis der Herausgeber", "gleiche Sache?",
         "gleicher Tag", "gleiche Signatur", "derselbe Fall")
SAME_PIECE, SAME_TEXT, PASSAGE, REFERENCE, MATTER, SAME_DAY, SIGNATURE, CASE = range(8)
SAME = LINKS / "same_documents.csv"   # vv.samedoc: the same document in two sources, by grade
JUDGED = LINKS / "same_cases.csv"    # vv.cases: pairs of two courts, read: the same case or not
GRADES = ("sicher", "wahrscheinlich", "möglich")
SIMILAR = .75       # gleiche Sache?: each the other's nearest from another source, cosine at least this,
NEAR_YEARS = 1      # and dated no more than this many years apart
NEAR_SAME, NEAR_OTHER = 5, 5


# ------------------------------------------------------------------ layout

def layout(kind: str, centre: bool = False) -> None:
    import umap
    from sklearn.cluster import KMeans
    from sklearn.decomposition import PCA
    ids, x, groups = whole(kind)
    y = PCA(50, random_state=1).fit_transform(centred(x, groups) if centre else x)
    flat, space = (umap.UMAP(n_components=n, n_neighbors=30, min_dist=.1, metric="cosine", random_state=42)
                   .fit_transform(y) for n in (2, 3))
    group = KMeans(REGIONS, n_init=4, random_state=1).fit_predict(flat)
    name = f"layout_{kind}{'_centred' if centre else ''}.npz"
    np.savez_compressed(OUT / name, ids=np.array(ids), flat=flat, space=space, group=group)
    print(f"{kind}: {len(ids)} documents -> {name}", flush=True)


def place(kind: str, k: int = PLACE_K) -> None:
    """Set documents that came after the layout into it, so that the map and the names of its regions stay: each new
    document goes to the region of its nearest placed document and to the mean place, weighted by the cosine, of its `k`
    nearest placed documents in that region. Documents that are gone leave the map. A new layout is `layout`."""
    z = np.load(OUT / f"layout_{kind}.npz")
    ids, x, _ = whole(kind)
    row = {i: n for n, i in enumerate(ids)}
    keep = np.array([i in row for i in z["ids"]])
    old_ids, flat, space, group = z["ids"][keep], z["flat"][keep], z["space"][keep], z["group"][keep]
    old = x[[row[i] for i in old_ids]]
    placed = set(old_ids)
    new = [i for i in ids if i not in placed]
    add_flat, add_space, add_group = [], [], []
    for i in range(0, len(new), BLOCK):
        s = x[[row[j] for j in new[i:i + BLOCK]]] @ old.T
        for c in s:
            g = group[np.argmax(c)]
            c = np.where(group == g, c, -1)
            top = np.argpartition(-c, k)[:k]
            w = np.maximum(c[top], 0) + 1e-6
            add_flat.append(w @ flat[top] / w.sum())
            add_space.append(w @ space[top] / w.sum())
            add_group.append(g)
    names = json.loads(NAMES.read_text()) if NAMES.exists() else {}
    named = names.get(kind, {}).get("stand") == cut(z["group"])
    out = {"ids": np.concatenate([old_ids, np.array(new, dtype=old_ids.dtype)]),
           "flat": np.concatenate([flat, np.array(add_flat, flat.dtype).reshape(-1, flat.shape[1])]),
           "space": np.concatenate([space, np.array(add_space, space.dtype).reshape(-1, space.shape[1])]),
           "group": np.concatenate([group, np.array(add_group, group.dtype)])}
    np.savez_compressed(OUT / f"layout_{kind}.npz", **out)
    if named:       # the regions are the same, only larger: their names still hold
        names[kind]["stand"] = cut(out["group"])
        NAMES.write_text(json.dumps(names, ensure_ascii=False, indent=1) + "\n")
    print(f"{kind}: {len(new)} documents set in, {int((~keep).sum())} gone, {len(out['ids'])} on the map", flush=True)


def scaled(a: np.ndarray) -> np.ndarray:
    """0 … 65000, the same scale on all axes. UMAP puts small groups of near copies far out; what lies beyond the core
    (CORE of the documents) is pulled in towards it, in the same direction, so that the core fills the map."""
    d = a - np.median(a, axis=0)
    r = np.linalg.norm(d, axis=1)
    core = np.quantile(r, CORE)
    over = np.maximum(r - core, 0) / core
    d *= np.where(r > core, (1 + PULL * over / (1 + over)) * core / np.maximum(r, 1e-9), 1)[:, None]
    lo, hi = d.min(0), d.max(0)
    return np.round(((d - (lo + hi) / 2) / (hi - lo).max() + .5) * 65000).astype("<u2")


# ------------------------------------------------------------------ names of the groups

WORD = re.compile(r"[^\W\d_]{4,}")


def names(group: np.ndarray, texts: list[str], top: int = 3) -> list[str]:
    """Each group by the words its titles and regests have far more often than all others."""
    words = [{fold(w): w for w in WORD.findall(t)} for t in texts]
    df = Counter(f for w in words for f in w)
    form = defaultdict(Counter)
    for w in words:
        for f, seen in w.items():
            form[f][seen] += 1
    out = []
    for g in range(group.max() + 1):
        rows = np.where(group == g)[0]
        tf = Counter(f for i in rows for f in words[i])
        score = {f: n / len(rows) * math.log(len(texts) / df[f]) for f, n in tf.items()
                 if f and n >= 5 and n / len(rows) >= LIFT * df[f] / len(texts)}
        best = sorted(score, key=score.get, reverse=True)[:top]
        out.append(", ".join(form[f].most_common(1)[0][0] for f in best) or "ohne Namen")
    return out


PROMPT = """Ein Gebiet einer Karte historischer Dokumente der Schweiz (Mittelalter, Frühe Neuzeit) braucht einen Namen.
Typische Wörter: {words}
Zufällig gezogene Dokumente aus dem Gebiet:
{sample}

Was verbindet die meisten dieser Dokumente inhaltlich? Antworte nur mit dem Namen: 2 bis 4 deutsche Wörter (Sache, dazu
Ort oder Personen nur, wenn sie das Gebiet wirklich kennzeichnen), keine Jahreszahlen, keine Erklärung."""


def label(kind: str) -> None:
    """Draft names of the regions by a model, from a sample of the embedded texts -> config/kartengebiete.json, to be
    read and corrected by hand. They hold for one layout only (`stand`); without them the typical words stand in."""
    z = np.load(OUT / f"layout_{kind}.npz")
    texts = {r["id"]: r["text"] for r in items("inhalt")}
    info = {d["id"]: d for d in documents()}
    typical = names(z["group"], [" ".join(filter(None, (info[i]["title"], info[i]["regest"]))) for i in z["ids"]], 8)
    rng, out = np.random.default_rng(1), []
    for g, words in enumerate(typical):
        ids = z["ids"][z["group"] == g]
        some = [i for i in rng.permutation(ids)[:40] if i in texts][:30]
        sample = "\n".join(f"- {info[i]['kind']}, {info[i]['year'] or 'ohne Jahr'}: {texts[i][:220]}" for i in some)
        out.append(ask(PROMPT.format(words=words, sample=sample)).strip(" .*\"«»\n"))
        print(f"{kind} {g:3} {len(ids):5}  {out[-1]}   [{words}]", flush=True)
    called = json.loads(NAMES.read_text()) if NAMES.exists() else {}
    called[kind] = {"stand": cut(z["group"]), "names": out}
    NAMES.write_text(json.dumps(called, ensure_ascii=False, indent=1) + "\n")


def cut(group: np.ndarray) -> str:
    """Tells one division into regions from another."""
    return hashlib.sha1(group.astype("<i4").tobytes()).hexdigest()[:10]


def ask(prompt: str) -> str:
    body = {"model": "qwen4-35b-a3b", "messages": [{"role": "user", "content": prompt}], "temperature": 0,
            "max_tokens": 60, "chat_template_kwargs": {"enable_thinking": False}}
    head = {"Authorization": f"Bearer {os.environ['GPUSTACK_API_KEY']}", "Content-Type": "application/json",
            "User-Agent": UA}
    url = os.environ["GPUSTACK_BASE_URL"].rstrip("/") + "/chat/completions"
    req = urllib.request.Request(url, json.dumps(body).encode(), head)
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)["choices"][0]["message"]["content"] or ""


def kind_of(grade: str, a: dict, b: dict) -> int:
    """Same wording in two sources, dated alike: the same piece (10 of 10 in the sample). Elsewhere the same wording is
    as often a copy, a version, a renewal or a common formulary as the same piece, so it stays «gleicher Text»."""
    if grade != "wortlaut":
        return PASSAGE
    alike = a["year"] and b["year"] and abs(a["year"] - b["year"]) <= NEAR_YEARS
    return SAME_PIECE if alike and a["source"] != b["source"] else SAME_TEXT


def judged() -> dict[tuple[str, str], dict]:
    """Pairs somebody has read already (vv.cases): what the reading says stands above any proposal."""
    return {(r["a"], r["b"]): r for r in csv.DictReader(JUDGED.open())} if JUDGED.exists() else {}


def case_lines(no: dict[str, int], lines: dict) -> None:
    """A line «derselbe Fall» for every pair read as one, unless the wording or the editors already connect it."""
    for (a, b), r in judged().items():
        if r["urteil"] == "fall" and a in no and b in no:
            lines.setdefault(tuple(sorted((no[a], no[b]))), (CASE, min(255, int(r["tage"] or 255)), 0))


def matter(no: dict[str, int], docs: list[dict]) -> list[tuple[int, int]]:
    """Pairs from two sources that are each other's nearest by content and dated alike: a proposal, not a find."""
    z = np.load(OUT / "near_inhalt.npz")
    ids, first, cos = [no[i] for i in z["ids"]], z["other"][:, 0], z["other_cos"][:, 0]
    out, known = [], judged()
    for k, (j, c) in enumerate(zip(first, cos, strict=True)):
        a, b = docs[ids[k]], docs[ids[j]]
        if first[j] == k and k < j and c >= SIMILAR and a["year"] and b["year"] \
                and abs(a["year"] - b["year"]) <= NEAR_YEARS and tuple(sorted((a["id"], b["id"]))) not in known:
            out.append(tuple(sorted((ids[k], ids[j]))))
    return out


def one_document(no: dict[str, int]) -> list[int]:
    """For every document the first number of its group: documents vv.samedoc calls «sicher» the same are one."""
    head = list(range(len(no)))

    def root(i: int) -> int:
        while head[i] != i:
            head[i] = head[head[i]]
            i = head[i]
        return i

    if SAME.exists():
        for r in csv.DictReader(SAME.open()):
            if r["stufe"] == "sicher" and r["a"] in no and r["b"] in no:
                a, b = sorted((root(no[r["a"]]), root(no[r["b"]])))
                head[b] = a
    return [root(i) for i in range(len(head))]


def entities(no: dict[str, int]) -> dict:
    """Persons and places of the joint index with the documents that name them (vv.mentions) -> n/, e/."""
    named = json.loads(MENTIONS.read_text())
    group = one_document(no)
    lists, chunks = defaultdict(list), defaultdict(dict)
    count, seen = Counter(), set()
    for kind, short in (("persons", "p"), ("places", "o")):
        for j in read_jsonl(LINKS / f"{kind}.jsonl"):
            got = sorted({no[d] for m in j["members"] for d in named.get(m, ()) if d in no})
            if not got:
                continue
            key = j["jid"]
            if key in seen:
                raise ValueError(f"{kind}: jid {key} twice in links/{kind}.jsonl (vv.link gives each entity its own)")
            seen.add(key)
            chunks[hashlib.sha1(key.encode()).hexdigest()[:2]][key] = [j["label"], short, got,
                                                                       len({group[i] for i in got})]
            letter = fold(j["label"])[:1]
            lists[letter if letter.isalpha() else "_"].append([key, j["label"], j.get("years"), short, len(got),
                                                                j["sources"]])
            count[short] += 1
    for letter, rows in lists.items():
        rows.sort(key=lambda r: (fold(r[1]), -r[4]))
        (DEST / "n" / f"{letter}.json").write_text(json.dumps(rows, ensure_ascii=False, separators=(",", ":")))
    for c, got in chunks.items():
        (DEST / "e" / f"{c}.json").write_text(json.dumps(got, separators=(",", ":")))
    return {"persons": count["p"], "places": count["o"]}


# ------------------------------------------------------------------ site data

def same_documents(no: dict[str, int], said: set, lines: dict) -> dict[tuple[int, int], int]:
    """Grades of vv.samedoc for the pairs (1 + index in GRADES). A pair without a line yet gets one of its own
    kind: the same archive signature, else the same day and content alike (the other evidence already draws a line)."""
    if not SAME.exists():
        print("no links/same_documents.csv: run python -m vv.samedoc")
        return {}
    out = {}
    for r in csv.DictReader(SAME.open()):
        if r["a"] not in no or r["b"] not in no:
            continue
        a, b = sorted((no[r["a"]], no[r["b"]]))
        out[a, b] = GRADES.index(r["stufe"]) + 1
        if (a, b) not in lines:
            found = r["belege"].split()
            editors = int(tuple(sorted((r["a"], r["b"]))) in said)
            if {"signatur", "signatur-teil"} & set(found):
                lines[a, b] = (SIGNATURE, int("signatur-teil" in found), editors)
            elif "tag" in found:
                lines[a, b] = (SAME_DAY, round(float(r["cos"]) * 100), editors)
            else:
                raise ValueError(f"{r['a']} {r['b']}: listed as {r['belege']} but without a line on the map")
    return out


def prefix(urls: list[str]) -> str:
    a, b = min(urls), max(urls)
    n = next((i for i, (p, q) in enumerate(zip(a, b, strict=False)) if p != q), len(a))
    return a[:n]


def site() -> None:
    docs = documents()
    no = {d["id"]: i for i, d in enumerate(docs)}
    n = len(docs)
    src = list(dict.fromkeys(d["source"] for d in docs))
    kinds = [k for k, _ in Counter(d["kind"] for d in docs).most_common()]
    langs = [k for k, _ in Counter(d.get("lang") or "" for d in docs).most_common()]
    shutil.rmtree(DEST, ignore_errors=True)
    for d in ("t", "n", "e"):
        (DEST / d).mkdir(parents=True)

    points = np.zeros(n, [("s", "u1"), ("k", "u1"), ("l", "u1"), ("o", "u1"), ("y", "<i2")])
    for i, d in enumerate(docs):
        points[i] = src.index(d["source"]), kinds.index(d["kind"]), langs.index(d.get("lang") or ""), 0, d["year"] or 0
    (DEST / "punkte.bin").write_bytes(points.tobytes())

    texts = [" ".join(filter(None, (d["title"], d["regest"]))) for d in docs]
    sets = {}
    for kind in SETS:
        z = np.load(OUT / f"layout_{kind}.npz")
        rows = np.array([no[i] for i in z["ids"]])
        a = np.full((n, 6), 65535, "<u2")
        a[rows, :2], a[rows, 2:5] = scaled(z["flat"]), scaled(z["space"])
        a[rows, 5] = z["group"]
        (DEST / f"{kind}.bin").write_bytes(a.tobytes())
        called = json.loads(NAMES.read_text()).get(kind, {}) if NAMES.exists() else {}
        typical = names(z["group"], [texts[i] for i in rows])
        if called.get("stand") == cut(z["group"]):
            typical = [a or b for a, b in zip(called["names"], typical, strict=True)]
        else:
            print(f"{kind}: no names for this layout, typical words instead")
        sets[kind] = {"n": len(rows), "groups": typical}

    said = explicit(set(no))
    lines, arten = {}, {}
    for r in csv.DictReader((LINKS / "document_edges.csv").open()):
        a, b = sorted((no[r["a"]], no[r["b"]]))
        lines[a, b] = (kind_of(r["grade"], docs[a], docs[b]), round(float(r["share"]) * 100),
                       int(tuple(sorted((r["a"], r["b"]))) in said))
        arten[a, b] = art(r, docs[no[r["a"]]], docs[no[r["b"]]]) + 1
    case_lines(no, lines)
    for a, b in matter(no, docs):
        lines.setdefault((a, b), (MATTER, 0, int(tuple(sorted((docs[a]["id"], docs[b]["id"]))) in said)))
    for p in said:
        a, b = sorted((no[p[0]], no[p[1]]))
        if docs[a]["source"] != docs[b]["source"]:
            lines.setdefault((a, b), (REFERENCE, 0, 1))
    same = same_documents(no, said, lines)
    # per pair of sources: the kinds, then the grades of vv.samedoc, last: found in the text and no editor refers to it
    matrix = defaultdict(lambda: [0] * (len(KINDS) + len(GRADES) + 1))
    out = np.zeros(len(lines), [("a", "<u4"), ("b", "<u4"), ("k", "u1"), ("p", "u1"), ("e", "u1"), ("o", "u1"),
                                ("t", "u1"), ("x", "u1", 3)])
    for i, ((a, b), (k, p, e)) in enumerate(sorted(lines.items())):
        g = same.get((a, b), 0)
        out[i] = (a, b, k, p, e, g, arten.get((a, b), 0), (0, 0, 0))
        m = matrix["|".join(sorted((docs[a]["source"], docs[b]["source"]), key=src.index))]
        m[k] += 1
        if g:
            m[len(KINDS) + g - 1] += 1
        m[-1] += int(k not in (REFERENCE, MATTER, SAME_DAY, CASE) and not e)
    (DEST / "linien.bin").write_bytes(out.tobytes())

    near = {}
    z = np.load(OUT / "near_inhalt.npz")
    ids = [no[i] for i in z["ids"]]
    for i, k, o in zip(ids, z["near"], z["other"], strict=True):
        near[i] = list(dict.fromkeys([ids[j] for j in k[:NEAR_SAME]] + [ids[j] for j in o[:NEAR_OTHER]]))
    basis = dict(json.loads((OUT / "inhalt.json").read_text()))
    short = {"regest": "r", "titel": "t", "titel und textanfang": "ta", "textanfang": "a"}
    start = {s: prefix([d["url"] for d in docs if d["source"] == s]) for s in src}
    for c in range(0, n, CHUNK):
        rows = []
        for i in range(c, min(n, c + CHUNK)):
            d = docs[i]
            t = d["title"] or ""
            rows.append([t if len(t) <= TITLE else t[:TITLE].rsplit(" ", 1)[0] + " …", d["place"] or "",
                         (d["date_text"] or "")[:60] if "date" not in d["machine"] else "",
                         d["url"][len(start[d["source"]]):], short.get(basis.get(d["id"]), ""), near.get(i, [])])
        (DEST / "t" / f"{c // CHUNK}.json").write_text(json.dumps(rows, ensure_ascii=False, separators=(",", ":")))
    named = entities(no)
    stamp = hashlib.sha1()
    for p in sorted(DEST.rglob("*.*")):
        stamp.update(p.read_bytes())
    cfg = sources()
    (DEST / "stand.json").write_text(json.dumps({
        "stand": stamp.hexdigest()[:10], "n": n, "chunk": CHUNK, "lines": len(out),
        "sources": [{"id": s, "short": cfg[s].get("short", s), "title": cfg[s]["title"], "url": start[s],
                     "n": sum(d["source"] == s for d in docs)} for s in src],
        "kinds": kinds, "langs": langs, "sets": sets, "matrix": matrix, "lineKinds": KINDS, "grades": GRADES,
        "arten": ARTEN, "named": named}, ensure_ascii=False, separators=(",", ":")))
    size = sum(p.stat().st_size for p in Path(DEST).rglob("*") if p.is_file())
    print(f"site/data/dok: {n} documents, {len(out)} lines, {size / 1e6:.1f} MB")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("what", choices=["layout", "place", "names", "site"])
    ap.add_argument("--set", choices=SETS, action="append")
    ap.add_argument("--centred", action="store_true", help="take the mean of each source off first (for comparison)")
    a = ap.parse_args()
    if a.what == "site":
        return site()
    for kind in a.set or SETS:
        if a.what == "names":
            label(kind)
        elif a.what == "place":
            place(kind)
        else:
            layout(kind, a.centred)


if __name__ == "__main__":
    main()
