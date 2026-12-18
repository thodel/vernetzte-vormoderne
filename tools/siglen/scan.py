"""Step 1: every place-like locator (Band, Seite, Nr.) in the four editions that no reader of vv/refs/read.py covers,
with the text before it. Reads the current state of the site checkouts, not the commits pinned in config/verweise.toml."""
# ruff: noqa: E501, SIM115, E741  (word lists and one-off pickles)

import pickle
import re
import subprocess
import sys

from vv.refs import collect, read, text
from vv.refs import pieces as _P
from vv.refs.pieces import load

STAND = {}
for _e in ("ssrq", "qw", "qsg", "ea"):  # the current state of each site, not the pin of the network
    _path = _P.REPOS / _P.CONFIG["editionen"][_e]["repo"].split("/")[1]
    _P.CONFIG["editionen"][_e]["commit"] = STAND[_e] = subprocess.run(
        ["git", "-C", str(_path), "rev-parse", "HEAD"], capture_output=True, text=True
    ).stdout.strip()
EDS = ("ssrq", "qw", "qsg", "ea")
for e in EDS:
    collect.EDS[e] = load(e)
LABELS = {read.label_key(v): k for k, v in collect.EDS["ssrq"].labels.items()}

ABBR = r"[A-ZÄÖÜ][\wäöüßÄÖÜ’'-]{0,14}\."
LOWA = r"[a-zäöü]{1,7}\."
ACR = r"(?=[\wÄÖÜäöü]*[A-ZÄÖÜ][\wÄÖÜäöü]*[A-ZÄÖÜ])[A-ZÄÖÜ][\wÄÖÜäöü]{1,11}"
WORD = r"[A-ZÄÖÜ][a-zäöüß]{2,}"
CONN = r"(?:der|des|d\.|von|v\.|zur|zum|z\.|für|f\.|und|u\.|de|du|di|la|le|des)"
TOK = rf"(?:{ACR}|{ABBR}|{LOWA}|{WORD}|{CONN})"
BACK = re.compile(rf"(?<![\wÄÖÜäöüß.])((?:{TOK}[ ,]{{1,2}}){{0,5}}{TOK}),? ?$")
LOC = re.compile(
    r"(?<![\w.])(?:(?:Bd\.|Bde?\.|vol\.|t\.|tom\.) ?)?(?:[IVX]{1,5}(?![\w])|\d{1,4}(?![\d]))|(?<![\w])(?:S\.|Nr\.|N\.|p\.|fol\.|col\.|Sp\.) ?\d"
)
STOPLEAD = set(
    [
        "Vgl.",
        "vgl.",
        "Vergl.",
        "vergl.",
        "dazu",
        "siehe",
        "s.",
        "S.",
        "Siehe",
        "Druck",
        "Druck:",
        "Regest",
        "Regest:",
        "Regesten",
        "Abdruck",
        "Abdr.",
        "Teildruck",
        "in",
        "In",
        "bei",
        "Bei",
        "und",
        "oder",
        "auch",
        "ferner",
        "ebenso",
        "ebd.",
        "Ebd.",
        "ebenda",
        "Ebenda",
        "ibid.",
        "Ibid.",
        "a.",
        "aO",
        "aaO",
        "cf.",
        "Cf.",
        "Edition",
        "Ed.",
        "ed.",
        "hg.",
        "Hg.",
        "gedr.",
        "Gedr.",
        "gedruckt",
        "Original",
        "Kopie",
        "Abschrift",
        "Or.",
        "Orig.",
        "Reg.",
        "vgl",
        "Vgl",
        "Dazu",
        "Zu",
        "zu",
        "nach",
        "Nach",
        "im",
        "Im",
        "am",
        "Am",
        "vom",
        "Vom",
        "des",
        "der",
        "die",
        "das",
        "den",
        "dem",
        "ein",
        "eine",
        "von",
        "u.",
        "und,",
        "f.",
    ]
)
STOP = set(
    [
        "Titel",
        "DM",
        "ISBN",
        "Fr.",
        "Perg.",
        "Pg.",
        "Pap.",
        "parch.",
        "Papier",
        "Pergament",
        "erw.",
        "ca.",
        "ff.",
        "ib.",
        "ibid.",
        "F.",
        "Mt.",
        "ici.",
        "etc.",
        "A.",
        "O.",
        "t.",
        "c.",
        "al.",
        "mod.",
        "art.",
        "bzw.",
        "nov.",
        "fr.",
        "Hd.",
        "Arm.",
        "Pf.",
        "sol.",
        "Gld.",
        "inbegr.",
        "Ende",
        "Register",
        "Tit.",
        "Schl.",
        "Sch.",
        "Mltr.",
        "Die",
        "Der",
        "Das",
        "Ein",
        "Eine",
        "Nr.",
        "Nrn.",
        "S.",
        "Art.",
        "Anm.",
        "Bd.",
        "Bde.",
        "Abs.",
        "Ziff.",
        "Kap.",
        "Jahr",
        "Jahre",
        "Jahren",
        "Fol.",
        "fol.",
        "Bl.",
        "Tafel",
        "Taf.",
        "Beil.",
        "Beilage",
        "Anh.",
        "Anhang",
        "Abschied",
        "Abschiede",
        "Bemerkung",
        "Bemerkungen",
        "Note",
        "Noten",
        "Stück",
        "Stücke",
        "Seite",
        "Seiten",
        "Zeile",
        "Zeilen",
        "Z.",
        "Lit.",
        "Litt.",
        "Punkt",
        "Ziffer",
        "Artikel",
        "Absatz",
        "Paragraph",
        "Pag.",
        "pag.",
        "Vers",
        "Spalte",
        "No.",
        "no.",
        "N.",
        "Nro.",
        "Num.",
        "Band",
        "Teil",
        "Theil",
        "Abth.",
        "Abt.",
        "Hälfte",
        "Lieferung",
        "Heft",
        "Jh.",
        "Jahrh.",
        "Jahrhundert",
        "Uhr",
        "Mann",
        "Gulden",
        "Pfund",
        "Kronen",
        "Batzen",
        "Schilling",
        "Pfennig",
        "Mark",
        "Stunden",
        "Tage",
        "Wochen",
        "Monate",
        "fl.",
        "Gl.",
        "lb.",
        "Pfd.",
        "Ct.",
        "Rp.",
        "Fr.",
        "Kr.",
        "Btz.",
        "ß.",
        "d.",
        "Sgl.",
        "Mütt",
        "Malter",
        "Viertel",
        "Juchart",
        "Tagwen",
        "Klafter",
        "Fuss",
        "Schuh",
        "Ellen",
        "Mass",
        "Saum",
        "Eimer",
        "Fass",
        "Stunde",
    ]
)
MON = re.compile(
    r"^(?:Jan|Febr?|März|Apr|Mai|Juni?|Juli?|Aug|Sept?|Okt|Oct|Nov|Dez|Dec|Jenner|Hornung|Brachmonat|Heumonat|Herbstmonat|Weinmonat|Wintermonat|Christmonat|Januar|Februar|April|August|September|Oktober|October|November|Dezember|December)\.?$"
)
DAY = re.compile(r"^(?:Montag|Dienstag|Mittwoch|Donnerstag|Freitag|Samstag|Sonntag|Sonnabend|Mitwoch|Zinstag)$")


def norm(s):
    s = s.replace("ſ", "s").replace("’", "'")
    s = re.sub(r"\s+", " ", s).strip(" ,;:")
    return s


def candidates(t):
    for m in LOC.finditer(t):
        a = m.start()
        w = t[max(0, a - 90) : a]
        b = BACK.search(w)
        if not b:
            continue
        toks = re.findall(rf"{TOK}", b[1])
        # trim leading words that only lead in
        while toks and (toks[0] in STOPLEAD or re.fullmatch(CONN, toks[0])):
            toks.pop(0)
        if not toks:
            continue
        # a sentence ends inside: keep what follows the last ending
        cut = [i for i, x in enumerate(toks[:-1]) if re.fullmatch(r"[a-zäöüß]{4,}\.|[A-ZÄÖÜ][a-zäöüß]{5,}\.", x)]
        if cut:
            toks = toks[cut[-1] + 1 :]
        if not toks:
            continue
        sig = " ".join(toks)
        start = a - len(w) + b.start(1) + b[1].find(toks[0])
        yield start, m.end(), sig, t[a : m.end()]


def keep(sig, loc, after):
    toks = sig.split()
    if re.fullmatch(r"[a-zäöüß]{4,}\.|[A-ZÄÖÜ][a-zäöüß]{5,}\.", toks[-1]):
        return False  # «werden. 3.», «Lucern. 2»
    if re.fullmatch(r"\d+", loc) and re.match(r"\.\s+[A-ZÄÖÜ]", after):
        return False  # an enumeration
    if re.fullmatch(r"R?BEMERKUNG(?:EN)?|[A-ZÄÖÜ]{6,}", toks[0]):
        return False
    last = toks[-1]
    if sig in STOP or last in STOP or toks[0] in STOP:
        return False
    if any(MON.match(x) or DAY.match(x) for x in toks):
        return False
    strong = any(re.fullmatch(ACR, x) or (x.endswith(".") and len(x) > 2 and x not in STOP) for x in toks)
    roman = re.match(r"(?:Bd\. ?)?[IVX]", loc)
    if roman and not strong and not re.match(r"[ ,/.]{1,2}\d", after):
        return False  # «König Heinrich VII», «der VII Orte»
    marker = re.match(r"(?:S\.|Nr\.|N\.|p\.|fol\.|col\.|Sp\.)", loc)
    year = re.fullmatch(r"1[0-9]\d\d", loc)
    if year and not strong:
        return False
    if not (strong or roman or marker):
        return False
    return not (len(toks) == 1 and re.fullmatch(r"[IVX]+\.?", last))


PRE = re.compile(r"([A-ZÄÖÜ][\wÄÖÜäöüß'’/-]*\.?|[a-zäöü]{1,8}\.)[,:]? ?[(]?$")
PRESTOP = {
    "S.",
    "Nr.",
    "Art.",
    "Anm.",
    "Bd.",
    "Bde.",
    "Abs.",
    "Ziff.",
    "N.",
    "No.",
    "Nro.",
    "p.",
    "fol.",
    "Bl.",
    "Kap.",
    "Titel",
    "Jahr",
    "Jahre",
    "Zeile",
    "Z.",
    "Taf.",
    "Sp.",
    "Abt.",
    "Heft",
    "Seite",
    "Seiten",
    "Tafel",
    "Punkt",
    "Stück",
    "Nrn.",
    "Jh.",
    "Jahrh.",
    "um",
    "vom",
    "am",
    "im",
    "den",
    "der",
    "die",
}


def scan(ed):
    """Raw candidates: every place-like locator not covered by a reader, with 120 characters before it."""
    e = collect.EDS[ed]
    out = []
    for p in e.pieces.values():
        if p.path.startswith("e/"):
            continue
        page = text.parse((e.root / p.path).read_text())
        t = page.text
        cov = [(a, b) for a, b, *_ in page.links]
        cites = []
        if ed != "ea":
            cites += read.qw(t)
        if ed in ("ssrq", "qw", "qsg"):
            cites += read.qsg(t)
            cites += read.ssrq(t, LABELS, p.vol)
        if ed in ("qw", "qsg"):
            cites += read.own(t, p.vol)
        cites += read.works(t, p.vol)
        cov += [(c.start, c.end) for c in cites]
        cov.sort()
        import bisect

        [y for x, y in cov]
        for m in LOC.finditer(t):
            a, b = m.start(), m.end()
            k = bisect.bisect_left(cov, (b, 0))
            if any(x < b and y > a for x, y in cov[max(0, k - 30) : k]):
                continue
            near = max([y for x, y in cov[max(0, k - 30) : k] if y <= a], default=-999)
            pre = t[max(0, a - 120) : a]
            mm = PRE.search(pre)
            if not mm or mm[1] in PRESTOP:
                continue
            out.append((ed, p.vol, p.id, p.title or "", pre, t[a:b], t[b : b + 60], a - near))
    return out


if __name__ == "__main__":  # raw rows: ed, vol, piece, title, before, loc, after, distance to the last read citation
    rows = []
    for ed in EDS:
        r = scan(ed)
        print(ed, len(r), file=sys.stderr, flush=True)
        rows += r
    pickle.dump(rows, open(sys.argv[1], "wb"))
