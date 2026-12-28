"""Eidgenössische Abschiede 1245–1798 (ea_print): documents only, the registers come later.

Most of the collection is the editors' report of a diet, not its wording; text_kind says which. Pieces that only point
to another place in the volumes have no text of their own.
"""
from __future__ import annotations

import json
import re

from ..common import document
from ..gittree import files, one
from ..texts import by_class, guess_lang, html_text, main_of

SITE = "https://thodel.github.io/ea_print_pages/"
KIND = {"edition": "Abschied", "herrschaft": "Herrschaftsartikel", "schirmort": "Herrschaftsartikel",
        "beilagen": "Beilage", "anhang": "Beilage"}

FALSE_YEAR = {"EA_7_1-0494"}  # the year of the treaty that the title names
#: a 3 read as 5: the Quellenwerk prints the same piece with the same day or month (I/2 1584, 1152, 1601; I/3a 90)
MISREAD_YEAR = {"EA_1-0050": (1351, 1331), "EA_1-A0125": (1525, 1323), "EA_1-A0148": (1351, 1331),
                "EA_1-A0157": (1355, 1335)}


def _dates(page) -> tuple[str | None, int | None]:
    """(full date, last year) as the site worked them out from the heading: «(1336-05-12 – 1336-05-16)»."""
    dd = page.xpath('.//dt[text()="Datum"]/following-sibling::dd[1]/span[@class="meta"]')
    found = re.findall(r"\d{4}(?:-\d\d){0,2}", dd[0].text_content()) if dd else []
    return (found[0] if found and len(found[0]) == 10 else None), int(found[-1][:4]) if len(found) > 1 else None


def load():
    return [], []


def documents():
    rows = {f"v/{r[1]}/d/{r[0].split('-', 1)[1]}.html": r for r in json.loads(one("ea", "s/documents.json"))}
    for path, data in files("ea", "v/*/d/*.html"):
        if path not in rows:
            continue
        pid, vol, part, no, year, date, title, _, town, _ = rows[path]
        if year and re.search(rf"\b(?:Seite|S\.) ?{year}\b", date or ""):  # a page number read as a year
            year = None
        if pid in FALSE_YEAR:
            year = None
        page = main_of(data)
        dd = page.xpath('.//dt[text()="Ort"]/following-sibling::dd[1]')
        at = town or (" ".join(dd[0].text_content().split()) if dd else None)
        if at and re.fullmatch(r"[IVXLC]+[a-z]?\.?", at):  # the number of an appendix, read as its place
            at = None
        parts, wording, report = [], False, False
        for ed in page.xpath('.//section[starts-with(@class, "edition")]'):
            items = by_class(ed, "item")
            for it in items:
                kind = set(it.get("class").split())
                if kind & {"verweis", "index", "heading"}:
                    continue
                parts.append(html_text(it))
                wording |= "quelle" in kind
                report |= "quelle" not in kind
            if not items and (t := html_text(ed)):
                parts.append(t)
                wording |= "source" in ed.get("class").split()
                report |= "source" not in ed.get("class").split()
        text = " ".join(p for p in parts if p)
        full, last = _dates(page)
        if pid in MISREAD_YEAR and year == MISREAD_YEAR[pid][0]:
            year, last = MISREAD_YEAR[pid][1], None
            full = full and f"{year}{full[4:]}"
        if full and year and int(full[:4]) != year:
            full = None
        yield document("ea", pid, re.sub(r" \([^()]*\)$", "", title) if at else title, date=full, date_text=date,
                       year=year, year_to=last if last and year and last > year else None, place=at,
                       lang=guess_lang(text), kind=KIND[part], url=SITE + path, extra={"volume": vol, "no": no},
                       text_kind=None if not text else "referat" if report else "wortlaut"), text
