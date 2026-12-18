"""Step 4: one row per siglum and one per siglum and volume, with proposals from the printed lists (abk2.pkl),
config/werke.tsv and the QW sigla table. Writes $SIGLEN_WORK/konkordanz.pkl."""
# ruff: noqa: E501, SIM115, E741  (word lists and one-off pickles)

import collections
import csv
import os
import pickle
import random
import re

S = os.environ.get("SIGLEN_WORK", "data/cache/siglen")  # working files (gitignored)
rows = pickle.load(open(f"{S}/siglen_rows.pkl", "rb"))
abk = pickle.load(open(f"{S}/abk2.pkl", "rb"))
SITE = {
    "ssrq": "https://thodel.github.io/ssrq_print_pages/",
    "qw": "https://thodel.github.io/qw_print_pages/",
    "qsg": "https://thodel.github.io/qsg_print_pages/",
    "ea": "https://thodel.github.io/ea_print_pages/",
}
WT = "."


def nk(s):
    return re.sub(r"[^0-9a-zäöüß]", "", s.lower())


# ---- known works: werke.tsv (Verweisnetz) and the QW sigla table
werke = list(csv.DictReader(open(f"{WT}/config/werke.tsv"), delimiter="\t"))
qws = [
    r
    for r in csv.DictReader(
        (
            l
            for l in open(
                os.path.join(os.environ.get("VV_REPOS", os.path.expanduser("~/Repos")), "qw_print/config/sigla.tsv")
            )
            if not l.startswith("#")
        ),
        delimiter="\t",
    )
]
EDITIONS = [
    (
        r"(?:Eidg\. ?|Amtl\. ?)?(?:EA|E\. ?A\.|Absch\.|Abschiede)$|Eidg\. Absch|Eidgen(?:össische)? Abschiede",
        "EA – Amtliche Sammlung der älteren Eidgenössischen Abschiede (im Netz)",
    ),
    (r"(?:SSRQ|SDS|FDS|RQ|Rqu\.|RQu|Rechtsquellen)\b", "SSRQ – Sammlung Schweizerischer Rechtsquellen (im Netz)"),
    (r"QW\b|Quellenwerk", "QW – Quellenwerk zur Entstehung der Schweizerischen Eidgenossenschaft (im Netz)"),
    (
        r"QSG|QSchwG|Quellen z(?:ur|\.) Schweizer(?:\.|ischen)? ?Gesch",
        "QSG – Quellen zur Schweizer Geschichte (im Netz)",
    ),
]


def known(sig, loc):
    for rx, t in EDITIONS:
        if re.match(rx, sig):
            return t, "Edition im Verweisnetz"
    for w in werke:
        try:
            if re.match(rf"(?:{w['muster']})", sig + " " + loc):
                return f"{w['key']}: {w['titel']}", "werke.tsv"
        except re.error:
            pass
    for q in qws:
        try:
            if re.match(rf"(?:{q['match']})", sig):
                return f"{q['title']}", f"QW-Siglen ({q['source']})"
        except re.error:
            pass
    return None, None


# ---- printed lists per volume
lists = {}
for vol, L in abk.items():
    d = {"abk": {}, "kurz": {}, "autor": collections.defaultdict(list)}
    for kind, a, b, head, pg in L:
        if kind == "abk":
            ak = a.replace(".", "").replace(" ", "")
            if not re.search(r"[A-Za-zÄÖÜäöü]", a) or re.fullmatch(r"[IVXLC]+\.?", a) or re.match(r"\d", b):
                continue
            if len(ak) > 8 and not re.search(r"\.", a) and not re.fullmatch(r"(?=.*[a-z])(?=.*[A-Z].*[A-Z]).+", ak):
                continue
            d["abk"].setdefault(ak if len(ak) <= 4 else nk(a), (f"{a} = {b}", f"{vol}, PDF-S. {pg + 1} ({head})"))
        else:
            m = re.search(r"\(([^()]{2,70})\)\s*\.?$", b)
            if m:
                d["kurz"].setdefault(nk(m[1]), (b, f"{vol}, PDF-S. {pg + 1} ({head})"))
            a2 = re.match(r"([A-ZÄÖÜ][\wäöüß'-]+(?:[ -][A-ZÄÖÜ][\wäöüß'-]+)?),", b)
            if a2:
                d["autor"][nk(a2[1])].append((b, f"{vol}, PDF-S. {pg + 1} ({head})"))
    lists[vol] = d


def printed(sig, vol):
    d = lists.get(vol)
    if not d:
        return None
    k = nk(sig)
    ks = sig.replace(".", "").replace(" ", "")
    if len(ks) <= 4:
        if ks in d["abk"]:
            return d["abk"][ks]
    elif k in d["abk"]:
        return d["abk"][k]
    if k in d["kurz"]:
        return d["kurz"][k]
    first = nk(re.split(r"[ ,]", sig)[0])
    cand = d["autor"].get(first, [])
    if len(sig.split()) > 1 and cand:
        rest = [nk(x)[:5] for x in sig.split()[1:] if len(nk(x)) >= 4]
        c2 = [c for c in cand if all(r in nk(c[0]) for r in rest)]
        if c2:
            return c2[0]
    if len(cand) == 1:
        return cand[0]
    if len(cand) > 1:
        return (
            "; ".join(c[0][:90] for c in cand[:3]) + (" …" if len(cand) > 3 else ""),
            cand[0][1] + f" ({len(cand)} Einträge)",
        )
    return None


ARCH = re.compile(
    r"archiv|Archiv|Archives|\bSt(?:a|adt|dt|i|ifts)?-?A\w*|\b(?:Bürger|Burger|Gde|OG|Kreis|Ko|Kirch|Pfarr|Kl|Bi|Dom|Kap)A\b|\b(?:GA|BAZug|KAZug|BAT|BAB|GLA|TLA|HHStA|LAA|AEF|AEG|AEV|ACV|AVL|AC|AASM|KBAR|KbAG|ZBZ|ZBL|BSB|UBH|BBB|KBL|StiAPf|StiASG|URK|COD|AKT)\b|Bibl|\bZB\w*|\bKB[A-Z]\w*|\bMs\.|\bCod\.|\bHs\.|Fasz|Fasc|Mappe|Kopialbuch|Urbar|Rathsbuch|Ratsbuch|Missiv|Instruc|Instruk|Abschiedeband|Landbuch|Landb\.|Protokoll|\bRP\b|\bRM\b|\bGRP\b|\bLGP\b|Akten|\bAKT\b|\bURK\b|\bCOD\b|Allg\. Absch|Absch\. Bd|Gest\.|Urk\. ?$|Tom\.|Rubr\.|Mandat|Manual"
)
DRUCK = re.compile(
    r"\bUB\b|Urkundenbuch|Urk\.-?[Bb]|Reg\.|Regest|Chron|Gesch|Mitt|Jahrb|Jb\.|Anz\.|Zeitschr|Ztschr|\bZ[A-Z]|Monumenta|\bMGH|\bMG\b|Quellen|\bRQ|\bSDS|\bSSRQ|Atlas|Lex|\bHLS|\bDHS|\bHBLS|Idiot|Wb\.|Wörterb|Sammlung|Samml|Archiv f|Arch\. f|Neujahrsbl|Taschenb|Beitr|Studien|Helv|Fontes|Codex|Cod\. dipl|Chart|Monuments|Mémoires|\bMDR\b|Recueil|Documents|Weistümer|Urkunden\b|Rechtsquellen|Rechtsgesch|Stammtaf|Geschlechterbuch|Taf\.|Kunstdenkm|KDM|KDGR|Bündner|Necr"
)


def category(sig, ed, pid, arch, res):
    if ed == "ea" and sig in ("Absch.",) and not arch:
        return "intern: Abschied-Nr. im selben EA-Band"
    if arch or ARCH.search(sig):
        return "Archiv/Handschrift"
    if res or DRUCK.search(sig):
        return "Druck/Literatur"
    if re.fullmatch(r"[A-ZÄÖÜ][a-zäöüß]+(?:[- ][A-ZÄÖÜ][a-zäöüß]+)?", sig):
        return "Kurztitel (Autor)"
    return "unklar"


# ---- group
groups = collections.defaultdict(list)
for r in rows:
    ed, vol, pid, sig, arch, loc, ctx = r
    key = nk(sig)
    if arch:
        key = nk(arch) + "|" + key
    if ed == "ea" and sig == "Absch." and not arch:
        key = "ea-intern|absch"
    groups[key].append(r)


def url(ed, pid):
    vol, _, rest = pid.partition("/")
    return f"{SITE[ed]}v/{vol}/d/{rest}.html" if rest else f"{SITE[ed]}v/{vol}/"


random.seed(7)
main, byvol = [], []
for key, L in groups.items():
    sigs = collections.Counter(r[3] for r in L)
    archs = collections.Counter(r[4] for r in L if r[4])
    sig = sigs.most_common(1)[0][0]
    arch = archs.most_common(1)[0][0] if archs else ""
    eds = collections.Counter(r[0] for r in L)
    vols = collections.Counter(r[1] for r in L)
    pieces = {r[2] for r in L}
    props = collections.Counter()
    per = {}
    for v in vols:
        p = printed(sig, v)
        if p:
            props[p] += vols[v]
            per[v] = p
    kn, kns = known(sig, L[0][5])
    res, src = props.most_common(1)[0][0] if props else (None, None)
    if not res and kn:
        res, src = kn, kns
    cat = category(sig, L[0][0], L[0][2], arch, res or kn)
    ex = random.sample(L, min(3, len(L)))
    main.append(
        {
            "Sigle": sig,
            "Archiv/Ort davor": arch,
            "Varianten": " | ".join(s for s, _ in sigs.most_common(6) if s != sig),
            "Stellen": len(L),
            "Stücke": len(pieces),
            "Bände": len(vols),
            "Editionen": ", ".join(f"{e.upper()} {n}" for e, n in eds.most_common()),
            "Hauptbände": ", ".join(f"{v} ({n})" for v, n in vols.most_common(6)),
            "Kategorie (Vorschlag)": cat,
            "Auflösung (Vorschlag)": res or "",
            "Quelle des Vorschlags": src or "",
            "Vorschläge abweichend": len(props) - 1 if len(props) > 1 else "",
            "Bekanntes Werk": kn or "",
            "Zitierform (Beispiele)": " | ".join(sorted({re.sub(r"\d", "9", r[5]) for r in L})[:4]),
            "Beispiel 1": ex[0][6],
            "Link 1": url(ex[0][0], ex[0][2]),
            "Beispiel 2": ex[1][6] if len(ex) > 1 else "",
            "Link 2": url(ex[1][0], ex[1][2]) if len(ex) > 1 else "",
            "Beispiel 3": ex[2][6] if len(ex) > 2 else "",
            "Link 3": url(ex[2][0], ex[2][2]) if len(ex) > 2 else "",
            # to fill in
            "Auflösung": "",
            "Art": "",
            "gilt für Bände": "",
            "Digitalisat (URL)": "",
            "Plattform": "",
            "Zielschema (Band/Seite/Nr. → URL)": "",
            "Priorität": "",
            "Bemerkung": "",
            "_key": key,
        }
    )
    for v, n in vols.items():
        e = next(r for r in L if r[1] == v)
        byvol.append(
            {
                "Sigle": sig,
                "Archiv/Ort davor": arch,
                "Band": v,
                "Edition": e[0].upper(),
                "Stellen": n,
                "Auflösung laut Band": per.get(v, ("", ""))[0],
                "Fundort": per.get(v, ("", ""))[1],
                "Beispiel": e[6],
                "Link": url(e[0], e[2]),
                "Auflösung (für diesen Band)": "",
                "_key": key,
            }
        )
main.sort(key=lambda r: (-r["Stellen"], r["Sigle"]))
order = {r["_key"]: i for i, r in enumerate(main)}
for i, r in enumerate(main, 1):
    r["Nr."] = i
byvol.sort(key=lambda r: (order[r["_key"]], -r["Stellen"]))
for r in byvol:
    r["Nr."] = main[order[r["_key"]]]["Nr."]
pickle.dump((main, byvol), open(f"{S}/konkordanz.pkl", "wb"))
print(len(main), "Siglen;", sum(1 for r in main if r["Stellen"] >= 3), "mit ≥3 Stellen;", len(byvol), "Sigle×Band")
print(collections.Counter(r["Kategorie (Vorschlag)"] for r in main if r["Stellen"] >= 3))
print(sum(1 for r in main if r["Stellen"] >= 3 and r["Auflösung (Vorschlag)"]), "mit Vorschlag (≥3)")
