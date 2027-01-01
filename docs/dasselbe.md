# Dasselbe Dokument in zwei Quellen

Stand 1.1.2027. Code: `vv/samedoc.py` und `vv/signatures.py`, Ausgabe: `links/same_documents.csv`, Issue
[#4](https://github.com/thodel/vernetzte-vormoderne/issues/4).

Dieselbe Urkunde steht oft in einer Edition im Wortlaut und in einer anderen nur als Regest, als Referat oder in einer
neuen Lesung. Die Liste bringt alle Belege dafür zusammen, je Paar aus zwei verschiedenen Quellen, und stuft sie wie
die Personen ein. Dokumente werden nie zusammengeführt. Die Paare sind **maschinell zusammengestellt**; gelesen wurden
nur Stichproben.

## Belege und Stufen

| Stufe | Beleg (`belege`) | Bedingung |
|---|---|---|
| sicher | `herausgeber` | Die Herausgeber nennen das Stück als Druck, Regest oder gleichen Text ([verweisnetz.md](verweisnetz.md)), höchstens ein Jahr auseinander oder eine Seite ohne Jahr |
| sicher | `wortlaut` | gleicher Wortlaut ([textstellen.md](textstellen.md)) und höchstens ein Jahr auseinander |
| sicher | `signatur` | gleiche Archivsignatur in den Angaben zur Überlieferung, höchstens ein Jahr auseinander (siehe unten) |
| wahrscheinlich | `signatur-teil` | ebenso, aber eine Edition fasst unter ihrer Nummer mehrere Stücke zusammen («(a) … (b) …») |
| wahrscheinlich | `tag` | gleiches Tagesdatum und ähnlicher Inhalt: Kosinus der `inhalt`-Vektoren mindestens 0,75 ([aehnlichkeit.md](aehnlichkeit.md)) |
| möglich | `inhalt` | gegenseitig der nächste Nachbar aus der anderen Quelle, Kosinus mindestens 0,75, höchstens ein Jahr auseinander (auf der Karte «gleiche Sache?») |
| möglich | `herausgeber-fern` | wie `herausgeber`, aber die Jahre liegen weiter auseinander |

Ein Paar erhält die höchste Stufe, die es erreicht, und alle seine Belege. `tage` ist der Abstand der Tagesdaten, `cos`
die inhaltliche Nähe. Die Datei enthält nur Ids und Zahlen, keinen Text.

**Warum `herausgeber-fern`** (seit 28.12.2026): Vorher galt jeder solche Hinweis der Herausgeber als sicher, auch über
Jahrhunderte. Unter den 136 Paaren, die mehr als ein Jahr trennt, sind meist andere Dokumente gemeint: ein Bund und
seine Erneuerung (1332 und 1359), eine Urkunde und ein späterer Streit darüber, ein Sammelartikel der EA zu einem
Herrschaftsgebiet. Einzelne sind doch dasselbe Stück, von zwei Editionen verschieden datiert (Hilfsgelöbnis Luzerns: 1352
im Quellenwerk, 1386/88 in der SSRQ).

## Zahlen

3 249 Paare: 1 935 sicher, 817 wahrscheinlich, 497 möglich. 481 der wahrscheinlichen Paare tragen nur den Beleg
`tag`; davon verbinden die Herausgeber 84 mit einem blossen Verweis («vgl.») und der Textvergleich 36 mit einer gemeinsamen
Textstelle (9 beides), die übrigen 370 hat bisher nichts verbunden.

| Quellen | sicher | wahrscheinlich | möglich |
|---|---|---|---|
| Bullinger – QSG | 1 007 | 117 | 33 |
| EA – SSRQ | 291 | 425 | 240 |
| Quellenwerk – SSRQ | 334 | 74 | 110 |
| EA – Quellenwerk | 154 | 106 | 12 |
| Königsfelden – Quellenwerk | 34 | 52 | 2 |
| QSG – SSRQ | 43 | 17 | 10 |
| Königsfelden – SSRQ | 39 | 13 | 0 |
| EA – QSG | 4 | 9 | 34 |
| übrige | 29 | 4 | 56 |

## Auf der Karte

`vv.docmap site` liest die Liste und schreibt die Stufe in jede Linie der Dokumentkarte (`dokumente.html`). Die Auswahl
«Linien: dasselbe Dokument, nach Stufe» färbt die 3 249 Paare nach Stufe; das Blatt eines Dokuments nennt bei jedem
Gegenstück die Stufe. Paare, die nichts sonst verbindet, bekommen eine eigene Art: 18 «gleiche Signatur», 370 «gleicher
Tag (Vorschlag)», mit der inhaltlichen Nähe. Die Tabelle unter der Karte zählt die Stufen je Quellenpaar.

## Archivsignaturen

Wo ein Stück liegt, sagen nur drei Quellen, und zwar für jedes Stück: das Quellenwerk (die Überlieferung jeder Urkunde,
2 156 Stücke mit Signatur), die SSRQ (der Abschnitt «Überlieferung / Beschreibung» der Druckseiten, 6 235) und
Königsfelden (die Signatur ist der Titel, 1 557). Die EA nennen nur das Archiv («Staatsarchiv Bern.»), die QSG bei 56 von
1 594 Briefen eine Signatur; sie liefern keinen Beleg.

`vv.signatures` bringt Archiv und Signatur in eine Schreibweise: «Staats-A. Luzern» und «StALU», «Stifts-A. St. Gallen
D. D. 1. E. 1.» und «StiASG, DD1 E1», «StAArgau: Königsfelden 763» und «StAAG U.17/0763» ergeben dasselbe. Es zählt
nur eine Signatur mit Nummer; bei einem Codex (Codex, Band, Kopialbuch, Urbar, Ratsbüchlein …) nur mit Folio oder
Seite; nichts in Klammern, denn dort verweisen die Herausgeber auf andere Stücke. Eine Signatur, die in einer Quelle
mehr als vier Stücke tragen, steht für einen Bestand, nicht für ein Stück, und zählt nicht. Die Rohangaben sind Text
und bleiben im lokalen Cache (`data/cache/signatures.json`, nicht im Repo).

Messung (22.12.2026): 59 Paare aus zwei Quellen haben eine Signatur gemeinsam. Alle 59 gelesen: Jedes meint dasselbe
Original. 14 davon sind ein Stück einer Sammelnummer des Quellenwerks (etwa QW I/2 Nr. 789 für Königsfelden 47, 48 und
49), darum nur `signatur-teil`. Die Signatur hebt 19 Paare von wahrscheinlich auf sicher und bringt 10 neue, alle
Königsfelden – Quellenwerk. Gelesen hat Claude, nicht Fachleute.

Die Ausbeute ist klein, weil sich die Signaturen geändert haben: Von 27 Paaren, welche die Herausgeber verbinden und die
auf beiden Seiten eine Signatur tragen, haben nur 5 dieselbe. Das Quellenwerk zitiert ältere Ordnungen («Staats-A.
Luzern, Tr. 143, Nr. 9»), die SSRQ die heutigen («StALU URK 490/8726»); ohne Konkordanz der Archive wird nichts
übersetzt. Treffer gibt es, wo die Ordnung geblieben ist: Königsfelden, Stiftsarchiv St. Gallen, Staatsarchiv Schwyz.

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

**Berner Chorgerichtsmanuale (1.1.2027):** Mit den St. Galler Missiven ein Paar, richtig: Das Schreiben nach St. Gallen wegen
Johannes Stark (1644) ist beim Empfänger erhalten. Mit den SSRQ acht, nur gleiches Thema. Die 27 Paare mit den Turmbüchern
stehen nicht mehr hier, sondern im nächsten Abschnitt: Es sind im besten Fall dieselben Fälle, nie dieselben Dokumente.

## Derselbe Fall vor zwei Gerichten

Code: `vv/cases.py` (`make cases`), Ausgabe: `links/same_cases.csv`, Stand 1.1.2027. Nur Chorgerichtsmanuale und Turmbücher.

Das Turmbuch hält Verhör und Urteil der Obrigkeit fest, das Manual die Verhandlung vor Chorgericht. Dieselben Leute
stehen oft in beiden: Barbara Hartman von Bellmund 1614, Ester Rosenveld von Vechigen 1650, Hans-Rudolf Zoni, der 1649
vor Chorgericht mit seiner Frau streitet und im Herbst wegen Gift an ihr verhört wird. «Derselbe Fall» heisst: dieselben Leute
in derselben Sache, auch was vorausging oder folgte (Scheidung nach einem Urteil, Streit um die Kosten).

**Vorschlag.** Höchstens 200 Tage auseinander, ohne Tag im gleichen Jahr; gemeinsame Namen, nach Seltenheit gewichtet und
über Schreibweisen hinweg verglichen, zusammen mit dem Kosinus nach Inhalt. Das ergibt 828 Paare. Verschiebt man die Jahre der
Turmbücher um 4 oder 8, sind es noch 297 bis 477: So viel bringt der Zufall, darum reicht der Vorschlag allein nicht.

**Lesung.** Claude Opus 5.6 hat 1 090 Paare gelesen (diese, die Vorschläge früherer Fassungen der Regel und 13 Paare von `vv.samedoc`), nach Datum,
Titel und Regest, im Zweifel nach dem Wortlaut:

| `urteil` | Paare | |
|---|---|---|
| `fall` | 391 | derselbe Fall: 264 Einträge der Manuale, 178 der Turmbücher, zusammenhängend 106 Fälle |
| `person` | 173 | dieselbe Person, andere Sache |
| `unsicher` | 112 | aus den beiden Einträgen nicht zu entscheiden |
| `nein` | 414 | verworfen; bleibt in der Liste, damit niemand es noch einmal liest |

Bei 295 der 391 haben beide Einträge einen Tag: Mitte 22 Tage auseinander, 234 höchstens 60. Auf der Karte ist es eine eigene Art
der Linie, «derselbe Fall»; in den Gegenstücken steht `fall` unter `belege`. Gelesene Paare schlägt `vv.samedoc` nicht mehr vor.

**Zweite Lesung.** Die erste Lesung am 1.1.2027 stützte sich auf Regesten der Turmbücher vom 14.12.2026 und ergab 244 Fälle.
Danach kamen die berichtigten Regesten und Daten der Edition herein (5 710 statt 3 369 Einträge mit Tag), und 598 Vorschläge wurden
gelesen, auch die 298 früher nicht als `fall` beurteilten, ohne das alte Urteil zu kennen. 147 Fälle kamen dazu, keiner fiel weg; die
244 wurden nicht noch einmal gelesen. Wo nur ein Übername oder ein Name im Nachbareintrag die beiden verbindet, steht `unsicher`.
Beide Editionen zeigen die Fälle beim Eintrag.

**Was fehlt.** Die Regel findet 361 der 391 Fälle wieder, die übrigen kamen aus früheren Fassungen und aus Hinweisen bei der
Lesung; wie viele ganz fehlen, ist nicht gemessen. Einige Einträge der Turmbücher enthalten ein Bandregister oder beginnen mit dem
Schluss des vorigen Falls, dort führen die Namen irre. Einzelne Daten sind verlesen (B_IX_464_e0116 steht unter 1623 statt 1629).
Für die meisten Jahre gibt es nur eines der beiden Gerichte. Kein Mensch hat die Urteile geprüft.

## Grenzen

- **Archivsignaturen** stehen nur im Quellenwerk, in den SSRQ und in Königsfelden; alte und neue Ordnungen eines Archivs
  werden nicht ineinander übersetzt.
- **Alter und neuer Stil:** Nur 2 bekannte Paare liegen 10 oder 11 Tage auseinander; die Umrechnung lohnt sich bisher
  nicht. Paare mit verschiedenem Datum findet nur `inhalt` oder der Wortlaut.
- **Nebenurkunden** vom selben Tag (Bund und Zusatzbrief, Vertrag und Revers) gleichen sich im Inhalt und können als
  «wahrscheinlich» erscheinen.
- **Innerhalb einer Quelle** wird nichts gesucht.
- Dokumente ohne volles Datum (bei den Herausgeber-Paaren 198 von 662) erreichen `tag` nie.

## Betrieb

```bash
python -m vv.signatures     # zuerst: Signaturen je Stück -> data/cache/signatures.json (nicht im Repo)
python -m vv.samedoc        # -> links/same_documents.csv (auch `make samedoc`); braucht vv.embed inhalt und vv.docmap layout/place
python -m vv.samedoc --add smr:   # nur die sicheren Paare neuer Dokumente, ohne Vektoren
python -m vv.docmap site    # danach: Stufen und neue Linien auf die Karte
```
