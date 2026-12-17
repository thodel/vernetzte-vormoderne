"""St. Gallen Missiven (dhbern/sg-missiven-data): the edition's person and place registers.

person.xml: persName main/alternative, <birth when> (in this export: the first dated mention, not a birth),
listBibl/bibl/ptr[@type] -> ssrq (per…), histhub, hls, gnd …; place.xml likewise (loc…, coordinates).
"""
from __future__ import annotations

import re

from lxml import etree

from ..common import RAW, document, ids_from_urls, norm_id, person, place
from ..gittree import files
from ..texts import cut, lang, tei_text, xml

NS = {"t": "http://www.tei-c.org/ns/1.0"}
XID = "{http://www.w3.org/XML/1998/namespace}id"
SITE = "https://dhbern.github.io/sg-missiven-data/"
PARSER = etree.XMLParser(recover=True, huge_tree=True)  # the export header has a broken <ref> in <p>


def _t(el, path):
    x = el.find(path, NS)
    return " ".join("".join(x.itertext()).split()) if x is not None else None


def _ids(el) -> dict:
    urls = [p.get("target") or "" for p in el.iterfind(".//t:ptr", NS)]
    ids = ids_from_urls(urls)
    for p in el.iterfind(".//t:ptr", NS):
        t, u = (p.get("type") or "").lower(), p.get("target") or ""
        if t == "ssrq" and (v := norm_id("ssrq", u)):
            ids["ssrq"] = v
        if t == "histhub" and (m := re.search(r"/(\d+)$", u)):
            ids["histhub"] = m.group(1)
    for idno in el.iterfind(".//t:idno", NS):
        t = (idno.get("type") or "").lower()
        if t in ("hls", "gnd", "wikidata", "geonames") and (v := norm_id(t, idno.text or "")):
            ids[t] = v
    return ids


def load():
    raw = RAW / "sg"
    persons, places = [], []
    for el in etree.parse(str(raw / "person" / "person.xml"), PARSER).iterfind(".//t:person", NS):
        pid = el.get(XID)
        main = _t(el, "t:persName[@type='main']") or pid
        alts = [" ".join("".join(x.itertext()).split()) for x in el.iterfind("t:persName[@type='alternative']", NS)]
        alts = [re.sub(r"\s*\(\d{4}[-0-9]*\)$", "", a) for a in alts]
        ys = [int(x) for b in el.iterfind("t:birth", NS) for x in re.findall(r"1\d{3}", b.get("when") or "")]
        ys += [int(x) for b in el.iterfind("t:death", NS) for x in re.findall(r"1\d{3}", b.get("when") or "")]
        num = pid.rsplit("-", 1)[-1]
        persons.append(person("sg", pid, main, forms=alts, years=[min(ys), max(ys)] if ys else None,
                              ids=_ids(el), url=f"{SITE}#/actors/{num}"))
    for el in etree.parse(str(raw / "place" / "place.xml"), PARSER).iterfind(".//t:place", NS):
        lid = el.get(XID)
        main = _t(el, "t:placeName[@type='main']") or lid
        geo = (_t(el, ".//t:geo") or "").replace(",", " ").split()
        num = lid.rsplit("-", 1)[-1]
        places.append(place("sg", lid, main, forms=[_t(el, "t:placeName[@type='full']") or ""],
                            lat=float(geo[0]) if len(geo) == 2 else None, lon=float(geo[1]) if len(geo) == 2 else None,
                            kind=el.get("type"), ids=_ids(el), url=f"{SITE}#/places/{num}"))
    return persons, places


def documents():
    """The edited letters, and the letters of the series read by machine. For the latter title, date, place and regest
    come from a language model that read the machine transcription: marked in `machine`."""
    for pattern in ("data/stasg_missiv_*.xml", "tei_unedited/*.xml"):
        machine = pattern.startswith("tei")
        for path, data in files("sg", pattern):
            root = xml(data)
            lid = path.rsplit("/", 1)[1].removesuffix(".xml")
            who = {}
            for a in root.iterfind(".//t:correspAction", NS):
                names = [tei_text(x) for x in a.iterchildren("{*}persName", "{*}orgName", "{*}name")]
                who[a.get("type")] = ", ".join(n for n in names if n)
            d = root.find(".//t:correspAction[@type='sent']/t:date", NS)
            date_text = " ".join("".join(d.itertext()).split()) if d is not None else None
            when = (d.get("when") or date_text) if d is not None else None
            full = re.match(r"\d{4}-\d\d-\d\d$", when or "")
            year = re.match(r"\d{4}", when or "")
            regest = next((tei_text(a) for a in root.iterfind(".//t:abstract", NS)
                           if (a.get("{http://www.w3.org/XML/1998/namespace}lang") or "de") == "de"), None)
            body = root.find(".//t:body", NS)
            text = tei_text(body) if body is not None else ""
            title = " an ".join(x for x in (who.get("sent"), who.get("received")) if x)
            ident = root.find(".//t:langUsage/t:language", NS)
            yield document("sg", lid, title or _t(root, ".//t:titleStmt/t:title"), date=when if full else None,
                           date_text=date_text, year=int(year.group(0)) if year else None,
                           place=_t(root, ".//t:correspAction[@type='sent']/t:placeName"), regest=cut(regest),
                           lang=lang(ident.get("ident")) if ident is not None else None, kind="Brief",
                           text_kind="wortlaut" if text else "nur regest" if regest else None,
                           machine=["title", "date", "place", "regest", "text"] if machine else [],
                           url=f"{SITE}#/letter/{lid}/1",
                           extra={"no": _t(root, ".//t:titleStmt/t:title"), "edition": not machine}), text
