# Vernetzte Vormoderne

Seite: https://thodel.github.io/vernetzte-vormoderne/

Ein gemeinsamer Index der Personen und Orte aus Rechtsquellen, Klosterakten, Briefwechseln und
Chroniken der Schweiz, etwa 1200–1800. Dazu kommen eine gemeinsame Karte, Steckbriefe der Personen und
eine [Karte aller Dokumente](https://thodel.github.io/vernetzte-vormoderne/dokumente.html) nach Ähnlichkeit. Das Repo ist das
Gegenstück zu [vernetzte-schweiz](https://github.com/thodel/vernetzte-schweiz) für die Vormoderne.

Plan, Entscheide und offene Fragen: [PLAN.md](PLAN.md). Weitere Dokumentation:
[Datenvertrag](docs/datenvertrag.md), [Verknüpfung](docs/verknuepfung.md), [Biografien](docs/biografien.md), [Verweisnetz](docs/verweisnetz.md),
[Gleicher Wortlaut](docs/textstellen.md), [Ähnlichkeit und Dokumentenkarte](docs/aehnlichkeit.md).

## Quellen

- **SSRQ:** Sammlung Schweizerischer Rechtsquellen, Druckbände, neu gelesen und registriert
  ([ssrq_print](https://thodel.github.io/ssrq_print_pages/)).
- **Königsfelden:** Urkunden und Akten des Klosters und des Oberamts Königsfelden 1308–1662
  ([Zenodo](https://doi.org/10.5281/zenodo.10950031), CC BY 4.0).
- **St. Galler Missiven:** Briefverkehr der Stadt St. Gallen 1400–1650
  ([sg-missiven-data](https://dhbern.github.io/sg-missiven-data/)).
- **Thuner Missiven:** Burgerarchiv Thun, maschinell gelesen und registriert
  ([thun-missiven-data](https://dhbern.github.io/thun-missiven-data/)).
- **Bullinger Digital:** Briefwechsel Heinrich Bullingers 1523–1575
  ([bullinger-korpus-tei](https://github.com/bullinger-digital/bullinger-korpus-tei)).
- **Berner Turmbücher:** Personen und Orte aus allen Einträgen (StABE B IX 422–509), maschinell gelesen und
  erkannt, ungeprüft
  ([turmbuecher-data](https://dhbern.github.io/turmbuecher-data/#/register/personen)).
- **Berner Chorgerichtsmanuale:** Einträge des Oberchorgerichts aus 30 Bänden von 1544 bis 1751 (StABE B III 458–666), Personen und
  Orte; Lesung, Erschliessung und Namen maschinell (Claude Opus 5.6, eigenes Modell) und ungeprüft, darum nur Kanten, keine
  Zusammenführung ([chorgericht-data](https://dhbern.github.io/chorgericht-data/), CC BY-SA 4.0).
- **Steck/Tobler:** Aktensammlung zur Geschichte der Berner-Reformation 1521–1532, neu gelesen, mit Registern
  ([swiss-early-modern-reread](https://thodel.github.io/swiss-early-modern-reread/))
- **Quellen zur Schweizer Geschichte (QSG):** Register der Alten Folge 1877–1906, neu gelesen und
  zusammengeführt ([qsg_print](https://thodel.github.io/qsg_print_pages/)). Ohne die Bände zur Helvetik und
  zum 19. Jahrhundert (11, 12, 19); Bd. 15/2 nur mit seinem Register, denn der Band enthält keine Dokumente.
- **Zürcher Ehedaten** 1524–1800, Staatsarchiv des Kantons Zürich
  ([opendata.swiss](https://opendata.swiss/de/dataset/ehedaten-kanton-zurich-16-bis-18-jahrhundert),
  [Zenodo](https://doi.org/10.5281/zenodo.11191059), CC BY 4.0): Personen mit einer Normdaten-Id im Index, alle 296 207 Einträge
  auf der Seite [Ehen](https://thodel.github.io/vernetzte-vormoderne/ehen.html) ([docs/ehedaten.md](docs/ehedaten.md)).
- **Zürcher Stillstandsprotokolle** des 17. Jahrhunderts, Texte vom Staatsarchiv des Kantons Zürich
  ([opendata.swiss](https://opendata.swiss/de/dataset/zurcher-stillstandsprotokolle-des-17-jahrhunderts), CC BY-SA 4.0),
  Personen und Orte maschinell erkannt, ungeprüft ([stillstandsprotokolle](https://thodel.github.io/stillstandsprotokolle/)).
- **Diplomatarium Wettingense:** Personen und Orte aus dem Urkundenbuch des Klosters Wettingen (Staatsarchiv Aargau,
  AA/3116, um 1490, Urkunden des 13. bis 16. Jh.); Lesung, Namen und Register maschinell und ungeprüft, darum nur Kanten,
  keine Zusammenführung ([wettingen](https://thodel.github.io/wettingen/)). Die Urkunden selbst fehlen noch in der Dokumentkarte.
- **Schuldenbuch Scharnachtal:** Personen und Orte aus den Heften DQ 336 und DQ 337 des Staatsarchivs Bern, um
  1416–1428, maschinell gelesen und erschlossen, ungeprüft
  ([scharnachtal-schuldenbuch](https://dhbern.github.io/scharnachtal-schuldenbuch/)).
- **Eidgenössische Abschiede (EA)** 1245–1798 ([ea_print](https://thodel.github.io/ea_print_pages/)) und
  **Quellenwerk zur Entstehung der Schweizerischen Eidgenossenschaft (QW)**
  ([qw_print](https://thodel.github.io/qw_print_pages/)): vorerst nur die Dokumente, noch keine Personen und Orte.
- **Konkordanzen:**
  - [Metagrid](https://metagrid.ch) (SAGW);
  - der Bestandsgraph des Agentic Historian (QLever, mit Human-Lineage-Schicht).
- **Biografien:** HLS (CC BY-SA 4.0), über die Datenbank von `hls_mcp`. Zurzeit sind keine veröffentlicht ([Stand](docs/biografien.md)).

Jede Quelle ist in [config/sources.toml](config/sources.toml) an einen Commit bzw. eine Version gebunden.

Für das [Verweisnetz](docs/verweisnetz.md) kommen die Textseiten von SSRQ, QW, EA, QSG, Hidber, Justinger, Anshelm und Steck/Tobler dazu, gebunden in
[config/verweise.toml](config/verweise.toml).

## Grundsatz

Zusammengeführt wird nur, was **sicher** dieselbe Person ist:
- eine gleiche Id, die eine Quelle selbst setzt;
- oder eine Konkordanz (Metagrid, Bestandsgraph).

Ids, die eine Quelle der falschen Person gibt, stehen in
[config/id_sperren.tsv](config/id_sperren.tsv) und werden nicht verwendet.

Ist die Übereinstimmung «wahrscheinlich» oder «möglich», bleiben es **zwei Personen**. Eine Kante
«möglicherweise dieselbe Person» verbindet sie und nennt ihren Beleg.

## Betrieb

```bash
make fetch      # Quellen am gepinnten Stand -> data/raw/
make norm       # Adapter -> data/norm/<quelle>/{persons,places}.jsonl
make docs       # alle Dokumente -> data/norm/<quelle>/documents.jsonl; Texte nur nach data/raw/texts/
make textlinks  # gleicher Wortlaut -> links/document_edges.csv (docs/textstellen.md; braucht 8 GB Arbeitsspeicher)
make mentions   # wer in welchem Dokument genannt ist -> data/cache/mentions.json
make samedoc    # dasselbe Dokument in zwei Quellen -> links/same_documents.csv (docs/dasselbe.md)
make cases      # ungelesene Vorschläge «derselbe Fall vor zwei Gerichten» -> data/cache/faelle.txt (docs/dasselbe.md)
make gegenstuecke  # Gegenstücke je Edition, für deren Stückseiten -> links/gegenstuecke/ (docs/gegenstuecke.md)
make docmap     # Karte der Dokumente -> site/data/dok/ (Einbettungen und Nachbarn zuerst: docs/aehnlichkeit.md)
make metagrid   # Konkordanzen (gedrosselt, kumulativ) -> links/metagrid.jsonl
make qlever     # owl:sameAs und Verwandtschaft aus dem Bestandsgraphen -> links/qlever*.jsonl
make link       # gemeinsamer Index -> links/{persons,places}.jsonl, links/*_edges.csv
make bio        # Steckbriefe; mit Modell (tei): Kurzbiografien -> links/bios.jsonl
make site       # Daten der Seite -> site/data/
make ehen       # Suche in den Zürcher Ehedaten -> site/data/ehen/
make verweise   # Verweisnetz SSRQ, QW, EA, QSG, Hidber, Justinger, Anshelm, Steck/Tobler und weitere -> links/verweise/, site/data/verweise/
make serve      # http://localhost:8000
make test
```

## Lizenz

- **Code und Seite:** MIT.
- **Verknüpfungen in `links/`:** CC0 1.0. Ausgenommen sind die Biografien in `links/bios.jsonl`: Sie
  bauen auf dem HLS auf und stehen unter CC BY-SA 4.0, mit Nennung des Artikels.
- **Angaben der Quellen** (Namen, Schreibweisen, Daten in `data/norm/`): unter den Lizenzen der
  Quellen, siehe `config/sources.toml`. Für die St. Galler Missiven gilt CC BY-NC 4.0. Für Bullinger
  Digital ist die Lizenz noch zu klären ([PLAN.md](PLAN.md), Frage 3).
