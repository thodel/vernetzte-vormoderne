"""Quellen zur Schweizer Geschichte, Alte Folge and the free volumes of the Neue Folge (qsg_print): the joint register
of the printed volumes.

Input: data/raw/qsg/g/register.json of the published site, so only volumes that are out of copyright. The
entries are the printed registers' own; their links (HLS, Wikidata, GND, Königsfelden) were matched
automatically by qsg_print and graded there. As with Thun, only a «sicher» link becomes an id of the record;
a «wahrscheinlich» one stays a proposal (`cands`) and can only give an edge, never a merge.

Left out: the volumes on the Helvetic Republic and after (SKIP), entries that only refer to another one, and
families, and people filed under a place. An entry whose link names only the place in it («Basel, Bistum»)
carries no id.
"""
from __future__ import annotations

import json
import re

from ..common import RAW, document, norm_id, person, place
from ..gittree import files, one
from ..texts import by_class, cut, guess_lang, html_text, iso_date, main_of

SITE = "https://thodel.github.io/qsg_print_pages/"
#: Stapfer's correspondence 1789–1842 and the French relations with the Helvetic Republic 1798–1803
SKIP = {"QSG_AF_11", "QSG_AF_12", "QSG_AF_19"}
#: the editors' apparatus, no documents: Paul Schweizer's introduction and the table of values of Bd. 15/2 (registers
#: are left out by their kind)
APPARATUS = {("QSG_AF_15_2", "D"), ("QSG_AF_15_2", "W")}

#: «Schaffhausen, Abt Sigfrid», «Basel, Bischöfe von»: filed under a place by the print, but people
PEOPLE = re.compile(r"(?:^|,\s*)(?:Erzb|B)isch[oö]fe?\b|,\s*(?:König|Kaiser"
                    r"|Herzog(?:in)?|Markgraf(?:en)?|Graf(?:en)?|Abt|Äbte)\b"
                    r"|^Kaiser und Könige|\breges\b")


def _ids(link: dict) -> tuple[dict, list]:
    if not link or link.get("rel"):
        return {}, []
    ids = {"hls": norm_id("hls", link.get("hls")), "gnd": norm_id("gnd", link.get("gnd")),
           "wikidata": norm_id("wikidata", link.get("wd"))}
    if link["kind"] == "person":  # Königsfelden uses the numbers of the SSRQ register of persons
        kf = (link.get("sisters") or {}).get("kf") or []
        ids["ssrq"] = next((norm_id("ssrq", i) for i, _n, grade in kf if grade == link["conf"]), None)
    ids = {k: v for k, v in ids.items() if v}
    if link["conf"] == "sicher":
        return ids, []
    return {}, [{"ids": ids, "grade": "wahrscheinlich", "rule": "qsg_print", "label": link.get("name")}] if ids else []


def _person_forms(x: dict) -> tuple[str, list]:
    """The label, and «Forename Surname» beside «Surname, Forename». Without surname or forename the name goes into
    brackets behind («Albertus (rex)»): the linker then compares it with nobody."""
    label = x["label"]
    if not x.get("surname") or not x.get("fore"):
        head, _, rest = label.partition(",")
        words = head.split()
        rest = ", ".join(t for t in (" ".join(words[1:]), rest.strip()) if t).replace("(", "").replace(")", "")
        return f"{words[0]} ({rest})" if rest and words else head, []
    forms = [f for f in x.get("forms") or [] if "," in f or " " in f]
    if "," in label:
        last, first = (t.strip() for t in label.split(",", 1))
        if first and not re.search(r"[,(\d]", first):
            forms.append(f"{first} {last}")
    return label, forms


def load(source: str = "qsg", register: str = "g/register.json", site: str = SITE):
    persons, places = [], []
    for x in json.loads((RAW / source / register).read_text()):
        if x.get("see") or set(x["volumes"]) <= SKIP:
            continue
        link = x.get("link") or {}
        ids, cands = _ids(link)
        common = {"ids": ids, "cands": cands, "years": x.get("years"), "docs": x.get("refs"),
                  "note": x.get("note"), "url": f"{site}g/index.html#{x['id']}",
                  "extra": {"volumes": x["volumes"]}}
        if x["type"] == "person":
            name, forms = _person_forms(x)
            persons.append(person(source, x["id"], name, forms=forms, birth=str(x.get("born") or ""),
                                  death=str(x.get("died") or ""), **common))
        elif link.get("kind", "place") != "family" and not PEOPLE.search(x["label"]):
            at = [None, None] if link.get("rel") else link.get("at") or [None, None]
            places.append(place(source, x["id"], x["label"], forms=x.get("forms"), lat=at[0], lon=at[1],
                                coord_grade=link["conf"] if at[0] is not None else None,
                                kind={"convent": "Kloster"}.get(link.get("kind")), **common))
    return persons, places


QSG_KIND = {"Prozessakte": "Akte", "Aufzeichnung": "Akte", "Traktat": "Darstellung", "Liste": "Akte",
            "Register": "Andere"}


#: letters to and from Bullinger, and the files of the Swabian War: many are summed up in German, with quotations
SUMMED_UP = {"QSG_AF_20", "QSG_AF_23", "QSG_AF_24", "QSG_AF_25", "STECK_TOBLER"}
NEW_GERMAN = re.compile(r"\b(?:dass|nicht|über|sei|seien|hat|habe|wird|werde|seine[nrms]?|sich|noch|auch|auf|für"
                        r"|ih[mnr]|ist|war|einen?|eine[rms]|diese[rnms]?|dankt|sendet|schreibt|zu|durch|und|von|aus)\b")
OLD_GERMAN = re.compile(r"\b(?:dz|nit|nitt|uff|uf|usz?|sy|syn|sin|sine[nrms]?|ouch|hand|ir|zů|zuo|vnd|unnd|üch|minen?"
                        r"|üwere?[nrms]?|wyter|wir|ich|uns)\b")


def _text_kind(volume: str, text: str) -> str | None:
    """A letter that opens in the editor's German, or whose quotations leave a good part over, is a report."""
    if not text:
        return None
    if volume in SUMMED_UP:
        rest = re.sub(r"[„“«][^“”»„«]{3,}[“”»]", " ", text)  # what is left is the editor's, if anything is quoted
        for part in (rest, text):
            words = part.split()[:25]
            first = " ".join(words)
            new = len(NEW_GERMAN.findall(first))
            if new >= max(2, 0.12 * len(words)) and not OLD_GERMAN.search(first):
                return "referat"
    return "wortlaut"


#: numbers read as a year: «1000» in Waldmann's enfeoffment (15th c.), «1111» in a chapter of a chronicle
FALSE_YEAR = {"QSG_NF_II_1-157", "QSG_NF_I_1-62"}


def _day(vol: str, date: str) -> str:
    """Steck/Tobler print the month first, the year stands in the heading: «Januar 14 [1527]» -> «14. Januar 1527»."""
    m = re.fullmatch(r"([A-ZÄ][a-zä]+) (\d{1,2}) \[(1\d{3})\]", date or "") if vol == "STECK_TOBLER" else None
    return f"{m[2]}. {m[1]} {m[3]}" if m else date


def documents(source: str = "qsg", site: str = SITE):
    """The pieces of the printed volumes; the same volumes are left out as in the register (SKIP)."""
    page = one(source, "s/stuecke.html").decode()
    vols = list(json.loads(re.search(r"VOLS\s*=\s*(\{.*?\})\s*[;<]", page, re.S).group(1)))
    rows = {}
    for v, key, no, date, year, at, title, regest, kind in json.loads(one(source, "s/stuecke.json")):
        # Abt. IV (Barth's bibliography) lists titles of books, no documents; nor are registers and apparatus
        if vols[v] in SKIP or vols[v].startswith("QSG_NF_IV_") or kind == "Register" or (vols[v], key) in APPARATUS:
            continue
        rows[f"v/{vols[v]}/d/{key}.html"] = (vols[v], key, no, date, year, at, title, regest, kind)
    for path, data in files(source, "v/*/d/*.html"):
        if path not in rows:
            continue
        vol, key, no, date, year, at, title, regest, kind = rows[path]
        if f"{vol}-{key}" in FALSE_YEAR:
            year = None
        text = " ".join(html_text(x) for x in by_class(main_of(data), "TEXT"))
        # a mere date line below a printed summary is no text
        text_kind = _text_kind(vol, "" if regest and len(text.split()) < 8 else text)
        yield document(source, f"{vol}-{key}", title, date=iso_date(_day(vol, date), year or None), date_text=date,
                       year=year or None, place=at.strip(" ().,"), regest=cut(regest), lang=guess_lang(text),
                       kind=QSG_KIND.get(kind, kind), url=site + path, extra={"volume": vol, "no": no},
                       text_kind=text_kind or ("nur regest" if regest else None)), text
