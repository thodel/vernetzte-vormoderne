# Verweisnetz

Die Bearbeiter der Quellenwerke zitieren einander («Druck: QW I/2, Nr. 39», «EA III 2, S. 247 a»), und die Forschung zitiert
sie. Das Verweisnetz macht daraus Verbindungen zwischen Stücken. Ausdrückliche Verweise sind gebaut (Teil 1). Implizite
Beziehungen sind geplant (Teil 2) und werden von den ausdrücklichen getrennt geführt.

## 1. Ausdrückliche Verweise (gebaut)

### Knoten

| Ebene | Beispiel | Bemerkung |
|---|---|---|
| Sammlung | `ssrq`, `qw`, `ea`, `qsg`, `smr`, `zeitschrift`, `werk` | die fünf Editionen und was darüber hinausgeht |
| Band oder Werk | `QW_I_2`, `gfr`, `ubzh` | weitere Werke: `config/werke.tsv` |
| Stück | `QW_I_2/39`, `szg-002/<pid>` | Stück einer Edition oder Aufsatz auf e-periodica |

### Kanten (`links/verweise/von_<sammlung>.csv`)

- `von`, `nach`: Stück; wo das Ziel nicht genauer zu bestimmen ist, der Band.
- `stufe`: wie genau das Ziel bekannt ist. `stueck`; `seite` (auf der Seite stehen mehrere Stücke); `band`;
  `stelle` (Stelle in einem Werk, das nicht stückweise online ist).
- `art`: `druck` und `regest` (dasselbe Stück anderswo), `gleicher Text`, `literatur`, `verweis` (alles Übrige);
  `artikel` und `abschied` verbinden innerhalb der EA den Sachartikel mit seinem Abschied.
- `herkunft`: `projekt` (Link oder Auswertung des Projekts) oder `muster` (hier aus dem Text gelesen).
- `zitat`: das Zitat, wie es dasteht. `seite`, `anker`, `von_anker`: für den Link.

Dazu `stuecke.csv` (Nummer, Titel, Jahr, Seite der verbundenen Stücke), `baende.csv` und `stand.json` (gelesener Stand,
Zählungen, Verworfenes mit Grund).

### Ablauf (`make verweise`)

1. `vv/refs/pieces.py` liest Bände und Stücke aus den Checkouts der vier Projektseiten. Die Commits sind in
   `config/verweise.toml` gebunden; ein anderer Stand bricht ab.
2. `vv/refs/text.py` und `vv/refs/read.py` lesen jede Stückseite: zuerst die Links des Projekts, dann Zitate mit Mustern.
   Wo das Projekt schon verlinkt hat, gilt sein Link.
3. `vv/refs/collect.py` sucht das Ziel. Nennt ein Zitat Nummer und Seite, müssen beide zusammenpassen (± 1 Seite);
   widersprechen sie sich, gilt nur die Seite. Was es auf den Seiten nicht gibt, wird keine Kante.
4. Dazu kommen Auswertungen von `ea_print`: Sachartikel und Abschied, SSRQ → EA, gleicher Text, e-periodica ↔ EA.
5. `vv/refs/site.py` schreibt die Daten der Seite `verweise.html`.

### Stand 2.1.2027

113 174 Verweise; davon sind 31 572 die EA-internen Verbindungen von Sachartikel und
Abschied, die auf der Seite erst der Filter «Art» zuschaltet.

| von \ nach | SSRQ | EA | QW | QSG | Hidber, Justinger, Anshelm, Steck/Tobler | Zeitschriften | weitere Werke |
|---|---:|---:|---:|---:|---:|---:|---:|
| SSRQ | 12 425 | 5 979 | 489 | 86 | 896 | 2 167 | 8 247 |
| EA | 14 | 31 572 | 2 | – | – | 494 | 534 |
| QW | 30 | 371 | 10 903 | 531 | 173 | 2 995 | 9 230 |
| QSG | – | 1 874 | – | 2 806 | 1 089 | 2 046 | 4 515 |
| Hidber, Justinger, Anshelm, Steck/Tobler | – | 1 156 | – | – | 124 | 29 | 1 577 |
| Zeitschriften | – | 10 820 | – | – | – | – | – |

Neu am 2.1.2027: **neuer Stand der SSRQ** (`9bc8f3ce7aa`, vorher `5a22aeaf307`). Die SSRQ-Seite verlinkt Anshelm, Justinger, Hidber und
Steck/Tobler jetzt selbst; diese Links gelten vor den hier gelesenen Zitaten.
- **Auf die vier Werke:** 896 statt 698 Verweise, 877 davon aus Links der SSRQ. Neu sind vor allem Aufzählungen («794 N 1840») bei
  Steck/Tobler. 28 neue Verweise mit Jahr und Titel des Ziels verglichen, kein Widerspruch.
- **Nichts verloren:** Kein Stück verliert ein Werk, auf das es vorher verwies. Gegenprobe: Der alte Stand ergibt mit dem alten Programm
  Byte für Byte die vorher veröffentlichten Dateien.
- **«Druck» und «Regest» berichtigt:** Steht das Wort im Link selbst («Druck: Eidg. Absch. II 790»), zählte der Verweis bisher als blosser
  «Verweis» oder nahm die Art des vorigen Zitats. Bei SSRQ → EA sind so 967 Verweise neu Druck oder Regest, 93 Regest statt Druck;
  27 am Text nachgesehen, alle richtig.
- **Links ohne Namen:** Links der SSRQ, die nur auf «Nr.», «S.» oder «Bd.» stehen, zählen nicht: Sie sitzen dort bei einem anderen Zitat.
- Die Stufen in `links/document_edges.csv` (`make samedoc`) sind noch nicht mit den berichtigten Arten neu gerechnet.

Neu am 1.1.2027: **B. Hidber**, *Schweizerisches Urkundenregister*, 2 Bände 1863–1877 (`HIDBER_1`, `HIDBER_2`), und **Conrad Justinger**,
*Berner-Chronik*, hg. G. Studer 1871, mit den kleineren Chroniken desselben Bandes (`JUSTINGER`).
- **Hidber:** 368 Verweise, davon 107 innerhalb des Registers; 365 auf das Regest, 3 auf die Seite («Urkundenregister II, 420» ist die Seite,
  «I, 837» die Nummer, weil Bd. I keine solche Regestenseite hat). Die Nummern laufen durch beide Bände; Bd. III ist nicht auf der Site.
  Die datierten Paare liegen meist höchstens ein Jahr auseinander; die übrigen angesehen: andere Datierung desselben Stücks, Vergleichsstücke
  oder wohl Druckfehler (QSG 3, Nr. 19 zitiert «Hidber 1174», dort steht 997 eine andere Urkunde).
- **Justinger:** 492 Verweise, 160 auf ein Kapitel, 332 auf eine Seite. QSG NF I 1 zitiert meist zwei Stellen («S. 71, 352»): Justinger und
  die Anonyme Stadtchronik. Stichprobe von 36 Verweisen angesehen, kein Widerspruch.
- **Bleibt beim Werk oder ist nicht gemeint (14):** die EA zitieren eine ältere Ausgabe Justingers; QSG 20 zitiert eine andere Arbeit Hidbers;
  BE I/1–2, BE II/8 und QSG NF IV 1.3.3 nennen die Person; «Hidber III, 2953» fehlt; «Justinger 10 Wochen» und «1430/33» sind keine Stellen.
- **Neue Verweise aus Hidber:** rund 1 560 auf ältere Werke, vor allem Neugarts Codex diplomaticus; sie zeigen nur auf das Werk.
  Viele Regesten nennen Neugart zweimal, mit Band und Seite und in der Konkordanz mit der Nummer; beides zählt.

Neu am 31.12.2026: **Valerius Anshelm**, *Berner-Chronik*, hg. E. Blösch, 6 Bände 1884–1901 (`smr`, `ANSHELM_1` bis `ANSHELM_6`).
- **Zitate Anshelms:** 1 034 Verweise auf die Chronik führen jetzt auf ein Kapitel (245), eine Seite (786) oder den Band (3); vorher waren es
  944, die nur auf das Werk zeigten (`anshelm`). Mehr sind es, weil Aufzählungen («Anshelm I. 270. II. 25») einzeln gelesen werden.
  Alle Ziele gibt es; 40 zufällige Verweise mit Zitat und Zielseite verglichen, kein Widerspruch.
- **Alte Ausgabe:** Die EA und QSG 6 zitieren die Ausgabe von 1825–1833 mit anderen Seitenzahlen; in der neuen lägen ihre Stellen rund zehn
  Jahre daneben. Diese 15 Verweise bleiben beim Werk, dazu 20 ohne lesbaren Band («Anshelm 160»).
- **Anmerkungen Blöschs:** 1 067 Verweise auf die EA, nach den Links der Site. Von 1 064 mit Jahr auf beiden Seiten liegen 1 031 höchstens
  ein Jahr auseinander; die 20 mit mehr als drei Jahren angesehen: meist Rückverweise, einzelne Druckfehler.
- Mit dem neuen Stand der Site sind auch vier Verweise von Steck/Tobler auf vierstellige Seiten der EA IV 1a richtig («1292 m»).

Neu am 30.12.2026: **Steck/Tobler**, *Aktensammlung zur Geschichte der Berner-Reformation 1521–1532* (`smr`). 186 Verweise der SSRQ,
die vorher nur auf das Werk führten (`stecktob`), führen jetzt auf 165 Stücke, 5 Seiten und 16-mal auf den Band; keiner ging
verloren. 28 davon mit dem Titel des Ziels durchgesehen, kein Widerspruch. Die Sammlung selbst zitiert 119-mal, vor allem die EA.

Ebenfalls am 30.12.2026: Die QSG wird im selben Stand gelesen wie für Personen und Dokumente (`1c479ec`, vorher 17.12.2026). Damit
kommen 3 418 Verweise dazu, fast alle aus den sechs freien Bänden der Neuen Folge (Brennwald, Waldmann, Schiner) und Bd. 15/2; keiner fiel
weg. 30 davon gelesen; wo beide Stücke datiert sind, liegen 461 von 498 neuen Verweisen auf die EA höchstens ein Jahr auseinander. Dabei zeigten sich zwei Fehler der QSG-Site, die vorher dort berichtigt wurden: «Absch. I» in den Bänden
NF III/5–6 meint Imeschs Walliser Landratsabschiede, nicht die EA (159 Links), und vierstellige Seiten mit Buchstabe («1235 l») führten auf
eine falsche Seite (36 Links).

Neu am 18.12.2026: 895 Verweise auf Werke aus der Siglen-Zuweisung (Topographischer Atlas 389, Feller 186, Dierauer 160,
Thurgauisches Urkundenbuch 125 mit Link auf den Band, URZH 35); sonst unverändert. Die SSRQ-Seiten enthalten Stücke, deren
Namen sich nur in der Gross-/Kleinschreibung unterscheiden (BE I/6.1 9A/9a usw.): auf einem Mac den Checkout auf einem
Volume mit Unterscheidung von Gross-/Kleinschreibung anlegen, sonst fehlen Stücke.

Geprüft:
- Alle 27 811 Stücke und alle Bände haben eine Seite; in einer Stichprobe von 6 000 Verweisen fehlte kein Anker.
- Vergleich der Jahre bei «Regest» und «Druck», wo beide Stücke datiert sind: QW → EA 97 % und 98 % gleich (± 1 Jahr),
  SSRQ → QW 77 % und 43 %. Die Abweichungen sind zum Teil echt (Sammelstücke wie das Habsburger Urbar, spätere
  Erneuerungen). Vor der Berichtigung der EA-Jahre (unten) waren es bei QW → EA 88 % und 98 %.
- Gegenprobe SSRQ → QW: Am 17.12.2026 hat `ssrq_print` seine Verweise auf das Quellenwerk selbst ausgewertet. Von 335 hier
  mit Mustern stückgenau gelesenen Verweisen bestätigt sie 327 (98 %). Wo der Druck die falsche Abteilung nennt (QW II/2 statt
  I/2), ist sie genauer; ihre Links sind jetzt übernommen.
- Die übrigen 37 000 mit Mustern gelesenen Verweise sind am 17.12.2026 in geschichteten Zufallsstichproben ausgezählt,
  Zitat und Zusammenhang gegen das Ziel gehalten. Geurteilt hat ein Sprachmodell (Claude), nicht ein zweiter Mensch;
  alle Urteile stehen in [verweisnetz-pruefung.tsv](verweisnetz-pruefung.tsv). «Richtig» heisst: Band, Stück und Seite
  stimmen, soweit angegeben; ein Verweis nur auf den Band ist richtig, wenn der Band stimmt.

  | von → nach | Umfang | 1. Stichprobe | 2. Stichprobe, nach der Korrektur | Vertrauensbereich 95 % |
  |---|---:|---:|---:|---:|
  | QW → QW | 10 855 | 60 von 60 | 78 von 80 | 91–99 % |
  | QSG → QSG | 1 706 | 41 von 45 | 50 von 50 | 93–100 % |
  | SSRQ → SSRQ | 875 | 52 von 55 | 48 von 50, zuletzt 59 von 60 | 91–100 % |
  | SSRQ → QSG | 86 | 20 von 25 | 86 von 86 (alle) | – |
  | SSRQ → Werke, Zeitschriften | 6 888 | 59 von 60 | 48 von 50 | 87–99 % |
  | QW → Werke, Zeitschriften | 11 650 | 60 von 60 | 50 von 50 | 93–100 % |
  | QSG → Werke, Zeitschriften | 4 437 | 49 von 50 | 50 von 50 | 93–100 % |
  | EA → Werke, Zeitschriften | 594 | 35 von 35 | 25 von 25 | 87–100 % |
  | zusammen | | 376 von 390 | 435 von 441 | nach Umfang gewichtet rund 98 % |

  Nach der ersten Stichprobe berichtigt: Anmerkungen, die als Nummer galten («Nr. 243, 1»), die drei eigens gezählten Teile von
  QSG 3, «QSG XV, 1, S. 618», Gremauds Greyerzer Urkunden (85 Verweise, vorher als Wallis) und Böhmers Fontes (47, vorher
  Fontes rerum Bernensium). Neu gelesen werden Aufzählungen («Nr. 335. 391») und «QW I/2 Nr. …» innerhalb des Quellenwerks,
  zusammen rund 2 900 Verweise. Nach der zweiten: Nachtragsnummern («QW I, 3, N 72»), Rodelnummern, Kolumnentitel und
  «RQ Bern I» und «II»: Das sind die Seiten der Erstausgabe, die Site hat die gemeinsame 2. Auflage; ein solcher Verweis führt
  jetzt auf den Band, ausser Seite und Nummer treffen dasselbe Stück. Am 18.12.2026 auch der letzte falsche Fall der
  2. Stichprobe (Nr. 271): Ein Abkürzungsverzeichnis («JbSG – Jahrbuch … 45 Bde.») beschreibt eine Reihe und zitiert sie nicht.
- Neue Schreibweisen (18.12.2026): «RQ LU 1/3 Nr. 339» und «SSRQ LU I/3», «RQ Vogtei Willisau II» (= LU II/2.2),
  «SSRQ TG I/2» bis «I/5», «SSRQ Aargau II/9», «SSRQ BE I/1 und 2», «RQ Bern Stadt III. 89», «IX/1.317» und «IX.1.320»
  sowie in den Berner Stadtrechtsbänden die Kurzform ohne Ort («RQ III 183 Nr. 78», «RQ II⁴ 74 N 171», «RQ IV1 396»).
  Das sind 2 277 Verweise mehr zwischen Bänden der SSRQ. Von TG I/1–2 und I/3–5 hat die Site nur die Teile 2 und 5;
  Zitate der Teile 1, 3 und 4 führen auf den Band. «RQ I» und «RQ II…» sind die Berner Erstausgaben und führen ebenfalls
  nur auf den Band. Geprüft: Bei «RQ Vogtei Willisau II» passen Seite und Nummer in 81 von 107 Zitaten zusammen
  (die übrigen zitieren eine Bemerkung weiter hinten im Stück); eine Zufallsstichprobe von 80 neuen Verweisen
  (Stichprobe 4 in der Tabelle) war ganz richtig, 80 von 80 (Vertrauensbereich 95 %: 95–100 %); von 20 Verweisen der
  Form «RQ Bern Stadt» war einer falsch («IX.1» als Seite 1), er ist berichtigt.
- Seite und Nummer zugleich: Wo ein Zitat beides nennt, passt es im Band «RQ Bern I/II» nur für diese Schreibweise
  zusammen; in den übrigen Bänden liegen die Abweichungen, soweit angesehen, meist innerhalb langer Stücke.

Dabei gefunden und in `ea_print` am Scan berichtigt: 24 verlesene Jahre (3 als 5) im Band EA 1 (2. Aufl.), etwa Nr. 50 (1331) und
Anhang 121–125 (1322/1323); hier seit dem Stand d246bcd4 übernommen.

### Die Seite

Filter: Zeit (in Jahrzehnten), Sammlung von und nach, Art, Genauigkeit, Herkunft, Band oder Werk, mit oder ohne Verweise
innerhalb desselben Bandes bzw. derselben Sammlung. Alle wirken auf Netz, Tabellen und Liste zugleich. Ein Klick auf Band
oder Linie öffnet die einzelnen Verweise, «alle Verweise dieses Stücks» zeigt beide Richtungen. Die Einstellungen
stehen in der Adresse, eine Ansicht lässt sich also verlinken (`verweise.html?paar=ZG_1.1>QW_I_2`).

### Grenzen

- «ebenda», «a. a. O.» und Siglen ausserhalb von `config/werke.tsv` werden nicht gelesen. Die ungelesenen Siglen mit Stellenzahl,
  Beispielen und Vorschlägen zur Auflösung stehen in [`siglen-konkordanz.md`](siglen-konkordanz.md) (18.12.2026: 5 799 Siglen mit
  mindestens 3 Stellen, 123 699 Stellen).
- Die Online-Edition der SSRQ ist nur Ziel, nicht Ausgangspunkt: Ihre Texte werden auf der Seite nachgeladen.
- Von e-periodica sind nur Zitate der EA ausgewertet. Aus den Aufsätzen (urheberrechtlich geschützt) werden
  nur Titel, Link und die kurze Zitatform übernommen.
- Das Solothurner Wochenblatt, das Idiotikon und andere Werke werden als Ganzes geführt, nicht stückweise.

- Nicht jede Schreibweise wird gelesen. Von 5 678 Stellen mit einer Sigle der Rechtsquellen oder der QSG in den Stücken der SSRQ
  bleiben 533 ohne Kante (vor dem 18.12.2026: 3 341). Es sind vor allem ältere Drucke, die die Site nicht hat («RQ Argau
  Landschaft», «RQ Gaster», «RQ Murten», «RQ Aarau», «SRQ Rheinfelden»), «SSRQ GR B III/1» (zwei Bände der Site),
  «SSRQ LU II/2» ohne Teil, die geschützten Bände der Neuen Folge der QSG (nicht auf der Site) und Erwähnungen ohne Stelle
  («wird in den RQ Bern erfolgen»).

### Nächste Ausbaustufen über die vier Editionen hinaus

1. **e-periodica → SSRQ, QW, QSG**: dieselbe Ernte wie für die EA, mit den Mustern aus `read.py`.
2. **Fontes rerum Bernensium**: 973 Zitate warten; stückweise verlinkbar, sobald die Seite online ist.
3. **Geschichtsfreund, Argovia, Jahrbuch**: Band und Seite auf den Aufsatz bei e-periodica auflösen.
4. **Urkundenbücher mit eigener Online-Ausgabe** (Zürich, St. Gallen): Nummer auf die Adresse abbilden.
5. **Königsfelden, Missiven, Bullinger**: deren Anmerkungen als Ausgangspunkt, sie sind hier schon Quelle der Personen.
6. **Online-Edition der SSRQ** als Ausgangspunkt, aus den TEI-Daten.

## 2. Implizite Beziehungen (Plan)

Ausgeführt werden sie unter M5 in [PLAN.md](../PLAN.md)
([Epic #1](https://github.com/thodel/vernetzte-vormoderne/issues/1)), auf der gemeinsamen Dokumentenliste
(`data/norm/<quelle>/documents.jsonl`). Dieser Teil ist ein Vorschlag dazu.

Implizit heisst: Zwei Stücke gehören zusammen, ohne dass eines das andere nennt. Solche Kanten kommen in eigene Dateien
(`links/beziehungen/*.csv`) mit `stufe` (`sicher`, `wahrscheinlich`, `moeglich`), `grund` und `wert`. Auf der Seite sind
sie standardmässig ausgeblendet und gestrichelt gezeichnet. Nie wird aus einer impliziten Kante ein ausdrücklicher Verweis.

| | Beziehung | Verfahren | Voraussetzung | Risiko |
|---|---|---|---|---|
| A | **dasselbe Dokument, zweimal ediert** | über gemeinsame Verweise (beide nennen «UB Zürich IX, Nr. 3321» als Druck), dann gleiches Datum und gleiche Parteien | Teil 1 | gering |
| B | **gleiche Person, gleicher Ort** | gemeinsamer Index dieses Repos: Stücke mit denselben Personen; nur Zusammenführungen der Stufe «sicher»; seltene Namen zählen mehr, häufige (Zürich, der König) kaum | Belegstellen von QW und EA im Index | mittel |
| C | **dasselbe Ereignis** | gleicher Ort und Tag oder gleiche Tagsatzung ± 3 Tage | Tagesdaten der vier Editionen, Kalenderstil | mittel |
| D | **übernommener Text** | gleiche Wortfolgen nach Angleichung der Schreibung, danach Ausrichtung der Kandidaten | Volltexte, einige Stunden Rechenzeit | gering bei langen Stellen; Formeln müssen ausgeschlossen werden |
| E | **ähnlicher Inhalt** (Stand: [aehnlichkeit.md](aehnlichkeit.md)) | nächste Nachbarn der Einbettungen über alle vier Editionen, nur gegenseitige | ein gemeinsames Modell für alle; Rechenzeit auf GPUStack nach den Projekten mit Vorrang | hoch, nur Vorschlag |

Reihenfolge: A (nur vorhandene Daten, höchster Ertrag), dann C und B, dann D, zuletzt E.

Prüfung, bevor etwas auf die Seite kommt:
- Die ausdrücklichen Verweise der Arten `druck`, `regest` und `gleicher Text` dienen als Testmenge: Wie viele findet das
  Verfahren wieder, ohne sie zu kennen?
- Je Verfahren und Stufe 100 zufällige Paare von Hand beurteilen. `sicher` verlangt mindestens 95 % richtige,
  `wahrscheinlich` 80 %; was darunter liegt, bleibt `moeglich` oder entfällt.
- Je Stück höchstens zehn Kanten pro Verfahren, sonst verdecken häufige Orte und Formeln das Netz.
