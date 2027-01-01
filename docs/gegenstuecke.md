# Gegenstücke je Edition

Stand 1.1.2027. Code: `vv/gegenstuecke.py`, Dateien: `links/gegenstuecke/<quelle>.csv`, Issue
[#8](https://github.com/thodel/vernetzte-vormoderne/issues/8).

Was hier gefunden wird, soll dort erscheinen, wo gelesen wird: auf der Seite des Stücks in seiner Edition. Dafür gibt es
je Quelle eine Datei. Jede Edition liest beim Bau ihrer Seiten die eigene Datei und zeigt einen Kasten «Derselbe Text in
…». Den Kasten baut jede Edition in ihrem eigenen Repo.

## Was drinsteht

Jedes Paar steht in den Dateien beider Dokumente. Aufgenommen sind:

- **Paare mit gemeinsamem Wortlaut** (`links/document_edges.csv`) mit ihrer Art nach `vv/arten.py`
  ([docs/arten.md](arten.md)). Formeln fehlen.
- **Dasselbe Dokument** nach `vv/samedoc.py` ([docs/dasselbe.md](dasselbe.md)), Stufe «sicher» oder «wahrscheinlich»,
  auch ohne gemeinsamen Wortlaut: Verweis der Herausgeber, gleiche Archivsignatur, gleicher Tag mit ähnlichem Inhalt.
  Die Stufe «möglich» fehlt.
- **Derselbe Fall** vor zwei Gerichten (Chorgerichtsmanuale und Turmbücher) nach `links/same_cases.csv`
  ([docs/dasselbe.md](dasselbe.md)): `belege` enthält `fall`, `dasselbe` bleibt leer, denn es sind zwei Dokumente.

| Spalte | Inhalt |
|---|---|
| `stueck`, `stueck_url` | das Stück dieser Edition (Id ohne Quelle) und seine Seite |
| `quelle`, `gegenstueck` | Quelle und Id des Gegenstücks |
| `titel`, `datum`, `url` | Titel, Datum (sonst Jahr) und Seite des Gegenstücks, wie in `documents.jsonl` |
| `art` | was der gemeinsame Text ist; leer ohne gemeinsamen Wortlaut |
| `anteil` | Anteil am kürzeren Text in %; leer ohne gemeinsamen Wortlaut |
| `dasselbe` | Stufe von `vv/samedoc.py`; leer, wenn das Paar dort nicht steht |
| `belege` | Belege von `vv/samedoc.py`: herausgeber, wortlaut, signatur, signatur-teil, tag, inhalt; dazu `fall` = derselbe Fall, zwei Dokumente |
| `herausgeber` | 1 = die Herausgeber verweisen selbst auf das Gegenstück; sonst maschinell gefunden |

Die Dateien enthalten nur Ids, Titel, Daten, Zahlen und Links, keinen Text.

| Quelle | Gegenstücke | Stücke | davon maschinell gefunden |
|---|---|---|---|
| SSRQ | 15 682 | 7 599 | 13 875 |
| EA | 3 439 | 1 612 | 2 847 |
| QSG | 2 254 | 1 763 | 2 202 |
| Turmbücher | 2 364 | 1 447 | 2 364 |
| Bullinger | 1 863 | 1 708 | 1 863 |
| Quellenwerk | 1 333 | 739 | 775 |
| Königsfelden | 1 196 | 567 | 1 196 |
| Chorgerichtsmanuale | 1 135 | 859 | 1 135 |
| Steck/Tobler | 432 | 341 | 349 |
| St. Galler Missiven | 432 | 300 | 432 |
| Thuner Missiven | 223 | 154 | 223 |
| Stillstandsprotokolle | 145 | 72 | 145 |

Gegenstücke innerhalb derselben Quelle sind mitgezählt: etwa dasselbe Stück in zwei SSRQ-Bänden oder zwei Verhöre
derselben Person in den Turmbüchern.

## Für den Kasten in der Edition

- **Kennzeichnen:** Steht `herausgeber` auf 0, ist das Gegenstück maschinell gefunden und nicht geprüft. Das soll im
  Kasten stehen, ebenso die Art.
- **Schon bekannt:** Bei `herausgeber` = 1 nennt die Edition das Gegenstück meist selbst. Ob es im Kasten noch einmal
  erscheint, entscheidet die Edition.
- **Innerhalb einer Quelle** heisst «gleicher Text, gleiche Zeit» oft Parallelurkunde, nicht dasselbe Stück
  ([docs/arten.md](arten.md)).

## Auf den Seiten hier

Steht dasselbe Dokument in zwei Editionen und nennen beide Register dieselbe Person, so zählte die Karte es bisher
zweimal. Jetzt nennen die Personenseite und die Karte daneben die Zahl der verschiedenen Dokumente. Als ein Dokument
gelten Dokumente, die `vv/samedoc.py` «sicher» dasselbe nennt. Das betrifft 149 Personen, am meisten Heinrich
Bullinger: Er ist in 12 161 Dokumenten genannt, 72 davon stehen als derselbe Brief zugleich in Bullinger Digital und
in der QSG; es sind also 12 089 verschiedene.

## Ausführen

`make gegenstuecke`, nach `make textlinks` und `make samedoc`. Der Lauf braucht wenige Sekunden.
