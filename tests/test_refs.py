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
    assert (c.vols, c.page) == (("QSG_AF_03",), 41)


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
