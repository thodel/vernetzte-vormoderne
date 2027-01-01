"""vv.pfarreien: which court entries name a parish, and with what grade."""
import csv
import json
import tempfile
import unittest
from pathlib import Path

from vv import pfarreien as P

CONF = {"trub": {"name": "Trub", "orte": {"gg25:908": "Trub"}, "gemeinden": ["Trub"], "nachbarn": ["Langnau"]},
        "kallnach": {"name": "Kallnach", "orte": {"gg25:304": "Kallnach", "K": "Niederried"}, "gemeinden": ["Kallnach"], "nachbarn": []}}
FARMS = [{"gemeinde": "Trub", "name": n} for n in ("Fankhaus", "Hinter Fankhaus", "Goldbach")]


def run(entries, single=""):
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        for s in ("entries", "taxonomy"):
            (root / s).mkdir()
        (root / "entries" / "entries.jsonl").write_text("\n".join(json.dumps({"regest": "x", **e}) for e in entries), encoding="utf-8")
        (root / "taxonomy" / "orte_eintrag.tsv").write_text("eintrag\tname\tort\tstufe\tbeleg\n" + single, encoding="utf-8")
        return [(r["pfarrei"], r["eintrag"], r["ort"], r["stufe"]) for r in P.collect("turm", root, CONF, FARMS)]


class Rules(unittest.TestCase):
    def setUp(self):
        self.old, P.namesakes = P.namesakes, lambda home: {"fankhaus": set(), "goldbach": {"Goldbach - Lützelflüh"}}

    def tearDown(self):
        P.namesakes = self.old

    def test_parish(self):
        self.assertEqual(run([{"id": "a", "orte": ["Trub"]}]), [("trub", "a", "Trub", "sicher")])

    def test_farm_alone_is_nothing(self):
        self.assertEqual(run([{"id": "a", "orte": ["Fankhaus", "Basel"]}]), [])

    def test_farm_with_neighbour(self):
        self.assertEqual(run([{"id": "a", "orte": ["Fannkhus", "Fankhaus", "Langnau"]}]), [("trub", "a", "Fankhaus (Trub)", "wahrscheinlich")])

    def test_itinerary_supports_no_farm(self):
        many = [f"Ort{c}" for c in "abcdefghijklmnop"]
        self.assertEqual(run([{"id": "a", "orte": ["Fankhaus", "Langnau", *many]}]), [("trub", "a", "Fankhaus (Trub)", "möglich")])

    def test_common_name(self):
        self.assertEqual(run([{"id": "a", "orte": ["Goldbach", "Langnau"]}]), [])
        self.assertIn(("trub", "a", "Goldbach (Trub)", "möglich"), run([{"id": "a", "orte": ["Goldbach", "Trub"]}]))

    def test_decided_by_hand(self):
        e = [{"id": "a", "orte": ["Niederried"]}, {"id": "b", "orte": ["Niederried"]}, {"id": "c", "orte": ["Niederried"]}]
        self.assertEqual(run(e, "a\tNiederried\tK\tsicher\tx\nb\tNiederried\t\toffen\tx\nc\tNiederried\tX\tsicher\tx\n"), [("kallnach", "a", "Niederried", "sicher")])


class File(unittest.TestCase):
    def test_map_knows_every_parish(self):
        from vv.common import LINKS, read_jsonl
        ids = {i for p in read_jsonl(LINKS / "places.jsonl") for i in [p["jid"], *p["members"]]}
        have = {v[0] for i, v in P.books(P.SITES, P.parishes()).items() if i in ids}
        self.assertEqual(have, {f"Kirchenbücher {p['name']}" for p in P.parishes().values()})

    def test_rows(self):
        with P.OUT.open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual(len(rows), len({(r["pfarrei"], r["eintrag"], r["ort_id"]) for r in rows}))
        for r in rows:
            self.assertIn(r["stufe"], P.GRADES)
            self.assertTrue(r["beleg"] or r["stufe"] == "sicher", r["eintrag"])
            self.assertTrue(r["url"].endswith(f"#/e/{r['eintrag']}/1"))


if __name__ == "__main__":
    unittest.main()
