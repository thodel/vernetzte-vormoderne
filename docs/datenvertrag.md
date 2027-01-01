# Datenvertrag

Jede Quelle wird von ihrem Adapter (`vv/adapters/<quelle>.py`) in dieselbe Form gebracht:
`data/norm/<quelle>/persons.jsonl` und `places.jsonl`, je eine Zeile pro Eintrag des Quellregisters.

## Person

| Feld | Inhalt |
|---|---|
| `id` | `<quelle>:<lokale id>`, z. B. `kf:per000089`, `ssrq:person5027446`, `bullinger:P2095` |
| `source`, `local_id` | Quelle und Id im Quellregister |
| `name`, `forms` | Ansetzung und alle Schreibweisen der Quelle |
| `years` | `[erstes, letztes]` Jahr der Belege, nicht die Lebensdaten |
| `birth`, `death` | Lebensdaten, wie die Quelle sie angibt (Text) |
| `roles` | Rollen in der Quelle (Aussteller, Empfänger, sender …) |
| `occupation`, `note` | Beruf/Amt; Beschreibung im Register |
| `places` | Orte bzw. Kantone, mit denen die Belege verbunden sind |
| `ids` | Normdaten und geteilte Ids: `hls`, `gnd`, `wikidata`, `ssrq` (`per…`), `bullinger`, `histhub`, `dodis`, `viaf` |
| `cands` | nur Vorschläge (Thun, Schuldenbuch, Chorgerichtsmanuale): `[{ids, grade, rule, label}]`, nie Ids; das Schuldenbuch nennt statt einer Nummer auch den Datensatz selbst (`record`, `record_name`: der Name muss stimmen) |
| `docs` | Zahl der Dokumente/Briefe, in denen die Person vorkommt (soweit die Quelle sie liefert) |
| `url` | Seite der Person im Quellprojekt |

Ein Ort hat dieselben Felder ausser den personenbezogenen, dazu `lat`, `lon`, `kind` und `coord_grade`.

**Ids in einer Schreibweise:**
- HLS sechsstellig (`021574`);
- GND wie in der GND;
- Wikidata `Q…`;
- SSRQ `per`/`loc` mit sechs Ziffern.

## Dokument

`data/norm/<quelle>/documents.jsonl`, eine Zeile pro Dokument (`make docs`). Die Liste beschreibt die Dokumente, sie
enthält keine Texte. Der Quellentext für den Vergleich liegt in `data/raw/texts/<quelle>.jsonl` (`id`, `text`) und
kommt nicht ins Repo.

| Feld | Inhalt |
|---|---|
| `id`, `source`, `local_id` | wie bei den Personen, z. B. `ea:EA_1-0093`, `qw:QW_I_1-655` |
| `title` | Titel der Quelle; bei Briefen «Absender an Empfänger» |
| `date` | volles Datum `JJJJ-MM-TT`, bei Zeiträumen und Doppeldaten (4./14. XI.) der erste Tag; nur wo die Quelle Tag und Monat nennt. Kalender wie in der Quelle, nichts umgerechnet |
| `date_text` | die Datumsangabe im Wortlaut |
| `year`, `year_to` | erstes Jahr; letztes Jahr, wo die Quelle einen Zeitraum ausweist |
| `place` | Ausstellungs- oder Tagungsort, soweit ihn die Quelle nennt. SSRQ und Turmbücher: leer |
| `regest` | Anfang des Regests, höchstens 300 Zeichen |
| `lang` | `de`, `la`, `fr`, `it` … Angabe der Quelle, sonst nach den häufigen kleinen Wörtern des Texts bestimmt. Leer, wenn unklar oder ohne Text |
| `kind` | Urkunde, Rechtsquelle, Abschied, Herrschaftsartikel, Beilage, Brief, Akte, Verhör, Urteil, Urfehde, Urbar, Rechnung, Chronik, Darstellung, Andere |
| `text_kind` | `wortlaut`, `referat` (Zusammenfassung, oft mit Zitaten), `nur regest`; leer, wenn die Quelle keinen Text hat |
| `words` | Zahl der Wörter des Quellentexts |
| `machine` | Felder, die ein Modell geschrieben oder gelesen hat und die niemand geprüft hat |
| `url` | Seite des Dokuments im Quellprojekt |
| `extra` | Band, Nummer u. Ä. |

**Was als Text gilt:** nur der Quellentext, ohne Apparat, Anmerkungen, Überlieferung, Zeilenzahlen und
Rückvermerke. Im Quellenwerk stehen die Worte der Bearbeiter kursiv; sie zählen zum Regest, nicht zum Text.

| Quelle | Dokumente | mit Text | nicht aufgenommen |
|---|---|---|---|
| SSRQ, Druckbände und digitale Edition | 49 460 | 39 412 | Einleitungen und Literaturlisten der digitalen Bände |
| EA | 12 840 | 11 890 | |
| Bullinger | 12 330 | 11 677 | reine Verweise und Hinweise des Korpus |
| Turmbücher | 8 689 | 8 689 | Register, Titelseiten und leere Einträge |
| Berner Chorgerichtsmanuale (`chor`) | 20 847 | 20 847 | Register, Titelseiten und leere Einträge |
| QSG, Alte Folge | 5 424 | 4 725 | Bd. 11, 12 und 19 (nach 1798); Register und Apparat (Bd. 15/2 enthält nur Einleitung, Register und Wertangaben) |
| Quellenwerk | 5 060 | 4 862 | Einleitungen, Übersetzungen, Verzeichnisse |
| St. Galler Missiven | 4 089 | 4 049 | |
| Thuner Missiven | 2 549 | 2 545 | |
| Steck/Tobler (`smr`), Berner Reformation 1521–1532 | 3 283 | 3 273 | Register |
| QSG, Neue Folge (Bd. I/1–2, II/1–2, III/5–6) | 2 154 | 1 840 | Register; Abt. IV (Bibliographie) |
| Königsfelden | 1 557 | 1 527 | |
| Zürcher Stillstandsprotokolle | 921 | 921 | – (ein Dokument ist ein Jahresprotokoll einer Gemeinde) |

**Grenzen:**
- Die Druckbände unterscheiden nicht zwischen Urkunde und Satzung. Stücke der SSRQ heissen deshalb alle «Rechtsquelle».
- **QSG Bd. 20 und 23–25:** Dort stehen Briefe teils im Wortlaut, teils als deutsche Zusammenfassung. `text_kind` ist
  nach den ersten Wörtern bestimmt und in rund einem von sechs Fällen falsch.
- **Chorgerichtsmanuale:** Text, Titel, Regest und Datum sind maschinell (Zeichenfehlerrate der Lesung 8,5 %, gemessen nur an Seiten des 17. und 18. Jh.).
- **Thun und Turmbücher:** Datum und Jahr sind maschinell gelesen. In Thun bleibt das Jahr leer, wo das
  Jahrhundert zweifelhaft ist (47 Briefe, `doubtful_years` in `vv/adapters/thun.py`): «ijcxxxix» ergäbe 1239 für 1439, und
  «anno etc. lxxxiij» nennt gar keines. `date_text` behält den Wortlaut. Einzelne andere Jahre können falsch sein.
- **Falsche Jahre der Editionen:** In den EA vier Mal eine 5 für eine 3 (1351 statt 1331, nach dem Quellenwerk
  berichtigt) und drei Seitenzahlen, in den QSG zwei blosse Zahlen (1000, 1111). Die Listen stehen in den Adaptern.
- **Königsfelden:** Drei Orte haben im Register Koordinaten, die der Region und den Normdaten desselben Eintrags
  widersprechen (Staretschwil bei Wien, Kirchberg BE im Elsass, Esslingen am Neckar in Esslingen ZH). Sie bleiben ohne Koordinaten.
- **Bullinger Digital:** Text und Regesten werden ausgewertet, aber nicht weitergegeben. Die Liste nennt nur
  Korrespondenten, Datum, Ort und Link.

## Quellen

| Quelle | Stand | Personen | Orte | Ids aus der Quelle |
|---|---|---|---|---|
| SSRQ (Druckbände, ssrq_print) | Commit in `config/sources.toml` | Superregister-Cluster | ja, Koordinaten gradiert | `per…` (Register), HLS (nur «match») |
| Königsfelden | Zenodo 10.5281/zenodo.10950031 | `people.xml` | `places.xml` | `per…`/`loc…` = SSRQ-Register, HLS/GND bei Orten |
| SG Missiven | Commit | `person.xml` | `place.xml` | SSRQ, histhub (über Metagrid) |
| Thun Missiven | Commit | automatisch erzeugtes Register | ja, automatisch | nur «sicher» als Id; Rest `cands` |
| Bullinger | Commit | `persons.xml` | `localities.xml` | GND, HLS, Bullinger `P…`; Briefe (CMIF) über die GND |
| Berner Turmbücher | Commit | `register/personen_register.json` (automatisch, nur `match_forms`; Personen nur mit Vornamenformen fehlen); seit 24.12.2026 aus allen Einträgen, aus der Erschliessung nach der besten Lesung (Rolle, Herkunft, Beruf) und der Namenerkennung (nur Name, selten Herkunft) | `register/orte.json`: Koordinaten über die swisstopo-Suche nach dem Namen | keine; nur Kanten |
| Berner Chorgerichtsmanuale | Commit | aus `entries/entries.jsonl` (Erschliessung) und `entries/namen.jsonl` (Namenerkennung), nicht aus dem dortigen Register nach Namensform: Ein Datensatz ist ein Name mit einer Herkunft, Belege höchstens 15 Jahre auseinander; nur Namen mit Vor- und Nachnamen | `register/orte.json`, Koordinaten wie Turmbücher | keine; nur Kanten, Vorschläge zu den Turmbüchern als `cands` |
| Zürcher Ehedaten | Zenodo 10.5281/zenodo.11191059 | nur Eheleute mit Normdaten-Id ([ehedaten.md](ehedaten.md)) | – | HLS, GND |
| Zürcher Stillstandsprotokolle | Commit | `data/personen.json` (Namenerkennung mit Claude Opus 5.6 und eigenem Modell; ein Eintrag ist ein Name in einer Gemeinde) | `data/orte.json`, Koordinaten über die swisstopo-Suche | keine; nur Kanten |
| Schuldenbuch Scharnachtal | Commit | `data/register.json` (automatisch, ohne Gruppen) | ja; Koordinaten nur, wo die Bestimmung sicher ist | nur «sicher» als Id; Rest `cands` |
| Diplomatarium Wettingense | Commit | `data/register.json` (automatisch) | ja; Koordinaten swisstopo, nur Schweiz | keine; Kanten nur mit Jahr auf beiden Seiten (`charter_pair`) |
| EA, Quellenwerk | Commit | vorerst nur Dokumente | – | – |
| Steck/Tobler (`smr`) | Commit | `docs/g/register.json` von swiss-early-modern-reread, gebaut wie die Seite der QSG | ja | wie QSG |
| QSG, Alte Folge | Commit | `g/register.json` der Seite (ohne Verweise, Familien, Bd. 11, 12, 19) | ja, Koordinaten der verknüpften Orte | automatisch verknüpft: nur «sicher» als Id (HLS, GND, Wikidata, `per…` über Königsfelden); Rest `cands` |

Die Rohdaten (`data/raw/`) sind nicht im Repo; `make fetch` lädt sie am gepinnten Stand.
Für die Dokumente liest `make docs` die Seiten und TEI-Dateien direkt aus Git (`vv/gittree.py`). Die Tabellen
`[<quelle>.documents]` in `config/sources.toml` nennen die Pfade. Wer die Repos der Quellen schon geklont hat, spart
mit `VV_MIRRORS=<Ordner>` das Herunterladen.
