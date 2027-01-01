# Vernetzte Vormoderne — Plan

Stand 18.11.2026 (M0). Ein eigenständiger Demonstrator wie `vernetzte-schweiz`. Die Quellen werden
in ihren eigenen Repos ausgewertet. Hier werden sie zu einem gemeinsamen Personen- und Ortsindex
zusammengeführt, auf einer gemeinsamen Karte gezeigt und mit Kurzbiografien versehen.

## Entscheide (18.11.2026)

| Frage | Entscheid |
|---|---|
| Was wird zusammengeführt? | Nur «sicher»: gleiche Id aus einer Quelle oder eine Konkordanz (Metagrid, Bestandsgraph). Bei «wahrscheinlich» oder weniger entstehen zwei Personen mit einer Kante «möglicherweise dieselbe Person». |
| Gemeinsame Achse | Das SSRQ-Personen- und Ortsregister (`per…`, `loc…`). Königsfelden, die St. Galler Missiven und Teile des Thuner Registers verwenden es. Daneben gelten HLS, GND, Wikidata und Bullinger-Ids. |
| Konkordanzen | Metagrid (für `ssrq`- und `bullinger`-Ids) und der QLever-Bestandsgraph des Agentic Historian (`owl:sameAs`, Human Lineage). |
| Biografien | Für Personen mit eigenem HLS-Artikel, allein aus diesem Artikel und Satz für Satz geprüft; die Belege der Quellen stehen daneben (seit 17.12.2026, vorher auch HBLS und alle Registereinträge). Maschinell erstellt und so gekennzeichnet. |
| HLS-Zugang | Über die Datenbank von `hls_mcp`, nicht über die Website: die lehnt automatisierte Abrufe ab. |
| Modell | gpt-oss-120b über GPUStack. Die Grenze wird mit `ssrq_print` geteilt: 2 Aufrufe gleichzeitig tags, 4 nachts. |
| Karte | Gemeinsame Orte mit Koordinaten, Farbe nach Quelle. Orte in mehreren Quellen dunkel; nur möglicherweise gleiche Orte bleiben eigene Punkte. |
| Sprache | Seite und Dokumentation deutsch, Code englisch. |

## Meilensteine

**M0 — Gerüst und erste Fassung.** ✔ 18.11.2026.
- **Adapter:** Fünf Adapter liefern den Datenvertrag (`docs/datenvertrag.md`).
- **Verknüpfer:** zusammenführen nach Sicherheit, mit Konfliktschutz.
- **Konkordanzen:** Metagrid- und QLever-Abfragen.
- **Biografien:** Steckbriefe für alle Personen; Kurzbiografien nur für eine erste Probe.
- **Seite:** Suche, Personenseiten, Karte.

Stand der ersten Läufe:
- **Gemeinsamer Index:** 64 611 Personen, 372 davon in mehreren Quellen. Metagrid ist für die 3 040
  meistbelegten Ids abgefragt (2 017 mit Konkordanz) und hat 99 Zusammenführungen beigetragen.
- **Kanten «möglicherweise dieselbe Person»:** 4 132; Konflikte (verweigerte Zusammenführungen): 21.
- **Karte:** 8 711 Orte.

**M1 — Konkordanzen vollständig.**
- Metagrid für alle `per…`- und `P…`-Ids, gedrosselt über mehrere Nächte.
- Der Bestandsgraph, sobald der Endpoint wieder antwortet: am 18.11. gab `/sparql/` 404 zurück, und der
  Tunnel auf tei war inaktiv.
- Danach messen, wie viele Personen mehrere Quellen haben und wie viele Konflikte entstehen.

**M2 — Prüfstichprobe.** Je Stufe und Quellpaar 50 Kanten von Hand prüfen. Daraus folgt, ob
«wahrscheinlich» bei Namen + Jahren + Ort zu einer Zusammenführung werden darf.

**Stand 25.12.2026 (QSG, 489 Kanten «wahrscheinlich» von Hand gelesen und nachgeprüft):** 279 gleich, 32 verschieden,
178 nicht zu entscheiden. Damit darf «wahrscheinlich» nicht von selbst zusammenführen: jede fünfzehnte Kante ist falsch,
jede dritte offen. Die Urteile stehen in `config/paare_geprueft.tsv` und wirken beim nächsten Lauf (docs/verknuepfung.md).

**M3 — Biografien.** Personen mit eigenem HLS-Artikel. Vor jeder Veröffentlichung werden 50 Texte gegen die
Artikel gelesen. **Stand 17.12.2026: noch nicht bestanden.** Erste Probe: 17 von 50 Texten mit falschen Angaben; die 23
veröffentlichten Biografien sind entfernt. Ursachen behoben, zweites Modell als Prüfer: noch 4 von 41 falsch
([docs/biografien.md](docs/biografien.md), «Messung»).

**M4 — weitere Quellen.** Kandidaten:
- Zürcher Ratsmanuale und Editionen (Zentrale Serien);
- die SSRQ-Online-Edition (editio-data);
- Dodis (aus dem Bestandsgraphen);
- weitere Missiven-Bestände.

Eingebaut: Berner Turmbücher; am 17.12.2026 die **QSG, Alte Folge** (7 021 Personen, 2 640 Orte; Register am Abend zweimal erneuert: gleichnamige Orte wie Bremen oder Matt/Zermatt getrennt, Orte, die mit ihrer Region verknüpft waren, wie Antwerpen → Belgien, berichtigt); am 18.12.2026 die ersten sechs gemeinfreien Bände der **Neuen Folge** (NF I/1–2 Brennwald,
II/1–2 Waldmann, III/5–6 Schiner; QSG nun 10 599 Personen, 3 784 Orte, 7 578 Dokumente). Damit stehen
599 Personen (vorher 492) und 637 Orte (vorher 185) in mehreren Quellen; am 20.12.2026 42 von Hand verknüpfte QSG-Personen (599 → 610 Personen in mehreren Quellen; u. a. Zwingli, Pellikan, Stumpf, Vermigli, Zanchi mit Bullinger, Röist und Stüssi mit der SSRQ, Karl der Kühne, Franz I.; alle über dieselbe Wikidata-Nummer, durchgesehen); am 19.12.2026 kamen 46 weitere von Hand verknüpfte QSG-Orte dazu (628 → 637, u. a. Suhr, Wohlen, Gränichen, Thann, Pfirt mit Königsfelden, SSRQ und St. Gallen). Am 18.12.2026 abends kamen dazu: 31 von Hand verknüpfte QSG-Orte (Sihl, Grimsel u. a.) und Bd. 15/2, das Register des Habsburgischen Urbars (Bearbeiter Walther Glättli † 1946, qsg_print#3; QSG nun 11 315 Personen, 6 515 Orte); dessen 118 neue Ortszusammenführungen, vor allem Dörfer im Aargau, in Zürich und Luzern mit SSRQ und Königsfelden, wurden durchgelesen, dabei der Fluss Töss vom Stadtkreis getrennt. Alle Zusammenführungen von Personen
mit der QSG wurden durchgelesen (mit der Neuen Folge drei in qsg_print gesperrt: jüngere Namensvettern in NF II/2); vier beruhten auf falschen HLS-Nummern der anderen Quellen und sind in
`config/id_sperren.tsv` gesperrt. Von den Kanten wurde nur eine Stichprobe gelesen.

Am 28.12.2026 kamen zwei Zürcher Quellen dazu, beide vom Staatsarchiv des Kantons Zürich: die **Ehedaten** (296 207 Einträge zum
Nachschlagen; im Index nur die Personen mit HLS- oder GND-Nummer, [docs/ehedaten.md](docs/ehedaten.md)) und die
**Stillstandsprotokolle** (921 Dokumente, Namen maschinell erkannt, [docs/verknuepfung.md](docs/verknuepfung.md)).

Am 1.1.2027 kamen die **Berner Chorgerichtsmanuale** dazu (20 847 Einträge 1544–1751, 46 415 Namen, 1 461 Orte, alles maschinell;
Personen nur mit Kanten, [docs/verknuepfung.md](docs/verknuepfung.md)); zugleich kam Steck/Tobler auf die Dokumentkarte.
Mit den Turmbüchern verbinden sie 245 Paare «derselbe Fall», vorgeschlagen und von Claude gelesen ([docs/dasselbe.md](docs/dasselbe.md)).

Dazu eine Konkordanz der Dokumente (thodel/ssrq_print#11) und Missiven ↔ Stücke (#12).

**M5 — Dokumente und implizite Verweise** (Epic [#1](https://github.com/thodel/vernetzte-vormoderne/issues/1)).
Gesucht werden Dokumente, die in mehreren Quellen vorkommen oder denselben Wortlaut brauchen. Ergebnis ist eine Karte
aller Dokumente. Entschieden am 17.12.2026:
- EA und Quellenwerk kommen dazu, zuerst nur ihre Dokumente.
- Der Text von Bullinger Digital darf ausgewertet werden. Veröffentlicht werden nur Korrespondenten, Datum, Ort,
  Zahlen und Links.
- Dokumente werden nie zusammengeführt. Jede Verbindung ist eine Kante mit ihrem Beleg.

Stand: Die Dokumentenliste steht (104 152 Dokumente aus neun Quellen, #2). Der Vergleich
des Wortlauts (#3) findet 3 326 Paare zwischen den Quellen und 12 921 innerhalb einer Quelle
(`docs/textstellen.md`). Gemeinsame Einbettungen (#5) und die Karte (#7, `dokumente.html`) sind gebaut; rund die Hälfte
der bekannten Paare steht unter den ersten zehn Nachbarn ([docs/aehnlichkeit.md](docs/aehnlichkeit.md)). Dasselbe Dokument ohne gleichen Wortlaut (#4): 3 249 Paare in drei Stufen, auch nach gleicher Archivsignatur; 388 davon
bisher unverbunden, alle auf der Karte nach Stufe ([docs/dasselbe.md](docs/dasselbe.md)). Filter nach Person
und Ort aus den Registern und sieben Arten der Linien sind gebaut. Was der gemeinsame Text ist (#6: dasselbe Stück, ganz in einem
längeren Text, Erneuerung, übernommene Stelle, Formel), steht bei jedem Gegenstück; 15 Paare je Art gelesen
([docs/arten.md](docs/arten.md)). Für die Rückverweise in die Editionen (#8) liegt je Quelle eine Datei mit den Gegenstücken
bereit ([docs/gegenstuecke.md](docs/gegenstuecke.md)); den Kasten baut jede Edition selbst. Gleicher Text zur gleichen Zeit im selben Band
heisst seit 25.12. «Parallelstück im selben Band». Offen: Prüfung je Sprache, Parallelstücke in zwei Bänden über die
Empfänger, Daten der Thuner Missiven.

**M6 — Verweisnetz.** ✔ ausdrückliche Verweise, 17.12.2026: 94 956 zwischen SSRQ, QW, EA, QSG, weiteren Werken und
Zeitschriften, mit Filtern auf `verweise.html`; am 30.12.2026 mit Steck/Tobler und den freien Bänden der QSG, Neue Folge, nun 109 812. Offen dazu:
Steck/Tobler auf der Dokumentkarte (Vektoren, GPUStack). Die impliziten Verweise gehören zu M5. Offen: von Hand ausgezählte Genauigkeit der
Muster, weitere Ausgangspunkte. Konzept: [docs/verweisnetz.md](docs/verweisnetz.md).

## Offene Fragen

1. ~~Sichtbarkeit~~ Entschieden am 19.11.2026: Repo und Seite sind öffentlich
   (https://thodel.github.io/vernetzte-vormoderne/). Die St. Galler Register stehen unter CC BY-NC 4.0;
   das ist im README und in der Fusszeile vermerkt.
2. **SSRQ-Superregister.** Personen aus verschiedenen Bänden bleiben getrennte Cluster, solange
   `ssrq_print` sie nicht bündelt. Sollen hier SSRQ-Datensätze untereinander als mögliche Entsprechungen
   verglichen werden?
3. **Lizenz Bullinger Digital** (korpus-tei ohne Lizenzangabe): bei Bullinger Digital nachfragen.
4. **HBLS-Zuordnung.** Nach Name und Jahren ist sie höchstens «wahrscheinlich». Soll sie als eigene
   Quelle mit Kanten in den Index (wie Thun), statt nur in die Biografie?
5. **Seiten-Links in die Quellprojekte.** Die Missiven-Viewer verlinken Personen über Hash-Routen. Zu
   prüfen ist, ob `#/actors/<n>` (SG) und `#/names/<id>` (Thun) die Personen öffnen.
