# Ähnlichkeit aller Dokumente

Gemeinsame Einbettungen aller Dokumente (Issue #5) und die Karte daraus (Issue #7, `site/dokumente.html`).

Code: `vv/embed.py` (Einbettungen), `vv/neighbours.py` (Nachbarn und Prüfung), `vv/docmap.py` (Karte).

## Einbettungen

Alle Quellen gehen durch dasselbe Modell (`qwen3-embedding-4b`, auf 1024 Dimensionen gekürzt), dieselbe Anweisung und
dieselbe Zerlegung. Es gibt zwei Reihen:

| Reihe | Was eingebettet ist | Dokumente |
|---|---|---|
| `inhalt` | das Regest; sonst der Titel, ein kurzer zusammen mit dem Textanfang; bei Titeln ohne Aussage (Briefe «X an Y», Signaturen) nur der Textanfang | 100 938 |
| `text` | der Quellentext in Abschnitten von rund 1 500 Zeichen, höchstens 24 je Dokument; auf der Karte deren Mittel | 87 380 |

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

Die Namen der Gebiete schlägt ein Sprachmodell aus einer Stichprobe vor; sie sind von Claude durchgesehen und stehen in
`config/kartengebiete.json`. Ein Name sagt, worum es in vielen Dokumenten des Gebiets geht, nicht in allen.

## Betrieb

```bash
python -m vv.embed items | inhalt | text    # GPUStack, zwischengespeichert; ein Aufruf nach dem andern
python -m vv.neighbours check               # die Tabelle oben
python -m vv.neighbours near                # nächste Nachbarn (rund 100 000 × 100 000, auf einem Server)
python -m vv.docmap layout                  # braucht umap-learn und scikit-learn
python -m vv.docmap names                   # Vorschläge für die Gebietsnamen, danach durchsehen
python -m vv.docmap site                    # -> site/data/dok/ (auch `make docmap`)
```

## Offen

- Ob sich Latein, Deutsch, Französisch und Italienisch gleich gut finden, ist nicht je Sprache gemessen.
- Die Karte lässt sich noch nicht nach Personen und Orten des gemeinsamen Index filtern.
- Die ähnlichsten Dokumente im Seitenfeld sind maschinelle Vorschläge, kein Mensch hat sie geprüft.
