"""Königsfelden (Staatsarchiv Aargau, Zenodo 10.5281/zenodo.10950031, CC BY 4.0).

The registers use the ids of the SSRQ person and place database (per…, loc…): a Königsfelden person and
an SSRQ register entry with the same id are the same person by the editors' own assignment.
Input: data/raw/kf/registers/{people,places}.xml, data/raw/kf/docs/*.xml (persName/@ref, origDate/@when).
"""
from __future__ import annotations

import re
from collections import defaultdict

from lxml import etree

from ..common import RAW, document, norm_id, person, place
from ..texts import cut, guess_lang, lang, tei_text, xml

NS = {"t": "http://www.tei-c.org/ns/1.0", "xml": "http://www.w3.org/XML/1998/namespace"}
XID = "{http://www.w3.org/XML/1998/namespace}id"
SITE = "https://koenigsfelden.sources-online.org/"


def _txt(el, path):
    x = el.find(path, NS)
    return " ".join("".join(x.itertext()).split()) if x is not None else None


def _year(s: str | None) -> int | None:
    m = re.search(r"(1[0-9]{3})", s or "")
    return int(m.group(1)) if m else None


def _mentions(raw):
    """id -> (number of documents, [first, last] year)"""
    docs, years = defaultdict(set), defaultdict(list)
    for f in sorted((raw / "docs").glob("*.xml")):
        tree = etree.parse(str(f))
        d = tree.find(".//t:origDate", NS)
        y = _year(d.get("when") or d.get("notBefore") or "".join(d.itertext())) if d is not None else None
        for el in tree.iterfind(".//t:persName[@ref]", NS):
            for r in re.findall(r"(per\d{6}|loc\d{6})", el.get("ref")):
                docs[r].add(f.stem)
                if y:
                    years[r].append(y)
        for el in tree.iterfind(".//t:placeName[@ref]", NS):
            for r in re.findall(r"(loc\d{6})", el.get("ref")):
                docs[r].add(f.stem)
                if y:
                    years[r].append(y)
    return {k: (len(v), [min(years[k]), max(years[k])] if years[k] else None) for k, v in docs.items()}


#: the coordinates contradict region and ids of the same entry: Staretschwil AG near Vienna, Kirchberg BE in Alsace,
#: Esslingen am Neckar at Esslingen ZH
FALSE_COORDINATES = {"loc012341", "loc001250", "loc006590"}


def load():
    raw = RAW / "kf"
    seen = _mentions(raw)
    persons, places = [], []
    for el in etree.parse(str(raw / "registers" / "people.xml")).iterfind(".//t:person", NS):
        pid = el.get(XID)
        name = _txt(el, "t:persName[@type='main']") or _txt(el, "t:persName") or pid
        first = el.find("t:event/t:label", NS)
        ev = el.find("t:event", NS)
        n, yrs = seen.get(pid, (0, None))
        if not yrs and ev is not None and first is not None and first.text == "Ersterwähnung":
            y = _year(ev.get("when-custom") or ev.get("when"))
            yrs = [y, y] if y else None
        ids = {"ssrq": pid}
        for idno in el.iterfind(".//t:idno", NS):
            t = (idno.get("type") or "").lower()
            if t in ("hls", "gnd", "wikidata"):
                ids[t] = norm_id(t, idno.text or "")
        persons.append(person("kf", pid, name, occupation=_txt(el, "t:occupation"), birth=_txt(el, "t:birth"),
                              death=_txt(el, "t:death"), years=yrs, docs=n, ids={k: v for k, v in ids.items() if v},
                              url=f"{SITE}"))
    for el in etree.parse(str(raw / "registers" / "places.xml")).iterfind(".//t:place", NS):
        lid = el.get(XID)
        name = _txt(el, "t:placeName[@xml:lang='deu']") or _txt(el, "t:placeName") or lid
        geo = (_txt(el, ".//t:geo") or "").split()
        ids = {"ssrq": lid}
        for idno in el.iterfind(".//t:idno", NS):
            t = (idno.get("type") or "").lower()
            if t in ("hls", "gnd", "wikidata", "geonames"):
                ids[t] = norm_id(t, idno.text or "")
        if lid in FALSE_COORDINATES:
            geo = []
        n, yrs = seen.get(lid, (0, None))
        places.append(place("kf", lid, name, lat=float(geo[0]) if len(geo) == 2 else None,
                            lon=float(geo[1]) if len(geo) == 2 else None, kind=_txt(el, "t:note[@type='type']"),
                            ids={k: v for k, v in ids.items() if v}, docs=n, years=yrs, url=SITE))
    return persons, places


def _aside(el) -> bool:
    """Marginal numbers and the later notes on the back of a charter are no part of its text."""
    return el.get("type") == "marginal" or (el.get("rend") or "").startswith(("dorsual", "Nummerierung", "StAAG"))


def documents():
    """Every transcribed document, copies in the cartularies included: a copy is a document of its own."""
    for f in sorted((RAW / "kf" / "docs").glob("*.xml")):
        root = xml(f.read_bytes())
        body = root.find(".//t:body", NS)
        text = tei_text(body, skip=_aside) if body is not None else ""
        d = root.find(".//t:origDate", NS)
        when = d.get("when") if d is not None else None
        date_text = " ".join("".join(d.itertext()).split()) if d is not None else None
        if when and re.fullmatch(r"\d{4}", date_text or ""):  # «1329» is given as when="1329-01-01"
            when = None
        first, last = (_year(d.get("from") or when or date_text), _year(d.get("to"))) if d is not None else (None, None)
        regest = next((t for s in root.iterfind(".//t:summary", NS) if (t := tei_text(s))), None)
        at = _txt(root, ".//t:origPlace")
        yield document("kf", f.stem, _txt(root, ".//t:titleStmt/t:title"), date=when, date_text=date_text, year=first,
                       year_to=last, place=None if re.fullmatch(r"(?i)o\.? ?o\.?", at or "") else at,
                       regest=cut(regest),
                       lang=lang(_txt(root, ".//t:textLang")) or guess_lang(text),
                       kind="Urkunde" if f.stem.startswith("U-") else "Akte",
                       text_kind="wortlaut" if text else "nur regest" if regest else None,
                       url=f"{SITE}data/docs/{f.stem}.xml"), text
