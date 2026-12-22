"""Archive signatures of the documents (issue #4): the same original cited by two editions is the same piece.

Only three sources say where each piece lies, and at the level of the piece: the Quellenwerk (the «tradition» of every
charter), the SSRQ (the section «Überlieferung / Beschreibung» of the print pages) and Königsfelden (the signature is
the title). The EA name the archive only («Staatsarchiv Bern.»), the QSG name a signature for 56 of 1 594 letters; both
give no evidence.

A signature is the archive (kind and canton or place) and the shelfmark in one spelling: «Staats-A. Luzern» and
«StALU», «Stifts-A. St. Gallen D. D. 1. E. 1.» and «StiASG, DD1 E1», «StAArgau: Königsfelden 763» and «StAAG
U.17/0763» come out alike. It counts only

  - with a number in the shelfmark;
  - for a codex (Codex, Band, Kopialbuch, Urbar, Ratsbüchlein …) only with a folio or page;
  - outside parentheses: there the editors cite other pieces, not the witness of this one.

Old and new signature systems (the Quellenwerk's «Staats-A. Luzern, Tr. 143, Nr. 9», the SSRQ's «StALU URK 490/8726»)
are not translated into each other.

  python -m vv.signatures     # -> data/cache/signatures.json {id: [signature, …]} (not in git)"""
from __future__ import annotations

import argparse
import html
import json
import re
from collections import Counter

from vv.common import CACHE, NORM, read_jsonl
from vv.gittree import files
from vv.texts import TEI, squeeze, tei_text, xml

OUT = CACHE / "signatures.json"
CANTON = {"LU": "luzern", "TG": "thurgau", "AG": "aargau", "BE": "bern", "ZH": "zürich", "GR": "graubünden",
          "SZ": "schwyz", "UR": "uri", "OW": "obwalden", "NW": "nidwalden", "ZG": "zug", "GL": "glarus",
          "SO": "solothurn", "BS": "basel", "BL": "basel-landschaft", "SH": "schaffhausen", "SG": "st. gallen",
          "AR": "appenzell", "AI": "appenzell", "FR": "freiburg", "TI": "ticino", "VS": "wallis", "NE": "neuenburg"}
#: the seat of a state archive stands for its canton
SEAT = {"aarau": "aargau", "argau": "aargau", "frauenfeld": "thurgau", "chur": "graubünden", "stans": "nidwalden",
        "sarnen": "obwalden", "altdorf": "uri", "fribourg": "freiburg", "lucern": "luzern", "zurich": "zürich"}
CODES = {"StiASG": "stift:st. gallen", "AEF": "staat:freiburg", "StAArgau": "staat:aargau",
         "StadtARap": "stadt:rapperswil"}
ARCHIVE = re.compile(
    r"\b(?:(?P<code>StiASG|AEF|StAArgau|StadtARap)|StA(?P<cc>[A-Z]{2}))\b"
    r"|\b(?P<kind>Staats-?\s?A(?:rchiv)?\.?|StaatsA|Stifts-?\s?A(?:rchiv)?\.?|StiftsA|Kloster-?\s?A(?:rchiv)?\.?"
    r"|KlosterA|Stadt-?\s?A(?:rchiv)?\.?|StadtA)\s*(?P<place>St\.\s?Gallen|[A-ZÄÖÜ][a-zäöü]+)")
#: where the shelfmark ends: the description of the piece, the next witness or the prints begin
END = re.compile(r"\s(?:Perg|Pap|Pg\b|Orig|Original|Kopie|Abschr|Druck|Regest|Siegel|Vidimus|Entwurf|Konzept"
                 r"|im |in |mit |nach |Dorsual|Rückseite|Rückvermerk|Latein|Deutsch)|[;(|—–]|\.\s+[A-ZÄÖÜ][a-zäöü]{3,}")
CODEX = re.compile(r"\b(cod|codex|bd|band|liber|ms|buch|büchlein|ratsbüchlein|diplomatar\w*|kopialbuch|urbar\w*"
                   r"|missiven|rp|quodlibet|ratsprotokoll\w*)\b")
FOLIO = re.compile(r"\b(fol|f|s|p|bl|pag)\b\.?\s*\d")
NOISE = re.compile(r"\b(nr|no|n°|n|urk|urkunde|urkunden|fasc|fasz|fach|tr|trucke)\b\.?")


def archive(m: re.Match) -> str:
    if m.group("code"):
        return CODES[m.group("code")]
    if m.group("cc"):
        return "staat:" + CANTON.get(m.group("cc"), m.group("cc").lower())
    kind = m.group("kind").lower()
    place = re.sub(r"st\.\s?gallen", "st. gallen", m.group("place").lower())
    if kind.startswith("staat"):
        return "staat:" + SEAT.get(place, place)
    return ("stift:" if kind.startswith(("stift", "kloster")) else "stadt:") + place


def shelfmarks(chunk: str) -> list[str]:
    """The shelfmarks a chunk after the archive names, in one spelling; [] for none that counts."""
    s = chunk.lower().replace(" u. ", " und ")
    if m := re.match(r"\s*königsfelden\s+(\d+[a-z]?(?:\s*(?:und|,)\s*\d+[a-z]?)*)", s):
        return ["u17/" + n.lstrip("0") for n in re.findall(r"\d+[a-z]?", m.group(1))]
    if m := re.match(r"\s*(u|aa)\s*\.?\s*(\d+)\s*/\s*(\d+[a-z]?)(.*)", s):
        s = f"{m.group(1)}{int(m.group(2))}/{m.group(3).lstrip('0')}{m.group(4)}"
    if CODEX.search(s) and not FOLIO.search(s):
        return []
    s = re.sub(r"\b0+(?=\d)", "", NOISE.sub(" ", s))
    out = ""
    for t in re.findall(r"\w+", s):         # numbers stay apart, letters join: «D. D. 1. E. 1.» = «DD1 E1»
        out += ("/" if out[-1:].isdigit() and t[0].isdigit() else "") + t
    return [out] if re.search(r"\d", out) else []


def signatures(note: str) -> set[str]:
    out = set()
    for m in ARCHIVE.finditer(note):
        if note[:m.start()].count("(") > note[:m.start()].count(")"):
            continue
        rest = note[m.end():].lstrip(" ,:.")
        cut = END.search(rest)
        out |= {f"{archive(m)}|{s}" for s in shelfmarks((rest[:cut.start()] if cut else rest)[:80])}
    return out


def _qw() -> dict[str, str]:
    out = {}
    for path, data in files("qw", "v/*/tei/*.xml"):
        div = xml(data).find(f".//{TEI}body/{TEI}div")
        notes = [squeeze(tei_text(x)) for x in div.iter(f"{TEI}div") if x.get("type") == "tradition"]
        if notes:
            vol, key = path.split("/")[1], path.rsplit("/", 1)[1].removesuffix(".xml")
            out[f"qw:{vol}-{key}"] = " | ".join(notes)
    return out


def _ssrq() -> dict[str, str]:
    out = {}
    for path, data in files("ssrq", "v/*/d/*.html"):
        m = re.search(r'<section class="description">(.*?)</section>', data.decode("utf-8", "replace"), re.S)
        if not m:
            continue
        s = re.sub(r'<span class="ln">\d+</span>|<span class="pb".*?</span>|<h2>.*?</h2>', "", m.group(1), flags=re.S)
        s = re.sub(r"-\s*\n\s*", "", html.unescape(re.sub(r"<[^>]+>", "", s)))
        vol, _, name = path[2:].partition("/d/")
        out[f"ssrq:{vol}-{name.removesuffix('.html')}"] = squeeze(s)
    return out


def notes() -> dict[str, str]:
    """The editors' note on where each piece lies, by document id."""
    kf = {d["id"]: d["title"] or "" for d in read_jsonl(NORM / "kf" / "documents.jsonl")}
    return {**_qw(), **_ssrq(), **kf}


def main() -> None:
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args()
    found = {k: sorted(s) for k, v in notes().items() if (s := signatures(v))}
    OUT.write_text(json.dumps(found, ensure_ascii=False, sort_keys=True))
    print(len(found), "documents with a signature", dict(Counter(k.split(":")[0] for k in found)))


if __name__ == "__main__":
    main()
