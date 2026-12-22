"""Embedding texts, neighbours and the files of the map."""
import json

import numpy as np
import pytest

from vv import docmap, embed, neighbours


def doc(**kw):
    return {"kind": "Urkunde", "title": "", "regest": None, **kw}


def test_sections_cover_the_text_and_keep_the_size():
    text = "Item ein satz von dem weidgang und der allmend zu Baden. " * 100
    parts = embed.sections(text)
    assert all(embed.MIN_CHUNK <= len(p) <= embed.CHUNK for p in parts)
    assert " ".join(parts) == text.strip()
    assert all(p.endswith(".") for p in parts)
    assert embed.sections("12 . . . . 13 " * 50) == []          # figures and dots are no text


def test_long_documents_give_evenly_spread_sections():
    got = embed.spread(list(range(1000)))
    assert len(got) == embed.MAX_SECTIONS and got[0] == 0 and got[-1] == 999


def test_content_takes_what_tells_the_matter():
    regest = "Schultheiss und Rat zu Bern bitten um Nachricht über den Zoll."
    letter = doc(kind="Brief", title="Bern an Thun, 1450", regest=regest)
    assert embed.content(letter, "") == ("regest", regest)      # correspondents would draw all their letters together
    assert embed.content(doc(title="Landesharzer.", regest=regest), "")[1].startswith("Landesharzer. Schultheiss")
    assert embed.content(doc(title="Landesharzer."), "Es soll niemand " * 20)[0] == "titel und textanfang"
    long = "Vergleich zwischen den Bauern und Tagnauern betr. den Weidgang auf dem Gemeinderied."
    assert embed.content(doc(title=long), "Es soll niemand " * 20) == ("titel", long)
    assert embed.content(doc(kind="Brief", title="Heinrich Bullinger an Théodor de Bèze (Beza)"), "") is None
    assert embed.content(doc(title="StAAG U.17/0304"), "") is None
    letter = "Gnad und frid von got. " * 10 + "Nüwes von dem krieg. " * 60
    assert "Gnad" not in embed.content(doc(kind="Brief", title="A an B"), letter)[1][30:]


def test_centring_takes_the_voice_of_the_source_off():
    rng = np.random.default_rng(0)
    matter = rng.normal(size=(300, 32))
    x = neighbours.unit(np.vstack([matter + 6 * np.eye(32)[0], matter + 6 * np.eye(32)[1]]))
    groups = [("a", "de")] * 300 + [("b", "de")] * 300
    first = lambda v: np.concatenate([k[:, 0] for _, k, _ in neighbours.nearest(v, np.arange(300), 1)])  # noqa: E731
    assert (first(x) >= 300).mean() < .5                        # the own source hides the counterpart
    assert (first(neighbours.centred(x, groups)) == np.arange(300, 600)).mean() > .95


def test_nearest_leaves_out_the_document_itself_and_what_is_not_allowed():
    x = neighbours.unit(np.array([[1, 0], [1, .1], [0, 1]], float))
    _, k, _ = next(neighbours.nearest(x, np.arange(3), 1))
    assert k[:, 0].tolist() == [1, 0, 1]
    _, k, _ = next(neighbours.nearest(x, np.arange(3), 1, lambda r: np.array([[0, 0, 1], [0, 0, 1], [1, 0, 0]], bool)))
    assert k[:, 0].tolist() == [2, 2, 0]


def test_groups_are_named_by_their_own_words():
    texts = ["Weidgang auf der Allmend zu Baden"] * 10 + ["Verhör wegen Zauberei zu Baden"] * 10
    a, b = docmap.names(np.array([0] * 10 + [1] * 10), texts)
    assert "Weidgang" in a and "Zauberei" in b and "Baden" not in a + b


def test_published_files_fit_together_and_hold_no_protected_volume():
    if not (docmap.DEST / "stand.json").exists():
        return
    s = json.loads((docmap.DEST / "stand.json").read_text())
    size = lambda f: (docmap.DEST / f).stat().st_size  # noqa: E731
    assert size("punkte.bin") == 6 * s["n"] and size("linien.bin") == 16 * s["lines"]
    assert size("inhalt.bin") == size("text.bin") == 12 * s["n"]
    chunks = [docmap.DEST / "t" / f"{c}.json" for c in range(-(-s["n"] // s["chunk"]))]
    rows = [r for c in chunks for r in json.loads(c.read_text())]
    assert len(rows) == s["n"] == sum(x["n"] for x in s["sources"])
    assert max(len(r[0]) for r in rows) <= docmap.TITLE + 2
    assert not any("QSG_NF" in r[3] or "QSG_AF_15_2" in r[3] for r in rows)


def test_same_wording_is_the_same_piece_only_across_sources_and_dated_alike():
    a = {"source": "qsg", "year": 1499}
    assert docmap.kind_of("wortlaut", a, {"source": "bullinger", "year": 1500}) == docmap.SAME_PIECE
    assert docmap.kind_of("wortlaut", a, {"source": "bullinger", "year": 1502}) == docmap.SAME_TEXT
    assert docmap.kind_of("wortlaut", a, {"source": "qsg", "year": 1499}) == docmap.SAME_TEXT     # formulary, copy
    assert docmap.kind_of("wortlaut", a, {"source": "ea", "year": None}) == docmap.SAME_TEXT
    assert docmap.kind_of("stelle", a, {"source": "ea", "year": 1499}) == docmap.PASSAGE


def test_named_persons_and_places_point_to_existing_documents():
    if not (docmap.DEST / "stand.json").exists():
        return
    s = json.loads((docmap.DEST / "stand.json").read_text())
    assert len(s["lineKinds"]) == len(docmap.KINDS)
    assert all(len(m) == len(docmap.KINDS) + len(docmap.GRADES) + 1 for m in s["matrix"].values())
    lines = np.frombuffer((docmap.DEST / "linien.bin").read_bytes(), np.uint8).reshape(-1, 16)
    assert lines[:, 8].max() < len(docmap.KINDS) and lines[:, 11].max() <= len(docmap.GRADES)
    assert (lines[lines[:, 8] == docmap.SAME_DAY, 11] > 0).all()        # a line of its own only for a listed pair
    text = np.isin(lines[:, 8], (docmap.SAME_PIECE, docmap.SAME_TEXT, docmap.PASSAGE))
    assert (lines[text, 12] > 0).all() and (lines[~text, 12] == 0).all() and lines[:, 12].max() <= len(s["arten"])
    listed = {r[0]: r for f in (docmap.DEST / "n").glob("*.json") for r in json.loads(f.read_text())}
    chunks = {j: e for f in (docmap.DEST / "e").glob("*.json") for j, e in json.loads(f.read_text()).items()}
    assert listed.keys() == chunks.keys() and len(listed) == s["named"]["persons"] + s["named"]["places"]
    assert all(len(chunks[j][2]) == r[4] and min(chunks[j][2]) >= 0 and max(chunks[j][2]) < s["n"]
               for j, r in listed.items())


def test_new_documents_are_set_into_the_layout_and_the_names_stay(tmp_path, monkeypatch):
    e = np.eye(4, dtype=np.float32)
    old = {"ids": np.array(["a", "b", "c"]), "flat": np.array([[0., 0.], [10., 0.], [0., 10.]]),
           "space": np.zeros((3, 3)), "group": np.array([0, 1, 1])}
    np.savez(tmp_path / "layout_inhalt.npz", **old)
    names = tmp_path / "kartengebiete.json"
    names.write_text(json.dumps({"inhalt": {"stand": docmap.cut(old["group"]), "names": ["Erstes", "Zweites"]}}))
    near_b = (e[1] * .9 + e[3] * .1) / np.linalg.norm(e[1] * .9 + e[3] * .1)
    vectors = np.stack([e[0], e[1], e[2], near_b])
    monkeypatch.setattr(docmap, "OUT", tmp_path)
    monkeypatch.setattr(docmap, "NAMES", names)
    monkeypatch.setattr(docmap, "whole", lambda kind: (["a", "b", "c", "d"], vectors, []))
    docmap.place("inhalt", k=1)
    z = np.load(tmp_path / "layout_inhalt.npz")
    assert list(z["ids"]) == ["a", "b", "c", "d"]
    assert z["group"][3] == 1 and z["flat"][3].tolist() == [10., 0.]
    assert z["flat"][:3].tolist() == old["flat"].tolist()
    assert json.loads(names.read_text())["inhalt"]["stand"] == docmap.cut(z["group"])


def test_same_documents_get_their_grade_and_a_line_only_if_they_had_none(tmp_path, monkeypatch):
    same = tmp_path / "same.csv"
    same.write_text("a,b,stufe,belege,tage,cos\n"
                    "ea:1,ssrq:1,sicher,herausgeber,0,0.9\n"
                    "ea:2,ssrq:2,wahrscheinlich,tag,0,0.81\n"
                    "ea:3,qw:3,wahrscheinlich,tag inhalt,0,0.8\n"
                    "ea:9,qw:9,möglich,inhalt,,0.8\n")             # not among the documents: left out
    monkeypatch.setattr(docmap, "SAME", same)
    no = {"ea:1": 0, "ssrq:1": 1, "ea:2": 2, "ssrq:2": 3, "ea:3": 4, "qw:3": 5}
    lines = {(0, 1): (docmap.REFERENCE, 0, 1), (4, 5): (docmap.MATTER, 0, 0)}
    got = docmap.same_documents(no, {("ea:2", "ssrq:2")}, lines)
    assert got == {(0, 1): 1, (2, 3): 2, (4, 5): 2}
    assert lines[0, 1] == (docmap.REFERENCE, 0, 1) and lines[4, 5] == (docmap.MATTER, 0, 0)
    assert lines[2, 3] == (docmap.SAME_DAY, 81, 1)
    same.write_text("a,b,stufe,belege,tage,cos\nea:1,qw:3,möglich,inhalt,,0.8\n")
    with pytest.raises(ValueError):                                     # only «tag» may come without a line
        docmap.same_documents(no, set(), {})
