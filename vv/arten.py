"""What a pair with the same wording is (issue #6): the same piece, a piece inside a longer text, a renewal, a borrowed
passage or a formula.

The edges of vv.textlinks say only that two texts share wording. The kind comes from what is known of both documents:

  Formel                        little of the match is rare (OWN, OWN_SAME), and its longest passage is short
                                (FORMULA_WORDS): titles, dating and clauses of papal and royal charters
  gleicher Text, gleiche Zeit   `wortlaut`, dated no more than NEAR_YEARS apart, of like length: across two sources
                                mostly the same piece, sometimes a parallel charter (docs/arten.md)
  ganz in einem längeren Text   `wortlaut`, the shorter text not half as long as the longer one, at any date: a letter
                                in an Abschied, an entry in an Urbar or Kopialbuch, an insert, several pieces under one
                                number
  gleicher Text, andere Zeit    `wortlaut`, further apart: a renewal, a confirmation, a common formulary, or the same
                                piece dated differently by the two editions
  gemeinsame Stelle, gleiche Zeit   `stelle`, dated alike: letter and Abschied, draft and treaty, a part printed twice
  gemeinsame Stelle, andere Zeit    `stelle`, further apart: a passage taken over, a formulary, a book and its entry
  Datum fehlt                   one of the two has no year

Only figures: the kind of every edge is computed from links/document_edges.csv and the documents when the site is built.
Persons and places are not used yet: the joint index names the parties only for some sources."""
from __future__ import annotations

NEAR_YEARS = 1          # as vv.docmap: a year apart is the same time (old and new style, dating by the editors)
LIKE_LENGTH = .5        # the shorter text at least this part of the longer: «gleicher Text», not «in einem längeren»
OWN = .65               # Formel: less than this part of the match in shingles of few documents (vv.textlinks.SCARCE),
OWN_SAME = .3           # for `wortlaut` less than this (a short piece copied often, as truces renewed every month, has
                        # common shingles of its own: 0.38 to 0.44 in pieces the editors call the same)
FORMULA_WORDS = 60      # and the longest passage shorter than this many words

ARTEN = ("gleicher Text, gleiche Zeit", "ganz in einem längeren Text", "gleicher Text, andere Zeit",
         "gemeinsame Stelle, gleiche Zeit", "gemeinsame Stelle, andere Zeit", "Formel", "Datum fehlt")
SAME_TIME, INSIDE, OTHER_TIME, PASSAGE_SAME_TIME, PASSAGE_OTHER_TIME, FORMULA, NO_DATE = range(len(ARTEN))


def art(edge: dict, a: dict, b: dict) -> int:
    """Index in ARTEN for an edge of links/document_edges.csv between the documents a and b."""
    rare = int(edge["own"]) / max(1, int(edge["words"]))
    if rare < (OWN_SAME if edge["grade"] == "wortlaut" else OWN) and int(edge["longest"]) < FORMULA_WORDS:
        return FORMULA
    lengths = sorted((a.get("words") or 1, b.get("words") or 1))
    if edge["grade"] == "wortlaut" and lengths[0] / lengths[1] < LIKE_LENGTH:
        return INSIDE
    if not (a.get("year") and b.get("year")):
        return NO_DATE
    near = abs(a["year"] - b["year"]) <= NEAR_YEARS
    if edge["grade"] == "wortlaut":
        return SAME_TIME if near else OTHER_TIME
    return PASSAGE_SAME_TIME if near else PASSAGE_OTHER_TIME
