"""Bullinger Digital (bullinger-digital/bullinger-korpus-tei): the person and place index, and the letters
(CMIF) for years, roles and places of writing. CMIF names persons by GND only, so letters count for the
persons with a GND number.
"""
from __future__ import annotations

import re
from collections import defaultdict

from lxml import etree

from ..common import RAW, document, norm_id, person, place
from ..gittree import files
from ..texts import lang, tei_text, xml

NS = {"t": "http://www.tei-c.org/ns/1.0"}
XID = "{http://www.w3.org/XML/1998/namespace}id"
SITE = "https://www.bullinger-digital.ch/"


def _name(pn) -> str:
    sur = pn.findtext("t:surname", default="", namespaces=NS).strip()
    fore = pn.findtext("t:forename", default="", namespaces=NS).strip()
    return f"{fore} {sur}".strip() or " ".join("".join(pn.itertext()).split())


def _letters(raw):
    """gnd -> {n, years, roles, places}"""
    acc = defaultdict(lambda: {"n": 0, "years": [], "roles": set(), "places": set()})
    tree = etree.parse(str(raw / "data" / "cmif" / "bullinger-korpus-cmif.xml"))
    for cd in tree.iterfind(".//t:correspDesc", NS):
        when = cd.find(".//t:correspAction[@type='sent']/t:date", NS)
        y = int(m.group(0)) if when is not None and (m := re.search(r"1[45]\d\d", when.get("when") or "")) else None
        where = cd.findtext(".//t:correspAction[@type='sent']/t:placeName", namespaces=NS)
        for act in cd.iterfind("t:correspAction", NS):
            for pn in act.iterfind("t:persName", NS):
                g = norm_id("gnd", pn.get("ref") or "") if "d-nb.info" in (pn.get("ref") or "") else None
                if not g:
                    continue
                a = acc[g]
                a["n"] += 1
                a["roles"].add("sender" if act.get("type") == "sent" else "recipient")
                if y:
                    a["years"].append(y)
                if where and act.get("type") == "sent":
                    a["places"].add(where)
    return acc


def load():
    raw = RAW / "bullinger"
    letters = _letters(raw)
    persons, places = [], []
    for el in etree.parse(str(raw / "data" / "index" / "persons.xml")).iterfind(".//t:person", NS):
        pid = el.get(XID)
        main = el.find("t:persName[@type='main']", NS)
        name = _name(main) if main is not None else pid
        forms = [_name(p) for p in el.iterfind("t:persName[@type='alias']", NS)]
        ids = {"bullinger": pid}
        for idno in el.iterfind("t:idno", NS):
            st = (idno.get("subtype") or idno.get("type") or "").lower()
            if st in ("gnd", "hls") and (v := norm_id(st, idno.text or "")):
                ids[st] = v
        lt = letters.get(ids.get("gnd", ""), {})
        ys = lt.get("years") or []
        persons.append(person("bullinger", pid, name, forms=forms, ids=ids, docs=lt.get("n", 0),
                              years=[min(ys), max(ys)] if ys else None, roles=sorted(lt.get("roles", [])),
                              places=sorted(lt.get("places", [])), url=f"{SITE}persons/{pid}"))
    for el in etree.parse(str(raw / "data" / "index" / "localities.xml")).iterfind(".//t:place", NS):
        lid = el.get(XID)
        name = el.findtext("t:settlement", namespaces=NS) or el.findtext("t:district", namespaces=NS) or lid
        geo = (el.findtext(".//t:geo", namespaces=NS) or "").split()
        ids = {}
        for idno in el.iterfind("t:idno", NS):
            st = (idno.get("subtype") or "").lower()
            if st == "geonames" and (m := re.search(r"(\d+)", idno.text or "")):
                ids["geonames"] = m.group(1)
        places.append(place("bullinger", lid, name.strip(), lat=float(geo[0]) if len(geo) == 2 else None,
                            lon=float(geo[1]) if len(geo) == 2 else None, ids=ids,
                            kind=el.findtext("t:country", namespaces=NS), url=f"{SITE}localities/{lid}"))
    return persons, places


def documents():
    """The letters and their enclosures, without the corpus' mere pointers («Verweis», «Hinweis»).

    The text is evaluated but not passed on (decided 17.12.2026): the record names the correspondents with the corpus'
    own index of persons, date, place and link. No title, regest or text of the edition goes into the list."""
    names = {p["local_id"]: p["name"] for p in load()[0]}
    raw = etree.parse(str(RAW / "bullinger" / "data" / "index" / "localities.xml"))
    where = {el.get(XID): el.findtext("t:settlement", namespaces=NS) for el in raw.iterfind(".//t:place", NS)}
    where = {k.lower(): v for k, v in where.items()}
    names = {k.lower(): v for k, v in names.items()}
    for path, data in files("bullinger", "data/letters/*.xml"):
        root = xml(data)
        if root.get("type") not in ("Brief", "Beilage"):
            continue
        lid = path.rsplit("/", 1)[1].removesuffix(".xml")
        who, at, d = {}, None, None
        for a in root.iterfind(".//t:correspDesc/t:correspAction", NS):
            who[a.get("type")] = ", ".join(filter(None, (names.get((p.get("ref") or "").lower())
                                                         for p in a.iterfind("t:persName", NS))))
            if a.get("type") == "sent":
                d = a.find("t:date", NS)
                pn = a.find("t:placeName", NS)
                at = where.get((pn.get("ref") or "").lower()) if pn is not None else None
        when = (d.get("when") or "") if d is not None else ""
        first = when or ((d.get("notBefore") or d.get("notAfter") or "") if d is not None else "")
        last = (d.get("notAfter") or "") if d is not None else ""
        body = root.find(".//t:body", NS)
        text = tei_text(body) if body is not None else ""
        if text.startswith("[Keine Transkription"):
            text = ""
        langs = sorted(root.iterfind(".//t:langUsage/t:language", NS), key=lambda x: -float(x.get("usage") or 0))
        has_regest = any(tei_text(p) for p in root.iterfind(".//t:summary", NS))
        yield document("bullinger", lid, " an ".join(x for x in (who.get("sent"), who.get("received")) if x),
                       date=when if re.fullmatch(r"\d{4}-\d\d-\d\d", when) else None,
                       date_text=when or "/".join(x for x in (first, last) if x),
                       year=int(first[:4]) if first[:4].isdigit() else None,
                       year_to=int(last[:4]) if last[:4].isdigit() else None, place=at,
                       lang=lang(langs[0].get("ident")) if langs else None,
                       kind="Brief" if root.get("type") == "Brief" else "Beilage",
                       text_kind="wortlaut" if text else "nur regest" if has_regest else None,
                       machine=["text"] if root.get("source") == "HTR" else [], url=f"{SITE}letter/{lid}"), text
