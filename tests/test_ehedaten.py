import json

from vv import ehen
from vv.adapters import ehe
from vv.common import NORM, SITE, fold


def row(**kw):
    r = {f"{f}_{w}": "" for f in ("Nachname", "Vorname", "Herkunft", "HLS_Artikel", "GND") for w in ("Mann", "Frau")}
    return r | {"Datum_Von": "1550.01.01"} | kw


def test_entries_of_one_person_meet_over_either_number():
    a, b = row(HLS_Artikel_Mann="10728", GND_Mann="118"), row(GND_Mann="118")
    c = row(HLS_Artikel_Mann="10729")
    assert sorted(len(g) for g in ehe.group([a, b, c, row()])) == [1, 2]


def test_only_identified_persons_enter_the_index():
    ps = [json.loads(x) for x in (NORM / "ehe" / "persons.jsonl").open()]
    assert len(ps) > 400 and all(p["ids"] and p["extra"]["marriages"] for p in ps)


def test_large_names_are_split_and_nothing_is_lost():
    items = [(k, [i]) for i, k in enumerate(["meier"] * 7000 + ["meierhans"] * 10 + ["me"] + ["huber"] * 3)]
    parts = ehen.shards(items)
    assert sum(map(len, parts.values())) == len(items)
    assert len(parts["meier_"]) == 7000 and len(parts["me_"]) == 1 and len(parts["h"]) == 3


def test_every_entry_is_on_the_page_twice():
    d = SITE / "data" / "ehen"
    idx = json.loads((d / "idx.json").read_text())
    assert idx["n"] == 296207 and idx["years"][0] == 1524
    assert {p.stem for p in d.glob("*.json")} == {*idx["files"], "idx"}
    rows = json.loads((d / "meier_.json").read_text())
    assert all(fold(r[0]) == "meier" and r[3] in "mf" for r in rows)
