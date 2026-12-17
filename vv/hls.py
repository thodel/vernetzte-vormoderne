"""HLS articles (hls-dhs-dss.ch, CC BY-SA 4.0): facts and text of a person's article, for the biographies.

Read from the database of hls_mcp (VV_HLS_DB: `articles`, `persons`), not from the website: the site refuses
automated clients, and we do not work around that. The article gives birth and death, the author and the
version; the text is input to the biography, which names article, author and version (CC BY-SA 4.0 asks for
that, docs/biografien.md).

The printed signs (⚭, *, †, ~, ▭) are not in the text but in the markup: `hls-alli` (marriage), `hls-dnais` (birth),
`hls-ddec` (death), `hls-bapt`, `hls-sepu` and `hls-cit` (only attested). They become words here; without them a
wife read as the mother and a first mention as the birth (sample of 17.12.2026). Abbreviations that a reader can
mistake are written out.
"""
from __future__ import annotations

import html
import re
import sqlite3
from functools import lru_cache

from .common import env

URL = "https://hls-dhs-dss.ch/de/articles/{}/"


def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


SIGN = {"dnais": "geboren", "ddec": "gestorben", "bapt": "getauft", "sepu": "begraben", "cit": "erwähnt"}
ABBR = {"Ehzg.": "Erzherzog", "Grosshzg.": "Grossherzog", "Hzg.": "Herzog", "Kg.": "König", "Kge.": "Könige",
        "Ks.": "Kaiser", "Pfalzgf.": "Pfalzgraf", "Mkgf.": "Markgraf", "Mgf.": "Markgraf", "Lgf.": "Landgraf",
        "Landgf.": "Landgraf",
        "Gf.": "Graf", "Frhr.": "Freiherr", "Frh.": "Freiherr", "Fs.": "Fürst", "Ebf.": "Erzbischof",
        "Fürstbf.": "Fürstbischof", "Weihbf.": "Weihbischof", "Bf.": "Bischof", "Kard.": "Kardinal", "Fam.": "Familie",
        "Erw.": "Erwähnt", "erw.": "erwähnt",
        "Gem.": "Gemeinde", "Kt.": "Kanton", "Bez.": "Bezirk", "Jh.": "Jahrhundert", "Univ.": "Universität",
        "Stud.": "Studium", "Prof.": "Professor", "Präs.": "Präsident", "Sekr.": "Sekretär", "Kl. Rat": "Kleiner Rat",
        "Gr. Rat": "Grosser Rat", "Kl. Rats": "Kleinen Rats", "Gr. Rats": "Grossen Rats", "geb.": "geborene",
        "gen.": "genannt", "ref.": "reformiert", "kath.": "katholisch", "prot.": "protestantisch",
        "ma.": "mittelalterlich"}
_ABBR = re.compile(r"(?<![\w.])(" + "|".join(map(re.escape, sorted(ABBR, key=len, reverse=True))) + r")(?=[\s,;)]|$)")
WORDS = {r"\bProfess\b": "Profess (Ordensgelübde)", r"\bRentner\b": "Rentner (lebte vom Vermögen)"}


def _span_years(s: str) -> str:
    """«1503/08» is a span, not a month; «1497/98» two possible years."""
    def words(m):
        a, b = int(m[1]), int(m[1][:2] + m[2])
        return f"{a} oder {b}" if b == a + 1 else f"zwischen {a} und {b}" if b > a else m[0]
    return re.sub(r"\b(1\d{3})/(\d{2})\b(?!\.)", words, s)


def _signs(body: str) -> str:
    """The marked dates with the word for their sign."""
    body = re.sub(r'<span class="wikilink"[^>]*>(.*?)</span>', r"\1", body, flags=re.S)

    def word(m):
        kind, value = m[1], _span_years(_clean(m[2]).strip("\u200b "))
        if kind == "alli":  # the span holds the date; now and then the whole marriage or only half of «1539/1540»
            date = re.match(r"\d{4}(?!\d)", value)
            rest = value[date.end():].strip() if date else value
            more = re.match(r"/\d{4}", body[m.end():]) if date and not rest else None
            when = f" {date[0]}{more[0] if more else ''}" if date else ""
            return f" Verheiratet{when} mit: {rest} " + ("\0" if more else "")
        around = body[max(0, m.start() - 30):m.start()] + body[m.end():m.end() + 25]
        if kind == "cit" and re.search(r"erw\.|erwähnt|bezeugt|belegt", around, re.I):
            return value
        return f"{SIGN[kind]} {value} " if value else f"{SIGN[kind]} "
    body = re.sub(r'<span class="hls-(dnais|ddec|bapt|sepu|cit|alli)"[^>]*>(.*?)</span>', word, body, flags=re.S)
    return re.sub(r"\0/\d{4}", "", body)


def initial(text: str, title: str) -> str | None:
    """The word of the title that the article shortens to its initial («F.» for Freiberg), or None."""
    words = [w for w in re.findall(r"[^\W\d_]{3,}", title) if w[0].isupper()]
    for w in reversed(words):
        if re.search(rf"(?<![\w.]){w[0]}\.(?:s\b|(?=\s[a-zäöü(]))", text):
            return w
    return None


def _life(lead: str) -> tuple[str | None, str | None]:
    """Birth and death from the head of the article, before parents and marriages. A baptism stands for a birth; a first
    mention does not."""
    head = re.split(r"(?:Sohn|Tochter|Söhne|Enkel|Bruder|Schwester)\b|hls-alli", lead)[0]
    out = []
    for kinds, word in ((("dnais", "bapt"), "getauft "), (("ddec", "sepu"), "begraben ")):
        val = None
        for k in kinds:
            if m := re.search(rf'class="hls-{k}"[^>]*>(.*?)</span>', head, re.S):
                v = _clean(m[1]).strip("\u200b ")
                if v:
                    val = v if k == kinds[0] else word + v
                    break
        out.append(val)
    return out[0], out[1]


def parse(body: str, title: str = "") -> dict:
    """Author, birth, death and paragraphs of an article's HTML (the text unit or the whole page)."""
    author = re.search(r'hls-article-author-function">[^<]*</span>(.*?)</div>', body, re.S)
    raw = re.findall(r"<p>(.*?)</p>", body, re.S)
    birth, death = _life(raw[0]) if raw else (None, None)
    text = "\n".join(p for p in (_clean(_signs(p)) for p in raw) if p).replace("( -> )", "").replace("\u200b", "")
    if w := initial(text, title):
        text = re.sub(rf"(?<![\w.]){w[0]}\.(?=s\b|[,;]|\s[a-zäöü(]| Verheiratet)", w, text)
    text = re.sub(r"(aus dem Haus der|Grafen und) Gf\.", r"\1 Grafen", text)
    text = _ABBR.sub(lambda m: ABBR[m[1]], text)
    for pat, full in WORDS.items():
        text = re.sub(pat, full, text)
    text = re.sub(r" +([,.;)])", r"\1", re.sub(r"[ \t]+", " ", text))
    return {"author": _clean(author.group(1)) if author else None, "birth": birth, "death": death,
            "attested": bool(raw) and not birth and "hls-cit" in raw[0][:400], "text": text}


@lru_cache(maxsize=1)
def _db():
    path = env("VV_HLS_DB")
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True) if path else None


@lru_cache(maxsize=4096)
def article(hls_id: str) -> dict | None:
    con = _db()
    if con is None or not hls_id:
        return None
    row = con.execute("SELECT id, version, title, content_html FROM articles WHERE id = ?", (hls_id,)).fetchone()
    if not row:
        return None
    aid, version, title, body = row
    out = {"id": aid, "url": URL.format(aid), "title": title, "version": version, **parse(body or "", title)}
    out["person"] = con.execute("SELECT 1 FROM persons WHERE article_id = ?", (aid,)).fetchone() is not None
    return out
