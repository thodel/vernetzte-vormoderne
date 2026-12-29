import csv
import json

from vv.common import LINKS, person
from vv.link import common_surnames, person_pair

COMMON = {"meier"}


def wett(name, years, places=(), occupation=None):
    return person("wett", "x", name, years=years, places=list(places), occupation=occupation)


def other(name, years, note=None, places=(), source="ssrq"):
    return person(source, "y", name, years=years, places=list(places), note=note)


def test_nothing_without_years():
    assert person_pair(wett("Hans Huser", None), other("Hans Huser", [1654, 1654])) is None
    assert person_pair(wett("Hans Huser", [1500, 1500]), other("Hans Huser", None)) is None


def test_a_common_surname_needs_the_town_or_an_office():
    a = wett("Hans Meier", [1503, 1503], ["Otelfingen", "ZH"], "Untervogt")
    assert person_pair(a, other("Hans Meier", [1505, 1505], places=["ZH"]), COMMON)[0] == "möglich"
    assert person_pair(a, other("Hans Meier", [1530, 1530], places=["ZH"]), COMMON) is None
    assert person_pair(a, other("Hans Meier", [1505, 1505], "von Otelfingen"), COMMON)[0] == "wahrscheinlich"
    assert person_pair(a, other("Hans Meier", [1505, 1505], "Untervogt"), COMMON)[0] == "wahrscheinlich"


def test_a_rare_name_needs_close_years():
    a = wett("Konrad Birkinger", [1461, 1461])
    assert person_pair(a, other("Konrad Birkinger", [1462, 1466]))[0] == "wahrscheinlich"
    assert person_pair(a, other("Konrad Birkinger", [1485, 1485]))[0] == "möglich"


def test_another_city_speaks_against_it():
    a = wett("Ulrich auf der Mauer", [1489, 1489], ["Schwyz"])
    assert person_pair(a, other("Ulrich auf der Mauer", [1485, 1485], "des Rats, Zürich"))[0] == "möglich"
    assert person_pair(a, other("Ulrich auf der Mauer", [1485, 1485], "Ammann zu Schwyz"))[0] == "wahrscheinlich"


def test_the_order_of_the_name_does_not_matter():
    assert person_pair(wett("Wernli Engel", [1441, 1441]), other("Engel, Wernli", [1441, 1471]))[0] == "wahrscheinlich"


def test_common_surnames_are_counted_over_forenames():
    many = [other(f"{f} Meier", None) for f in "Anna Hans Heinrich Jakob Johannes Konrad Klaus Peter Rudolf Ulrich Werner Verena Uli".split()]
    assert common_surnames([*many, other("Konrad Birkinger", None)]) == {"meier"}


def test_cartulary_persons_are_never_merged():
    for x in (LINKS / "persons.jsonl").open():
        j = json.loads(x)
        assert not ("wett" in j["sources"] and len(j["sources"]) > 1), j["jid"]


def test_edges_carry_their_reason():
    rows = [r for r in csv.DictReader((LINKS / "person_edges.csv").open()) if "wett:" in r["record_a"] + r["record_b"]]
    assert rows and all(r["evidence"].startswith("name+jahre") for r in rows)
