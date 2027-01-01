# Kirchenbücher und Gerichtsquellen: gleiche Orte

Pilot vom 1.1.2027 für die Pfarreien Trub und Kallnach (mit Niederried). `python -m vv.pfarreien` sucht in den
Turmbüchern und Chorgerichtsmanualen die Einträge, die diese Orte nennen, und schreibt `links/orte_pfarrei.csv`.

**Verknüpft sind Orte, keine Personen.** Eine Zeile sagt: Dieser Gerichtseintrag nennt diesen Ort. Sie sagt nicht, dass
jemand daraus in den Kirchenbüchern steht. Die Seiten zeigen sie darum nur bei Orten, nie bei Personen oder Familien.

| Stufe | Bedingung | gezeigt |
|---|---|---|
| sicher | Name der Pfarrei oder ihres Dorfs, nur einmal vergeben; oder einzeln zugeordnet, und die Quelle sagt es selbst | ja |
| wahrscheinlich | Hof, der mit der Pfarrei oder einem Nachbarort genannt ist und dessen Namen swisstopo sonst nirgends kennt; oder einzeln zugeordnet nach dem Zusammenhang | ja |
| möglich | Hof, mit der Pfarrei genannt, aber der Name kommt auch anderswo vor («Goldbach», «Rüti», «Ried») | nein |

- **Niederried** heissen vier Orte (bei Kallnach, in der Gemeinde Bern, bei Lützelflüh, bei Interlaken). Bis 1.1.2027 stand
  jedes beim letzten. Jetzt entscheidet `taxonomy/orte_eintrag.tsv` in den beiden Gerichtsprojekten Eintrag für
  Eintrag, mit Beleg. Was offen ist, bleibt ohne Ort.
- **Höfe** stehen mit Koordinaten in `config/pfarreien/siedlungen.tsv` (swisstopo, Siedlungsnamen der heutigen Gemeinden
  Trub, Trubschachen und Kallnach, gesucht nach den Hofnamen der Rodel: nicht vollständig). Die Gemeinde ist die heutige;
  ob ein Hof damals zur Pfarrei gehörte, ist nicht geprüft.
- `config/pfarreien/gleichnamige.json` hält fest, was swisstopo zu einem Hofnamen sonst kennt (`--ask` fragt nach).
- Trub: Vollständig gelesen sind nur Bände ab 1842, die Gerichtsquellen enden im 18. Jahrhundert. Personen zu
  verknüpfen lohnt sich erst, wenn die älteren Rodel gelesen sind.

Die Kirchenbücher lesen die Datei mit `scripts/link_gericht.py`. Ändert sich die Nummer eines Eintrags, neu bauen;
`tests/test_pfarreien.py` prüft Regeln und Datei.
