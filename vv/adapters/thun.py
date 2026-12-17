"""Thun Missiven (dhbern/thun-missiven-data): the register generated automatically from the tagging.

Nothing in it is an editor's assertion. Its candidates (HLS, SSRQ, Königsfelden, Wikidata) are graded
«sicher» / «wahrscheinlich» / «möglich» by St. Gallen's measured rules. Only a «sicher» candidate becomes an
id of the record; the others stay proposals (`cands`), which the linker turns into «possibly the same»
edges, never into a merge (docs/verknuepfung.md).
"""
from __future__ import annotations

import csv
import json

from ..common import RAW, document, norm_id, person, place
from ..gittree import one
from ..texts import cut

SITE = "https://dhbern.github.io/thun-missiven-data/"
SCHEMES = ("hls", "ssrq", "gnd", "wikidata")


def _split(cands: list) -> tuple[dict, list]:
    ids, rest = {}, []
    for c in cands or []:
        cid = {s: norm_id(s, str(c[s])) for s in SCHEMES if c.get(s)}
        cid = {k: v for k, v in cid.items() if v}
        if not cid:
            continue
        if c.get("grade") == "sicher" and not ids:
            ids = cid
        else:
            rest.append({"ids": cid, "grade": c.get("grade") or "möglich", "rule": c.get("rule"),
                         "label": c.get("label")})
    return ids, rest


def load():
    raw = RAW / "thun" / "registers"
    persons, places = [], []
    for pid, e in json.loads((raw / "persons.json").read_text())["entries"].items():
        ids, cands = _split(e.get("candidates"))
        roles = sorted((e.get("roles") or {}).keys())
        persons.append(person("thun", pid, e["name"], forms=[f for f, _ in e.get("forms") or []],
                              years=e.get("years"), roles=roles, ids=ids, cands=cands,
                              docs=len(e.get("letters") or []), url=f"{SITE}#/names/{pid}"))
    for lid, e in json.loads((raw / "places.json").read_text())["entries"].items():
        ids, cands = _split(e.get("candidates"))
        geo = e.get("geo") or [None, None]
        places.append(place("thun", lid, e["name"], forms=[f for f, _ in e.get("forms") or []],
                            lat=geo[0], lon=geo[1], coord_grade=e.get("geo_grade"), ids=ids, cands=cands,
                            docs=len(e.get("letters") or []), years=e.get("years"), url=f"{SITE}#/places/{lid}"))
    return persons, places


def documents():
    """Every letter, read by machine only. Dates are those the repository read by rule from the date line
    (dates/dates.jsonl); title, place and regest are a language model's draft."""
    def rows(path, key):
        return {r[key]: r for r in (json.loads(x) for x in one("thun", path).decode().splitlines() if x.strip())}
    pages = {}
    for name in ("gemini-4-argon", "joint-qwen3.8"):  # the joint reading where there is one
        pages |= {k: r["text"] for k, r in rows(f"readings/{name}.jsonl", "key").items() if r.get("text", "").strip()}
    drafts, dates = rows("regests/drafts.jsonl", "id"), rows("dates/dates.jsonl", "id")
    table = one("thun", "readings/letters.tsv").decode().splitlines()
    for r in csv.DictReader(table, delimiter="\t"):
        dr, dt = drafts.get(r["id"], {}), dates.get(r["id"], {})
        draft = dr.get("draft") or {}
        text = "\n".join(pages[k] for k in r["pages"].split(";") if k in pages)
        yield document("thun", r["id"], dr.get("heading") or r["title"], date=dt.get("date"),
                       date_text=dt.get("date_text"), year=dt.get("year"), place=draft.get("place"),
                       regest=cut(draft.get("regest")), lang="de", kind="Brief",
                       text_kind="wortlaut" if text else None, machine=["title", "date", "place", "regest", "text"],
                       url=f"{SITE}#/letter/{r['id']}/1", extra={"no": r["title"]}), text
