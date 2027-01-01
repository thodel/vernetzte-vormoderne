import csv
from collections import Counter

from vv import cases, docmap


def test_names_meet_across_spellings_but_not_across_people():
    assert cases.key("Vlj Liechti") == cases.key("Uli Liechtin")
    assert cases.key("Cathrina Müllerin") == cases.key("Catrin Müller")
    assert cases.key("Hanns Speÿch") == cases.key("Hans Speich")
    assert cases.key("Hans Graf") != cases.key("Uli Graf")
    assert cases.key("sein Weib Anna") is None


def test_every_judgement_is_one_pair_of_the_two_courts():
    rows = list(csv.DictReader(cases.OUT.open()))
    assert list(rows[0]) == cases.FIELDS and {r["urteil"] for r in rows} <= set(cases.VERDICTS)
    assert all(r["a"].startswith("chor:") and r["b"].startswith("turm:") for r in rows)
    assert max(Counter((r["a"], r["b"]) for r in rows).values()) == 1


def test_only_a_case_gets_a_line_and_never_over_a_stronger_one(tmp_path, monkeypatch):
    f = tmp_path / "cases.csv"
    f.write_text("a,b,urteil,tage,cos\nchor:1,turm:1,fall,12,.7\nchor:1,turm:2,nein,3,.7\nchor:2,turm:1,fall,,.7\n"
                 "chor:2,turm:2,fall,427,.7\nchor:9,turm:1,fall,1,.7\n")
    monkeypatch.setattr(docmap, "JUDGED", f)
    lines = {(1, 2): (docmap.PASSAGE, 30, 0)}
    docmap.case_lines({"chor:1": 0, "chor:2": 1, "turm:1": 2, "turm:2": 3}, lines)
    assert lines == {(0, 2): (docmap.CASE, 12, 0), (1, 2): (docmap.PASSAGE, 30, 0), (1, 3): (docmap.CASE, 255, 0)}


def test_no_pair_read_as_a_case_or_not_is_called_the_same_document():
    same = {(r["a"], r["b"]): r["belege"] for r in csv.DictReader(docmap.SAME.open())}
    assert not [p for p in docmap.judged() if set(same.get(p, "").split()) & {"tag", "inhalt"}]
