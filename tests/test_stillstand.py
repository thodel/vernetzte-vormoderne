import csv
import json

from vv.common import LINKS, NORM, person
from vv.link import offices, person_pair


def still(name, years, places=("ZH", "Brütten"), roles=()):
    return person("still", "x", name, years=list(years), places=list(places), roles=list(roles))


def other(name, years, note=None, places=(), source="ssrq", **kw):
    return person(source, "y", name, years=list(years), places=list(places), note=note, **kw)


def test_a_common_name_alone_is_no_link():
    assert person_pair(still("Meyer, Jakob", (1650, 1660)), other("Meyer, Jakob", (1650, 1650), places=["GR"])) is None
    assert person_pair(still("Meyer, Jakob", (1650, 1660)), other("Meyer, Jakob", (1650, 1650), places=["ZH"])) is None


def test_the_parish_or_an_office_in_zurich_makes_one():
    assert person_pair(still("Meyer, Jakob", (1650, 1660)), other("Meyer, Jakob", (1650, 1650), "von Brütten"))[0] == "wahrscheinlich"
    vogt = still("Schneeberger, Johann Ludwig", (1637, 1643), roles=["Landvogt"])
    assert person_pair(vogt, other("Schneberger, Johann Ludwig", (1634, 1634), "B zu Zürich, Landvogt der Freien Ämter"))[0] == "wahrscheinlich"
    assert person_pair(vogt, other("Schneberger, Johann Ludwig", (1634, 1634), "Landvogt von Bern")) is None


def test_second_forenames_must_agree():
    vogt = still("Escher, Hans Jakob", (1689, 1689), roles=["Landvogt"])
    assert person_pair(vogt, other("Escher, Hans Kaspar", (1689, 1689), "Landvogt, Zürich")) is None
    assert person_pair(vogt, other("Escher, Johann Jakob", (1689, 1689), "Landvogt, Zürich"))[0] == "wahrscheinlich"


def test_offices_are_words_not_parts_of_words():
    assert "rat" not in {o for o in offices(still("X, Y", (1650, 1650), roles=["Heirat"]))}


def test_protocol_persons_are_never_merged_by_name():
    for x in (LINKS / "persons.jsonl").open():
        j = json.loads(x)
        assert not ("still" in j["sources"] and len(j["sources"]) > 1), j["jid"]


def test_the_edges_stay_few():
    n = sum("still:" in r["record_a"] + r["record_b"] for r in csv.DictReader((LINKS / "person_edges.csv").open()))
    assert 0 < n < 500


def test_marriages_carry_their_grade():
    ps = [json.loads(x) for x in (NORM / "still" / "persons.jsonl").open()]
    wed = [m for p in ps for m in (p["extra"].get("marriages") or [])]
    assert len(ps) > 3000 and wed and {m[4] for m in wed} <= {"wahrscheinlich", "möglich"}
