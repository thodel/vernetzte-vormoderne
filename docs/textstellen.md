# Gleicher Wortlaut

Stand 18.12.2026. Code: `vv/textlinks.py`, Ausgabe: `links/document_edges.csv`, Issue
[#3](https://github.com/thodel/vernetzte-vormoderne/issues/3).

Verglichen werden die Quellentexte aller Dokumente untereinander: 92 137 Texte aus zehn Quellen, seit 18.12.2026 mit den sechs gemeinfreien Bänden der QSG, Neue Folge, seit 28.12.2026 mit den Zürcher Stillstandsprotokollen, seit 30.12.2026 mit Steck/Tobler (nun 95 410 Texte, 16 613 Paare, davon 304 mit Steck/Tobler), seit 1.1.2027 mit den Berner Chorgerichtsmanualen (nun 116 257 Texte, 17 144 Paare, davon 552 mit den Manualen), am selben Tag mit dem heutigen Stand der Turmbücher (nun 17 497 Paare, davon 1 672 mit den Turmbüchern, vorher 1 317; die Zahlen weiter unten sind älter). Die Paare sind
**maschinell gefunden**. Gelesen wurden nur Stichproben.

## Verfahren

1. **Schreibung vereinheitlichen:** Kleinbuchstaben ohne Zeichen über den Vokalen, ſ/s, u/v/w, i/j/y, th/t, dt/t, ck/k,
   cz/tz/z, Doppelbuchstaben einfach. Die Wortgrenzen fallen weg.
2. **Kandidaten suchen:** Zwei Texte sind ein Kandidat, wenn sie genügend Folgen von 15 Buchstaben teilen. Folgen, die
   in mehr als zwölf Dokumenten stehen, zählen nicht. Das ergibt 614 419 Kandidaten.
3. **Textstellen ausrichten:** Gemeinsame Folgen, die in beiden Texten in derselben Reihenfolge stehen, werden zu einer
   Stelle verbunden. Einzelne Lesefehler und kurze Einschübe unterbrechen sie nicht.
4. **Einstufen:**

| Stufe | Bedingung |
|---|---|
| `wortlaut` | mindestens die Hälfte des kürzeren Texts ist gemeinsam, und mindestens die Hälfte davon steht in höchstens acht Dokumenten |
| `stelle` | mindestens 30 gemeinsame Wörter (und 30 % der gemeinsamen) stehen in höchstens vier Dokumenten |
| nicht ausgegeben | alles andere, meist Formeln: Titulaturen, Datierungen, Klauseln der Papst- und Königsurkunden |

Teile desselben Stücks (Nr. 186 und 186a) gelten nicht als Fund.

## Spalten

| Spalte | Inhalt |
|---|---|
| `a`, `b` | Ids der Dokumente |
| `grade` | `wortlaut` oder `stelle` |
| `share` | gemeinsamer Anteil am kürzeren Text |
| `words`, `own` | gemeinsame Wörter; davon geschätzt in höchstens vier Dokumenten |
| `longest`, `passages` | Wörter der längsten Stelle, Zahl der Stellen |
| `a_from` … `b_to` | Lage der längsten Stelle in beiden Texten, als Nummer des Worts ab 0 (`vv.textlinks.words`) |

Die Datei enthält nur Zahlen, keinen Text.

## Warum Buchstabenfolgen

Die Vormessung hatte Folgen von fünf Wörtern verwendet. Getestet wurde an Dokumenten, die in zwei Lesungen vorliegen.
Angegeben ist der Median des gemeinsamen Anteils; ideal wären 100 %.

| Zwei Lesungen desselben Texts | Abweichung der Buchstaben | 5 Wörter | 3 Wörter | 15 Buchstaben |
|---|---|---|---|---|
| St. Gallen: Edition und Gemini (611) | 3 % | 40 % | 50 % | 52 % |
| Thun: Handabschrift und gemeinsame Lesung (125) | 5 % | 31 % | 48 % | 46 % |
| Thun: Gemini und PyLaia (477) | 6 % | 18 % | 32 % | 32 % |
| Turmbücher: Fable und gemeinsame Lesung (1 176) | 17 % | 10 % | 20 % | 19 % |

Folgen von drei Wörtern sind gleich gut, scheitern aber an anderer Worttrennung. Folgen von zwölf Buchstaben finden noch
etwas mehr, bringen aber auch mehr fremde Paare.

## Ergebnis

| | `wortlaut` | `stelle` |
|---|---|---|
| zwischen zwei Quellen | 1 756 | 1 570 |
| davon Bullinger – QSG | 1 018 | 288 |
| innerhalb einer Quelle | 2 221 | 10 700 |

Die QSG-Bände 23–25 drucken Briefe aus Bullingers Korrespondenz. Die Paare mit Bullinger Digital sind deshalb
meist derselbe Brief. Von den 1 756 Paaren mit gleichem Wortlaut sind 231 bereits durch einen ausdrücklichen Verweis
auf das einzelne Stück verbunden (`docs/verweisnetz.md`).

## Prüfung

**Richtig?** Zwei Stichproben zwischen den Quellen, gleichmässig über die Quellpaare verteilt. An der ersten (70
Paare) wurden die Schwellen gesetzt, an der zweiten (75 Paare, ohne Überschneidung) geprüft. Gelesen wurde nur die
längste gemeinsame Stelle mit Titel und Datum, nicht das ganze Dokument. In der zweiten:

| Stufe | Ergebnis |
|---|---|
| `wortlaut` (30, ohne Bullinger – QSG) | 25 dasselbe Dokument, 3 Parallelurkunden, 2 nur gleiches Formular |
| `stelle` (45) | 32 gemeinsamer Text (dasselbe Dokument, übernommene Passage oder gleiche Vorlage), 13 blosse Formel |

Seltene Quellpaare wiegen in dieser Auswahl gleich viel wie häufige. Die Anteile gelten deshalb nicht für die ganze Liste.

**QSG, Neue Folge (18.12.2026):** Die sechs Bände bringen 173 neue Paare. Die 19 mit gleichem Wortlaut zu einer anderen
Quelle sind nur nach Titel und Datum beurteilt, nicht gelesen: etwa 5 dasselbe Dokument (Zusatz zum englischen Bündnis
1516 in den EA, Zürcher Sittenmandat 1488), 7 Parallelurkunden (Bannerbriefe Schiners vom 24.7.1512 an verschiedene
Empfänger), 6 Chronik und Vorlage (Brennwald übernimmt das «Herkommen der Schwyzer» aus dem Quellenwerk und ein Stück der
EA), 1 verwandtes, aber anderes Stück. Mit den neuen Texten stehen einige Folgen in mehr als zwölf Dokumenten und zählen
nicht mehr; dadurch fielen 27 bisherige Paare weg (26 `stelle`, 1 `wortlaut`), 2 sanken von `wortlaut` auf `stelle`.

**Berner Chorgerichtsmanuale (1.1.2027):** 552 neue Paare, 550 davon innerhalb der Manuale. Zwölf davon gelesen: zwei dieselbe Sache
zweimal protokolliert, eines der gleiche Kopf einer Sitzung, die übrigen Formeln der Urteile («zur straff sins fällers …», «von Ime ledig erkhennt»); sie heissen nicht alle
«Formel». Zwei Paare mit der SSRQ, beide richtig: B III 648 zitiert 1740 die Chorgerichtssatzung (SSRQ BE I 6.2 Nr. 30g), B III 633
enthält 1731 den Erlass über Wappen und Titel (SSRQ BE I 7.1 Nr. 3h). Mit den Turmbüchern keines: Derselbe Fall steht dort in anderen
Worten ([dasselbe.md](dasselbe.md)). Weil einige Folgen nun in mehr als zwölf Dokumenten stehen, fielen 21 bisherige Paare weg (20 `stelle`,
1 `wortlaut`).

**Vollständig?**
- **Derselbe Brief bei Bullinger Digital und in der QSG** (gleicher Tag, Absender und Empfänger, beide im Wortlaut): 437
  von 451 gefunden.
- **Druckhinweise der Herausgeber**, beide Stücke im Wortlaut: 72 von 90 gefunden. 13 der verfehlten wurden angesehen:
  Bei 7 ist der Text verschieden (der Hinweis gilt einer verwandten Urkunde), bei 6 druckt eine Seite nur Teile, oder
  der gemeinsame Text ist zu kurz.

## Grenzen

- **Regesten, Übersetzungen und Referate** ohne wörtliches Zitat findet das Verfahren nicht (#4, #5).
- **Formeln** bleiben das Hauptproblem bei `stelle`, vor allem zwischen Papsturkunden (Königsfelden, QSG 21, EA 4/2).
- **Texte in vielen Fassungen:** Was in mehr als zwölf Dokumenten steht, schlägt keine Kandidaten vor, auch wenn es ein echter,
  oft wiederholter Text ist.
- **Art des Verweises:** Ob dasselbe Dokument, eine Erneuerung, eine übernommene Passage oder eine Formel vorliegt,
  schätzt `vv/arten.py` aus Datum, Länge und Seltenheit des Texts ([docs/arten.md](arten.md)).
- **Innerhalb einer Quelle** ist die Genauigkeit mit den endgültigen Schwellen nicht gemessen. Serien nach gleichem
  Formular (Schenkungen an Allerheiligen, Lindauer Briefe) sind dort häufig.

## Ausführen

`make textlinks` (vorher `make docs`). Der Lauf dauert auf idhefix mit zehn Prozessen gut drei Minuten und braucht rund
7,5 GB Arbeitsspeicher. `--all` gibt auch die verworfenen Paare aus.
