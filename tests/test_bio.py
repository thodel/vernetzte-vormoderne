"""The biography step: the HLS signs, the checks that need no model, and impossible years."""

from vv import bio, checkids, hls

THUMYSEN = (
    '<p>Erstmals erwähnt <span class="hls-cit" locale="de">1531</span> in Zürich, '
    '<span class="hls-ddec">21.12.1566</span> Zürich, von Zürich. Sohn des Rudolf (<a>-&gt;</a>). '
    '<span class="hls-alli">\u200b</span>Elisabeth Maurer. Schmied. Ab 1531 im Grossen Rat.</p>')
FREIBERG = (
    '<p><span class="hls-dnais">1442</span> Schwaben, <span class="hls-ddec">vor 6.11.1480</span> Rom. Sohn '
    'des Michael (<span class="hls-ddec">1470</span>). 1474-80 Bf. von Konstanz. Es gelang F. nicht, in '
    'Konstanz einzuziehen. Der Ehzg. half.</p>')


def test_signs_become_words():
    a = hls.parse(THUMYSEN, "Itelhans Thumysen")
    assert a["birth"] is None and a["death"] == "21.12.1566" and a["attested"]
    assert "Erstmals erwähnt 1531 in Zürich, gestorben 21.12.1566" in a["text"]
    assert "Verheiratet mit: Elisabeth Maurer" in a["text"] and "​" not in a["text"]


def test_death_of_a_parent_is_not_the_persons():
    a = hls.parse(FREIBERG.replace('<span class="hls-ddec">vor 6.11.1480</span> Rom', "Rom"), "Ludwig von Freiberg")
    assert a["death"] is None and "Michael (gestorben 1470)" in a["text"]


def test_abbreviations():
    t = hls.parse(FREIBERG, "Ludwig von Freiberg")["text"]
    assert "gelang Freiberg nicht" in t and "Bischof von Konstanz" in t and "Erzherzog half" in t
    assert hls._span_years("1503/08") == "zwischen 1503 und 1508" and hls._span_years("1497/98") == "1497 oder 1498"


def pack(html, title):
    return {"titel": title, "text": hls.parse(html, title)["text"]}


def test_faults():
    p = pack(THUMYSEN, "Itelhans Thumysen")
    ok = "Itelhans Thumysen, erstmals 1531 erwähnt, starb 1566 in Zürich. Er war Schmied."
    assert bio.faults(ok, p) == []
    assert any("keine Geburt" in f for f in bio.faults("Itelhans Thumysen wurde 1531 geboren. Er war Schmied.", p))
    assert any("Ehefrau" in f for f in bio.faults("Er war der Sohn des Rudolf und der Elisabeth Maurer.", p))
    assert any("1540" in f for f in bio.faults("Er war 1540 Schmied.", p))
    assert any("Winterthur" in f for f in bio.faults("Er starb in Winterthur.", p))


def test_short_second_years_count():
    assert {1474, 1480} <= bio._years("1474-80 Bischof") and {1514, 1534} <= bio._years("1509/14-34 Kleinrat")


def test_copied_run():
    run = "eins zwei drei vier fünf sechs sieben acht neun zehn elf zwölf dreizehn vierzehn fünfzehn"
    assert any("Wörtlich" in f for f in bio.faults(run + ".", {"titel": "", "text": run}))


def test_write_gives_up_and_passes_the_faults_on(monkeypatch):
    seen = []

    def ask(prompt, p, model=None):
        seen.append(p.get("beanstandet"))
        return "Er war 1540 Schmied.", "m"
    monkeypatch.setattr(bio, "ask", ask)
    out = bio.write(pack(THUMYSEN, "Itelhans Thumysen"))
    assert out["bio"] is None and len(out["log"]) == bio.TRIES
    assert seen[0] is None and "1540" in seen[1][0]


def test_attested_leaves_out_years_beyond_the_life():
    recs = {"ssrq:1": {"source": "ssrq", "years": [1297, 1638]}, "sg:1": {"source": "sg", "years": [1424, 1424]}}
    text, doubt = bio.attested({"members": list(recs)}, recs, "15.2.1368", "9.12.1437")
    assert "1297" not in text and "(1424)" in text and len(doubt) == 1 and "SSRQ" in doubt[0]


def test_year():
    assert bio.year("24./25.10.1534") == 1534 and bio.year("vor dem 25.1.1562") == 1562 and bio.year(None) is None


def test_impossible_years():
    assert checkids.impossible([1765, 1765], 1766, 1842) and checkids.impossible([1601, 1601], None, 1442)
    assert not checkids.impossible([1450, 1600], 1500, 1560) and not checkids.impossible(None, 1500, 1560)


def test_reviewed_list_names_no_blocked_record():
    rows = [line.split("\t") for line in (checkids.ROOT / "config" / "id_geprueft.tsv").read_text().splitlines()[1:]]
    assert rows and {r[3] for r in rows} == {"richtig", "unklar"}


def test_marriage_markup_that_is_cut_wrong():
    half = hls.parse('<p><span class="hls-alli">1539</span>/1540 Veronika W.</p>')["text"]
    whole = hls.parse('<p><span class="hls-alli">1533 Katharina Ryff, Nonne. Ambrosius </span>Blarer zog fort.</p>')
    whole = whole["text"]
    assert half == "Verheiratet 1539/1540 mit: Veronika W."
    assert whole == "Verheiratet 1533 mit: Katharina Ryff, Nonne. Ambrosius Blarer zog fort."


def test_mentioned_is_said_once():
    a = hls.parse('<p>Erw. zwischen <span class="hls-cit">1462</span> und <span class="hls-cit2">1477</span>, '
                  'Landmann.</p>')
    b = hls.parse('<p><span class="hls-cit">1559</span> erstmals erwähnt, katholisch.</p>')
    assert a["text"].startswith("Erwähnt zwischen 1462 und 1477,") and b["text"].startswith("1559 erstmals erwähnt,")


def test_umlauts_have_to_be_written():
    p = {"titel": "Hans Müller", "text": "geboren 1500, Vogt der Fürsten"}
    assert bio.faults("Hans Mueller diente fuer die Fuersten.", p) == ["Schreibe ä, ö und ü, nicht ae, oe und ue."]
    assert bio.faults("Hans M\\u00fcller war Vogt.", p) == ["Schreibe ä, ö und ü, nicht ae, oe und ue."]


def test_review_counts_the_statements_the_article_denies(monkeypatch):
    monkeypatch.setattr(bio, "ask", lambda *a: (
        "JA | geboren 1500 | geboren 1500\nNEIN | wurde 1496 Subprior | 1496 als Subprior erwähnt\n"
        "JA | Vogt | Vogt", "m"))
    text = "Er wurde 1496 Subprior und war Vogt."
    assert bio.review(text, {"titel": "", "text": ""}) == ["wurde 1496 Subprior (Artikel: 1496 als Subprior erwähnt)"]
    assert bio.review("Er war Vogt.", {"titel": "", "text": ""}) == []  # not a statement of this text
    monkeypatch.setattr(bio, "ask", lambda *a: ("Alles stimmt.", "m"))
    assert bio.review("x", {"titel": "", "text": ""})
