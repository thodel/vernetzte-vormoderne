import json
import re

import pytest
from lxml import html

from vv import gittree
from vv.adapters import qsg, thun
from vv.common import DOC_SOURCES, KINDS, NORM, TEXT_KINDS, document
from vv.texts import cut, guess_lang, html_text, iso_date, tei_text, xml


@pytest.mark.parametrize("line, date", [
    ("1251 Mai 16.", "1251-05-16"), ("1291, 1. August", "1291-08-01"), ("30. Mai [1499]", "1499-05-30"),
    ("1575 Aprilis 30", "1575-04-30"), ("[1258] Ianuarii 18", "1258-01-18"), ("1428 décembre 1", "1428-12-01"),
    ("9. V. 1674", "1674-05-09"), ("1680 X 26", "1680-10-26"), ("1357 (n. st.) janvier 9", "1357-01-09"),
    ("1564.) Februar 29", "1564-02-29"), ("3 Messidor VII [21. Juni 1799]", "1799-06-21"),
    ("5. bis 17. August 1795", "1795-08-05"), ("27. Juli bis 4. August 1763", "1763-07-27"),
    ("20. und 21. April 1728", "1728-04-20"), ("1499, 3. Mai, 1500", "1499-05-03"),
    ("1474 März 7 – 1505 Dezember 15", "1474-03-07"),
    ("1352 nach Oktober 16", None), ("vor 1486 Mai 3", None), ("1471/72", None), ("ab 1437", None),
    ("1618-01-01 – 1618-12-31", None), ("1500 Februar 31", None), ("", None), (None, None)])
def test_iso_date(line, date):
    assert iso_date(line) == date


def test_steck_tobler_prints_the_month_first():
    from vv.adapters.qsg import _day
    assert iso_date(_day("STECK_TOBLER", "Januar 14 [1527]"), 1527) == "1527-01-14"
    assert iso_date(_day("STECK_TOBLER", "Vor März 10 [1530]"), 1530) is None      # no day of its own
    assert _day("QSG_AF_24", "Januar 14 [1527]") == "Januar 14 [1527]"


def test_iso_date_refuses_another_year():
    assert iso_date("Project vom 4. Juli 1655", 1655) == "1655-07-04"
    assert iso_date("Project vom 4. Juli 1655", 1701) is None


def test_tei_text_is_the_source_without_notes_and_abbreviations():
    el = xml(b"""<p xmlns="http://www.tei-c.org/ns/1.0"><lb/>Wir der schult<pc force="weak">-</pc><lb break="no"/>heize,
      <choice> <abbr>un</abbr> <expan>und</expan> </choice> die burger<ref type="note" target="#n1">1</ref>
      <note>Anmerkung</note>costan<reg type="lb">\xc2\xac</reg>
      <lb break="no"/>tzer <hi rend="italic">beurkunden</hi></p>""")
    assert tei_text(el) == "Wir der schultheize, und die burger costantzer beurkunden"
    assert tei_text(el, skip=lambda e: e.get("rend") == "italic").endswith("costantzer")


def test_html_text_drops_line_numbers_and_note_marks():
    el = html.fromstring('<div><span class="l"><span class="ln">13</span>köuff ge-\n</span>\n<span class="l">'
                         '<span class="ln">14</span>schehen<sup>a</sup> sind</span><span class="pb">S. 1r</span></div>')
    assert html_text(el) == "köuff geschehen sind"


def test_cut_and_lang():
    assert cut("kurz") == "kurz"
    assert cut("eins zwei, drei", 11) == "eins zwei …"
    assert guess_lang("Wir der schultheiss und der rat ze Bern tuͦnd kunt mit disem brief das wir in dem jare") == "de"
    assert guess_lang("In nomine domini amen nos frater et conventus notum facimus quod ad preces eius est") == "la"
    assert guess_lang("zu kurz") is None


def test_summaries_in_german_are_reports():
    assert qsg._text_kind("QSG_AF_24", "Er dankt für die Nachrichten. „Vide autem, frater“") == "referat"
    assert qsg._text_kind("QSG_AF_24", "S. Non habeo sane, reverende pater, quod scribam") == "wortlaut"
    assert qsg._text_kind("QSG_AF_20", "Uns sind ilends diser stund brief von unsern hauptlüten zukomen") == "wortlaut"
    assert qsg._text_kind("QSG_AF_03", "") is None


def test_document_year_comes_from_the_date():
    r = document("ea", "x", "t", date="1291-08-01", year_to=1291)
    assert (r["id"], r["year"], r["year_to"]) == ("ea:x", 1291, None)


def test_a_year_alone_is_no_date():
    d = document("qw", "1", "t", date="1269-00-00")
    assert (d["date"], d["year"]) == (None, 1269)


def test_thun_leaves_a_doubtful_century_open():
    dates = {f"v_{n}": {"year": 1420 + n % 20, "date_text": "anno mo cccc xxviij"} for n in range(60)}
    dates |= {"v_60": {"year": 1239, "date_text": "Barnabe anno dm ijcxxxix etc."},        # read for iiijc
              "v_61": {"year": 1331, "date_text": "Georii anno domini mo cccmo xxxjo"},
              "v_62": {"year": 1536, "date_text": "Jacobi anno millmo cccc xxxvijo"},      # contradicts itself
              "v_63": {"year": 1535, "date_text": "Mathei anno etc. xxxv"},                # century supplied
              "v_64": {"year": 1588, "date_text": "Actum 8.ten januarij Jm 1588.ten"},     # a later letter, kept
              "v_65": {"year": 1390, "date_text": "Pauli conversionis anno mo ccc xc"}}    # fits no century: kept
    open_year = thun.doubtful_years(dates, dict.fromkeys(dates, "v")) - thun.FALSE_YEAR
    assert open_year == {"v_60", "v_61", "v_62", "v_63"}


def test_gittree_wants_only_the_listed_paths(monkeypatch, tmp_path):
    monkeypatch.setattr(gittree, "GIT", tmp_path)
    paths = ["s/a.json", "v/*/d/*.html"]
    monkeypatch.setattr(gittree, "spec", lambda s: {"repo": "x/y", "commit": "c", "paths": paths})

    def git(repo, *args, **kw):
        if args[0] == "ls-tree":
            assert args[-2:] == ("s/a.json", "v")
            return b"100644 blob 1\ts/a.json\x00100644 blob 2\tv/B/d/1.html\x00100644 blob 3\tv/B/p.html\x00"
        return b"commit"
    monkeypatch.setattr(gittree, "_git", git)
    assert gittree.tree("x") == {"s/a.json": "1", "v/B/d/1.html": "2"}


# ------------------------------------------------------------------ the lists in the repository

@pytest.mark.parametrize("source", DOC_SOURCES)
def test_list_keeps_the_contract(source):
    path = NORM / source / "documents.jsonl"
    rows = [json.loads(x) for x in path.open()]
    assert len({r["id"] for r in rows}) == len({r["url"] for r in rows}) == len(rows) > 900
    for r in rows:
        assert r["source"] == source and r["id"] == f"{source}:{r['local_id']}"
        assert r["url"].startswith("https://") and r["kind"] in KINDS and r["text_kind"] in (None, *TEXT_KINDS)
        assert r["date"] is None or re.fullmatch(r"\d{4}-\d\d-\d\d", r["date"])
        # Thun's dates are computed from feasts and weekdays and can fall just across the turn of the year written
        assert not r["date"] or abs(r["year"] - int(r["date"][:4])) <= (source == "thun")
        assert r["year"] is None or 500 <= r["year"] <= 1901
        assert len(r["regest"] or "") <= 302 and len(r["title"] or "") <= 450, "a list, not the texts"
        assert "text" not in r


def test_nothing_protected_is_listed():
    q = {json.loads(x)["extra"]["volume"] for x in (NORM / "qsg" / "documents.jsonl").open()}
    free = {"QSG_NF_I_1", "QSG_NF_I_2", "QSG_NF_II_1", "QSG_NF_II_2", "QSG_NF_III_5", "QSG_NF_III_6"}   # qsg_print#4
    assert all(v.startswith("QSG_AF_") or v in free for v in q), "no protected volume of the Neue Folge"
    assert free <= q
    # Bd. 15/2 is free (Glättli † 1946, qsg_print#3), but holds only apparatus: in the register, not among documents
    assert "QSG_AF_15_2" not in q
    assert any("QSG_AF_15_2" in json.loads(x)["extra"]["volumes"] for x in (NORM / "qsg" / "persons.jsonl").open())
    assert not q & {"QSG_AF_11", "QSG_AF_12", "QSG_AF_19"}
    for x in (NORM / "bullinger" / "documents.jsonl").open():
        assert json.loads(x)["regest"] is None, "Bullinger Digital: no regest and no text"
