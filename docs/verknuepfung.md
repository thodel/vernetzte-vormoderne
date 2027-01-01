# Verknüpfung: zusammenführen nach Sicherheit

Stand 18.11.2026. Code: `vv/link.py`, Konkordanzen `vv/metagrid.py`, `vv/qlever.py`.

## Grundsatz

Zusammengeführt wird nur, was **sicher** dieselbe Person (derselbe Ort) ist. Ist die Sicherheit
«wahrscheinlich» oder geringer, entstehen **zwei Personen**. Sie sind durch eine Kante
«möglicherweise dieselbe Person» verbunden, und diese Kante trägt ihren Beleg. Ein späterer Beleg,
etwa eine neue Konkordanz oder eine Prüfung von Hand, kann aus einer Kante eine Zusammenführung machen.
Umgekehrt geht das nicht, ohne dass jemand eine Zusammenführung zurücknimmt.

| Stufe | Beleg | Folge |
|---|---|---|
| sicher | gleiche Id, die eine Quelle selbst setzt (SSRQ-Register `per…`/`loc…`, HLS, GND, Wikidata, Bullinger `P…`, GeoNames) | zusammengeführt |
| sicher (Konkordanz) | Metagrid oder `owl:sameAs` im Bestandsgraphen (QLever) verbindet zwei Ids | zusammengeführt |
| wahrscheinlich | Thun: Kandidat «wahrscheinlich»; Name gleich (gefaltet), Jahre passen, gleicher Ort oder Belege ≤ 10 Jahre auseinander; Orte: gleicher Name, ≤ 3 km | Kante |
| möglich | Thun: Kandidat «möglich»; Nachname und Vorname gleich, Jahre widersprechen nicht; Orte: gleicher Name, ≤ 15 km oder ohne Koordinaten | Kante |
| Konflikt | eine Zusammenführung ergäbe zwei Werte desselben Schemas (zwei HLS-Artikel, zwei SSRQ-Ids …) | Kante, nicht zusammengeführt |

## Ablauf

1. **Eigene Ids zuerst.** Was eine Quelle selbst behauptet, wird vor den Konkordanzen verbunden. Eine
   Konkordanz kann so nicht auseinanderreissen, was eine Edition gesetzt hat.
2. **Konkordanzen.** Metagrid wird nach `ssrq` (`per…`) und `bullinger` (`P…`) gefragt, der
   Bestandsgraph nach HLS, GND und Wikidata. Gilt die Zusammenführung, hält der Datensatz fest, über wen
   die Id kam (`via`).
3. **Vorschläge einer Quelle.** Die Kandidaten des automatisch erzeugten Thuner Registers werden Kanten
   zu der Person, die die vorgeschlagene Id trägt.
4. **Namen.**
   - **Blöcke:** gebildet nach gefaltetem Nachnamen und erstem Vornamen. Gefaltet heisst: ſ/s, u/v/w,
     i/j/y, th/t, ck/k, Doppelbuchstaben, ohne «von», «zum» usw.
   - **Paare:** verglichen werden nur Paare aus verschiedenen Quellen. Innerhalb einer Quelle gilt deren
     eigene Bündelung.
   - **Grosse Blöcke:** Blöcke über 150 Datensätze («Hans Müller») werden übersprungen und gezählt.

### Namen aus den Stillstandsprotokollen

Die Personen der Zürcher Stillstandsprotokolle sind meist Dorfleute mit häufigen Namen. Die Regel oben verband sie mit
Namensvettern in Graubünden, St. Gallen oder im Aargau (28.12.2026, beim Lesen von 25 Kanten «wahrscheinlich» fast nur solche).
Ihre Gemeinde ist aber bekannt. Darum braucht es für diese Quelle mehr als Name und Jahre (`local_pair` in `vv/link.py`):

- alle Vornamen vertragen sich (Hans Jakob ist nicht Hans Kaspar; Hans und Johann gelten als gleich), **und**
- die andere Quelle nennt die Gemeinde oder den Wohnort, **oder** die Person trägt ein Amt, das über das Dorf hinaus bekannt ist
  (Bürgermeister, Landvogt, Pfarrer, Zunftmeister …), und die andere gehört nach Zürich. Nennt auch die andere Quelle das Amt und
  passen Zeit und voller Name, heisst die Kante «wahrscheinlich», sonst «möglich».

Ehepaare, die ein Protokoll mit beiden Namen nennt, sind mit ihrer Heirat in den Ehedaten verbunden; die Probe dazu steht in
[ehedaten.md](ehedaten.md).

### Namen aus den Berner Chorgerichtsmanualen

46 415 Datensätze, meist Leute mit häufigen Namen, die nur einmal vorkommen. Wie viel ein Merkmal sagt, wurde am 1.1.2027 gemessen:
dieselbe Suche noch einmal, die Jahre der Manuale um 70 verschoben. Was dann noch passt, ist Zufall.

| Merkmal (Abstand höchstens 10 Jahre, voller Name) | Paare | mit verschobenen Jahren |
|---|---|---|
| Turmbücher: gleicher Ort | 107 | 11–15 |
| Turmbücher: gleiches Amt (auch «Junker») | 81 | 9–18 |
| Turmbücher: seltener Nachname, sonst nichts | 477 | 43–85 |
| Turmbücher: häufiger Nachname, sonst nichts | 3 776 | 1 172–2 007 |
| andere Quellen: seltener Nachname, sonst nichts | 40 | 22–62 |
| zwei Personen in beiden Quellen zusammen genannt, höchstens 5 Jahre (Paare von Einträgen) | 84 | 0–5 |

Daraus die Regel (`court_pair` in `vv/link.py`, `together` in `vv/adapters/chor.py`), immer mit Jahr auf beiden Seiten:

- **wahrscheinlich:** voller Name, höchstens 10 Jahre und derselbe Ort oder dasselbe Amt; oder eine zweite Person, die in beiden
  Einträgen mitgenannt ist (David Singenberg und Elsbeth Spiesser 1629; Adam Hugi, Hans Ritter und Margreth Winiger 1574);
- **möglich:** Ort oder Amt bei grösserem Abstand (bis 30 Jahre); gegenüber den Turmbüchern auch ein seltener Nachname allein;
- **sonst keine Kante.** Bern gilt nicht als gemeinsamer Ort.

Die Manuale bestimmen nicht mit, welche Nachnamen als häufig gelten, und machen keinen Block zu gross: Die Kanten zwischen den
übrigen Quellen blieben alle, wie sie waren. Ein Datensatz kann mehrere Namensvettern enthalten, eine Person mehrere Datensätze haben.

## Gemeinsame Ids

- **SSRQ-Register:** Königsfelden, die St. Galler Missiven und Teile des Thuner Registers verwenden die
  Ids des SSRQ-Personen- und Ortsregisters. Eine Königsfelder Person `per000089` und der SSRQ-Eintrag
  mit derselben Id sind darum nach der Zuordnung der Editoren dieselbe Person. Ob dieselbe Id in zwei
  Projekten wirklich dieselbe Person meint, hängt am SSRQ-Register; Konflikte werden gezählt.
- **Joint-Id:** Die gemeinsame Person trägt die Id des am breitesten geteilten Normdatums:
  HLS vor GND, Wikidata, SSRQ, Bullinger, GeoNames. Sonst gilt die Id ihres ersten Datensatzes. Damit
  bleibt die Joint-Id stabil, solange sich die Normdaten nicht ändern.
- **Eindeutig auch bei einem Konflikt:** Wird eine Zusammenführung abgelehnt, tragen zwei Personen oder
  Orte dieselbe HLS-Id, etwa ein Familienartikel, den Bullinger mehreren Familienmitgliedern gibt, oder
  Bern als Stadt und als Ort des St. Galler Registers mit zwei SSRQ-Ids. Bis 18.12.2026 bekamen dann
  beide dieselbe Joint-Id: 12 Personen und 13 Orte, ihre Seiten überschrieben sich und die
  Konflikt-Kante zwischen ihnen fiel weg. Jetzt behält die Id, wer mehr Quellen und Datensätze hat; die
  anderen nehmen ihre nächste eigene Id (GND, Wikidata, SSRQ, Bullinger), die keine andere Person als
  erste hat, sonst die Id ihres ersten Datensatzes. Dabei bekamen 16 Personen und 13 Orte eine neue Id
  (z. B. Bern des St. Galler Registers `ssrq-loc008425`, Heinrich von Ulm d.Ä. `bullinger-P2300`).

## Ausgaben

- **`links/persons.jsonl`, `links/places.jsonl`:** die gemeinsamen Personen bzw. Orte mit ihren
  Datensätzen (`members`), Quellen, Ids und Jahren.
- **`links/person_edges.csv`, `links/place_edges.csv`:** die Kanten, je Paar die stärkste.
- **`links/*_summary.json`:** die Zählungen.
- **`links/metagrid.jsonl`, `links/qlever.jsonl`:** die Konkordanzen. Sie sind kumulativ; die Antworten
  liegen in `data/cache/`.

## Offen

- **Personen im SSRQ-Superregister:** Zwei Personen aus verschiedenen Bänden sind dort getrennte
  Cluster. Wie sie zusammengehen, entscheidet `ssrq_print`; hier werden SSRQ-Datensätze nicht
  untereinander verglichen.
- **Orte:** Die Zuordnung stützt sich auf Koordinaten unterschiedlicher Güte. SSRQ-Koordinaten sind
  gradiert, die Thuner sind automatisch. Eine Ortskante mit «≤ 3 km» ist darum nur so gut wie die
  schlechtere der beiden Koordinaten.

## Verknüpfungen mit unmöglichen Jahren

`make checkids` (auf tei, braucht die HLS-Datenbank) zeigt Registereinträge, die vor der Geburt der verknüpften
HLS-Person enden oder mehr als 60 Jahre nach ihrem Tod beginnen. Nicht jeder Treffer ist ein Fehler: Die Register der
Rechtsquellen zählen das Jahr des gedruckten Stücks, auch wenn nur der Kommentar jemanden nennt, etwa einen Historiker
des 19. Jahrhunderts. Darum wird jeder Treffer gelesen.

**Durchsicht vom 17.12.2026:** 169 Personen, beurteilt nach Amt, Ort, Verwandtschaft und Jahr im Register und im
HLS-Artikel, nicht an den Editionen selbst.

| Urteil | Personen |
|---|---|
| mindestens ein Eintrag falsch verknüpft | 90 |
| richtig (Kommentar, zitierte Literatur, Datum des Stücks) | 69 |
| nicht zu entscheiden | 10 |

- **Falsche:** 133 Einträge in `config/id_sperren.tsv`, mit Grund. Davon fielen 95 durch die Jahre auf; 38 weitere standen
  bei denselben Personen und passten nach Amt oder Ort nicht. Die Einträge bleiben im Index, ohne die fremde HLS-Nummer.
- **Richtige und offene:** `config/id_geprueft.tsv`. Sie werden nicht wieder gemeldet.
- **Grenze der Prüfung:** Namensvettern mit passenden Jahren findet sie nicht. Dass es sie gibt, zeigen die 38.

**Durchsicht vom 28.12.2026:** Personen und Orte, deren Einträge sich widersprechen. Gelesen wurden Register,
Beschreibung und HLS-Titel, nicht die Editionen.
- **Personen:** 72 Gruppen mit mehr als 60 Jahren Abstand. 69 Einträge neu gesperrt. Meist führt das SSRQ-Register unter
  einer Nummer mehrere Männer mit häufigem Namen (Hans Kaspar: sechs). Bei den übrigen erklärt sich der Abstand aus dem Jahr
  des Bandes, aus zitierter Literatur oder aus einem Kommentar, oder er bleibt offen (Konrad Hässi, Konrad Payer).
- **Orte:** 285 Einträge gesperrt, 284 davon in der SSRQ. Verglichen wurden die Namensformen mit dem HLS-Titel und die
  Koordinaten. Teils ist ein ähnlicher Name gemeint (Muhen war mit München verknüpft, Konstanz mit Constantine), teils
  trägt eine Flur oder ein Bach die Nummer der Gemeinde (Bätzenmatt: Birmensdorf). Zweifelhafte Fälle blieben stehen.
- Die Nummern stammen aus dem SSRQ-Register und wären dort zu berichtigen; die Sperren wirken nur in diesem Index.

## Paare von Hand (`config/paare_geprueft.tsv`)

Eine Zeile nennt zwei Datensätze mit ihren Namen, ein Urteil und den Grund. **gleich** führt sie zusammen
(Schritt «sicher (von Hand)», nach den Ids und Konkordanzen). Ergäbe das zwei Werte desselben Schemas, wird es wie jede
Zusammenführung abgelehnt. **verschieden** löscht ihre Kante. **zurückgestellt** lässt die Kante stehen und vermerkt im
Beleg, dass das Paar gelesen ist. Stimmt ein Name nicht mehr, weil ein Register neu erzeugt wurde, gilt die Zeile nicht,
und der Lauf meldet sie.

**Durchsicht vom 22.12.2026, nachgeprüft am 25.12.2026:** die 484 Kanten «wahrscheinlich» zwischen QSG und den anderen
Quellen, dazu 7 neue zu den Turmbüchern (zwei Zeilen fielen weg, weil deren Einträge neu erzeugt wurden).

| Urteil | Paare |
|---|---|
| gleich | 279 |
| verschieden | 32 (anderer Ort oder anderes Amt, andere Generation) |
| zurückgestellt | 178 (häufiger Name ohne Ort oder Amt; Partner-Eintrag fasst mehrere Generationen zusammen; Vater und Sohn gleichen Namens) |

- **Nachprüfung:** Beim ersten Durchgang stand «Name, Zeit und Amt oder Ort passen» auch bei Paaren, deren Registereintrag
  weder Amt noch Ort nennt. Diese Paare wurden an den Stücken selbst gelesen, die übrigen «gleich» an Registernotiz,
  Partnerquelle oder HLS-Lebensdaten. Elf fielen weg: vier sind verschieden, sieben zurückgestellt.
- **Falsch waren:** Hans Imhof (Uri / Waldshut), Hans Tobig (Kaplan zu Pfäffikon / Rat in Winterthur), Johannes von
  Ringgenberg (Graubünden / Berner Oberland), Hans von Sax-Misox (Vater des Pflegers Barnabas / Johann Peter).
- **Lehre:** Eine gemeinsame Id zählt nicht, wenn sie auf einer Seite selbst nur ein Vorschlag ist (Ringgenberg, Sax).
- Zwei «gleich» werden abgelehnt, weil das SSRQ-Register selbst zwei Nummern führt: Hans Haab, Heinrich Stapfer.