"""The same document in two sources: evidence and grades (issue #4)."""
from vv.samedoc import days, evidence, grade


def doc(date=None, year=None):
    return {"date": date, "year": year or (int(date[:4]) if date else None)}


def test_same_day_and_alike_content_is_probable_but_not_certain():
    a, b = doc("1352-06-04"), doc("1352-06-04")
    found = evidence(a, b, editors=False, wortlaut=False, cos=.8, mutual=False)
    assert found == ["tag"] and grade(found) == "wahrscheinlich"


def test_same_day_alone_is_no_evidence():
    a, b = doc("1352-06-04"), doc("1352-06-04")
    assert evidence(a, b, editors=False, wortlaut=False, cos=.5, mutual=False) == []
    assert grade([]) is None


def test_the_same_wording_counts_only_when_dated_alike():
    assert evidence(doc(year=1352), doc(year=1360), editors=False, wortlaut=True, cos=None, mutual=False) == []
    found = evidence(doc(year=1352), doc(year=1353), editors=False, wortlaut=True, cos=None, mutual=False)
    assert grade(found) == "sicher"


def test_the_editors_word_is_certain_and_all_evidence_is_kept():
    a, b = doc("1474-06-11"), doc("1474-06-11")
    found = evidence(a, b, editors=True, wortlaut=False, cos=.9, mutual=True)
    assert found == ["herausgeber", "tag", "inhalt"] and grade(found) == "sicher"


def test_the_editors_word_is_not_certain_when_the_years_lie_apart():
    def found(a, b):
        return evidence(a, b, editors=True, wortlaut=False, cos=.6, mutual=False)
    far = found(doc(year=1226), doc(year=1469))
    assert far == ["herausgeber-fern"] and grade(far) == "möglich"
    assert grade(found(doc(year=1352), doc(year=1353))) == "sicher"
    assert grade(found(doc(year=1352), doc())) == "sicher"  # no year says nothing against it
    assert grade(found(doc(year=1346), {"date": None, "year": 1338, "year_to": 1346})) == "sicher"


def test_nearest_by_content_alone_is_only_possible():
    assert grade(["inhalt"]) == "möglich"


def test_days_needs_two_full_dates():
    assert days(doc("1564-02-28"), doc("1564-02-29")) == 1
    assert days(doc(year=1564), doc("1564-02-29")) is None


def test_the_same_signature_is_certain_and_a_part_of_several_pieces_only_probable():
    a, b = doc(year=1310), doc(year=1310)
    found = evidence(a, b, editors=False, wortlaut=False, cos=None, mutual=False, signature=True)
    assert found == ["signatur"] and grade(found) == "sicher"
    b["title"] = "a) Abt Heinrich und der Konvent von Einsiedeln tun kund"
    found = evidence(a, b, editors=False, wortlaut=False, cos=None, mutual=False, signature=True)
    assert found == ["signatur-teil"] and grade(found) == "wahrscheinlich"
    b["title"] = "Herzog Leopold verpfändet (a) dem Bilgeri von Wagenberg"
    assert evidence(a, b, editors=False, wortlaut=False, cos=None, mutual=False, signature=True) == ["signatur-teil"]
    assert evidence(a, doc(year=1330), editors=False, wortlaut=False, cos=None, mutual=False, signature=True) == []
