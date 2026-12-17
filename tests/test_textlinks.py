import csv

from vv.common import DOC_SOURCES, LINKS, document
from vv.textlinks import FIELDS, K, edges, fold, grade, letters, related, shingles, words

CHARTER = """Wir der schultheiss und der rat ze Bern tůnd kunt menglichem mit disem brief, das wir den erbern lüten von
Thun ir alten recht und guten gewonheiten bestetiget habent, umb den zol an der brugg und umb die weid uff dem berg"""
# the same charter as a machine read it: u/v, doubles, broken lines, torn words, three letters wrong
READING = """Wir der schulthes vnd der ratt ze Bernn tuond kunt meng-\nlichem mit disem brieff das wir den erbern
luten von Thun ir alten rechtt vnd gutten gewon heiten besteliget habent vmb den zol an der brugg vnd vmb die
weyd vff dem bexg"""
OTHER = """Item es ist geordnet wer holtz schlecht in dem banwald ane des meyers willen der git dem hof dri pfund
pfenningen als dick das beschicht, und sol ouch das holtz lassen ligen untz der meyer im das erloubet"""


def doc(i, source="ssrq"):
    return document(source, i, i)


def test_fold():
    assert fold("Schultheiſs") == fold("schultheiss") == fold("SCHULTHEIẞ".lower())
    assert fold("vnnd") == fold("und") and fold("thätt") == fold("tat") and fold("weyd") == fold("weid")
    assert fold("hawß") == fold("hauuss") and fold("litteræ") == fold("litere")
    assert fold("Straßburg") != fold("Stansburg")


def test_words_join_broken_lines_and_letters_know_their_word():
    assert words("meng-\nlichem, S. 12 mit") == ["menglichem", "S", "mit"]
    s, at = letters("Wir der rat")
    assert s == b"uirderrat"
    assert len(s) == len(at) and list(dict.fromkeys(at.tolist())) == [0, 1, 2]
    assert len(shingles(b"x" * (K - 1))) == 0 and len(shingles(b"x" * K)) == 1


def test_a_machine_reading_is_found_and_placed():
    texts = {"ssrq:a": "Vorred des schribers. " + CHARTER, "thun:b": READING, "ea:c": OTHER}
    rows = edges([doc("a"), doc("b", "thun"), doc("c", "ea")], texts)
    assert [(r["a"], r["b"], r["grade"]) for r in rows] == [("ssrq:a", "thun:b", "wortlaut")]
    r = rows[0]
    assert r["share"] > 0.6 and 3 <= r["a_from"] <= 6 and r["b_from"] <= 3
    a, b = words(texts["ssrq:a"]), words(READING)
    assert fold(a[r["a_to"]])[:2] == fold(b[r["b_to"]])[:2], "both ends name the same place"


def test_the_order_of_the_documents_does_not_matter():
    texts = {"ssrq:a": CHARTER + " " + OTHER, "thun:b": READING}
    one = edges([doc("a"), doc("b", "thun")], texts)[0]
    two = edges([doc("b", "thun"), doc("a")], texts)[0]
    ends = [[r[f"{x}_{y}"] for x in order for y in ("from", "to")] for r, order in ((one, "ab"), (two, "ba"))]
    assert ends[0] == ends[1]


def test_a_phrase_of_many_documents_is_a_formula():
    ids = [f"n{i}" for i in range(40)]
    texts = {f"ssrq:{i}": f"{OTHER[k:k + 60]} {k * 'x'} {CHARTER}" for k, i in enumerate(ids)}
    assert not [r for r in edges([doc(i) for i in ids], texts) if r["grade"]]


def test_grade():
    assert grade(0.9, 200, 0.95, 0.9) == "wortlaut"
    assert grade(0.9, 30, 0.49, 0.02) is None, "a papal mandate: the form is shared, not the document"
    assert grade(0.05, 45, 1.0, 1.0) == "stelle"
    assert grade(0.05, 20, 1.0, 1.0) is None and grade(0.05, 130, 0.6, 0.2) is None


def test_parts_of_one_document_are_no_finding():
    assert related(doc("AG_I_5-186"), doc("AG_I_5-186a")) and related(doc("AG_I_5-186a"), doc("AG_I_5-186b"))
    assert not related(doc("AG_I_5-18"), doc("AG_I_5-186")) and not related(doc("AG_I_5-1"), doc("AG_I_5-1", "ea"))


def test_the_edges_in_the_repository():
    rows = list(csv.DictReader((LINKS / "document_edges.csv").open()))
    assert tuple(rows[0]) == FIELDS and len(rows) > 10000, "numbers only, no words of the texts"
    assert len({frozenset((r["a"], r["b"])) for r in rows}) == len(rows)
    assert {r["grade"] for r in rows} == {"wortlaut", "stelle"}
    assert {x.split(":")[0] for r in rows for x in (r["a"], r["b"])} == set(DOC_SOURCES)
    assert all(0 < float(r["share"]) <= 1 and int(r["a_from"]) < int(r["a_to"]) for r in rows)
