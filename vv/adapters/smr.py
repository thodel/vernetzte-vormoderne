"""Medieval and Early Modern Swiss Materials (reread; thodel/swiss-early-modern-reread): source editions outside the great
series, so far R. Steck, G. Tobler, Aktensammlung zur Geschichte der Berner-Reformation 1521-1532 (STECK_TOBLER).

The site is built like that of the QSG, so its register and pieces are read the same way (adapters.qsg): only a «sicher» link
becomes an id of the record."""
from __future__ import annotations

from . import qsg

SITE = "https://thodel.github.io/swiss-early-modern-reread/"


def load():
    return qsg.load("smr", "docs/g/register.json", SITE)


def documents():
    return qsg.documents("smr", SITE)
