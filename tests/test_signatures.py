"""Archive signatures in one spelling (issue #4)."""
from vv.signatures import signatures


def test_old_and_new_spellings_of_one_charter_come_out_alike():
    assert signatures("Stifts-A. St. Gallen D. D. 1. E. 1. — Orig.: Pg.") == {"stift:st. gallen|dd1e1"}
    assert signatures("Original: StiASG, DD1 E1; Pergament, 20 x 10,5 cm") == {"stift:st. gallen|dd1e1"}
    assert signatures("Staats-A. Aarau, Königsfelden 49. — Orig.: Pg.") == {"staat:aargau|u17/49"}
    assert signatures("StAAG U.17/0049") == {"staat:aargau|u17/49"}
    assert signatures("Perg. 4 cm im StAArgau: Königsfelden 763") == {"staat:aargau|u17/763"}
    assert signatures("Original: StASZ, Urk. Nr. 106, Perg.") == signatures("Staats-A. Schwyz, Nr. 106. – Orig.: Pg.")


def test_numbers_stay_apart():
    assert signatures("Staats-A. Luzern, Tr. 143, Nr. 9. — Orig.") == {"staat:luzern|143/9"}
    assert signatures("Staats-A. Luzern, Tr. 14, Nr. 39. — Orig.") != signatures("Staats-A. Luzern, Tr. 143, Nr. 9.")


def test_no_number_no_codex_without_folio_and_nothing_in_parentheses():
    assert signatures("Überlieferung Staatsarchiv Bern. Pergamentene Urkunde") == set()
    assert signatures("StALU COD 1055 („Ältestes Ratsbüchlein“)") == set()
    assert signatures("StALU COD 1245 von 1573, fol. 31r") == {"staat:luzern|cod1245von1573fol31r"}
    assert signatures("dem Kloster Königsfelden (Staats-A. Aarau, Königsfelden 157).") == set()
