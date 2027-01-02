"""The text of a piece page as the editors wrote it, with the links already set in it.

Left out: navigation, line numbers, the links to page view and scan, register, related pieces. Words broken at the
line end are joined."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from lxml import html as LH

DROP_CLASS = {
    "crumbs",
    "pnav",
    "ln",
    "pb",
    "related",
    "register",
    "legend",
    "meta",
    "lead",
    "links",
    "doclinks",
    "parts",
    "envoys",
    "mehr",
    "npg",
    "names",
    "weights",
    "archsel",
    "fn",
    "rueck",  # EA: notes added by the website (cited by the SSRQ, in journals), not by the editors
}
DROP_H2 = re.compile(
    r"^(Im Register|Auf dieses Stück|Möglicher Verweis|Verwandte|Kette|Zitiert|"
    r"Auch gedruckt|In Zeitschriften|Quelle|Aktenstück)"
)
BLOCK = {"p", "div", "li", "section", "h1", "h2", "h3", "h4", "dd", "dt", "ul", "dl", "tr", "table"}
BREAK = re.compile(r"(?<=[a-zäöüß])[-‐¬]\s*\n\s*(?=[a-zäöüß])")
PB = re.compile(r"S\.\s*(\d+)(?:\s*[–-]\s*(\d+))?")


@dataclass
class Page:
    text: str = ""
    links: list[tuple[int, int, str, str]] = field(default_factory=list)  # start, end, href, title
    pages: list[int] = field(default_factory=list)
    h1: str = ""
    when: str = ""
    head: str = ""


LABEL = re.compile(r"\s*(?:Druck|Regest|Lit\.|Literatur): ?")


def _tidy(text: str, links: list[tuple[int, int, str, str]]) -> list[tuple[int, int, str, str]]:
    """A link set on both sides of a line break is one link; «Druck:» at its start is what it is cited for, not part of it."""
    out: list[tuple[int, int, str, str]] = []
    for s, e, href, title in links:
        if out and out[-1][2] == href and not text[out[-1][1] : s].strip():
            out[-1] = (out[-1][0], e, href, title)
            continue
        m = LABEL.match(text, s, e)
        out.append((m.end() if m and m.end() < e else s, e, href, title))
    return out


def parse(raw: str) -> Page:
    a, b = raw.find("<main"), raw.find("<footer")
    if a < 0:
        return Page()
    root = LH.fromstring(raw[a : b if b > a else None])
    out, links, page = [], [], Page()
    size = 0

    def put(s: str | None):
        nonlocal size
        if s:
            out.append(s)
            size += len(s)

    def walk(el):
        if not isinstance(el.tag, str):
            return
        cls = set((el.get("class") or "").split())
        if el.tag == "h1":
            page.h1 = " ".join(el.text_content().split())
        if "when" in cls:
            page.when = el.text_content()
        if cls & {"meta", "pb", "np", "links"}:
            t = el.text_content()
            if "S." in t:
                for m in PB.finditer(t):
                    lo, hi = int(m[1]), int(m[2] or m[1])
                    page.pages += range(lo, hi + 1) if lo <= hi < lo + 80 else [lo]
        h2 = el.find("h2") if el.tag == "section" else None
        if (
            cls & DROP_CLASS
            or el.tag in ("h1", "script", "style")
            or "np" in cls
            or (h2 is not None and DROP_H2.match(h2.text_content()))
        ):
            return
        if el.tag in BLOCK:
            put("\n¶")
        elif el.tag == "br":
            put("\n")
        start = size
        put(el.text)
        for ch in el:
            walk(ch)
            put(ch.tail)
        if el.tag == "a" and "xref" in (el.get("class") or ""):
            links.append((start, size, el.get("href") or "", el.get("title") or ""))

    walk(root)
    text = "".join(out).replace("­", "")
    # join broken words and squeeze blanks, moving the link positions along
    new, pos, last = [], [0] * (len(text) + 1), 0
    n = 0
    cut = [(m.start(), m.end(), "") for m in BREAK.finditer(text)]
    cut += [
        (m.start(), m.end(), " ")
        for m in re.finditer(r"[^\S¶]{2,}|\n", text)
        if not any(x <= m.start() < y for x, y, _ in cut)
    ]
    for x, y, rep in sorted(cut):
        if x < last:
            continue
        for k in range(last, x):
            pos[k] = n + k - last
        new.append(text[last:x])
        n += x - last
        for k in range(x, y):
            pos[k] = n
        new.append(rep)
        n += len(rep)
        last = y
    for k in range(last, len(text) + 1):
        pos[k] = n + k - last
    new.append(text[last:])
    page.text = "".join(new)
    page.links = _tidy(page.text, [(pos[s], pos[e], h, t) for s, e, h, t in links if s <= e < len(pos)])
    page.pages = sorted(set(page.pages))
    return page
