# Zürcher Ehedaten

Stand 28.12.2026. Code: `vv/adapters/ehe.py` (Personen), `vv/ehen.py` (Suche), Seite `site/ehen.html`.

## Die Quelle

Das Staatsarchiv des Kantons Zürich hat die Ehebücher der Zürcher Kirchgemeinden von 1524 bis 1800 erfasst: 296 207 Einträge aus
157 Kirchgemeinden mit Namen, Herkunft, Datum und Link in den Archivkatalog.

- Datensatz: [Ehedaten Kanton Zürich, 16. bis 18. Jahrhundert](https://opendata.swiss/de/dataset/ehedaten-kanton-zurich-16-bis-18-jahrhundert) auf opendata.swiss
- Daten: [doi:10.5281/zenodo.11191059](https://doi.org/10.5281/zenodo.11191059), Version 6.0 vom 14.05.2024, CC BY 4.0

## Was in den gemeinsamen Index kommt

Nur Eheleute, denen das Staatsarchiv selbst eine HLS- oder GND-Nummer gibt: 427 Personen, fast alles Männer. Eine Nummer ist
eine Person, mit allen ihren Ehen. 147 davon stehen auch in einer anderen Quelle des Index und zeigen dort ihre Ehen.
Zusammengeführt wird wie überall nur über die gleiche Id.

## Warum nicht über den Namen

Verglichen wurden Nachname, erster Vorname und die Zeit (28.12.2026):

- **Probe an Personen, deren Eintrag über die Nummer bekannt ist:** Wo der Name genau einen Eintrag trifft (7 Fälle), ist er
  zweimal der falsche.
- **Probe an Unbeteiligten:** Von 34 190 Personen der Berner Turmbücher, die mit Zürich kaum etwas zu tun haben, finden 2 547
  (7 %) eine «Ehe» in Zürich. Solche Treffer sind Zufall.
- Häufige Namen treffen sechs und mehr Einträge.

Darum gibt es für alle anderen keine Verbindung und keine Kante, sondern die Suche. Personenseiten mit einem Zürcher Ort und
passender Zeit verweisen auf sie; die Zuordnung bleibt den Lesenden überlassen.

## Paare aus den Stillstandsprotokollen

Anders ist es, wo eine Quelle **beide Eheleute** nennt. Die [Stillstandsprotokolle](https://thodel.github.io/stillstandsprotokolle/)
tun das oft. Gesucht wird die Heirat mit beiden Familiennamen, beiden Vornamen und passender Zeit (`stillstand/ehen.py` dort).
Gegenprobe: dieselbe Suche, aber jede Frau gegen die eines anderen Paars vertauscht.

| 1 786 Paare aus den Protokollen | gefunden | Gegenprobe (Mittel aus fünf) |
|---|---|---|
| in der eigenen Gemeinde | 671 | 1,6 |
| anderswo im Kanton | 123 | 12,6 |

In der eigenen Gemeinde ist ein Treffer also kaum je Zufall («wahrscheinlich»), anderswo in etwa jedem zehnten Fall
(«möglich»). Diese Ehen stehen auf den Personenseiten mit ihrer Stufe.

## Grenzen

- Dieselbe Ehe steht oft mehrmals da: in zwei Gemeinden, oder als Verkündung und Trauung.
- Trägt eine Person in zwei Einträgen verschiedene Nummern desselben Verzeichnisses, wird diese Nummer nicht verwendet.
- Die Nummern stammen vom Staatsarchiv und sind hier nicht nachgeprüft.
