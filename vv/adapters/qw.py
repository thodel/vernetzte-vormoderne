"""Quellenwerk zur Entstehung der Schweizerischen Eidgenossenschaft (qw_print): documents only, registers come later.

The TEI of every charter, roll and chronicle chapter. In the charters italics are the editors' words (the regest, and
the summary between quotations), upright type is the source.
"""
from __future__ import annotations

import re

from ..common import document
from ..gittree import files
from ..texts import TEI, XID, by_class, cut, guess_lang, html_text, main_of, squeeze, tei_text, xml

SITE = "https://thodel.github.io/qw_print_pages/"
KIND = {"charter": "Urkunde", "urbar": "Urbar", "chapter": "Chronik", "document": "Chronik"}
#: pieces of III/2 and III/4 that are source text and have no TEI; the other pages without TEI are introductions,
#: translations and indexes
NO_TEI = {"QW_III_2": ("herkommen-latein", "herkommen-deutsch", "herkommen-etterlin", "lied-text", "tellenspiel-text"),
          "QW_III_4": ("prologus", "liber-1", "liber-2", "liber-3", "anhang")}


def _italic(el) -> bool:
    return el.tag == f"{TEI}hi" and el.get("rend") == "italic"


def _regest(text_divs: list) -> str:
    """The editors' words of a charter: its italics, up to the first longer stretch of the source."""
    out = []
    for div in text_divs:
        for hi in div.iter(f"{TEI}hi"):
            if _italic(hi):
                out.append(tei_text(hi))
        if out:
            break
    return re.sub(r"(\w)- (?=[a-zäöü])", r"\1", squeeze(" ".join(out)))


def load():
    return [], []


def documents():
    for path, data in files("qw", "v/*/tei/*.xml"):
        root = xml(data)
        div = root.find(f".//{TEI}body/{TEI}div")
        vol, key = path.split("/")[1], path.rsplit("/", 1)[1].removesuffix(".xml")
        head = div.find(f"{TEI}head")
        kind = KIND[div.get("type")]
        d = head.find(f".//{TEI}date") if head is not None else None
        when = (d.get("when") or d.get("from") or d.get("n") or "") if d is not None else ""
        last = (d.get("to") or "")[:4] if d is not None else ""
        divs = [x for x in div.iter(f"{TEI}div") if x.get("type") in ("text", "insert")]
        charter = kind == "Urkunde"
        text = squeeze(" ".join(tei_text(x, skip=_italic if charter or vol == "QW_III_1" else None) for x in divs
                                if x.get("type") == "text"))
        regest = " ".join(tei_text(x) for x in div.iter(f"{TEI}div") if x.get("type") == "regest")
        regest = regest or (_regest(divs) if charter else "")
        words = len(re.findall(r"\w+", text))

        def part(tag, head=head):
            x = head.find(f".//{TEI}{tag}") if head is not None else None
            return tei_text(x) if x is not None else None
        title = part("title") or (cut(regest, 140) if regest else None)
        if org := part("orgName"):
            title = f"{org}: {title}" if title else org
        # shorter than a sentence: only names and formulas are quoted inside the regest
        text_kind = "wortlaut" if words >= (25 if charter else 1) else "nur regest" if regest else None
        yield document("qw", f"{vol}-{key}", title, date=when if re.fullmatch(r"\d{4}-\d\d-\d\d", when) else None,
                       date_text=part("date"), year=int(when[:4]) if when[:4].isdigit() else None,
                       year_to=int(last) if last.isdigit() else None, place=(part("placeName") or "").strip(" .,"),
                       regest=cut(regest), lang=guess_lang(text), kind=kind, text_kind=text_kind,
                       url=f"{SITE}v/{vol}/d/{key}.html",
                       extra={"volume": vol, "no": part("num") or div.get(XID)}), text
    for vol, keys in NO_TEI.items():
        for key in keys:
            for path, data in files("qw", f"v/{vol}/d/{key}.html"):
                page = main_of(data)
                text = " ".join(html_text(x) for x in by_class(page, "TEXT"))
                yield document("qw", f"{vol}-{key}", squeeze(page.findtext(".//h1")), kind="Chronik",
                               lang=guess_lang(text), text_kind="wortlaut", url=SITE + path,
                               extra={"volume": vol}), text
