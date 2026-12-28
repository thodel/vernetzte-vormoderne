import csv
import json

import pytest

from vv import common, link
from vv.common import fold, ids_from_urls, name_key, norm_id, person


def test_fold_and_name_key():
    assert fold("Thůrn") == fold("Turn")
    assert fold("ſchwytz") == fold("Schwiz")
    assert name_key("Landenberg, Wildhans von") == ("landenberg", "uildhans")
    assert name_key("Hans von Klingenberg") == ("klingenberg", "hans")


def test_norm_id():
    assert norm_id("hls", "https://hls-dhs-dss.ch/de/articles/021574/") == "021574"
    assert norm_id("hls", "per-25549") == "025549"
    assert norm_id("ssrq", "https://www.ssrq-sds-fds.ch/persons-db-edit/?query=per009962") == "per009962"
    assert norm_id("wikidata", "https://www.wikidata.org/wiki/Q68978") == "Q68978"
    ids = ids_from_urls(["https://www.bullinger-digital.ch/persons/P20126", "https://d-nb.info/gnd/11860371X",
                         "https://dodis.ch/P58258"])
    assert ids == {"bullinger": "P20126", "gnd": "11860371X", "dodis": "P58258"}


@pytest.fixture
def world(tmp_path, monkeypatch):
    monkeypatch.setattr(link, "NORM", tmp_path / "norm")
    monkeypatch.setattr(link, "LINKS", tmp_path / "links")
    monkeypatch.setattr(link, "SOURCES", ("a", "b", "c"))

    def put(src, rows):
        common.write_jsonl(tmp_path / "norm" / src / "persons.jsonl", rows)
    return put, tmp_path


def test_merge_only_when_sure(world):
    put, tmp = world
    put("a", [person("a", "1", "Hans von Klingenberg", ids={"ssrq": "per000001"}, years=[1440, 1450]),
              person("a", "2", "Ulrich Zwick", years=[1500, 1510])])
    put("b", [person("b", "x", "Klingenberg, Hans von", ids={"ssrq": "per000001", "hls": "012345"}),
              person("b", "y", "Zwick, Ulrich", years=[1505, 1505])])
    put("c", [])
    s = link.build("persons")
    rows = [json.loads(x) for x in (tmp / "links" / "persons.jsonl").open()]
    merged = next(r for r in rows if "a:1" in r["members"])
    assert merged["members"] == ["a:1", "b:x"] and merged["jid"] == "hls-012345"
    zw = [r for r in rows if any(m in r["members"] for m in ("a:2", "b:y"))]
    assert len(zw) == 2, "a name match alone never merges"
    edges = list(csv.DictReader((tmp / "links" / "person_edges.csv").open()))
    assert any(e["grade"] in ("wahrscheinlich", "möglich") and {e["record_a"], e["record_b"]} == {"a:2", "b:y"}
               for e in edges)
    assert s["joint"] == 3


def test_conflict_is_refused(world):
    put, tmp = world
    put("a", [person("a", "1", "Anna Meier", ids={"ssrq": "per000002", "hls": "000001"})])
    put("b", [person("b", "1", "Anna Meier", ids={"ssrq": "per000002", "hls": "000002"})])
    put("c", [])
    link.build("persons")
    rows = [json.loads(x) for x in (tmp / "links" / "persons.jsonl").open()]
    assert len(rows) == 2
    edges = list(csv.DictReader((tmp / "links" / "person_edges.csv").open()))
    assert edges and all(e["grade"] in ("Konflikt", "wahrscheinlich", "möglich") for e in edges)


def test_a_refused_merge_still_gives_each_entity_its_own_jid(world):
    """One HLS family article on two persons with different GND numbers (Bullinger's von Ulm, Bern twice): the
    merge is refused, the one with more sources keeps hls-…, the other takes its next own id, and the
    conflict edge between them survives."""
    put, tmp = world
    put("a", [person("a", "1", "Heinrich von Ulm", ids={"hls": "020327", "gnd": "1"}),
              person("a", "2", "Gregor von Ulm", ids={"hls": "020327", "gnd": "2"}),
              person("a", "3", "Hans Ulmer", ids={"gnd": "3"})])
    put("b", [person("b", "1", "Ulm, Heinrich von", ids={"gnd": "1"})])
    put("c", [person("c", "1", "Gregor Ulm", ids={"gnd": "2", "hls": "020327"})])
    link.build("persons")
    rows = [json.loads(x) for x in (tmp / "links" / "persons.jsonl").open()]
    jid = {m: r["jid"] for r in rows for m in r["members"]}
    assert len({r["jid"] for r in rows}) == len(rows) == 3
    assert jid["a:3"] == "gnd-3", "a group whose first id is its own keeps it"
    assert {jid["a:1"], jid["a:2"]} == {"hls-020327", "gnd-1"} or {jid["a:1"], jid["a:2"]} == {"hls-020327", "gnd-2"}
    edges = list(csv.DictReader((tmp / "links" / "person_edges.csv").open()))
    assert any(e["grade"] == "Konflikt" and {e["a"], e["b"]} == {jid["a:1"], jid["a:2"]} for e in edges)


def test_candidates_are_edges_not_merges(world):
    put, tmp = world
    put("a", [person("a", "1", "Peter Schopfer", ids={"ssrq": "per027248"})])
    put("b", [person("b", "t1", "Peter Schopffer",
                     cands=[{"ids": {"ssrq": "per027248"}, "grade": "möglich", "rule": "ssrq"}])])
    put("c", [])
    link.build("persons")
    rows = [json.loads(x) for x in (tmp / "links" / "persons.jsonl").open()]
    assert len(rows) == 2
    edges = list(csv.DictReader((tmp / "links" / "person_edges.csv").open()))
    assert any("kandidat" in e["evidence"] or e["grade"] == "möglich" for e in edges)


def test_candidate_naming_a_record_is_an_edge_if_the_name_agrees(world):
    put, tmp = world
    put("a", [person("a", "1", "Diesbach, Niclaus"), person("a", "2", "Somebody Else")])
    put("b", [person("b", "1", "Clawss von Diessbach", cands=[
        {"ids": {}, "grade": "wahrscheinlich", "rule": "m", "record": "a:1", "record_name": "Diesbach, Niclaus"},
        {"ids": {}, "grade": "wahrscheinlich", "rule": "m", "record": "a:2", "record_name": "Diesbach, Hans"}])])
    put("c", [])
    link.build("persons")
    assert len((tmp / "links" / "persons.jsonl").read_text().splitlines()) == 3, "nobody is merged"
    edges = list(csv.DictReader((tmp / "links" / "person_edges.csv").open()))
    assert [({e["record_a"], e["record_b"]}, e["grade"]) for e in edges] == [({"a:1", "b:1"}, "wahrscheinlich")]


def test_scharnachtal_links_never_merge_without_an_authority_id():
    from vv.adapters import scha
    rec = {"rec": "thun:1", "recname": "Franz"}
    ids, cands = scha._split([{"grade": "sicher", "ids": {}, **rec},
                              {"grade": "möglich", "fam": True, "ids": {"hls": "020050"}}])
    assert not ids and [(c["grade"], c["record"]) for c in cands] == [("wahrscheinlich", "thun:1")]


def test_a_new_pin_fetches_the_files_again(tmp_path, monkeypatch):
    from vv import fetch
    calls = []
    monkeypatch.setattr(fetch, "RAW", tmp_path)
    monkeypatch.setattr(fetch, "get", lambda url, **kw: calls.append(url) or url.encode())
    old, new = {"repo": "x/y", "files": ["r.json"], "commit": "a" * 40}, {"repo": "x/y", "files": ["r.json"], "commit": "b" * 40}
    for cfg in (old, old, new):
        fetch.fetch_github("s", cfg)
    assert len(calls) == 2, "same pin: kept; new pin: fetched"
    assert "b" * 40 in (tmp_path / "s" / "r.json").read_text()


def test_pairs_read_by_hand(world, monkeypatch):
    """«gleich» merges, «verschieden» drops the edge, «zurückgestellt» keeps it and says so; a renamed record is
    not touched."""
    put, tmp = world
    put("a", [person("a", "1", "Stapfer, Jakob", years=[1499, 1499]),
              person("a", "2", "Studer, Hans", years=[1489, 1489]),
              person("a", "3", "Meyer, Hans", years=[1510, 1510]),
              person("a", "4", "Ritzi, Hans", years=[1466, 1466])])
    put("b", [person("b", "1", "Jakob Stapfer", years=[1491, 1491]),
              person("b", "2", "Hans Studer", years=[1485, 1490]),
              person("b", "3", "Hans Meyer", years=[1514, 1514]),
              person("b", "4", "Hans Ritzi", years=[1465, 1465])])
    put("c", [])
    p = tmp / "paare.tsv"
    p.write_text("record_a\tname_a\trecord_b\tname_b\turteil\tgrund\n"
                 "a:1\tStapfer, Jakob\tb:1\tJakob Stapfer\tgleich\tx\n"
                 "a:2\tStuder, Hans\tb:2\tHans Studer\tverschieden\tx\n"
                 "a:3\tMeyer, Hans\tb:3\tHans Meyer\tzurückgestellt\tx\n"
                 "a:4\tRitzi, Hans (alt)\tb:4\tHans Ritzi\tgleich\tx\n")
    monkeypatch.setattr(link, "PAIRS", p)
    s = link.build("persons")
    rows = [json.loads(x) for x in (tmp / "links" / "persons.jsonl").open()]
    jid = {m: r["jid"] for r in rows for m in r["members"]}
    assert jid["a:1"] == jid["b:1"] and s["steps"]["sicher (von Hand)"] == 1
    assert jid["a:4"] != jid["b:4"], "the name in the table must still be the record's name"
    edges = {frozenset((e["record_a"], e["record_b"])): e for e in csv.DictReader((tmp / "links" / "person_edges.csv").open())}
    assert frozenset(("a:2", "b:2")) not in edges
    assert "zurückgestellt" in edges[frozenset(("a:3", "b:3"))]["evidence"]


def test_concordance_merges(world, monkeypatch):
    put, tmp = world
    put("a", [person("a", "1", "Johannes Aal", ids={"bullinger": "P1"})])
    put("b", [person("b", "1", "Johann Aal", ids={"ssrq": "per000009"})])
    put("c", [])
    (tmp / "links").mkdir(parents=True, exist_ok=True)
    row = {"key": "bullinger:P1", "ids": {"ssrq": "per000009"}}
    (tmp / "links" / "metagrid.jsonl").write_text(json.dumps(row) + "\n")
    link.build("persons")
    rows = [json.loads(x) for x in (tmp / "links" / "persons.jsonl").open()]
    assert len(rows) == 1 and rows[0]["members"] == ["a:1", "b:1"]


def test_hls_parse():
    from vv.hls import parse
    html = ('<div class="hls-article-text-author"><span class="hls-article-author-function">Autorin/Autor:</span>'
            ' Hans Muster </div><p><span class="hls-dnais">1.1.1500</span> Bern, '
            '<span class="hls-ddec">2.2.1560</span> Basel. Ratsherr.</p>')
    a = parse(html)
    assert a["author"] == "Hans Muster" and a["birth"] == "1.1.1500" and "Ratsherr" in a["text"]


def test_blocked_id_needs_the_name(tmp_path):
    p = tmp_path / "s.tsv"
    p.write_text("record\tname\tschemes\tgrund\na:1\tHans Hugi\thls\tx\na:2\tAnna\thls\tx\na:9\tweg\thls\tx\n")
    assert link.blocked({"a:1": {"name": "Hans Hugi"}, "a:2": {"name": "Otto"}}, p) == {"a:1": {"hls"}}


def test_qsg_only_certain_links_are_ids():
    from vv.adapters import qsg
    lk = {"conf": "sicher", "kind": "person", "name": "Rudolf Brun", "hls": "018053", "wd": "Q1",
          "sisters": {"kf": [["per019557", "Rudolf Brun", "sicher"]]}}
    assert qsg._ids(lk) == ({"hls": "018053", "wikidata": "Q1", "ssrq": "per019557"}, [])
    ids, cands = qsg._ids({**lk, "conf": "wahrscheinlich"})
    assert not ids and cands[0]["ids"]["hls"] == "018053" and "ssrq" not in cands[0]["ids"]
    assert qsg._ids({**lk, "rel": "Ort"}) == ({}, [])


def test_qsg_names_and_people_under_places():
    from vv.adapters import qsg
    name, forms = qsg._person_forms({"label": "Brun, Rudolf", "surname": "Brun", "fore": ["rudolf"]})
    assert name_key(name) == name_key(forms[0]) != ("", "")
    for s in ("Schaffhausen, Abt Sigfrid", "Basel, Bischöfe von", "Frankreich, König v"):
        assert qsg.PEOPLE.search(s)
    for s in ("Bischofszell", "Königsfelden", "Burgau, Markgrafschaft", "Kaiserstuhl"):
        assert not qsg.PEOPLE.search(s)
