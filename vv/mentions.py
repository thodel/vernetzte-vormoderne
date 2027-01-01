"""Which documents name which person or place of the joint index: the filter «Person oder Ort» of the document map (#7).

Every source says it in its own way; only what the source itself assigns is used, nothing is looked up by name:

  ssrq       register entries with their pieces (r/data/*: D = {volume: [piece ids]})
  kf         persName/placeName @ref in the documents (per…, loc…)
  sg         persName/orgName/placeName @ref in the letters; in the letters read by machine the tags are a model's
  thun       the automatic register: letters of each entry
  chor       the automatic registers: entries of each name and place
  turm       the automatic registers: entries of each person and place
  still      the automatic registers: protocols of each person and place
  bullinger  persName/placeName @ref in the letters: correspondents and persons named in the text
  qsg        the printed registers give pages: a page counts for the piece on it; if more pieces share the page, for
             those whose text has the entry's first word

EA and QW deliver no register yet, so their documents are found by no person or place.

  python -m vv.mentions   -> data/cache/mentions.json  {record id: [document ids]}"""
from __future__ import annotations

import json
import re
from collections import defaultdict

from lxml import etree

from vv.common import CACHE, NORM, RAW, fold, read_jsonl
from vv.gittree import files

OUT = CACHE / "mentions.json"
TEXTS = RAW / "texts"
NS = {"t": "http://www.tei-c.org/ns/1.0"}
REF = re.compile(r'<(?:persName|orgName|placeName)\b[^>]*\bref="([^"]+)"')


def ssrq(add) -> None:
    for kind in ("persons", "places"):
        for f in sorted((RAW / "ssrq" / "r" / "data").glob(f"{kind}-*.json")):
            for cid, c in json.loads(f.read_text()).items():
                for pieces in c["D"].values():
                    for p in pieces:
                        add(f"ssrq:{cid}", f"ssrq:{p}")


def kf(add) -> None:
    for f in sorted((RAW / "kf" / "docs").glob("*.xml")):
        for el in etree.parse(str(f)).iterfind(".//t:*[@ref]", NS):
            if el.tag.endswith(("persName", "placeName")):
                for r in re.findall(r"(?:per|loc)\d{6}", el.get("ref")):
                    add(f"kf:{r}", f"kf:{f.stem}")


def tagged(source: str, patterns: tuple[str, ...], record) -> None:
    """Letters in TEI whose names carry the id of the source's register."""
    def run(add):
        for pattern in patterns:
            for path, data in files(source, pattern):
                doc = f"{source}:{path.rsplit('/', 1)[1].removesuffix('.xml')}"
                for ref in REF.findall(data.decode("utf-8", "replace")):
                    for r in ref.split():
                        if rid := record(r.lstrip("#")):
                            add(f"{source}:{rid}", doc)
    return run


def thun(add) -> None:
    for kind in ("persons", "places"):
        for rid, e in json.loads((RAW / "thun" / "registers" / f"{kind}.json").read_text())["entries"].items():
            for letter in e.get("letters") or []:
                add(f"thun:{rid}", f"thun:{letter}")


def turm(add) -> None:
    for rid, p in json.loads((RAW / "turm" / "register" / "personen_register.json").read_text())["persons"].items():
        for entry in p.get("entries") or []:
            add(f"turm:{rid}", f"turm:{entry}")
    orte = json.loads((RAW / "turm" / "register" / "orte.json").read_text())
    for entry, a, b in orte["entries"]:
        for i in {*a, *b}:
            add(f"turm:{orte['places'][i]['id'].replace(':', '-')}", f"turm:{entry}")


def chor(add) -> None:
    for r in read_jsonl(NORM / "chor" / "persons.jsonl"):
        for d in r["extra"]["docs"]:
            add(r["id"], f"chor:{d}")
    orte = json.loads((RAW / "chor" / "register" / "orte.json").read_text())
    for entry, a, b in orte["entries"]:
        for i in {*a, *b}:
            add(f"chor:{orte['places'][i]['id'].replace(':', '-')}", f"chor:{entry}")


def still(add) -> None:
    for kind in ("persons", "places"):
        for r in read_jsonl(NORM / "still" / f"{kind}.jsonl"):
            for d in r["extra"]["docs"]:
                add(r["id"], f"still:{d}")


def qsg(add) -> None:
    """Register references are pages. A page belongs to the pieces that begin on it and to the one that runs on; where
    that is more than one, only the pieces whose text has the entry's first word count (data/raw/texts, local only)."""
    on_page = {}
    for path, data in files("qsg", "v/*/pages.json"):
        vol, current = path.split("/")[1], []
        for page in json.loads(data)["pages"]:
            starting = [f"qsg:{vol}-{d[0]}" for d in page.get("d") or []]
            on_page[vol, page["i"]] = current[-1:] + starting if starting else current[-1:]
            current = starting or current
    text = {r["id"]: fold(r["text"]) for r in read_jsonl(TEXTS / "qsg.jsonl")}
    for _, data in files("qsg", "g/data/*.json"):
        for rid, entry in json.loads(data).items():
            for printed in entry[0]:
                word = fold(re.split(r"[,(]", printed[3])[0]).split(" ")[0]
                for _, url in printed[4]:
                    if m := re.search(r"v/(QSG_(?:AF|NF)_[\w]+)/p\.html#(\d+)", url):
                        docs = on_page.get((m.group(1), int(m.group(2))), [])
                        for doc in docs:
                            if len(docs) == 1 or (len(word) > 3 and word in text.get(doc, "")):
                                add(f"qsg:{rid}", doc)


def smr(add) -> None:
    """Steck/Tobler's registers give the numbers of the pieces, so every reference leads to one."""
    for _, data in files("smr", "g/data/*.json"):
        for rid, entry in json.loads(data).items():
            for printed in entry[0]:
                for _, url in printed[4]:
                    if m := re.search(r"v/(\w+)/d/([\w.-]+)\.html", url or ""):
                        add(f"smr:{rid}", f"smr:{m[1]}-{m[2]}")


READERS = {
    "ssrq": ssrq, "kf": kf, "thun": thun, "turm": turm, "qsg": qsg, "smr": smr, "still": still, "chor": chor,
    "sg": tagged("sg", ("data/stasg_missiv_*.xml", "tei_unedited/*.xml"),
                 lambda r: r if r.startswith("stadtasg-") else None),
    "bullinger": tagged("bullinger", ("data/letters/*.xml",),
                        lambda r: r.upper() if re.fullmatch(r"[pP]\d+", r) else r.lower() if re.fullmatch(r"[lL]\d+", r)
                        else None),
}


def build() -> dict[str, list[str]]:
    docs = {d["id"] for s in READERS for d in read_jsonl(NORM / s / "documents.jsonl")}
    records = {r["id"] for s in READERS for k in ("persons", "places") if (NORM / s / f"{k}.jsonl").exists()
               for r in read_jsonl(NORM / s / f"{k}.jsonl")}
    out, missed = defaultdict(set), defaultdict(int)

    def add(record: str, doc: str) -> None:
        if record in records and doc in docs:
            out[record].add(doc)
        else:
            missed[record.split(":")[0]] += 1
    for name, read in READERS.items():
        before = sum(map(len, out.values()))
        read(add)
        print(f"{name}: {sum(map(len, out.values())) - before} mentions ({missed[name]} without record or document)",
              flush=True)
    found = {k: sorted(v) for k, v in sorted(out.items())}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(found, separators=(",", ":")))
    return found


if __name__ == "__main__":
    build()
