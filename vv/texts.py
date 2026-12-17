"""Helpers for the document lists: the source text out of HTML and TEI, dates, language."""
from __future__ import annotations

import re
import unicodedata

from lxml import etree, html

TEI = "{http://www.tei-c.org/ns/1.0}"
XID = "{http://www.w3.org/XML/1998/namespace}id"


def squeeze(s: str | None) -> str:
    return " ".join((s or "").split())


def cut(s: str | None, n: int = 300) -> str | None:
    """At most n characters, cut between words: the list carries a preview of a regest, not the regest."""
    s = squeeze(s)
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0].rstrip(",;:.") + " …"


# ------------------------------------------------------------------ TEI

#: editors' notes, the abbreviated form beside its expansion, running heads
SKIP_TEI = {"note", "abbr", "fw", "figDesc", "teiHeader", "facsimile"}


def tei_text(el, skip=None) -> str:
    """The text of a TEI element, one line. A word split at a line end is joined; skip(el) drops more elements."""
    out: list[str] = []

    def walk(e):
        if not isinstance(e.tag, str):
            return
        tag = e.tag.removeprefix(TEI)
        if tag in ("lb", "pb", "cb"):
            if e.get("break") == "no":
                while out and not out[-1].strip():
                    out.pop()
                if out:
                    out[-1] = re.sub(r"[-¬=⸗]?\s*$", "", out[-1])
            else:
                out.append(" ")
            return
        if tag in SKIP_TEI or (tag == "pc" and e.get("force") == "weak") or (skip and skip(e)):
            return
        if tag in ("sic", "orig") and e.getparent() is not None and e.getparent().tag == f"{TEI}choice":
            return
        if tag == "ref" and e.get("type") == "note":
            return
        if tag == "choice":  # the blanks between the alternatives are layout of the file
            for c in e:
                walk(c)
            return
        if e.text:
            out.append(e.text)
        for c in e:
            walk(c)
            if c.tail:
                # after a joined line end the source's own indentation is no space of the text
                joined = isinstance(c.tag, str) and c.tag == f"{TEI}lb" and c.get("break") == "no"
                out.append(c.tail.lstrip() if joined else c.tail)
        if tag in ("p", "ab", "div", "head", "l", "item", "cell", "s", "opener", "closer"):
            out.append(" ")
    walk(el)
    return squeeze("".join(out).replace("¬", ""))


# ------------------------------------------------------------------ HTML of the edition sites

#: line numbers, page breaks, note marks, headings, hints of the site
SKIP_CLASS = {"ln", "pb", "fn", "todo", "meta", "cap", "legend"}


def main_of(page: bytes):
    """The <main> of a page, parsed alone (navigation and footer are no part of the document)."""
    a, b = page.find(b"<main"), page.find(b"</main>")
    return html.fromstring(page[a:b + 7].decode("utf-8")) if a >= 0 and b > a else None


def html_text(el) -> str:
    """Text of an element without line numbers, page breaks and note marks. A word split at a line end is joined."""
    out: list[str] = []

    def walk(e):
        if not isinstance(e.tag, str) or e.tag in ("sup", "h2", "h3", "button", "script"):
            return
        cls = set((e.get("class") or "").split())
        if cls & SKIP_CLASS:
            return
        if e.text:
            out.append(e.text)
        for c in e:
            walk(c)
            if c.tail:
                out.append(c.tail)
        if "l" in cls or e.tag in ("br", "p", "div", "li", "td"):
            out.append("\n")
    walk(el)
    return squeeze(re.sub(r"(\w)[-¬=]\s*\n\s*(?=[a-zà-ÿſ])", r"\1", "".join(out)))


def by_class(root, name: str) -> list:
    return root.xpath(f'.//*[contains(concat(" ", normalize-space(@class), " "), " {name} ")]')


# ------------------------------------------------------------------ dates

_MONTHS = (("jan", "jän", "jen", "gen"), ("feb", "fév", "fev", "hornung"), ("mär", "mar", "mer"), ("apr", "avr"),
           ("mai", "maj", "may", "mag"), ("jun", "juin", "giu", "brachm"), ("jul", "juil", "lug", "heum"),
           ("aug", "aoû", "aou", "ago"), ("sep", "set", "herbstm"), ("oct", "okt", "ott", "weinm"),
           ("nov", "winterm"), ("dez", "déc", "dec", "dic", "christm"))
_ROMAN = {r: i for i, r in enumerate(("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"), 1)}
_MONTH = r"(?P<m>[A-Za-zäéû]{3,}|[IVX]{1,4}(?![A-Za-z]))\.?"
_YEAR = r"[\[(]?(?P<y>1\d{3}|[5-9]\d\d)[\])]?"
_NOT_A_DAY = re.compile(r"(?i)\b(?:vor|nach|um|ca|zwischen|avant|après|vers|prima|dopo)\.?\s*(?:dem|de|le|il)?"
                        r"\s*[\[(]?$")
_DAY = r"\[?(?P<d>[0-3]?\d)(?:\.|er|ten|th|°)?\]?"
#: «5. bis 17. August», «27. Juli bis 4. August»: the first day stands before the full date
_FROM = re.compile(rf"(?<!\d){_DAY}\s*(?:{_MONTH}\s*)?(?:bis|und|et|au|al|e|u\.|[-–/&,])\s*$")
_PATTERNS = [re.compile(p) for p in (
    r"\b(?P<y>\d{3,4})-(?P<m>\d\d)-(?P<d>\d\d)\b",
    rf"{_YEAR}[.,:]?[\])]?\s*{_DAY}\s*{_MONTH}",
    rf"{_YEAR}[.,:]?[\])]?\s*\[?{_MONTH}\s*(?:die\s*)?{_DAY}(?!\d)",
    rf"(?<!\d){_DAY}\s*{_MONTH},?\s*(?:im Jahre\s*)?{_YEAR}(?!\d)")]


def month(word: str) -> int | None:
    if word.isdigit():
        return int(word) if 1 <= int(word) <= 12 else None
    if word in _ROMAN:
        return _ROMAN[word]
    w = re.sub(r"^i(?=[au])", "j", unicodedata.normalize("NFC", word.lower()))
    return next((i for i, stems in enumerate(_MONTHS, 1) if w.startswith(stems)), None)


def iso_date(text: str | None, year: int | None = None) -> str | None:
    """The first full date (year, month, day) written out in a date line, as YYYY-MM-DD; None if there is none.

    Feast days are not computed, «vor» and «nach» a day are no date. With `year` given, a date of another year is
    refused."""
    if re.search(r"(\d{4})-01-01\s*[–-]\s*\1-12-31", text or ""):  # a whole year, written as its first and last day
        return None
    text = re.sub(r"\s*\((?:n|a|v)\.? ?st\.?\)", "", text or "")  # new and old style
    best = None
    for rx in _PATTERNS:
        for m in rx.finditer(text):
            mon = month(m["m"])
            d, y = int(m["d"]), int(m["y"])
            if not mon or not 1 <= d <= (31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)[mon - 1]:
                continue
            if (year and y != year) or _NOT_A_DAY.search(text[:m.start()]):
                continue
            if rx is _PATTERNS[3] and (a := _FROM.search(text[:m.start()])):
                first = (month(a["m"]) if a["m"] else mon, int(a["d"]))
                if first[0] and (1, 1) <= first < (mon, d):
                    mon, d = first
            if best is None or m.start() < best[0]:
                best = (m.start(), f"{y:04d}-{mon:02d}-{d:02d}")
    return best[1] if best else None


# ------------------------------------------------------------------ language

_STOP = {
    "de": "und der die das daz dz in von zu ze zů mit dem den ist wir so ouch sol nit als ein unser vnd vnnd vnser "
          "sin auf uf für wird durch oder auch nicht einer einem umb an im des si sy er",
    "la": "et in ad est cum quod non ut qui de ex per que sunt vel sed pro nos nostri nostre dei domini quam aut "
          "anno ac etiam eius ab hoc esse sicut sive predictus dicti",
    "fr": "et le la les des du que qui en par pour est dans il ne pas sur au aux ce une leur avec ledit dudit nous "
          "vous lesdits sont à de ses comme plus",
    "it": "e il che di la per non con del della alli li le si da al nel dei degli in più come sono detto detta "
          "signori anche ma"}
STOP = {k: set(v.split()) for k, v in _STOP.items()}


def guess_lang(text: str) -> str | None:
    """de, fr, it or la by its small words; None for short texts and where two languages are close."""
    words = re.findall(r"[^\W\d_]+", text.lower())[:600]
    if len(words) < 12:
        return None
    n = sorted(((sum(w in s for w in words), k) for k, s in STOP.items()), reverse=True)
    return n[0][1] if n[0][0] >= 0.08 * len(words) and n[0][0] >= 1.4 * n[1][0] else None


LANG = {"deu": "de", "ger": "de", "gmh": "de", "lat": "la", "fra": "fr", "fre": "fr", "ita": "it",
        "frühneuhochdeutsch": "de", "deutsch": "de", "latein": "la", "französisch": "fr", "italienisch": "it"}


def lang(code: str | None) -> str | None:
    c = (code or "").strip().lower()
    return LANG.get(c, c if len(c) == 2 else None)


PARSER = etree.XMLParser(recover=True, huge_tree=True, resolve_entities=False, no_network=True)


def xml(data: bytes):
    return etree.fromstring(data, PARSER)
