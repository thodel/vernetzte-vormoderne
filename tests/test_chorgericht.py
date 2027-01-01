from vv.adapters.chor import split
from vv.common import person
from vv.link import person_pair

COMMON = {"meier", "miler"}


def chor(name, years, places=(), occupation=None):
    return person("chor", "x", name, years=years, places=list(places), occupation=occupation)


def other(name, years, note=None, places=(), source="turm", occupation=None):
    return person(source, "y", name, years=years, places=list(places), note=note, occupation=occupation)


def test_names_are_split_whatever_their_order():
    assert split("Meyer, Hans Jacob") == split("Hanns Jakob Meÿer") == (("hans", "iakob"), "meier")
    assert split("Herr Peter von Erlach") == (("peter",), "erlakh")
    assert split("Peter Heinrich Ott") == (("peter", "heinrikh"), "ot")


def test_no_person_without_forename_and_surname():
    for name in ("Präses", "Kilchberger", "von Erlach", "Herr Steiger", "Hans Müllers Frau", "sein Weib Anna", "Frau Zerläder geb. Willd"):
        assert split(name) is None, name


def test_a_common_name_alone_is_nothing():
    assert person_pair(chor("Hans Meyer", [1650, 1650], ["Belp"]), other("Hans Meyer", [1650, 1650]), COMMON) is None
    assert person_pair(chor("Hans Meyer", [1650, 1650], ["Bern"]), other("Hans Meyer", [1650, 1650], places=["Bern"]), COMMON) is None


def test_home_or_office_with_close_years():
    a = chor("Hans Meyer", [1650, 1650], ["Belp"])
    assert person_pair(a, other("Hans Meyer", [1655, 1655], places=["Belp"]), COMMON)[0] == "wahrscheinlich"
    assert person_pair(a, other("Hans Meyer", [1670, 1670], places=["Belp"]), COMMON)[0] == "möglich"
    assert person_pair(a, other("Hans Meyer", [1690, 1690], places=["Belp"]), COMMON) is None
    a = chor("Hans Meyer", [1650, 1650], occupation="Landvogt zu Nidau")
    assert person_pair(a, other("Hans Meyer", [1652, 1652], occupation="Landvogt"), COMMON)[0] == "wahrscheinlich"


def test_other_forenames_are_another_person():
    assert person_pair(chor("Hans Jakob Meyer", [1650, 1650], ["Belp"]), other("Hans Kaspar Meyer", [1650, 1650], places=["Belp"]), COMMON) is None


def test_a_rare_name_counts_only_against_the_turmbuecher():
    a = chor("Peter Wantzenried", [1594, 1594])
    assert person_pair(a, other("Peter Wanzenried", [1599, 1599]), COMMON)[0] == "möglich"
    assert person_pair(a, other("Peter Wanzenried", [1610, 1610]), COMMON) is None
    assert person_pair(a, other("Peter Wanzenried", [1599, 1599], source="ssrq"), COMMON) is None
