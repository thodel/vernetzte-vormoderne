"""Citations in the text of a piece, by pattern, for what the projects have not linked themselves.

  qw(), qsg(), ssrq()   the sister editions: volume, page, number
  own()                 «vgl. Nr. 24 A. 3» in QW and QSG: a piece of the same volume
  works()               further editions, chronicles, journals (config/werke.tsv), with the place cited

Each yields Cite(start, end, edition, volume candidates, pages, numbers, key, place). Whether the place exists is
decided in collect."""

# ruff: noqa: E501  (a pattern is easier to read in one piece)
from __future__ import annotations

import csv
import re
from collections.abc import Iterator
from functools import cache
from typing import NamedTuple

from ..common import ROOT
from .pieces import ROMAN


class Cite(NamedTuple):
    start: int
    end: int
    ed: str
    vols: tuple[str, ...] = ()
    page: int | None = None
    nrs: tuple[str, ...] = ()
    key: str = ""
    place: str = ""
    part: int = 0  # QSG 3: which of its three separately paged parts
    older: bool = False  # cites an edition paged differently: a page alone does not lead to its place


# what a reference is for: the nearest word before it, within the same paragraph
ROLE = re.compile(
    r"(?P<druck>\b(?:Teil)?[Dd]r(?:uck|\.)(?:e|es)?\b|[Gg]edruckt|[Aa]bgedruckt|Abdruck|\bEdit(?:ion|iert|é)|\bEd\.|Imprimé|Édition)|"
    r"(?P<regest>\b(?:Teil)?[Rr]egest(?:en)?\b|\bReg\.(?= ?:)|\bRégeste)|(?P<literatur>\bLit(?:eratur|\.)|Littérature)|"
    r"(?P<verweis>\b[Vv](?:gl|ergl|ergleiche|gI)\b|\b[Ss]iehe\b|\bs\. |\bS\. (?=oben|auch|Nr|a\.)|[Vv]oir|\bcf\.|Bemerkung|Anmerkung|Kopf|¶\S*(?:Orig|Kopie|Abschr|Archiv)|"
    r"\b(?:Or|Kop|Abschr|Orig|Original|Abschrift|Kopie)\b)"
)
NR = r"(?:N(?:r[ns]?|um|o|\b)?[.°]{0,2}|n[.°o]{1,2}) ?"


def role(text: str, at: int) -> str:
    cut = max(text.rfind("¶", 0, at), at - 600, 0)
    for m in reversed(list(ROLE.finditer(text, cut, at))):
        closed, opened = _brackets(text[cut : m.start()], text[m.end() : at])
        if closed:
            continue  # «1289 (Regesten von Einsiedeln S. 141), 1292 (Herrgott III, 549)»
        # «Druck: Weber, Bürgerbuch (Gfr. 75)» is where it is printed, «Regest: Oe. 5 (vgl. Kopp I, 3)» is an aside
        if opened and m.lastgroup in ("druck", "regest") and re.search(r"\d", re.split(r"[;–—]", opened)[-1]):
            return "verweis"
        return m.lastgroup
    return "verweis"


def _brackets(before: str, between: str) -> tuple[bool, str]:
    """Is the bracket the word stands in closed before the citation; and the text up to one opened since and still open."""
    inside = before.count("(") > before.count(")")
    stack: list[int] = []
    for i, c in enumerate(between):
        if c == "(":
            stack.append(i)
        elif c == ")":
            if stack:
                stack.pop()
            elif inside:
                return True, ""
    return False, between[: stack[0]] + " " if stack else ""


# ---------------------------------------------------------------- Quellenwerk
QW = re.compile(
    r"(?<![\w/])(?:QW|Quellenwerk(?: zur Entstehung der Schweiz\w*\.? Eidgenossenschaft)?)[ ,:]{1,2}(?:Abt\. ?|Bd\. ?)?"
    r"(?P<abt>III|II|I|[123])(?:[ ,/]{1,3}|, ?(?:Bd|Teil)\. ?)(?:Bd\. ?|Urk\. ?)?(?P<bd>III|II|I|IV|[1-4])(?:[ ,]{0,2}/ ?(?P<teil>[12]))?(?![\d.]\d)"
)
PAGE_NR = re.compile(
    rf"[ ,;(]{{0,3}}(?:(?:S\. ?|p\. ?)?(?P<p>\d{{1,4}}+)(?: ?[–-] ?\d{{1,4}})?(?: ?ff?\b\.?)?(?: (?:Z\. ?)?\d{{1,2}}\b(?! ?[–-]))?)?"
    rf"[ ,;(]{{0,3}}(?:{NR}(?P<n>\d{{1,4}}+(?: ?[a-d]\b)?))?"
)
MONTH = re.compile(r"\.? ?(?:Jan|Feb|März|Mrz|Apr|Mai|Jun|Jul|Aug|Sept|Okt|Oct|Nov|Dez|Dec)")
# «Nr. 12, 14», «Nr. 12 und 14», and in the notes of QW and QSG also «Nr. 335. 391.», «Nr. 12 A. 3. 45»
MORE = re.compile(
    r"(?P<t>,| und| u\.) ?(?:Nr\. ?)?(?P<n>\d{1,4}(?: ?[a-c]\b(?!\.))?)(?![\d\w]|\.\d)(?! ?[A-Z]?ff)"
)
DOTS = re.compile(
    r"(?P<a> ?A(?:nm)?\. ?\d{1,2})?(?P<t>\.|,| und| u\.) ?(?:Nr\. ?)?(?P<n>\d{1,4})"
    r"(?=[.,;:)]| (?:und|u\.|A\.|Anm\.|f\.|ff\.|¶)| ?¶|\s*$)(?!\.\d)"
)


def _int(nr: str) -> int:
    return int(re.match(r"\d+", nr)[0])


def _more(text: str, end: int, nrs: list[str], dots: bool = False) -> int:
    """The further numbers of a list. They ascend: in «Nr. 243, 1» the 1 is a note, in «Nr. 24 A. 3. 5» so is the 5."""
    at, note = end, False
    while x := MORE.match(text, at) or (DOTS.match(text, at) if dots else None):
        n, at = _int(x["n"]), x.end()
        if n <= 31 and MONTH.match(text, at):
            break  # «Nr. 12 und 24. Februar»
        if n <= min(_int(nrs[-1]), 31) and (note or x["t"] in (",", ".")):
            if x["t"] != ",":
                break
            note = True  # «Nr. 422, 2 und 425»: a note of 422, the list may go on
            continue
        if x.groupdict().get("a") and n < 40:
            break
        nrs.append(x["n"].replace(" ", ""))
        end = at
    return end


def _place(text: str, at: int, bare: str) -> tuple[int | None, tuple[str, ...], int]:
    """Page and numbers after a siglum. `bare`: what a number without a word means (page or nr)."""
    m = PAGE_NR.match(text, at)
    page, nr = m["p"], m["n"]
    if page and not nr and bare == "nr" and not re.search(r"[Sp]\. ?$", text[m.start() : m.start("p")]):
        page, nr = None, page
    if not page and not nr:
        return None, (), at
    end, nrs = m.end(), []
    if nr:
        nrs = [nr.replace(" ", "")]
        end = _more(text, end, nrs)
        s = re.match(r"[ ,]{0,2}S\. ?(\d{1,4})", text[end : end + 12])
        if s and not page:
            page, end = s[1], end + s.end()
    return int(page) if page else None, tuple(nrs), end


def qw(text: str) -> Iterator[Cite]:
    for m in QW.finditer(text):
        a, b = (ROMAN.get(m[g], None) or int(m[g]) for g in ("abt", "bd"))
        abt = "I" * a
        if a == 1 and b == 3:
            vols = {"1": ("QW_I_3a",), "2": ("QW_I_3b",)}.get(m["teil"] or "", ("QW_I_3a", "QW_I_3b"))
        else:
            vols = (f"QW_{abt}_{b}",)
        # the first part counts its charters, «QW I/2, 807»; the others are rolls and texts, cited by page
        page, nrs, end = _place(text, m.end(), "nr" if a == 1 else "page")
        if a == 1 and b == 3 and re.match(r"[, ]{0,2}N ?\d", text[m.end() : end]):
            nrs = (f"N{nrs[0]}", *nrs[1:])  # «QW I, 3, N 72» counts in the supplement
        own = re.match(r" ?S\. ?(\d{1,4})", text[end : end + 8]) if a > 1 and page else None
        if own:  # «QW II 2 35 S. 159»: the number of the roll, then the page
            page, end = int(own[1]), end + own.end()
        yield Cite(m.start(), end, "qw", vols, page, nrs)


# ---------------------------------------------------------------- Quellen zur Schweizer Geschichte
QSG = re.compile(
    r"(?:\bQSG|(?:Q|\bq)uellen (?:z\.|zur) ?Schwei[zt]\w*\.? ?Gesch(?:ichte|\.)?),? ?(?!N\. ?F|NF|Neue)(?:Bd\. ?)?(?P<bd>X{0,2}(?:IX|IV|V?I{0,3})(?![A-Za-z])|\d{1,2}(?!\d))(?!/(?:[IVX]|\d))"
    r"(?:[,/ ]{1,2}(?P<teil>[12I]{1,2})(?=[ ,]{1,2}(?:S\. ?|n[.°]{1,2} ?|Nr\. ?)?\d))?(?:[12₁₂¹²](?= ?\d))?(?: ?\(\d{4}\))?"
)
HU = re.compile(
    r"\b(?:Habsb(?:urg\w*|\.)? ?Urb(?:ar\w*|\.)?|HU\b)(?: ?\(?ed\. Maag\)?)?[ ,:]{0,2}(?:\(?Quellen z\. Schweiz\. Gesch\. XIV\)? ?)?"
    r"(?:Bd\. ?)?(?P<bd>II|I|1|2)(?![A-Za-z\d])[/ ,]{0,2}(?P<teil>[12₁₂](?=[ ,]))?"
)
# vol. 3 holds three editions, each paged from 1: Allerheiligen, Rheinau, Acta Murensia. The digit the citations add is
# sometimes the part, sometimes a note; what the sentence speaks of decides first, then «III, 2, S. 65».
QSG3 = re.compile(r"(?P<p3>Acta (?:Mur|Found|Fund)|\bMuri\b|\bMure\b|Kiem)|(?P<p1>Allerheiligen|Schaffhausen)|(?P<p2>Rheinau)")
QSG3_PART = re.compile(r"III(?:, ?|[ ]?)(?P<t>[123¹²³])(?:[., ]{1,3}(?:besonders )?S\. ?(?P<p>\d{1,3})|(?=[.,]? ?\)))")
QSG_VOL = {n: (f"QSG_AF_{n:02d}",) for n in range(1, 26) if n != 15} | {15: ("QSG_AF_15_1",)}


def qsg(text: str) -> Iterator[Cite]:
    for m in QSG.finditer(text):
        if not m["bd"]:
            continue
        n = int(m["bd"]) if m["bd"].isdigit() else _roman(m["bd"])
        if not n or n > 25 or (n == 15 and (m["teil"] or "1") in ("2", "II")):
            continue
        page, nrs, end = _place(text, m.end(), "page")
        if n == 3:
            page, part, end = _qsg3(text, m.start(), page, end)
            yield Cite(m.start(), end, "qsg", QSG_VOL[n], page, (), part=part)
            continue
        yield Cite(m.start(), end, "qsg", QSG_VOL[n], page, nrs)
    for m in HU.finditer(text):
        two = m["bd"] in ("II", "2")
        if two and (m["teil"] or "1") in ("2", "₂"):
            continue  # vol. 15/2 is not on the site
        page, _, end = _place(text, m.end(), "page")
        if page:
            yield Cite(m.start(), end, "qsg", ("QSG_AF_15_1" if two else "QSG_AF_14",), page)


# Steck/Tobler counts its pages and numbers through both volumes: «Steck und Tobler I 946 30 (Nr. 2105)», «Steck-Tobler, Nr. 628–630»
STECK = re.compile(
    r"(?<![\wäöüß.])S(?:teck|TECK) ?(?:und|u\.|[–/-]) ?T(?:obler|OBLER)\b"
    r"(?:,? ?Akt\w*\.?(?: ?z\w*\.? ?Ge[^;\d]{0,60}?Ref\w*\.?)?)?(?:,? ?1521 ?[–-] ?(?:15)?32)?(?:,? ?(?:Bern )?19[12]\d(?![\d.]))?"
    r"(?:,? ?(?:Bd\. ?)?I{1,2}\b)?"
)


def steck(text: str) -> Iterator[Cite]:
    for m in STECK.finditer(text):
        page, nrs, end = _place(text, m.end(), "page")
        yield Cite(m.start(), end, "smr", ("STECK_TOBLER",), page, nrs)


# Anshelm's chronicle, six volumes each paged from 1: «Anshelm III. 134», «ANSHELM I 115, 177f., 185», «Anshelm I. 270. II. 25»
# The EA and QSG 6 cite the edition of 1825–1833, paged differently: their places are about ten years off in the new one
OLD_ANSHELM = {"QSG_AF_06"}
ANSHELM = re.compile(
    r"(?<![\wäöüß.])A(?:nshelm|NSHELM)s?,?(?: (?:Berner[- ]?)?Chron\w*\.?,?| ?\((?:ed\.|hg\.|hrsg\.)[^)]{0,20}\),?)? ?(?:Bd\. ?)?(?=(?:VI|IV|V|I{1,3}|[1-6])(?![A-Za-z\d]))"
)
_LINE = r"(?:(?:\d?5|[1-4]0) (?=(?:S\. ?)?\d))?"  # a line number of the page, read into the citation: «Anshelm II 35 177»
_YEAR = r"(?: ?\(1\d{3}[^)]{0,6}\))?"
ANSHELM_VOL = re.compile(
    rf"(?:Bd\. ?)?(?P<bd>VI|IV|V|I{{1,3}}|[1-6](?=\. ?\d|, ?S\.))(?![A-Za-z\d])(?: \(1[89]\d\d\))?[., ]{{0,3}}{_LINE}(?:(?:S|p|pag)\.? ?)?(?P<p>\d{{1,3}})(?!\d)"
)
ANSHELM_END = re.compile(rf"(?: ?[-–] ?\d{{1,3}}(?!\d))?(?: ?ff?\b\.?)?{_YEAR}")
ANSHELM_MORE = re.compile(
    rf"{ANSHELM_END.pattern}(?:[,.]| und| u\.) ?(?:S\. ?)?(?P<p>\d{{1,3}})(?!\d|(?!ff?\b)\w|\.? ?(?:Jan|Feb|März|Apr|Mai|Jun|Jul|Aug|Sept|Okt|Nov|Dez))"
)
ANSHELM_NEXT = re.compile(r"[;,. ]{1,3}(?:und |u\. )?(?=(?:VI|IV|V|I{1,3})[., ]{1,3}(?:S\. ?)?\d)")


def anshelm(text: str) -> Iterator[Cite]:
    """One Cite for each page. All of a list begin at the name: works() leaves the place to them."""
    for m in ANSHELM.finditer(text):
        at = m.end()
        while v := ANSHELM_VOL.match(text, at):
            vols = (f"ANSHELM_{ROMAN.get(v['bd']) or int(v['bd'])}",)
            page, at = int(v["p"]), v.end()
            yield Cite(m.start(), ANSHELM_END.match(text, at).end(), "smr", vols, page)
            while (x := ANSHELM_MORE.match(text, at)) and int(x["p"]) > page:  # they ascend; a smaller number is a line or a note
                page, at = int(x["p"]), x.end()
                yield Cite(m.start(), at, "smr", vols, page)
            at = ANSHELM_END.match(text, at).end()
            n = ANSHELM_NEXT.match(text, at)
            if not n:
                break
            at = n.end()


# Hidber counts his summaries through both volumes; the third, never finished, is not on the site
HIDBER = re.compile(
    r"(?<![\wäöüß.])(?:Hidb?er,? ?(?:Schweiz\w*\.? )?(?:Urk\w*\.?-?(?:[Rr]eg\w*\.?)?,? ?)?|Schweiz\w*\.? ?Urk\w*\.?-? ?[Rr]eg\w*\.? ?)(?:(?P<vol>I{1,2}), ?)?"
    r"(?:S\. ?\d+,? ?|\d+, (?=Nr)|\d+ (?=n ?o \d))?(?P<nr>N(?:r|o)?\. ?|n ?o )?(?P<n>\d{1,4})(?![\d/]|[–-]\d{4}| ?ff)"
)
HIDBER_MORE = re.compile(r"(?:[,.]| und| u\.) ?(?:Nr\. ?)?(?P<n>\d{1,4})(?=[.,;:)]| ?$| [–—-]| u\.| und )")
HIDBER_LAST = {"HIDBER_1": 1803, "HIDBER_2": 2874}
HIDBER_PAGES = {"I": 600, "II": 509}


def hidber_volume(nr: int) -> str:
    return next((v for v, last in HIDBER_LAST.items() if 1 <= nr <= last), "")


def hidber(text: str) -> Iterator[Cite]:
    for m in HIDBER.finditer(text):
        nr, at = int(m["n"]), m.end()
        if m["vol"] and not m["nr"] and nr <= HIDBER_PAGES[m["vol"]]:  # «Urkundenregister II, 152»: the page
            yield Cite(m.start(), at, "smr", (f"HIDBER_{len(m['vol'])}",), nr)
            continue
        while vol := hidber_volume(nr):
            yield Cite(m.start(), at, "smr", (vol,), None, (str(nr),))
            x = HIDBER_MORE.match(text, at)
            if not x or not nr < int(x["n"]) <= nr + 200:
                break
            nr, at = int(x["n"]), x.end()


# Justinger, ed. Studer 1871: «Justinger S. 27, 326» (the second in the anonymous chronicle of the same volume), «JUSTINGER 164 N 261»
JUSTINGER = re.compile(
    r"(?<![\wäöüß.])(?:J(?:ustinger|USTINGER)|An(?:on)?\. ?Bern\. ?Chron\.),? ?\(?(?:ed\. ?Studer,? ?)?"
    r"(?:(?P<n>(?:Nr\.|N) ?\d{1,3}) )?(?:[1-4]?[05] (?=S\. ?\d|\d{2,3} f))?(?:S\. ?)?(?P<p>\d{1,3})(?!\d| (?:[Ww]ochen|[Gg]uldin|[Gg]ulden|[Jj]ahre?)\b)"
)
JUSTINGER_END = re.compile(r"(?: ?[-–/] ?\d{1,3}(?!\d))?(?: ?ff?\b\.?)?")
JUSTINGER_MORE = re.compile(
    rf"{JUSTINGER_END.pattern}(?P<t>,|\.| u\.| und)? ?(?:S\. ?)?(?P<p>\d{{1,3}})(?!\d|(?!ff?\b)\w|\. ?(?:Jan|Feb|März|Apr|Mai|Jun|Jul|Aug|Sept|Okt|Nov|Dez))"
)
JUSTINGER_NR = re.compile(r",? ?(?:Nrn?\.|N) ?(?P<n>\d{1,3})(?: ?[–-] ?\d{1,3})?(?:, (?P<m>\d{1,3})(?!\d))?")
JUSTINGER_PAGES = 505


def justinger(text: str) -> Iterator[Cite]:
    for m in JUSTINGER.finditer(text):
        pages, at = [int(m["p"])], m.end()
        while x := JUSTINGER_MORE.match(text, at):
            p = int(x["p"])
            # after a full stop or nothing a small number is the next note or a line
            if not (x["t"] or "").strip(" ").startswith((",", "u")) and (p < 50 or not re.search(r"f\.? ?$", text[at : x.start("p")])):
                break
            pages.append(p)
            at = x.end()
        at = JUSTINGER_END.match(text, at).end()
        nr = JUSTINGER_NR.match(text, at)
        first = re.search(r"\d+", m["n"])[0] if m["n"] else ""
        nrs = tuple(x for x in (nr["n"], nr["m"]) if x) if nr else (first,) if first else ()
        at = nr.end() if nr else at
        if nrs and len(pages) == 1:
            yield Cite(m.start(), at, "smr", ("JUSTINGER",), pages[0], nrs)
            continue
        for p in pages:
            if 0 < p <= JUSTINGER_PAGES:
                yield Cite(m.start(), at, "smr", ("JUSTINGER",), p)


# The EA cite Justinger and Anshelm in their older editions; QSG 20 cites another work of Hidber, two volumes name the man; BE I/1–2 speaks of Justinger the clerk
NOT_MEANT = {"hidber": {"QSG_AF_20", "QSG_NF_IV_1_3_3", "BE_II_8"}, "justinger": {"BE_I_1_und_2"}, "anshelm": OLD_ANSHELM}


def singles(text: str, ed: str, vol: str) -> list[Cite]:
    """Anshelm, Justinger and Hidber by page or number. A work does not cite itself by its name."""
    out: list[Cite] = []
    for name, read_ in (("hidber", hidber), ("justinger", justinger), ("anshelm", anshelm)):
        if vol in NOT_MEANT[name] or (ed == "ea" and name != "hidber") or vol.startswith(name.upper()) and name != "hidber":
            continue
        out += read_(text)
    return out


def _qsg3(text: str, at: int, page: int | None, end: int) -> tuple[int | None, int, int]:
    glued = re.search(r"III(?:\d{1,2}|[¹²³]) (\d{1,3})\b", text[at : end + 8])  # «III8 74»: the 8 is a note
    if glued:
        page, end = int(glued[1]), at + glued.end()
    elif re.search(r"III\d", text[at:end]):
        page = None
    x = None if glued else QSG3_PART.search(text, at, end + 24)
    if x:
        part = {"¹": 1, "²": 2, "³": 3}.get(x["t"]) or int(x["t"])
        return (int(x["p"]) if x["p"] else None), part, max(end, x.end()) if x["p"] else x.end()
    part = 0
    for m in QSG3.finditer(text, max(text.rfind("¶", 0, at), at - 260, 0), at):
        part = int(m.lastgroup[1])
    return (page if part else None), part, end


def _roman(s: str) -> int:
    v = {"I": 1, "V": 5, "X": 10}
    return sum(-v[c] if i + 1 < len(s) and v[s[i + 1]] > v[c] else v[c] for i, c in enumerate(s))


# ---------------------------------------------------------------- Rechtsquellen
SIGLA = {  # «RQ <Ort> <Bd>»: volumes of the series, after ssrq_print/config/ref_sigla.tsv
    "bern i/ii": "BE_I_1_und_2",
    "bern i": "BE_I_1_und_2",
    "bern ii": "BE_I_1_und_2",
    "bern iii": "BE_I_3",
    "bern iv": "BE_I_4.1|BE_I_4.2",
    "bern v": "BE_I_5",
    "bern vi": "BE_I_6.1|BE_I_6.2",
    "bern vii": "BE_I_7.1|BE_I_7.2",
    "bern viii": "BE_I_8.1|BE_I_8.2",
    "bern ix": "BE_I_9.1|BE_I_9.2",
    "bern x": "BE_I_10",
    "bern xi": "BE_I_11",
    "bern xii": "BE_I_12",
    "solothurn i": "SO_I_1",
    "solothurn ii": "SO_I_2",
    "fä i": "AG_II_8",
    "fa i": "AG_II_8",
    "fä ii": "AG_II_9",
    "zug i": "ZG_1.1",
    "zg i": "ZG_1.1",
    "obersimmental": "BE_II_1.1",
    "niedersimmental": "BE_II_1.2",
    "frutigen": "BE_II_2",
    "saanen": "BE_II_3",
    "konolfingen": "BE_II_4",
    "laupen": "BE_II_5",
    "interlaken": "BE_II_6",
    "oberhasli": "BE_II_7",
    "emmental": "BE_II_8",
    "burgdorf": "BE_II_9",
    "oberaargau": "BE_II_10",
    "thun": "BE_II_11",
    "genf i": "GE_1",
    "genf ii": "GE_2",
    "genf iii": "GE_3",
    "genf iv": "GE_4",
}
SSRQ = re.compile(
    r"\bSSRQ,? (?P<lab>(?:AG|AR/AI|BE|FR|GE|GL|GR ?[AB]?|LU|NE|SG|SH|SO|TG|VD ?[A-D]?|VS|ZG|ZH(?: [AN]F)?)[ ,]{1,2}(?:[IV]+(?:[/ ,]{1,2}\d+(?:[./]\d+)*)?|\d+(?:[./]\d+)?))(?![\d])"
)
RQ = re.compile(
    r"\bRQ\.? (?:Bern Stadt (?=[IVX]+\b))?(?P<ort>[A-ZÄÖÜ][a-zäöüA-Z]+(?: Stadt)?)(?:-Unterseen)?(?: (?P<bd>I/II|[IVX]+)(?:/(?P<teil>\d))?(?![A-Za-z]))?"
)


BERN_PART = re.compile(r" (?P<bd>\d)(?:/(?P<t>[12])|, (?P<h>[12])\. Hälfte)(?!\d)")


# further forms, each checked on citations naming page and number (docs/verweisnetz.md)
ROMAN_N = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "1": 1, "2": 2, "3": 3, "4": 4, "5": 5}
MORE_SSRQ = re.compile(
    r"\b(?:SSRQ|RQ),? (?:LU|Luzern) (?P<lu>I{1,2}|[12])/(?P<lub>[1-5])(?![\d.])"
    r"|\bRQ Stadt Luzern,? (?:I|1)\b"
    r"|\bRQ (?:Vogtei Willisau|Vogtei|Willisau),? (?P<wi>I{1,3})\b"
    r"|\bSSRQ,? TG (?:I|1)/(?P<tg>[1-5])(?!\d)"
    r"|\b(?:SSRQ|RQ),? Aargau (?P<ag>I{1,2})/(?P<agb>\d{1,2})(?![\d.])"
    r"|\bSSRQ,? BE (?P<be12>I/1 und 2)\b"
    r"|\bSSRQ,? BE (?P<be8>II/8\.[12])(?!\d)"
)
# inside the volumes of the city of Bern «RQ III 183» is that series; «RQ II⁴ 74» a part of the first edition
STADT_TAIL = re.compile(r"(?:/|\.(?=[12]\.\d))(?P<t>[12])\.?(?= ?\d)|\.(?P<u>[12])(?![\d.])(?! ?\d)|\.(?= ?\d)")
BERN_SHORT = re.compile(r"\bRQ (?P<bd>I{1,3}|IV|VI{0,3}|IX|XI{0,2}|X)(?P<sup>[a-d]|[1-4¹²³⁴]|\^[1-4])?(?= \d)")
SITE_VOL = {"I": 1, "II": 2}


def _more_ssrq(text: str, vol: str) -> Iterator[Cite]:
    for m in MORE_SSRQ.finditer(text):
        page, nrs, end = _place(text, m.end(), "page")
        if m["lu"]:
            v = f"LU_{'I' * ROMAN_N[m['lu']]}_{m['lub']}"
            vols = (v,) if v != "LU_II_2" else ("LU_II_2.1", "LU_II_2.2", "LU_II_2.3")
        elif m["wi"]:
            vols = (f"LU_II_2.{len(m['wi'])}",)
        elif m["tg"]:
            # the site has part 2 of TG I/1–2 and part 5 of TG I/3–5; of the others only the volume
            part = int(m["tg"])
            vols = ("TG_I_1-2",) if part <= 2 else ("TG_I_3-5",)
            if part not in (2, 5):
                page, nrs = None, ()
        elif m["ag"]:
            b = m["agb"]
            vols = ("AG_I_2.1", "AG_I_2.2") if (m["ag"], b) == ("I", "2") else (f"AG_{m['ag']}_{b}",)
        elif m["be12"]:
            vols = ("BE_I_1_und_2",)
        elif m["be8"]:  # a half volume of BE II/8; its pages are not those of the site
            vols, page, nrs = ("BE_II_8",), None, ()
        else:
            vols = ("LU_I_1",)
        yield Cite(m.start(), end, "ssrq", vols, page, nrs)
    if not vol.startswith("BE_I_"):
        return
    for m in BERN_SHORT.finditer(text):
        bd = m["bd"]
        vols = tuple(SIGLA[f"bern {bd.lower()}"].split("|")) if f"bern {bd.lower()}" in SIGLA else ()
        sup = (m["sup"] or "").strip("^").translate(str.maketrans("¹²³⁴", "1234"))
        if not vols:
            continue
        if len(vols) == 2 and sup in ("1", "2"):
            vols = (vols[int(sup) - 1],)
        page, nrs, end = _place(text, m.end(), "page")
        yield Cite(m.start(), end, "ssrq", vols, page, nrs, older=bd in ("I", "II"))


def ssrq(text: str, by_label: dict[str, str], vol: str = "") -> Iterator[Cite]:
    """by_label: the normalised label («lu ii/2.1») -> volume id; vol: the citing volume."""
    yield from _more_ssrq(text, vol)
    for m in SSRQ.finditer(text):
        vol = by_label.get(label_key(m["lab"]))
        page, nrs, end = _place(text, m.end(), "page")
        if vol:
            yield Cite(m.start(), end, "ssrq", (vol,), page, nrs)
    for m in RQ.finditer(text):
        name, bd = m["ort"].replace(" Stadt", "").lower(), m["bd"] or ""
        if "Bern Stadt" in m[0]:  # «RQ Bern Stadt III»: a numeral of two or more letters is read as the place
            name, bd = "bern", bd or m["ort"]
        vol = SIGLA.get(f"{name} {bd.lower()}".strip())
        if not vol:
            continue
        half = BERN_PART.match(text, m.end()) if name == "bern" and bd == "I" else None
        if half:  # «RQ Bern I 4/1, 425»: part I, volume 4/1
            page, nrs, end = _place(text, half.end(), "page")
            yield Cite(m.start(), end, "ssrq", (f"BE_I_{half['bd']}.{half['t'] or half['h']}",), page, nrs)
            continue
        vols, teil, at = vol.split("|"), m["teil"], m.end()
        if "Bern Stadt" in m[0] and (tail := STADT_TAIL.match(text, at)):  # «RQ Bern Stadt IX/1. 317», «III. 89»
            teil, at = teil or tail["t"] or tail["u"], tail.end()
        if teil and len(vols) == 2 and teil in "12":
            vols = [vols[int(teil) - 1]]
        page, nrs, end = _place(text, at, "page")
        # «RQ Bern I» and «II» are the first editions, the site has the joint second one, «RQ Bern I/II»
        yield Cite(m.start(), end, "ssrq", tuple(vols), page, nrs, older=name == "bern" and bd in ("I", "II"))


def label_key(s: str) -> str:
    s = re.sub(r"[ ,]+", " ", s.lower()).replace("ssrq ", "").strip()
    return re.sub(r"(?<=[iv]) (?=\d)", "/", s)


# ---------------------------------------------------------------- the same volume
OWN = re.compile(
    r"(?P<w>\b(?:[Vv]gl|[Vv]ergl|[Ss])\.|\b[Ss]iehe|\b[Oo]ben|\b[Uu]nten|\b[Nn]ach|\bzu|\bin|\bvon|\((?=N))(?P<a>(?: (?:auch|oben|unten|noch|dazu|die|Urk\.|Urkunde))*) ?"
    r"(?:(?:QW )?Bd\. ?(?P<bd>I{1,3}|[123])(?:/(?P<t>[12]))?, ?)?Nrn?\. ?(?P<n>\d{1,4}(?: ?[a-c]\b)?)"
)


def own(text: str, vol: str) -> Iterator[Cite]:
    for m in OWN.finditer(text):
        strong = m["w"].lower().rstrip(".") in ("vgl", "vergl", "s", "siehe", "oben", "unten")
        if not strong:
            continue
        target = vol
        if vol.startswith("HIDBER_"):
            target = hidber_volume(int(re.match(r"\d+", m["n"])[0]))
        elif m["bd"]:
            b = ROMAN.get(m["bd"]) or int(m["bd"])
            if not vol.startswith("QW_I_"):
                continue
            target = {1: "QW_I_1", 2: "QW_I_2", 3: "QW_I_3a"}[b]
        nrs = [m["n"].replace(" ", "")]
        end = _more(text, m.end(), nrs, dots=True)
        yield Cite(m.start(), end, "smr" if target.startswith(("STECK", "HIDBER")) else target.split("_")[0].lower(), (target,), None, tuple(nrs))


# ---------------------------------------------------------------- further works
PLACE = re.compile(
    r"[ ,:(]{0,3}(?:(?:NF|N\. ?F\.|Bd\. ?|Band |Jahrg\. ?|Jg\. ?|T\. ?|vol\. ?)? ?(?:[IVX]+[₁₂₃¹²³\d]?(?![A-Za-z])|\d+)[a-c]?[ ,./)(]{0,3}|(?:S\. ?|p\. ?|Nrn?\.? ?|N[o°]?\.? ?|n[.°]+ ?|Reg\. ?|Anm\. ?|A\. ?|Abt\. ?|Teil )\d+[a-z]?\b(?: ?[–-] ?\d+)?[ ,)]{0,2}|ff?\.[ ,]?)+"
)


@cache
def _works() -> tuple[list[dict], re.Pattern]:
    rows = list(csv.DictReader((ROOT / "config" / "werke.tsv").open(), delimiter="\t"))
    return rows, re.compile("|".join(rf"(?P<k_{r['key']}>(?<![\wäöüß.])(?:{r['muster']}))" for r in rows))


def work_list() -> list[dict]:
    return _works()[0]


# «Fontes IV, 282» after these names, and everywhere in QSG 18, is Böhmer's collection, not the Bernese one
BOEHMER = re.compile(r"B[öoœ]hmer|Neuenburg|N[üu]wenb|Die[ßs]{1,2}enhoven|Ensmingen|Victor|Victring")


def _meant(key: str, text: str, m: re.Match, vol: str) -> str:
    if key == "frb" and m[0] == "Fontes" and (vol == "QSG_AF_18" or BOEHMER.search(text, max(0, m.start() - 60), m.start())):
        return "boehmer"
    if key == "gremaud" and vol == "BE_II_3":  # the Saanen volume cites his charters of Gruyère
        return "gruyere"
    return key


SERIES_ENTRY = re.compile(r"\.? ?(?:Bisher )?\d+ Bde\b")
SIGLUM_DASH = re.compile(r"(?:^|[\s*¶])[A-Z][A-Za-z]{1,7}\d* – $")


def works(text: str, vol: str = "") -> Iterator[Cite]:
    for m in _works()[1].finditer(text):
        p = PLACE.match(text, m.end())
        place = p[0].strip(" ,;(:") if p else ""
        if place.count(")") > place.count("("):  # «(Herrgott III, 748), 1393 (…»: the bracket closes the reference
            place = place[: place.index(")")] if "(" not in place else place.rstrip(")")
        place = place.rstrip(". ,;")
        if SERIES_ENTRY.match(text, m.end()) or SIGLUM_DASH.search(text, 0, m.start()):
            continue  # «JbSG – Jahrbuch … 45 Bde.»: a list of abbreviations describes the series, it cites nothing
        if re.search(r"\d|^[IVX]+$", place):  # a name without a place is a mention, not a reference
            end = m.end() + p[0].find(place) + len(place)
            yield Cite(m.start(), end, "werk", key=_meant(m.lastgroup[2:], text, m, vol), place=place)
