"""Volumes and pieces of the four editions, read from local checkouts of their published sites.

A piece is `<volume>/<slug>`, the slug being the name of its page (`v/<volume>/d/<slug>.html`). The checkout has to
stand at the commit pinned in config/verweise.toml: a new state is a deliberate change of that file."""

from __future__ import annotations

import html
import json
import os
import re
import subprocess
import tomllib
from bisect import bisect_right
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path

from ..common import ROOT

CONFIG = tomllib.loads((ROOT / "config" / "verweise.toml").read_text())
REPOS = Path(os.environ.get("VV_REPOS", Path.home() / "Repos"))
EDITIONS = ("ssrq", "qw", "ea", "qsg", "smr")
ROMAN = {
    "I": 1,
    "II": 2,
    "III": 3,
    "IV": 4,
    "V": 5,
    "VI": 6,
    "VII": 7,
    "VIII": 8,
    "IX": 9,
    "X": 10,
    "XI": 11,
    "XII": 12,
}


def checkout(ed: str) -> Path:
    """The local checkout of an edition's site, at the pinned commit."""
    cfg = CONFIG["editionen"][ed]
    path = REPOS / cfg["repo"].split("/")[1]
    head = subprocess.run(
        ["git", "-C", str(path), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()
    if head != cfg["commit"]:
        raise SystemExit(f"{path}: steht auf {head[:10]}, config/verweise.toml verlangt {cfg['commit'][:10]}")
    return path / cfg.get("root", "")


def year(text: str | int | None) -> int | None:
    m = re.search(r"(?<!\d)(\d{3,4})(?!\d)", str(text or ""))
    return int(m[1]) if m and 400 <= int(m[1]) <= 1900 else None


@dataclass
class Piece:
    vol: str
    slug: str
    nr: str
    title: str
    year: int | None
    path: str  # path of its page in the site
    pages: list[int] = field(default_factory=list)  # printed pages it stands on

    @property
    def id(self) -> str:
        return f"{self.vol}/{self.slug}"


class Edition:
    def __init__(self, ed: str):
        self.ed, self.root = ed, checkout(ed)
        self.labels: dict[str, str] = {}
        self.pieces: dict[str, Piece] = {}

    @cached_property
    def by_vol(self) -> dict[str, list[Piece]]:
        out = defaultdict(list)
        for p in self.pieces.values():
            out[p.vol].append(p)
        return out

    @cached_property
    def by_nr(self) -> dict[tuple[str, str], list[Piece]]:
        out = defaultdict(list)
        for p in self.pieces.values():
            if self.ed == "smr" and re.match(r"[A-Z]-", p.slug):
                continue  # Hidber's charters, the other chronicles in Justinger: counted again from 1
            out[p.vol, p.nr.lower()].append(p)
        return out

    @cached_property
    def by_page(self) -> dict[tuple[str, int], list[Piece]]:
        out = defaultdict(list)
        for p in self.pieces.values():
            for n in p.pages:
                out[p.vol, n].append(p)
        return out

    def page_index(self, vol: str, part: int = 0) -> dict[int, int]:
        """Printed page -> index in the page view (p.html#index); `part`: of the n-th run of page numbers alone."""
        if vol not in self._runs:
            f = self.root / "v" / vol / "pages.json"
            runs: list[dict[int, int]] = [{}]
            last = 0
            for p in json.loads(f.read_text())["pages"] if f.exists() else []:
                if str(p.get("n") or "").isdigit():
                    n = int(p["n"])
                    if n < last - 20:  # the pages start again
                        runs.append({})
                    runs[-1].setdefault(n, int(p["i"]))
                    last = n
            self._runs[vol] = runs
            whole: dict[int, int] = {}
            for r in runs:
                whole = r | whole
            self._pages[vol] = whole
        return self._runs[vol][part - 1] if part else self._pages[vol]

    def twice(self, vol: str) -> set[int]:
        """Printed pages the volume has more than once: such a number alone does not name a page."""
        self.page_index(vol)
        seen = Counter(n for r in self._runs[vol] for n in r)
        return {n for n, k in seen.items() if k > 1}

    _pages: dict
    _runs: dict


def _volume_labels(root: Path) -> dict[str, str]:
    """Volume id -> label, from the crumbs of one piece each."""
    out = {}
    for d in sorted(root.glob("v/*/d")) + sorted(root.glob("e/*/d")):
        f = next(iter(sorted(d.glob("*.html"))), None)
        m = f and re.search(r'class="?crumbs.*?</a> › <a [^>]*>(.*?)</a>', f.read_text(), re.S)
        out[d.parent.name] = html.unescape(re.sub("<[^>]+>", "", m[1])).strip() if m else d.parent.name
    return out


def load(ed: str) -> Edition:
    e = Edition(ed)
    e._pages, e._runs = {}, {}
    e.labels = _volume_labels(e.root)
    short = CONFIG["editionen"][ed]["kurz"]
    if ed == "smr":  # works of their own, each with its name; of the site only those named in the config
        e.labels = {v: x for v, x in e.labels.items() if v in CONFIG["editionen"][ed]["baende"]}
    else:
        e.labels = {v: (x if x.startswith(short) else f"{short} {x}") for v, x in e.labels.items()}
    if ed == "ssrq":
        rows = {(r[1], r[0]): r for r in json.loads((e.root / "s/documents.json").read_text())}
        for (vol, pid), r in rows.items():
            online = bool(r[7])
            slug = pid if online else pid[len(vol) + 1 :]
            if (
                not online and not (e.root / f"v/{vol}/d/{slug}.html").exists()
            ):  # TG_I_1-2: the id has one part of the range more
                slug = pid[vol.rfind("-") + 1 :]
            _add(e, Piece(vol, slug, str(r[3]), r[6], r[4] or None, f"{'e' if online else 'v'}/{vol}/d/{slug}.html"))
    elif ed == "ea":
        for r in json.loads((e.root / "s/documents.json").read_text()):
            slug = r[0][len(r[1]) + 1 :]
            _add(e, Piece(r[1], slug, str(r[3]), r[6], r[4] or None, f"v/{r[1]}/d/{slug}.html"))
    elif ed in ("qsg", "smr"):
        vols = json.loads((e.root / "s/pages.json").read_text())["vols"]
        for r in json.loads((e.root / "s/stuecke.json").read_text()):
            vol = vols[r[0]]
            if vol not in e.labels:
                continue
            _add(
                e,
                Piece(
                    vol,
                    r[1],
                    str(r[2]),
                    ", ".join(x for x in (r[6], r[5]) if x),
                    r[4] or None,
                    f"v/{vol}/d/{r[1]}.html",
                ),
            )
    else:
        for f in sorted(e.root.glob("v/*/d/*.html")):
            _add(e, Piece(f.parts[-3], f.stem, f.stem, "", None, str(f.relative_to(e.root))))
    return e


def _add(e: Edition, p: Piece) -> None:
    if (e.root / p.path).exists():
        e.pieces[p.id] = p


def nearest_before(starts: list[int], n: int) -> int | None:
    i = bisect_right(starts, n)
    return starts[i - 1] if i else None
