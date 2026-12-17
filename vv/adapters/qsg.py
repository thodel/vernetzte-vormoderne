"""Quellen zur Schweizer Geschichte, Alte Folge (qsg_print): the joint register of the printed volumes.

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

from ..common import RAW, norm_id, person, place

SITE = "https://thodel.github.io/qsg_print_pages/"
#: Stapfer's correspondence 1789–1842 and the French relations with the Helvetic Republic 1798–1803
SKIP = {"QSG_AF_11", "QSG_AF_12", "QSG_AF_19"}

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


def load():
    persons, places = [], []
    for x in json.loads((RAW / "qsg" / "g" / "register.json").read_text()):
        if x.get("see") or set(x["volumes"]) <= SKIP:
            continue
        link = x.get("link") or {}
        ids, cands = _ids(link)
        common = {"ids": ids, "cands": cands, "years": x.get("years"), "docs": x.get("refs"),
                  "note": x.get("note"), "url": f"{SITE}g/index.html#{x['id']}",
                  "extra": {"volumes": x["volumes"]}}
        if x["type"] == "person":
            name, forms = _person_forms(x)
            persons.append(person("qsg", x["id"], name, forms=forms, birth=str(x.get("born") or ""),
                                  death=str(x.get("died") or ""), **common))
        elif link.get("kind", "place") != "family" and not PEOPLE.search(x["label"]):
            at = [None, None] if link.get("rel") else link.get("at") or [None, None]
            places.append(place("qsg", x["id"], x["label"], forms=x.get("forms"), lat=at[0], lon=at[1],
                                coord_grade=link["conf"] if at[0] is not None else None,
                                kind={"convent": "Kloster"}.get(link.get("kind")), **common))
    return persons, places
