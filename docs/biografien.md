# Kurzbiografien

**Stand 17.12.2026:** Zurzeit ist keine Kurzbiografie veröffentlicht. Das Verfahren ist
repariert, aber noch nicht gut genug (siehe «Messung»). Die Steckbriefe bleiben.

Code: `vv/bio.py` (Steckbrief, Text, Prüfung), `vv/hls.py` (HLS-Artikel).

## Was geschrieben wird

- **Steckbrief für jede gemeinsame Person:** ohne Modell aus den Belegen gebaut. Er nennt Name, Lebensdaten, Amt,
  die Quellen mit Jahren und Rollen.
- **Kurzbiografie:** nur für Personen mit einem eigenen HLS-Artikel (1 266 Personen; ein Artikel über die Familie
  zählt nicht, Personen mit Geburt ab 1800 auch nicht). 3–5 Sätze, geschrieben vom Textmodell (gpt-oss-120b über
  GPUStack).

## Was die erste Probe falsch machte und was sich geändert hat

| Fehler in der ersten Probe | Ursache | Jetzt |
|---|---|---|
| Ehefrau als Mutter | Das Heiratszeichen steht im HLS nur in der Auszeichnung und ging verloren | `vv/hls.py` schreibt die Zeichen als Wörter: geboren, gestorben, getauft, begraben, erwähnt, verheiratet mit |
| «Erstmals erwähnt 1531» als Geburt | Das Jahr galt als Geburtsjahr | Geburt und Tod kommen nur aus der jeweiligen Auszeichnung am Anfang des Artikels, nicht von Eltern |
| Erzherzog als Erzbischof, «F.» als Friedrich, «1503/08» als August | Abkürzungen | Titel, Namensinitialen und Jahresspannen sind ausgeschrieben |
| Verschiedene Personen in einem Text, erfundene Rollen | Das Modell bekam alle Registereinträge auf einmal | Das Modell bekommt nur den HLS-Artikel. Wo die Person belegt ist, sagt ein Satz, der ohne Modell entsteht |
| Belegjahre weit ausserhalb des Lebens | Die Register vermischen Namensvettern und zählen Erwähnungen im Kommentar | Solche Jahre stehen nicht im Text, sondern als Hinweis unter «Unsicher» |
| Keine Kontrolle | | Prüfung vor der Annahme, siehe unten |

HBLS und Bestandsgraph fliessen nicht mehr in den Text ein: Die Zuordnung zum HBLS beruht nur auf Name und Jahren.

## Prüfung vor der Annahme

1. **Ohne Modell** (`faults`): Jede Jahreszahl und jeder Name muss im Artikel stehen. Eine Ehefrau darf nicht als Mutter
   erscheinen, eine erste Erwähnung nicht als Geburt. Mehr als 14 Wörter am Stück dürfen nicht übernommen sein.
2. **Mit einem zweiten Modell** (`review`, qwen3.8-27b): Es zerlegt den Text in Angaben und muss zu jeder die Stelle im
   Artikel nennen. Das schreibende Modell taugt dafür nicht: Es liess 9 falsche Texte von 47 durch, das zweite Modell
   beanstandete alle 9.
3. Bei Beanstandungen wird neu geschrieben, höchstens viermal insgesamt. Bleibt etwas, behält die Person den Steckbrief.

Das ersetzt die Stichprobe nicht. Vor jeder Veröffentlichung werden 50 Texte gegen die Artikel gelesen.

## Messung

Alle Texte hat Claude gegen den HLS-Artikel gelesen, ein Mensch hat sie nicht geprüft. Die vierte Stichprobe enthält nur
Personen, die vorher nicht vorkamen.

| Stichprobe vom 17.12.2026 | Texte angenommen | mit falscher Aussage |
|---|---|---|
| 1: altes Verfahren, alle Belege auf einmal | 50 von 50 | 17 (34 %) |
| 2: nur HLS-Artikel, Zeichen als Wörter, Prüfung durch dasselbe Modell | 40 von 50 | 7 (18 %), davon 1 mit zerstörten Umlauten |
| 3: Antwort als Text, Prüfung mit Zitat, dasselbe Modell | 47 von 50 | 9 (19 %) |
| 4: Prüfung durch ein zweites Modell | 41 von 50 | 4 (10 %) |

Die vier falschen der letzten Stichprobe: «wurde er Pfand des Amtes Habsburg» (er hatte es als Pfand), die Herrschaft
Gachnang der Frau statt dem Mann zugeschrieben, «lehrte in der Apotheke» statt einer Lehre, und «wurde Mitglied» in
Jahren, in denen er nur als Mitglied belegt ist. Dazu kommen sieben ungenaue Texte, meist mit weggelassenem «wohl»,
«vermutlich» oder «(?)».

Bei rund 1 000 Texten wären also etwa hundert falsch.

## Lizenz und Nennung

- **HLS-Texte:** stehen unter CC BY-SA 4.0. Die Biografien stehen darum ebenfalls unter CC BY-SA 4.0 und nennen
  Artikel, Autorin oder Autor und Version.
- **Kennzeichnung:** Die Biografien sind maschinell erstellt und nicht redigiert. Die Seite sagt das bei jeder
  Biografie, mit Modell und Datum.

## Betrieb

Auf tei, wo die Datenbank und GPUStack liegen:

```bash
export VV_HLS_DB=/home/dh/hls_db/hls.db
export VV_LLM_SLOT_DIR=/home/dh/ssrq_print/data/llm_slots   # teilt die Grenze (2 tags, 4 nachts) mit ssrq_print
. ~/ssrq_print/scripts/env_tei.sh                            # GPUSTACK_BASE_URL, GPUSTACK_API_KEY
.venv/bin/python -m vv.bio --limit 200
```

Die Antworten werden nach Modell, Prompt und Artikel zwischengespeichert.
