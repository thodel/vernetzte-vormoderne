from vv.refs import read


def one(cites):
    cites = list(cites)
    assert len(cites) == 1, cites
    return cites[0]


def test_qw():
    c = one(read.qw("Reg.: QW I, 2, Nr. 39"))
    assert (c.vols, c.nrs) == (("QW_I_2",), ("39",))
    c = one(read.qw("Druck: QW II/3, 115; Tschudi"))
    assert (c.vols, c.page) == (("QW_II_3",), 115)


def test_rq_page_is_not_split():
    c = one(read.ssrq("Druck: RQ Konolfingen 115 Nr. 67", {}))
    assert (c.vols, c.page, c.nrs) == (("BE_II_4",), 115, ("67",))
    c = one(read.ssrq("RQ Interlaken-Unterseen 353 N 189", {}))
    assert (c.vols, c.page, c.nrs) == (("BE_II_6",), 353, ("189",))


def test_qsg_footnote_digit_is_no_page():
    c = one(read.qsg("Quellen z. Schweiz. Gesch. III2 41; vgl."))
    assert (c.vols, c.page) == (("QSG_AF_03",), None)  # which of its three parts is not said
    c = one(read.qsg("in comitatu Rore, quod Mure nuncupatum est. — Quellen z. Schweiz. Gesch. III2 41; vgl."))
    assert (c.part, c.page) == (3, 41)


def test_work_needs_a_place():
    c = one(read.works("Druck: Kopp, Urk. I, Nr. 52"))
    assert (c.key, c.place) == ("koppurk", "I, Nr. 52")
    assert not list(read.works("wie schon Justinger berichtet"))
    assert one(read.works("(Herrgott III, 748), 1393 (Rüeger)")).place == "III, 748"


def test_role():
    t = "Druck: Gfr. 8, 5. Regest: Oe. 3"
    assert read.role(t, t.index("Gfr")) == "druck"
    assert read.role(t, t.index("Oe")) == "regest"


def test_notes_of_the_website_are_no_citations():
    from vv.refs import text

    note = '<aside class="rueck"><h2>In Zeitschriften</h2><p>Gfr. 16, 86</p></aside>'
    page = text.parse(f"<main><p>Druck: Gfr. 8, 5</p>{note}</main><footer>")
    assert "Gfr. 8, 5" in page.text and "16, 86" not in page.text


def test_lists_of_numbers():
    nrs = lambda t: [c.nrs for c in read.own(t, "QW_I_2")]  # noqa: E731
    assert nrs("1 S. Nr. 335. 391. ¶2 Ohmstal") == [("335", "391")]
    assert nrs("7 S. Nr. 173 und 176.") == [("173", "176")]
    assert nrs("S. Nr. 249 A. 6. 598. ¶3 Heinrich") == [("249", "598")]
    assert nrs("Vgl. oben Nr. 10. 11. 16. 50. 325.") == [("10", "11", "16", "50", "325")]


def test_a_note_or_a_date_is_no_number():
    nrs = lambda t: [c.nrs for c in read.own(t, "QSG_AF_23")]  # noqa: E731
    assert nrs("vgl. Nr. 243, 1 Anm. — ¶1 Gemeint") == [("243",)]
    assert nrs("S. oben Nr. 251,2, Anm. 1.") == [("251",)]
    assert nrs("S. Nr. 24 A. 3. 5. ¶2") == [("24",)]
    assert nrs("Vgl. Nr. 12. 24. Februar 1499.") == [("12",)]
    assert nrs("s. Nr. 12 und 24. Februar 1499.") == [("12",)]


def test_qsg_part_before_the_page():
    c = one(read.qsg("Reg.: QSG XV, 1, S. 618 f.; QW"))
    assert (c.vols, c.page) == (("QSG_AF_15_1",), 618)
    assert not list(read.qsg("Regest: QSG IV/IV, S. 71"))  # N. F., IV. Abt.


def test_qsg_3_has_three_parts():
    c = one(read.qsg("StAAarau, Acta Murensia, fol. 6. – Druck: QSG III, 27."))
    assert (c.part, c.page) == (3, 27)
    c = one(read.qsg("Besitzungen von Rheinau (Quellen zur Schweiz. Geschichte III, 2., S. 65; Zürcher"))
    assert (c.part, c.page) == (2, 65)
    c = one(read.qsg("Urkunde von 1116 (Quellen zur Schweiz. Geschichte III, 52)"))
    assert (c.part, c.page) == (0, None)  # only the volume is certain


def test_role_ends_with_its_bracket():
    t = "1289 (Regesten von Einsiedeln S. 141, Nr. 115), 1292 (Herrgott III, 549)"
    assert read.role(t, t.index("Herrgott")) == "verweis"
    t = "Druck: Tschudi I, 4 (zum Jahr 1291); Kopp, Urk. I, Nr. 52"
    assert read.role(t, t.index("Kopp")) == "druck"


def test_two_fontes():
    assert one(read.works("Cont. Matthiæ Nüwenb. 201 (Fontes IV, 282)")).key == "boehmer"
    assert one(read.works("Druck: Fontes IV, Nr. 123")).key == "frb"


def test_lists_go_on():
    nrs = lambda t: [c.nrs for c in read.own(t, "QW_I_1")]  # noqa: E731
    assert nrs("vgl. Nr. 344 und 1264 Nov. 1.") == [("344", "1264")]
    assert nrs("vgl. Nr. 422, 2 und 425 f.") == [("422", "425")]
    assert nrs("vgl. Nr. 229, 3 und 4.") == [("229",)]
    assert nrs("vgl. Nr. 399, 453 a, 932. ¶9") == [("399", "453a", "932")]


def test_role_of_a_series_in_brackets():
    t = "Druck: P. X. Weber, Bürgerbuch (Gfr. 75) 103 ff."
    assert read.role(t, t.index("Gfr")) == "druck"
    t = "Druck: Jecklin, Nr. 21, irrig (Teildruck); Thommen III, Nr. 301"
    assert read.role(t, t.index("Thommen")) == "druck"
    t = "Druck: Neugart II, 258 (Verbesserungen Gfr. 2, 62 Anm.)"
    assert read.role(t, t.index("Gfr")) == "verweis"


def test_qw_first_part_is_cited_by_number():
    c = one(read.qw("des Bundesbriefes von 1315 (QW I/2, 807) entspricht"))
    assert (c.page, c.nrs) == (None, ("807",))
    assert one(read.qsg("Acta Murensia ed. Kiem in Quellen z. Schweiz. Geschichte III8 74.")).page == 74


def test_qw_supplement_and_roll_number():
    assert one(read.qw("Kirchherr von Neu-Rapperswil: QW I, 3, N 72.")).nrs == ("N72",)
    assert one(read.qw("Nachtherberge (QW II 2 35 S. 159 Anm. 2)")).page == 159


def test_bern_first_edition():
    assert one(read.ssrq("RQ Bern I 104 N 156", {})).older
    assert not one(read.ssrq("RQ Bern I/II 694 Nr. 177", {})).older
    assert not one(read.ssrq("RQ Bern III 71 Nr. 40", {})).older
    c = one(read.ssrq("Druck: RQ Bern I 4/1, 425 Nr. 167 f.", {}))
    assert (c.vols, c.page, c.nrs) == (("BE_I_4.1",), 425, ("167",))


def test_more_ssrq_forms():
    c = one(read.ssrq("vgl. RQ LU 1/3 Nr. 339 Art. 190", {}))
    assert (c.vols, c.nrs) == (("LU_I_3",), ("339",))
    assert one(read.ssrq("Druck: RQ Vogtei Willisau II, S. 26 (Nr. 11b)", {})).vols == ("LU_II_2.2",)
    assert one(read.ssrq("SSRQ TG I/2, Nr. 56", {})).vols == ("TG_I_1-2",)
    assert one(read.ssrq("SSRQ TG I/4, Nr. 366", {})).nrs == ()  # part 4 is not on the site
    assert one(read.ssrq("SSRQ Aargau II/9, S. 116", {})).vols == ("AG_II_9",)
    c = one(read.ssrq("RQ Bern Stadt III. 89 N 50", {}))
    assert (c.vols, c.page) == (("BE_I_3",), 89)


def test_bern_short_only_in_bern():
    c = one(read.ssrq("(RQ III 183 Nr. 78)", {}, "BE_I_4.1"))
    assert (c.vols, c.page, c.older) == (("BE_I_3",), 183, False)
    assert one(read.ssrq("RQ II4 74 N 171", {}, "BE_I_5")).older
    assert one(read.ssrq("RQ IV1 396 N 167a", {}, "BE_I_6.1")).vols == ("BE_I_4.1",)
    assert not list(read.ssrq("(RQ III 183 Nr. 78)", {}, "LU_I_3"))


def test_bern_stadt_single_numeral():
    assert one(read.ssrq("RQ Bern Stadt X", {})).vols == ("BE_I_10",)
    assert one(read.ssrq("RQ Bern Stadt XI. 315", {})).page == 315
    c = one(read.ssrq("RQ Bern Stadt IX/1. 317 N 144", {}))
    assert (c.vols, c.page) == (("BE_I_9.1",), 317)


def test_ssrq_be_spelled_out():
    c = one(read.ssrq("(SSRQ BE I/1 und 2, Nr. 239, S. 331)", {}))
    assert (c.vols, c.page) == (("BE_I_1_und_2",), 331)
    c = one(read.ssrq("(SSRQ BE II/8.1, S. 25, 36)", {}))
    assert (c.vols, c.page) == (("BE_II_8",), None)
    c = one(read.ssrq("RQ Bern Stadt IX.1 und", {}))
    assert (c.vols, c.page) == (("BE_I_9.1",), None)
    c = one(read.ssrq("RQ Bern Stadt IX.1.320). 26.", {}))
    assert (c.vols, c.page) == (("BE_I_9.1",), 320)
    assert one(read.ssrq("RQ Bern Stadt III.12 N 5", {})).page == 12


def test_abbreviation_list_is_no_reference():
    t = "*JbSG – Jahrbuch für schweizerische Geschichte. 45 Bde. 1876–1920.* Zürich."
    assert not list(read.works(t))
    assert list(read.works("vgl. Jahrbuch für schweizerische Geschichte 45, S. 12"))


def test_volume_links_of_works():
    from vv.refs.collect import band_url

    tub = next(w for w in read.work_list() if w["key"] == "tub")
    c = one(read.works("Druck: UB TG VI Nr. 2606 S. 177."))
    assert c.key == "tub"
    assert band_url(tub, c.place).endswith("Urkundenbuch_Bd_6.pdf")
    assert band_url(tub, "S. 12") == ""
    assert [x.key for x in read.works("DIERAUER II 298f. FELLER I 419.")] == ["dierauer", "feller"]
    assert one(read.works("westlich von Zell (Top. Atlas, Blatt 68)")).place == "68"
    assert one(read.works("URZH VI, 7316; 7318")).key == "urzh"


def test_steck_tobler_by_page_and_number():
    c = one(read.steck("Druck: Steck und Tobler p. 707 Nr. 1660."))
    assert (c.ed, c.vols, c.page, c.nrs) == ("smr", ("STECK_TOBLER",), 707, ("1660",))
    c = one(read.steck("STECK und TOBLER Aktensammlung z. Gesch. d. Berner Reform. 1923 712 Nr. 1667"))
    assert (c.page, c.nrs) == (712, ("1667",))
    c = one(read.steck("Steck-Tobler, Aktensammlung, Nr. 631, Nr. 633"))
    assert c.page is None and c.nrs == ("631", "633")
    c = one(read.steck("Steck und Tobler I 946 30 (Nr. 2105)"))
    assert (c.page, c.nrs) == (946, ("2105",))
    assert (
        one(
            read.steck("Steck-Tobler, Aktensammlung zur Geschichte der Berner Reformation 1521–1532, Bern 1923, S. 12")
        ).page
        == 12
    )
    assert one(read.own("vgl. Nr. 512", "STECK_TOBLER")).ed == "smr"


def test_anshelm_by_volume_and_page():
    def got(text):
        return [(c.vols[0], c.page) for c in read.anshelm(text)]

    assert got("vgl. Anshelm III. 134.") == [("ANSHELM_3", 134)]
    assert got("ANSHELM I 115, 177f., 185. Dazu E. A.") == [("ANSHELM_1", 115), ("ANSHELM_1", 177), ("ANSHELM_1", 185)]
    assert got("Anshelm I. 270. II. 25. III. 177") == [("ANSHELM_1", 270), ("ANSHELM_2", 25), ("ANSHELM_3", 177)]
    assert got("ANSHELM II 123 (1499) I 321 (1487), 366 (1490)")[1:] == [("ANSHELM_1", 321), ("ANSHELM_1", 366)]
    assert got("Anshelms Chronik III pag 477") == [("ANSHELM_3", 477)]
    assert got("Val. Anshelm, Berner Chronik II 50.") == [("ANSHELM_2", 50)]
    assert got("(Anshelm 4.423)") == [("ANSHELM_4", 423)]
    # a smaller number after it is a note or a line, a line number may stand before the page
    assert got("ANSHELM I 305. 4 Vgl.") == [("ANSHELM_1", 305)]
    assert got("Anshelm II 35 177") == [("ANSHELM_2", 177)]
    # no volume, or the abbot of Einsiedeln
    assert got("nach Anshelm 7000 Mann") == [] and got("Abt Anshelm S. 103") == []


def test_hidber_by_number() -> None:
    def got(text: str) -> list[tuple[str, tuple[str, ...]]]:
        return [(c.vols[0], c.nrs) for c in read.hidber(text)]

    assert got("Reg.: Hidber 1119. 1120; Oe. 7") == [("HIDBER_1", ("1119",)), ("HIDBER_1", ("1120",))]
    assert got("Hidber Nr. 1804.") == [("HIDBER_2", ("1804",))]
    page = list(read.hidber("Schweiz. Urkundenregister II, 420)."))
    assert [(c.vols, c.page, c.nrs) for c in page] == [(("HIDBER_2",), 420, ())]
    both = got("Schweiz. Urkundenregister II, 169, Nr. 823 und 824, Brandi")
    assert both == [("HIDBER_1", ("823",)), ("HIDBER_1", ("824",))]
    three = got("Schweizer. Urk.-Reg. 1617, 1624 u. 1626. Stumpf")
    assert three == [("HIDBER_1", (n,)) for n in ("1617", "1624", "1626")]
    assert got("Schweiz. Urkundenregister 1341 n o 1331 und Stumpf") == [("HIDBER_1", ("1331",))]
    assert got("Hidber III, 2953") == []  # the third volume is not on the site
    assert got("Basilius Hidber, 1817–1901") == []


def test_justinger_by_page_and_number() -> None:
    def got(text: str) -> list[tuple[int | None, tuple[str, ...]]]:
        return [(c.page, c.nrs) for c in read.justinger(text)]

    assert got("Justinger S. 137 f., 398 f.") == [(137, ()), (398, ())]
    assert got("JUSTINGER 164 N 261") == [(164, ("261",))]
    assert got("An. Bern. Chron. (S. 421)") == [(421, ())]
    assert got("nach Justinger 10 Wochen") == []
    assert got("JUSTINGER 1430/33") == []
    assert got("Justinger S. 74/75, 354/355.") == [(74, ()), (354, ())]


def test_editions_not_meant() -> None:
    assert read.singles("Vergl. Justinger 368.", "ea", "EA_1") == []
    assert read.singles("s. Hidber 45.", "qsg", "QSG_AF_20") == []


def test_project_link_with_its_label_and_over_two_lines() -> None:
    from vv.refs import text

    page = text.parse(
        '<main><div><span class="l">Siegel. <a class="xref konkordanz" href="https://x.ch/5" title="Thurgauisches Urkundenbuch">'
        'Druck: UB TG V, Nr.</a> 2197. Reg.: <a class="xref hidber" href="https://y.ch/1" title="H">Hidber</a>\n'
        '</span><span class="l"><a class="xref hidber" href="https://y.ch/1" title="H">1392</a>, Oechsli 10.</span></div></main><footer>'
    )
    assert [page.text[a:b] for a, b, *_ in page.links] == ["UB TG V, Nr.", "Hidber 1392"]
    assert [read.role(page.text, a) for a, *_ in page.links] == ["druck", "regest"]


def test_linked_works_are_those_of_the_list() -> None:
    from vv.refs.collect import BARE, LINKED, _extern

    keys = {w["key"]: w for w in read.work_list()}
    assert {k for k in LINKED.values() if k} <= set(keys)
    assert _extern("Aegidius Tschudi, Chronicon Helveticum, hg. J. R. Iselin, Bd. I, 1734", keys, {}, "") == "tschudi"
    assert [
        x for x in ("Nr.", "S.", "Geschichte, S.", "Segesser a. O.", "Stettlers Regesten") if not BARE.match(x)
    ] == [
        "Segesser a. O.",
        "Stettlers Regesten",
    ]
