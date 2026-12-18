"""Step 3: the siglum before each candidate, filtered. Reads $SIGLEN_WORK/siglen_roh.pkl, writes siglen_rows.pkl."""
# ruff: noqa: E501, SIM115, E741  (word lists and one-off pickles)

import collections
import os
import pickle
import re
import sys
import unicodedata

S = os.environ.get("SIGLEN_WORK", "data/cache/siglen")  # working files (gitignored)
REPOS = os.path.expanduser("~/Repos")
raw = pickle.load(open(f"{S}/siglen_roh.pkl", "rb"))
abk = pickle.load(open(f"{S}/abk2.pkl", "rb"))
SITE = {
    "ssrq": "https://thodel.github.io/ssrq_print_pages/",
    "qw": "https://thodel.github.io/qw_print_pages/",
    "qsg": "https://thodel.github.io/qsg_print_pages/",
    "ea": "https://thodel.github.io/ea_print_pages/",
}

ABBR = r"[A-ZÄÖÜ][\wäöüßÄÖÜ'’-]{0,14}\."
LOWA = r"[a-zäöü]{1,8}\."
ACR = r"(?=[\wÄÖÜäöü]*[A-ZÄÖÜ][\wÄÖÜäöü]*[A-ZÄÖÜ])[A-ZÄÖÜ][\wÄÖÜäöü/-]{1,11}"
WORD = r"[A-ZÄÖÜ][a-zäöüß]{2,}(?:-[A-ZÄÖÜ][a-zäöüß]+)?"
CONN = r"(?:der|des|d\.|von|v\.|zur|zum|z\.|für|f\.|und|u\.|de|du|di|la|le|in|im)"
TOK = rf"(?:{ACR}|{ABBR}|{LOWA}|{WORD}|{CONN})"
BACK = re.compile(rf"(?<![\wÄÖÜäöüß.])((?:{TOK}(?:[ ,]{{1,2}}|, ?)){{0,6}}{TOK})[,:]? ?$")
LEAD = set(
    [
        "Beschreibung",
        "Überlieferung",
        "Bemerkungen",
        "Anmerkungen",
        "BEMERKUNGEN",
        "BEMERKUNG",
        "Textkritischer",
        "Apparat",
        "Original",
        "Originale",
        "Originals",
        "Editionsvorlage",
        "Ausfertigung",
        "Ausfertigungen",
        "Eintrag",
        "Protokolleintrag",
        "Ratsprotokolleintrag",
        "Registereintrag",
        "Konzept",
        "Konzepte",
        "Entwurf",
        "Kopie:",
        "Kopien:",
        "Regest:",
        "Druck:",
        "Abschriftliche",
        "Auszug",
        "Auszüge",
        "Auszug:",
        "Publié",
        "Imprimé",
        "Edd.",
        "Doppel",
        "Doppel:",
        "Vorlage",
        "Vorlage:",
        "Reg.:",
        "Or.:",
        "Or",
        "Quelle",
        "Quellen",
        "Quelle:",
        "Fundort",
        "Signatur",
        "Signatur:",
        "Best.",
        "Dies.",
        "Vgl.",
        "vgl.",
        "Vergl.",
        "vergl.",
        "Vgl",
        "Dazu",
        "dazu",
        "siehe",
        "s.",
        "S.",
        "Siehe",
        "Druck",
        "Druck:",
        "Drucke",
        "Regest",
        "Regest:",
        "Regesten",
        "Abdruck",
        "Abdr.",
        "Teildruck",
        "Teildr.",
        "In",
        "in",
        "bei",
        "Bei",
        "und",
        "oder",
        "auch",
        "ferner",
        "ebenso",
        "Ebenso",
        "ebd.",
        "Ebd.",
        "ebenda",
        "Ebenda",
        "ibid.",
        "Ibid.",
        "cf.",
        "Cf.",
        "Edition",
        "Ed.",
        "ed.",
        "hg.",
        "Hg.",
        "gedr.",
        "Gedr.",
        "Gedruckt",
        "gedruckt",
        "Original",
        "Kopie",
        "Kopien",
        "Abschrift",
        "Abschriften",
        "Or.",
        "Orig.",
        "Reg.",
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
        "f.",
        "Lit.",
        "Lit.:",
        "Literatur",
        "Literatur:",
        "Edd.",
        "Ed.:",
        "Imprimé",
        "Imprimé:",
        "Publié",
        "publié",
        "Éd.",
        "éd.",
        "voir",
        "Voir",
        "v.",
        "trad.",
        "Trad.",
        "Edito",
        "edito",
        "Edizione",
        "Bibl.",
        "Bibliographie",
        "mit",
        "Mit",
        "sowie",
        "Sowie",
        "als",
        "laut",
        "Laut",
        "gemäss",
        "Gemäss",
        "zit.",
        "Zit.",
        "zitiert",
        "Zitiert",
        "Kopie:",
        "Abschrift:",
        "Fassung",
        "Fassungen",
        "erwähnt",
        "Erwähnt",
    ]
)
STOP = set(
    [
        "ib.",
        "Ib.",
        "ibd.",
        "Ibd.",
        "aaO",
        "aao",
        "Pf.",
        "Pgstr.",
        "Hd.",
        "Cfr.",
        "cc.",
        "Kpf.",
        "Einzelpreis",
        "Subskriptionspreis",
        "Halbleder",
        "Fr.",
        "BEMERKUNGEN",
        "BEMERKUNG",
        "Schill.",
        "Nr.",
        "Nrn.",
        "S.",
        "Art.",
        "Anm.",
        "Bd.",
        "Bde.",
        "Abs.",
        "Ziff.",
        "Zif.",
        "Kap.",
        "Fol.",
        "fol.",
        "Bl.",
        "Taf.",
        "Tafel",
        "Beil.",
        "Beilage",
        "Beilagen",
        "Anh.",
        "Anhang",
        "Bemerkung",
        "Bemerkungen",
        "Bem.",
        "Note",
        "Noten",
        "Stück",
        "Stücke",
        "Seite",
        "Seiten",
        "Zeile",
        "Zeilen",
        "Zeile.",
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
        "Sp.",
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
        "Abtheilung",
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
        "Jahre",
        "Jahr",
        "Jahren",
        "fl.",
        "Gl.",
        "Gld.",
        "lb.",
        "Pfd.",
        "Ct.",
        "Rp.",
        "Fr.",
        "Kr.",
        "Btz.",
        "ß.",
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
        "Mltr.",
        "Mtr.",
        "Titel",
        "Tit.",
        "DM",
        "ISBN",
        "Perg.",
        "Pg.",
        "Pap.",
        "parch.",
        "Papier",
        "Pergament",
        "Ende",
        "Register",
        "Schl.",
        "Sch.",
        "Die",
        "Der",
        "Das",
        "Ein",
        "Eine",
        "Text",
        "Auf",
        "Wie",
        "Vgl.",
        "Das.",
        "das.",
        "Hauptteil",
        "Entwurf",
        "Hand.",
        "Hand",
        "Ammann",
        "Urkunde",
        "Urkunden",
        "Abschnitt",
        "Abschn.",
        "Kopf",
        "Datum",
        "Ort",
        "Art",
        "Überlieferung",
        "Verhandlungen",
        "Anmerkung",
        "Anmerkungen",
        "Tom.",
        "Rubr.",
        "Gr.",
        "cm.",
        "Siegel",
        "Siegel:",
        "Rückvermerk",
        "Dorsualnotiz",
        "Nachtrag",
        "Zusatz",
        "Zusätze",
        "Kapitel",
        "Buch",
        "Lade",
        "Kiste",
        "Schachtel",
        "Trucke",
        "Mappe",
        "Faszikel",
        "Fasz.",
        "Fasc.",
        "Akte",
        "Akten",
        "Urk.",
        "Vorbem.",
        "Satz.",
        "Satzg.",
        "Tr.",
        "Kpf.",
        "Str.",
        "Cap.",
        "cap.",
        "Ann.",
        "Ib.",
        "Ibid.",
        "Ebd.",
        "Daselbst",
        "Dasselbe",
        "Derselbe",
        "Dieselbe",
        "Gest.",
        "Bf.",
        "Ab.",
        "Mt.",
        "HS",
        "Hs.",
        "Ms.",
        "Cod.",
        "Cod",
        "Missive",
        "Missiven",
        "Instruktion",
        "Instruction",
        "Brief",
        "Briefe",
        "Schreiben",
        "Antwort",
        "Bericht",
        "Protokoll",
        "Rodel",
        "Urbar",
        "Jahrzeitbuch",
        "Stadtbuch",
        "Landbuch",
        "Ratsbuch",
        "Rathsbuch",
        "Kopialbuch",
        "Chronik",
        "Geschichte",
        "Archiv",
        "Zürich",
        "Bern",
        "Luzern",
        "Lucern",
        "Basel",
        "Solothurn",
        "Freiburg",
        "Schaffhausen",
        "Uri",
        "Schwyz",
        "Zug",
        "Glarus",
        "Appenzell",
    ]
)
GENERIC = set(
    [
        "Missive",
        "Missiven",
        "Rathsbuch",
        "Ratsbuch",
        "Kopialbuch",
        "Urbar",
        "Stadtbuch",
        "Landbuch",
        "Chronik",
        "Protokoll",
        "Rodel",
        "Jahrzeitbuch",
        "Archiv",
        "Urk.",
        "Akten",
        "Fasz.",
        "Fasc.",
        "Mappe",
        "Cod.",
        "Ms.",
        "Hs.",
        "HS",
        "Absch.",
        "Instructionsbuch",
        "Missivenbuch",
        "Abschiedeband",
    ]
)
MON = re.compile(
    r"^(?:Jan|Febr?|März|Apr|Mai|Juni?|Juli?|Aug|Sept?|Okt|Oct|Nov|Dez|Dec|Jenner|Hornung|Brachmonat|Heumonat|Herbstmonat|Weinmonat|Wintermonat|Christmonat|Januar|Februar|April|August|September|Oktober|October|November|Dezember|December|janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre|gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|dicembre)\.?$",
    re.I,
)
DAY = re.compile(r"^(?:Montag|Dienstag|Mittwoch|Donnerstag|Freitag|Samstag|Sonntag|Sonnabend|Mitwoch|Zinstag|Mentag)$")
ARCHPRE = re.compile(
    r"((?:(?:Staats|Kantons|Stifts|Stadt|Bundes|Landes|Gemeinde|Bürger|Kloster|Pfarr|Familien|Haupt|Kirchen|Spital|Zunft|Korporations)?[Aa]rchiv(?:es)?(?: des Kantons| der Stadt| von| de| d[ie]| cantonales?| communales?| de l'État de)? [A-ZÄÖÜ][\w.'-]+(?: [A-ZÄÖÜa-zäöü][\w.'-]+)?|K\. ?A\. [A-ZÄÖÜ]\w+|St\. ?A\. [A-ZÄÖÜ]\w+|(?:Zentral|Kantons|Stadt|Burger|Stifts|Universitäts)bibliothek [A-ZÄÖÜ]\w+))[.,:]? ?$"
)
YEAR = re.compile(r"1[0-9]\d\d")


def clean(s):
    s = unicodedata.normalize("NFC", s.replace("ſ", "s").replace("’", "'").replace("¶", " "))
    s = re.sub("[\u0300-\u036f]", "", unicodedata.normalize("NFC", s))  # marks that do not compose (uͦ, aͤ)
    return re.sub(r"\s+", " ", s)


# words that occur without a trailing dot are full words: «Zürich.», «werden.» end a sentence, «Absch.» does not
plain, dotted = collections.Counter(), collections.Counter()
for r in raw[::3]:
    c = clean(r[4])
    for w in re.findall(r"\b([A-Za-zÄÖÜäöüß]{3,})\b(?!\.)", c):
        plain[w] += 1
    for w in re.findall(r"\b([A-Za-zÄÖÜäöüß]{3,})\.", c):
        dotted[w] += 1


def fullword(t):
    if not t.endswith("."):
        return False
    return (
        plain[t[:-1]] >= 8
        and plain[t[:-1]] >= dotted[t[:-1]] / 3
        and (len(t) >= 5 or (t[:1].islower() and len(t) >= 4))
    )


def siglum(before):
    b = clean(before).rstrip()
    m = BACK.search(b[-100:])
    if not m:
        return None, None
    toks = re.findall(TOK, m[1])
    pre = b[: len(b) - len(b[-100:]) + m.start(1)]
    while toks and (toks[0] in LEAD or re.fullmatch(CONN, toks[0])):
        toks.pop(0)
    cut = [i for i, x in enumerate(toks[:-1]) if fullword(x) or (x[:1].islower() and x.endswith(".") and len(x) >= 7)]
    if cut:
        pre = pre + " " + " ".join(toks[: cut[-1] + 1])
        toks = toks[cut[-1] + 1 :]
    while toks and (toks[0] in LEAD or re.fullmatch(CONN, toks[0])):
        toks.pop(0)
    cutl = [
        i
        for i, x in enumerate(toks)
        if x
        in (
            "Bemerkungen",
            "Anmerkungen",
            "Beschreibung",
            "Überlieferung",
            "BEMERKUNGEN",
            "BEMERKUNG",
            "Apparat",
            "Textkritischer",
        )
    ]
    if cutl:
        toks = toks[cutl[-1] + 1 :]
    while toks and (toks[0] in LEAD or re.fullmatch(CONN, toks[0])):
        toks.pop(0)
    while len(toks) > 1 and re.fullmatch(r"[IVXLC]+(?:[/.]|\d|[¹²³⁴])?", toks[-1]):
        toks.pop()  # «F. IX», «DIERAUER II»: the volume
    if toks and re.fullmatch(r"[IVXLC]+(?:[/.]|\d|[¹²³⁴])?", toks[-1]):
        return None, None
    if not toks:
        return None, None
    arch = ARCHPRE.search(pre.rstrip(" ,;:/("))
    return " ".join(toks), (arch[1] if arch else None)


def keep(sig, loc, after, ed):
    toks = sig.split()
    last = toks[-1]
    if all(t[:1].islower() for t in toks):
        return "klein"
    if sig in STOP or (len(toks) == 1 and last in STOP and last not in GENERIC):
        return "stop"
    if toks[0] in STOP and toks[0] not in GENERIC and len(toks) <= 2:
        return "stop"
    if any(MON.match(x) or DAY.match(x) for x in toks):
        return "datum"
    if len(toks) == 1 and fullword(last):
        return "satzende"
    if last[:1].islower() and last.endswith(".") and (fullword(last) or len(last) >= 7):
        return "satzende"
    if re.search(r"\b(?:ib|ibd|ibid|ebd|ebenda|daselbst|das)\.|a\. ?a\. ?O|\baao\b|\bloc\. cit", sig, re.I):
        return "rückverweis"
    if last in ("Fr.", "DM", "Pf.", "Kpf.", "Mt.", "Schl.", "Gl.", "Gld.", "lb.", "ß.", "Schill."):
        return "betrag"
    if ed == "ea" and sig == "SSRQ":
        return "rückverweis"
    if toks[0] == "Von" or (
        re.fullmatch(r"[A-ZÄÖÜ][a-zäöüß]+", toks[0]) and len(toks) >= 2 and toks[1][:1].islower() and fullword(last)
    ):
        return "überschrift"
    acr = any(re.fullmatch(ACR, x) for x in toks)
    abbr = any(x.endswith(".") and len(x) > 2 for x in toks)
    roman = re.match(r"(?:Bd\. ?)?[IVX]", loc)
    marker = re.match(r"(?:S\.|Nr\.|N\.|p\.|fol\.|col\.|Sp\.)", loc)
    if YEAR.fullmatch(loc) and (not acr or re.match(r",? ?\d{1,2}\.? ?[A-Za-zä]", after)):
        return "jahr"
    if roman and not (acr or abbr) and not re.match(r"[ ,/.]{1,2}\d", after):
        return "roemisch"
    if not (acr or abbr or roman or marker):
        return "schwach"
    if len(toks) == 1 and re.fullmatch(r"[IVXLC]+\.?", last):
        return "roemisch"
    if len(toks) == 1 and len(last) <= 2 and not marker and not roman:
        return "kurz"
    return None


rows, why = [], collections.Counter()
for ed, vol, pid, title, before, loc, after, near in raw:
    if re.search(
        r"Register|Glossar|Verzeichnis der Sigel|Abkürzungen|Literaturverzeichnis|Index|Indice|Tavole|Inhaltsverzeichnis",
        title,
    ):
        why["registerstück"] += 1
        continue
    sig, arch = siglum(before)
    if not sig:
        why["kein siglum"] += 1
        continue
    if near < len(sig) + 3:
        why["an gelesener stelle"] += 1
        continue
    k = keep(sig, loc, after, ed)
    if k:
        why[k] += 1
        continue
    if re.search(r"\d$", loc):
        mo = re.match(r"\d+", after)
        if mo:
            loc, after = loc + mo[0], after[mo.end() :]
    rows.append((ed, vol, pid, sig, arch, loc, clean(before)[-110:] + "⟦" + loc + "⟧" + clean(after)[:40]))
print(len(raw), "roh;", len(rows), "behalten;", why.most_common(), file=sys.stderr)
pickle.dump(rows, open(f"{S}/siglen_rows.pkl", "wb"))
