# Dasselbe Dokument in zwei Quellen

Stand 18.12.2026. Code: `vv/samedoc.py`, Ausgabe: `links/same_documents.csv`, Issue
[#4](https://github.com/thodel/vernetzte-vormoderne/issues/4).

Dieselbe Urkunde steht oft in einer Edition im Wortlaut und in einer anderen nur als Regest, als Referat oder in einer
neuen Lesung. Die Liste bringt alle Belege dafür zusammen, je Paar aus zwei verschiedenen Quellen, und stuft sie wie
die Personen ein. Dokumente werden nie zusammengeführt. Die Paare sind **maschinell zusammengestellt**; gelesen wurden
nur Stichproben.

## Belege und Stufen

| Stufe | Beleg (`belege`) | Bedingung |
|---|---|---|
| sicher | `herausgeber` | Die Herausgeber nennen das Stück als Druck, Regest oder gleichen Text ([verweisnetz.md](verweisnetz.md)) |
| sicher | `wortlaut` | gleicher Wortlaut ([textstellen.md](textstellen.md)) und höchstens ein Jahr auseinander |
| wahrscheinlich | `tag` | gleiches Tagesdatum und ähnlicher Inhalt: Kosinus der `inhalt`-Vektoren mindestens 0,75 ([aehnlichkeit.md](aehnlichkeit.md)) |
| möglich | `inhalt` | gegenseitig der nächste Nachbar aus der anderen Quelle, Kosinus mindestens 0,75, höchstens ein Jahr auseinander (auf der Karte «gleiche Sache?») |

Ein Paar erhält die höchste Stufe, die es erreicht, und alle seine Belege. `tage` ist der Abstand der Tagesdaten, `cos`
die inhaltliche Nähe. Die Datei enthält nur Ids und Zahlen, keinen Text.

## Zahlen

3 237 Paare: 2 052 sicher, 826 wahrscheinlich, 359 möglich. 490 der wahrscheinlichen Paare tragen nur den Beleg
`tag`; davon verbinden die Herausgeber 84 mit einem blossen Verweis («vgl.») und der Textvergleich 36 mit einer gemeinsamen
Textstelle (9 beides), die übrigen 379 hat bisher nichts verbunden.

| Quellen | sicher | wahrscheinlich | möglich |
|---|---|---|---|
| Bullinger – QSG | 1 007 | 117 | 33 |
| EA – SSRQ | 342 | 425 | 188 |
| Quellenwerk – SSRQ | 414 | 74 | 30 |
| EA – Quellenwerk | 158 | 106 | 8 |
| Königsfelden – Quellenwerk | 15 | 61 | 2 |
| QSG – SSRQ | 43 | 17 | 10 |
| Königsfelden – SSRQ | 39 | 13 | 0 |
| EA – QSG | 5 | 9 | 33 |
| übrige | 30 | 4 | 55 |

## Auf der Karte

`vv.docmap site` liest die Liste und schreibt die Stufe in jede Linie der Dokumentkarte (`dokumente.html`). Die Auswahl
«Linien: dasselbe Dokument, nach Stufe» färbt die 3 237 Paare nach Stufe; das Blatt eines Dokuments nennt bei jedem
Gegenstück die Stufe. Die 379 Paare, die nichts sonst verbindet, bekommen eine eigene Art: «gleicher Tag (Vorschlag)»,
mit der inhaltlichen Nähe. Die Tabelle unter der Karte zählt die Stufen je Quellenpaar.

## Warum diese Schwellen

**Gleiches Datum mit gemeinsamen Personen oder Orten trägt nicht.** Von den 712 Paaren mit gleichem Tagesdatum, die
die Herausgeber verbinden, teilt keines eine Person oder einen Ort, der im gemeinsamen Index in zwei Quellen steht; der
Index ist dafür zu dünn. Die 83 Paare, die so neu gefunden würden, sind meist Zufall (ein Brief an Bullinger und eine
St. Galler Missive vom selben Tag, die beide Luther nennen).

**Gleiches Datum mit ähnlichem Inhalt trennt gut.** Unter den 17 972 Paaren aus zwei Quellen mit gleichem Tagesdatum
liegt die inhaltliche Nähe der Paare, die die Herausgeber als dasselbe Stück nennen, im Median bei 0,81, bei den
übrigen bei 0,45. Ab 0,75 bleiben 215 der 303 genannten Paare und 611 bisher unverbundene (gemessen vor dem Einbau der Stufen; gezählt
wurden nur Paare mit Vektoren für beide Dokumente).

**Stichproben**, gelesen am 18.12.2026: Titel, Regest und die ersten rund 1 800 Zeichen des Texts beider Dokumente.
Gelesen hat Claude, nicht Fachleute. Die Paare sind zufällig gezogen (`random.seed` 4 aus den 611 bisher unverbundenen
Paaren mit gleichem Tagesdatum und Kosinus ≥ 0,75, `random.seed` 7 aus den möglichen Paaren); alle 30 der ersten Probe
stehen heute als «wahrscheinlich» in der Liste.

| Stufe | Paare | dasselbe Dokument | unsicher | verwandt, aber anders | nichts |
|---|---|---|---|---|---|
| wahrscheinlich, bisher unverbunden | 30 | 24 | 2 | 4 | – |
| möglich | 20 | 7 | 1 | 10 | 2 |

- **Wahrscheinlich, verwandt:** eine Nebenurkunde vom selben Tag (der Revers der Glarner zum Glarnerbund 1352), ein
  eigener Vertrag einer Landschaft (Saanen mit Mailand neben dem Bündnis der Orte, 1498), eine Parallelurkunde
  (Österreichs Aussöhnung mit Schwyz neben der mit Luzern, 1352) und ein Chronikbericht über den Waffenstillstand von
  1386 neben der Urkunde. **Unsicher:** ein EA-Regest fasst zwei Urkunden König Sigmunds zusammen, von denen die SSRQ
  eine bringt (1415); bei der Landgrafschaft Buchsgau (1426) hat die SSRQ-Seite nur einen Titel.
- **Möglich, verwandt:** Briefe derselben Korrespondenz an verschiedenen Tagen (vier Paare), Vollmacht und Vermittlung,
  Konferenz und spätere Abmachung, zwei Kapitulationen desselben Feldzugs, zwei Pfandbriefe an denselben Ritter.
  **Unsicher:** ein Spruch der Rapperswiler 1511 in den EA, den die SSRQ Thurgau mit dem ganzen Verfahren unter 1512
  bringt. **Nichts:** zwei Paare, die nur der Aussteller oder die Partei verbindet.
- Bei 9 der 30 und 4 der 20 Paare hatte eine Seite nur Titel und Regest, keinen Text.

Beispiele für «wahrscheinlich»: die Ewige Richtung 1474 in den EA und in der SSRQ Zug, Berns Schutzvertrag mit
Savoyen 1268 im Quellenwerk und in der SSRQ Bern, die Bestätigung der Freiheiten Königsfeldens 1441 im Urkundenbuch
Königsfelden und in der SSRQ Aargau.

## Grenzen

- **Archivsignaturen** stehen noch nicht in den Dokumenten aller Quellen und sind darum noch kein Beleg.
- **Alter und neuer Stil:** Nur 2 bekannte Paare liegen 10 oder 11 Tage auseinander; die Umrechnung lohnt sich bisher
  nicht. Paare mit verschiedenem Datum findet nur `inhalt` oder der Wortlaut.
- **Nebenurkunden** vom selben Tag (Bund und Zusatzbrief, Vertrag und Revers) gleichen sich im Inhalt und können als
  «wahrscheinlich» erscheinen.
- **Innerhalb einer Quelle** wird nichts gesucht.
- Dokumente ohne volles Datum (bei den Herausgeber-Paaren 198 von 662) erreichen `tag` nie.

## Betrieb

```bash
python -m vv.samedoc        # -> links/same_documents.csv (auch `make samedoc`); braucht vv.embed inhalt und vv.docmap layout/place
python -m vv.docmap site    # danach: Stufen und neue Linien auf die Karte
```
