import csv

from vv import docmap, gegenstuecke


def doc(i, source, year=1400, words=300):
    return {"id": i, "source": source, "local_id": i.split(":", 1)[1], "url": f"https://x/{i}", "title": f"T {i}",
            "date": None, "year": year, "words": words}


def write(path, fields, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fields)
        w.writeheader()
        w.writerows(rows)


def test_both_sides_listed_formulas_left_out_same_document_without_wording_kept(tmp_path, monkeypatch):
    docs = {d["id"]: d for d in (doc("ssrq:A-1", "ssrq"), doc("qw:B-2", "qw"), doc("ea:C-3", "ea", 1450),
                                 doc("kf:D-4", "kf"))}
    write(tmp_path / "document_edges.csv", ["a", "b", "grade", "share", "words", "own", "longest"], [
        {"a": "ssrq:A-1", "b": "qw:B-2", "grade": "wortlaut", "share": ".91", "words": 200, "own": 190, "longest": 150},
        {"a": "ssrq:A-1", "b": "ea:C-3", "grade": "stelle", "share": ".1", "words": 90, "own": 20, "longest": 30}])
    write(tmp_path / "same.csv", ["a", "b", "stufe", "belege"], [
        {"a": "kf:D-4", "b": "ssrq:A-1", "stufe": "sicher", "belege": "signatur"},
        {"a": "ea:C-3", "b": "kf:D-4", "stufe": "möglich", "belege": "inhalt"}])
    monkeypatch.setattr(gegenstuecke, "LINKS", tmp_path)
    monkeypatch.setattr(gegenstuecke, "SAME", tmp_path / "same.csv")
    monkeypatch.setattr(gegenstuecke, "explicit", lambda ids: {("qw:B-2", "ssrq:A-1"): True})
    by = gegenstuecke.rows(docs)
    assert sorted(by) == ["kf", "qw", "ssrq"]                 # the formula with EA and the «möglich» pair are not there
    assert [(r["quelle"], r["art"], r["dasselbe"], r["herausgeber"]) for r in by["ssrq"]] == [
        ("kf", "", "sicher", 0), ("qw", "gleicher Text, gleiche Zeit", "", 1)]
    assert by["qw"][0]["gegenstueck"] == "A-1" and by["qw"][0]["url"] == "https://x/ssrq:A-1"


def test_the_same_document_counts_once(tmp_path, monkeypatch):
    write(tmp_path / "same.csv", ["a", "b", "stufe"], [
        {"a": "a:1", "b": "b:1", "stufe": "sicher"}, {"a": "b:1", "b": "c:1", "stufe": "sicher"},
        {"a": "a:2", "b": "b:2", "stufe": "wahrscheinlich"}])
    monkeypatch.setattr(docmap, "SAME", tmp_path / "same.csv")
    no = {i: n for n, i in enumerate(["a:1", "a:2", "b:1", "b:2", "c:1"])}
    group = docmap.one_document(no)
    assert len({group[i] for i in range(5)}) == 3             # a:1 = b:1 = c:1; a:2 and b:2 only «wahrscheinlich»
    assert group[no["c:1"]] == group[no["a:1"]] != group[no["a:2"]] != group[no["b:2"]]
