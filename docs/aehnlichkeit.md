# Ähnlichkeit aller Dokumente

Gemeinsame Einbettungen aller Dokumente (Issue #5) und die Karte daraus (Issue #7, `site/dokumente.html`).

Code: `vv/embed.py` (Einbettungen), `vv/neighbours.py` (Nachbarn und Prüfung), `vv/docmap.py` (Karte).

## Einbettungen

Alle Quellen gehen durch dasselbe Modell (`qwen3-embedding-4b`, auf 1024 Dimensionen gekürzt), dieselbe Anweisung und
dieselbe Zerlegung. Es gibt zwei Reihen:

| Reihe | Was eingebettet ist | Dokumente |
|---|---|---|
| `inhalt` | das Regest; sonst der Titel, ein kurzer zusammen mit dem Textanfang; bei Titeln ohne Aussage (Briefe «X an Y», Signaturen) nur der Textanfang | 128 700 |
| `text` | der Quellentext in Abschnitten von rund 1 500 Zeichen, höchstens 24 je Dokument; auf der Karte deren Mittel | 114 592 |

Die Vektoren und die Texte liegen nicht im Repo. Im Netz stehen nur Positionen, Titel und Links.

## Finden sich bekannte Paare?

Geprüft an 640 Paaren, die Herausgeber als dasselbe Stück ausweisen, und an den Funden aus dem Textvergleich
([textstellen.md](textstellen.md)). Anteil der Paare, bei denen das Gegenstück steht:

| Paare | Reihe | unter den ersten 10 | unter den ersten 10 der anderen Quelle | dort zuvorderst |
|---|---|---|---|---|
| Herausgeber: dasselbe | `inhalt` | 51 % | 62 % | 44 % |
| Herausgeber: dasselbe | `text`, nächste Abschnitte | 51 % | 61 % | 44 % |
| gleicher Wortlaut | `text`, nächste Abschnitte | 93 % | 97 % | 88 % |
| gleiche Textstelle | `text`, nächste Abschnitte | 52 % | 75 % | 41 % |

Rund die Hälfte der bekannten Gegenstücke steht also **nicht** unter den ersten zehn. Ähnlichkeit ist ein Suchhilfsmittel
und kein Beleg. Darum macht sie nie einen Verweis, und auf der Karte stehen Linien nur für gleichen Wortlaut, gleiche
Textstellen und Verweise der Herausgeber.

## Verdeckt die Edition den Inhalt?

Zum Teil. Die nächsten Nachbarn stammen weit häufiger aus derselben Quelle, als es deren Grösse erwarten lässt (zufällig
wären es 28 %). Auf der Karte liegen darum Editionen oft beisammen. Zieht man jeder Quelle ihren Mittelwert ab, mischen
sich die Quellen stärker, aber die bekannten Paare rücken auseinander: Auf der Karte liegen noch 18 % statt 47 % der
Paare «dasselbe» unter dem nächsten Hundertstel. Darum gelten die unveränderten Vektoren.

## Karte

UMAP ordnet die Dokumente in der Fläche und im Raum an, k-means teilt die Fläche in 80 Gebiete. Auf der Karte liegen 47 %
(`inhalt`) bzw. 34 % (`text`) der Paare «dasselbe» unter dem nächsten Hundertstel aller Dokumente, beim gleichen Wortlaut
66 % (`text`). Abstände über grosse Strecken bedeuten nichts.

Die 921 Zürcher Stillstandsprotokolle kamen am 28.12.2026 dazu, ohne die Karte neu zu rechnen: Jedes steht bei seinen nächsten
Nachbarn (`vv.docmap place`), alle anderen Dokumente und die Gebiete blieben, wo sie waren. Die Einbettungen rechnete dasselbe
Modell auf einem eigenen Server (Kosinus zu 60 schon vorhandenen Vektoren: im Mittel 0,9999).

Die Namen der Gebiete schlägt ein Sprachmodell aus einer Stichprobe vor; sie sind von Claude durchgesehen und stehen in
`config/kartengebiete.json`. Ein Name sagt, worum es in vielen Dokumenten des Gebiets geht, nicht in allen.

Am 1.1.2027 kamen auf dieselbe Weise die 20 847 Einträge der Berner Chorgerichtsmanuale und die 3 283 Stücke von Steck/Tobler dazu
(Kosinus zu 60 vorhandenen Vektoren: im Mittel 0,9999, mindestens 0,9998). Die Gebiete haben sie nicht mitbestimmt; eine neue
Anordnung (`layout`) würde die Ehesachen feiner gliedern. Die Zahlen in den Tabellen dieser Seite sind, wo nicht anders vermerkt, älter.

Am selben Tag kamen die Turmbücher vom Stand des 14.12.2026 auf den der heutigen Edition (9 374 statt 8 689 Einträge, fast alle
Titel und Regesten neu). Neu gesetzt wurden die neuen Einträge und jene, deren Vektor sich deutlich verschob (Kosinus zum alten
unter 0,8), zusammen 4 422 in `inhalt` und 944 in `text`. Alle übrigen Punkte, die Gebiete und ihre Namen blieben gleich.

**Später hinzugekommene Dokumente** werden in die bestehende Anordnung eingesetzt, statt sie neu zu rechnen
(`python -m vv.docmap place`): Jedes neue Dokument kommt in das Gebiet seines nächsten Nachbarn auf der Karte und dort an
die mittlere Lage seiner zehn nächsten Nachbarn in diesem Gebiet, gewichtet nach der Ähnlichkeit. So bleiben Lage,
Gebiete und ihre Namen gleich. Am 18.12.2026 kamen so die sechs gemeinfreien Bände der QSG, Neue Folge dazu (2 050
Dokumente in `inhalt`, 1 827 in `text`). Die Gebiete haben sie nicht mitbestimmt; wo sie nirgends hinpassen, liegen sie
trotzdem bei ihrem nächsten Nachbarn. Ein Teil der lateinischen Briefe Schiners liegt so bei Bullingers lateinischen
Briefen, eher nach dem Briefstil als nach der Sache. Eine neue Anordnung (`layout`) verlangt auch neue Gebietsnamen.

### Arten der Linien

Gleicher Wortlaut (`docs/textstellen.md`) ist nicht immer dasselbe Stück. Gelesen wurden Paare mit ihren Texten:

| Stichprobe | gelesen | Ergebnis |
|---|---|---|
| gleicher Wortlaut, zwei Quellen, gleiches Jahr | 10 | 10 dasselbe Stück |
| gleicher Wortlaut, zwei Quellen, verschiedene Jahre | 25 | 17 dasselbe Stück (Abschrift, Vidimus, Insert), 2 Erneuerung, 5 übernommene Stelle, 1 Formel |
| gleicher Wortlaut, eine Quelle, gleiches Jahr | 20 | 6 dasselbe, 7 Parallelurkunde oder Formular, 4 übernommene Stelle, 3 Formel |
| gleicher Wortlaut, eine Quelle, verschiedene Jahre | 25 | gemischt: Fassungen eines Rechtsbuchs, etwa 6 Formularbriefe, Erneuerungen, Bestätigungen mit Insert |

Daraus die Arten der Linien (`KINDS` in `vv/docmap.py`; Zahlen vom 22.12.2026):

| Art | Regel | Linien |
|---|---|---|
| dasselbe Stück | gleicher Wortlaut, zwei Quellen, höchstens ein Jahr auseinander | 1 472 |
| gleicher Text | gleicher Wortlaut sonst: Abschrift, Fassung, Erneuerung oder Formular, maschinell nicht zu trennen | 2 505 |
| gleiche Textstelle | ein gemeinsamer Abschnitt | 12 270 |
| Verweis der Herausgeber | nur die Edition verbindet die beiden | 3 846 |
| gleiche Sache? (Vorschlag) | zwei Quellen, gegenseitig der nächste Nachbar nach Inhalt, Kosinus ≥ 0,75, höchstens ein Jahr auseinander, noch nicht anders verbunden | 758 |
| gleicher Tag (Vorschlag) | zwei Quellen, gleiches Tagesdatum, Kosinus nach Inhalt ≥ 0,75, noch nicht anders verbunden ([dasselbe.md](dasselbe.md)) | 370 |
| gleiche Signatur | zwei Quellen nennen dieselbe Archivsignatur, noch nicht anders verbunden ([dasselbe.md](dasselbe.md)) | 18 |
| derselbe Fall | Chorgerichtsmanuale und Turmbücher: dieselben Leute in derselben Sache, maschinell vorgeschlagen, von Claude gelesen ([dasselbe.md](dasselbe.md); Stand 1.1.2027) | 391 |

Für die Vorschläge wurden 30 gegenseitig nächste Paare mit Kosinus ≥ 0,75 ohne Rücksicht auf das Jahr gelesen: 11 dasselbe
Stück, 1 gleiche Angelegenheit, 6 nur gleiches Thema, 12 nichts. Mit der Jahresbedingung (30 gelesen): etwa 18 dasselbe
Stück, 9 dieselbe Angelegenheit, 3 schwach oder nichts. Deshalb die Jahresbedingung, und deshalb bleibt die Linie ein
Vorschlag, der erst angezeigt wird, wenn man ihn wählt. Die Zahlen sind Lesungen von Claude, nicht von Fachleuten.

Unabhängig von der Art trägt jede Linie die Stufe aus [dasselbe.md](dasselbe.md), wenn das Paar dort steht (sicher,
wahrscheinlich, möglich). Die Auswahl «dasselbe Dokument» zeigt die Linien nach dieser Stufe statt nach der Art.

### Person oder Ort

`python -m vv.mentions` liest, welche Dokumente nach dem Register der Quelle eine Person oder einen Ort nennen, und schreibt
`data/cache/mentions.json`. Nur was die Quelle selbst zuweist, zählt; nach Namen wird nichts gesucht. `vv.docmap site` führt
das über die Mitglieder des gemeinsamen Index zusammen (`site/data/dok/n/`, `site/data/dok/e/`): 113 872 Personen und 34 364
Orte nennen mindestens ein Dokument der Karte.

| Quelle | Nennungen | ohne Eintrag oder Dokument | Grund |
|---|---|---|---|
| SSRQ | 253 252 | 1 337 | |
| Königsfelden | 14 238 | 19 | |
| Thun | 8 920 | 0 | |
| Turmbücher (1.1.2027) | 86 420 | 2 076 | |
| QSG | 22 262 | 24 707 | Verweisungen und nicht als Person oder Ort bestimmte Einträge; Bände 11, 12 und 19 ohne Stücke auf der Karte |
| St. Gallen | 10 058 | 9 332 | Körperschaften («Bürgermeister und Rat zu St. Gallen»); der Index hat nur Personen und Orte |
| Bullinger | 153 630 | 3 038 | |

Die QSG-Register geben Seiten. Eine Seite zählt für das Stück, das darauf läuft; beginnen mehrere Stücke darauf, nur für die,
deren Text das erste Wort des Registereintrags enthält. Ohne diese Probe nannte Adrian von Bubenberg 22 Dokumente, mit ihr 2
(in drei der 20 weggefallenen nachgesehen: er steht nicht darin). Die Probe braucht die Texte in `data/raw/texts/`, die nicht veröffentlicht
werden. In den nicht edierten St. Galler Missiven hat ein Modell die Namen ausgezeichnet. EA und QW haben kein Register.

Bis 18.12.2026 gab der gemeinsame Index 25 jids zweimal; seither hat jede Person und jeder Ort eine eigene
(siehe `docs/verknuepfung.md`, «Gemeinsame Ids»).

### Bedienung

In 3D wird die Wolke zwischen dem 1. und 99. Perzentil je Achse in die Mitte gerückt und so gross gemacht, dass 98 % der
Dokumente in der Einheitskugel liegen. Zoomen mit zwei Fingern ist am 18.12.2026 in Safari im iOS-Simulator geprüft
(iPhone 17, iOS 27.3), nicht auf einem echten Gerät: Die Karte zoomt, auch wenn ein Finger auf einer Themenbeschriftung
beginnt; ein einzelnes Antippen wählt ein Dokument oder ein Thema. Vorher fing eine Beschriftung den Finger ab, die Geste
zoomte nicht und konnte das Thema filtern. Seither gehören Finger auf Beschriftungen zur Geste der Karte, und der
Rahmen beim Überfahren erscheint nur noch bei einer Maus. Im Simulator zeichnet die Karte ein neues Bild erst nach
ein bis zwei Sekunden; auf einem Gerät ist das nicht gemessen.

## Betrieb

```bash
python -m vv.embed items | inhalt | text    # GPUStack, zwischengespeichert; ein Aufruf nach dem andern
python -m vv.neighbours check               # die Tabelle oben
python -m vv.neighbours near                # nächste Nachbarn (rund 100 000 × 100 000, auf einem Server)
python -m vv.docmap layout                  # braucht umap-learn und scikit-learn
python -m vv.docmap place                   # neue Dokumente in die bestehende Anordnung (statt layout)
python -m vv.docmap names                   # Vorschläge für die Gebietsnamen, danach durchsehen
python -m vv.mentions                       # wer in welchem Dokument genannt ist (auch `make mentions`)
python -m vv.docmap site                    # -> site/data/dok/ (auch `make docmap`)
```

## Offen

- Ob sich Latein, Deutsch, Französisch und Italienisch gleich gut finden, ist nicht je Sprache gemessen.
- Zoomen mit zwei Fingern ist nur im iOS-Simulator geprüft, nicht auf einem echten Telefon und nicht unter Android.
- «Gleicher Text» trennt Abschrift, Fassung, Erneuerung und Formular nicht.
- Die ähnlichsten Dokumente im Seitenfeld sind maschinelle Vorschläge, kein Mensch hat sie geprüft.
