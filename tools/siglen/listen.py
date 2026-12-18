"""Step 2: printed lists of abbreviations and literature in the front and back matter of each volume (pages.json of
the four sites). Writes {volume: [(kind, siglum, text, heading, page)]} to the file given."""
# ruff: noqa: E501, SIM115, E741  (word lists and one-off pickles)

import glob
import html
import json
import os
import pickle
import re
import sys

REPOS = os.environ.get("VV_REPOS", os.path.expanduser("~/Repos"))
HEAD = re.compile(
    r"^(?:\d+\.\s*|[IVX]+\.\s*|[a-z]\)\s*)?(?:Verzeichnis der )?(Abkürzungen|Abkürzungsverzeichnis|Siglen|Sigel|Verzeichnis der Sigel|Abréviations|Liste des abréviations|Abbreviazioni|Sigle|Literatur|Literaturverzeichnis|Abgekürzt zitierte Literatur|Gedruckte Quellen|Quellen und Literatur|Bibliographie|Bibliografia|Sources imprimées|Ouvrages cités|Benützte Literatur|Benutzte Literatur|Ungedruckte Quellen|Archivalien|Sources manuscrites|Abkürzung der wichtigsten Zitate|Abkürzungen und Literatur)\b[^:\d]{0,40}[.:]?$",
    re.I,
)
STOPHEAD = re.compile(
    r"^(?:Einleitung|Introduction|Introduzione|Texte|Inhaltsverzeichnis|Inhalt|Table des matières|Übersicht|Register|Glossar|Orts- und Personenregister|Sachregister|Vorwort|Préface)\b.{0,30}$",
    re.I,
)


def lines(p):
    out = []
    for b in p["b"]:
        h = b[1] if isinstance(b, list) else b
        h = re.sub(r'<span class="(?:ln|lab)">[^<]*</span>', "", h)
        for part in re.split(r'<span class="l">', h)[1:]:
            l = html.unescape(re.sub(r"<[^>]+>", "", part)).strip()
            if l:
                out.append(l)
    return out


def entries(ls):
    """Join wrapped lines into entries."""
    ents, cur = [], ""
    for l in ls:
        if re.fullmatch(r"[IVXLC]+|\d{1,4}", l):
            continue  # page numbers
        if cur and (re.search(r"[.)\]]$", cur) or len(cur) < 25) and re.match(r"[A-ZÄÖÜ–\-«]", l):
            ents.append(cur)
            cur = l
        else:
            cur = (cur[:-1] if cur.endswith("-") and not cur.endswith(" -") else cur + " ") + l if cur else l
    if cur:
        ents.append(cur)
    return ents


res = {}
for f in sorted(glob.glob(f"{REPOS}/*_print_pages/v/*/pages.json")):
    d = json.load(open(f))
    vol = f.split("/")[-2]
    pages = d["pages"]
    blocks = []
    i = 0
    while i < len(pages):
        ls = lines(pages[i])
        hit = None
        n = len(pages)
        if i > n * 0.3 and i < n * 0.85:
            i += 1
            continue  # lists sit in the front or back matter
        for k, l in enumerate(ls[:6]):
            if l[:1].isupper() and HEAD.match(l) and not re.search(r"…|\.\.\.|\s[\dIVXLC]+$", l):
                hit = k
                break
        if hit is None:
            i += 1
            continue
        head = ls[hit]
        got = ls[hit + 1 :]
        j = i + 1
        while j < len(pages) and j < i + 30:
            nl = lines(pages[j])
            if not nl:
                break
            if any(STOPHEAD.match(x) for x in nl[:3]) or (nl and HEAD.match(nl[0])):
                break
            got += nl
            j += 1
        blocks.append((head, i, got))
        i = j
    ab = []
    for head, pg, ls in blocks:
        # abbreviation pairs on alternating lines
        k = 0
        isabk = re.search(r"Abk|Sigl|Sigel|Abr|Abbrev|Sigle|Zitate", head)
        while isabk and k < len(ls) - 1:
            a, b = ls[k], ls[k + 1]
            if (
                len(a) <= 22
                and len(a.split()) <= 4
                and not re.search(r"[,;]$", a)
                and len(b) > len(a)
                and not HEAD.match(b)
                and re.match(r"[\wÄÖÜ]", a)
            ):
                ab.append(("abk", a, b, head, pg))
                k += 2
                continue
            k += 1
        for e in entries(ls):
            m = re.match(
                r"^([A-ZÄÖÜ][\w.ÄÖÜäöü/:'’-]{0,14}(?: [A-ZÄÖÜIVX][\w.ÄÖÜäöü/:-]{0,12}){0,3}) {1,3}(?:=|–|-|:)? ?([A-ZÄÖÜ].{8,})$",
                e,
            )
            if isabk and m and len(m[1]) <= 24:
                ab.append(("abk", m[1], m[2], head, pg))
            ab.append(("lit", "", e, head, pg))
    res[vol] = ab
pickle.dump(res, open(sys.argv[1], "wb"))
print(len(res), sum(len(v) for v in res.values()))
