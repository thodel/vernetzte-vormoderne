from vv import arten


def edge(grade="wortlaut", words=200, own=180, longest=150):
    return {"grade": grade, "words": str(words), "own": str(own), "longest": str(longest)}


def doc(year=1400, words=300):
    return {"year": year, "words": words}


def test_same_wording_at_the_same_time_and_of_like_length():
    assert arten.art(edge(), doc(1400), doc(1401)) == arten.SAME_TIME
    assert arten.art(edge(), doc(1400), doc(1402)) == arten.OTHER_TIME


def test_a_short_piece_inside_a_long_text_at_any_date():
    # an entry in an Urbar dated by its first year, a charter inserted in a later one
    assert arten.art(edge(), doc(1290, 16712), doc(1316, 275)) == arten.INSIDE
    assert arten.art(edge(), doc(1400, 1000), doc(1400, 499)) == arten.INSIDE
    assert arten.art(edge(), doc(1400, 1000), doc(1400, 500)) == arten.SAME_TIME


def test_passages_by_date():
    assert arten.art(edge("stelle"), doc(1400, 3000), doc(1400, 200)) == arten.PASSAGE_SAME_TIME
    assert arten.art(edge("stelle"), doc(1400), doc(1450)) == arten.PASSAGE_OTHER_TIME
    assert arten.art(edge("stelle"), doc(None), doc(1450)) == arten.NO_DATE


def test_a_formula_is_common_and_short():
    assert arten.art(edge("stelle", 120, 70, 45), doc(1487), doc(1559)) == arten.FORMULA
    assert arten.art(edge("stelle", 120, 50, 60), doc(1487), doc(1559)) == arten.PASSAGE_OTHER_TIME
    assert arten.art(edge("stelle", 120, 80, 45), doc(1487), doc(1559)) == arten.PASSAGE_OTHER_TIME
    # a short piece copied often (a truce renewed) shares common shingles, yet is the same piece
    assert arten.art(edge("wortlaut", 81, 31, 51), doc(1319, 177), doc(1319, 100)) == arten.SAME_TIME
    assert arten.art(edge("wortlaut", 30, 5, 30), doc(1371, 126), doc(1372, 39)) == arten.FORMULA
