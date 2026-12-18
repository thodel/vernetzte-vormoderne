# Konkordanz der ungelesenen Siglen

Stand 18.12.2026. Liste zum Ausfüllen: [`siglen-konkordanz.xlsx`](siglen-konkordanz.xlsx) (dieselbe Hauptliste als
[`siglen-konkordanz.tsv`](siglen-konkordanz.tsv), alle Siglen in [`siglen-alle.tsv`](siglen-alle.tsv)).
Ziel: die oft zitierten Werke, Bestände und Handschriften auflösen und, wo ein Digitalisat besteht, als Verweisziel
aufbereiten. Das Blatt «Erläuterung» in der Arbeitsmappe beschreibt die Spalten.

## Was erfasst ist

Alle Stellen in den Stücken von SSRQ, QW, QSG und EA, an denen auf eine Sigle oder einen Kurztitel ein Locator folgt
(Band römisch oder arabisch, «S.», «Nr.», «p.», «fol.»), und die weder verlinkt sind noch von einem Leser in
`vv/refs/read.py` erkannt werden. Gelesen wird der aktuelle Stand der vier Site-Checkouts.

| | Siglen | Stellen |
|---|---:|---:|
| erkannte Stellen insgesamt | 38 058 | 160 485 |
| davon mit mindestens 3 Stellen (Blatt «Siglen») | 5 799 | 123 699 |
| die 100 häufigsten | 100 | 57 644 |
| die 500 häufigsten | 500 | 83 143 |

Grobe Einteilung der 5 799 Siglen nach ihrer Form (Vorschlag, in der Liste zu prüfen):

| Kategorie | Siglen | Stellen | Beispiele |
|---|---:|---:|---|
| intern (EA) | 1 | 20 376 | «Absch. 508. c.» in den Sachregistern der EA: Nummer des Abschieds im selben Band |
| Archiv/Handschrift | 1 703 | 45 997 | StATG, StALU RP, COD, StAAG AA, StALU URK, GLA Karlsruhe, «Staatsarchiv Zürich: Abschiede III» |
| Druck/Literatur | 871 | 20 694 | «F. IV 514» (FRB, 884 Stellen), Top. Atlas, MDR, SDS BE, Zürch. Sieg., Scarcia, Wartmann |
| Kurztitel (Autor) | 800 | 9 064 | Ott, Zürcher, Dubach, Rigendinger, Stoffel, Göldi, Meyer |
| unklar | 2 424 | 27 568 | LdR, FELLER, DIERAUER, Arm. (Vatikan), LRC, ST, CD, HBG |

274 Siglen (27 474 Stellen) gehören zu Werken, die das Netz schon kennt, in einer Form, die der Leser nicht erfasst:
vor allem die EA («EA 7/1, 1043», «Eidg. Absch. III² 509», «Absch. VI 2 S. 174»; zusammen 22 920 Stellen samt den
EA-internen), die Rechtsquellen in älteren Formen («RQ Argau Land I 536», «Rqu. Bern»), Tschudi, die Zürcher
Siegelabbildungen, MGH, Mohr und Grimm. Diese Stellen lassen sich ohne Auflösung durch einen erweiterten Leser
gewinnen.

## Vorschläge zur Auflösung

Für 428 der 5 799 Siglen steht ein Vorschlag in der Liste. Er stammt, in dieser Reihenfolge, aus
1. dem gedruckten Abkürzungs- oder Literaturverzeichnis eines zitierenden Bandes (aus `pages.json` der Sites; in 53
   Bänden ist ein Abkürzungsverzeichnis, in 71 ein Literaturverzeichnis gefunden). Gleich lautende Abkürzungen bis vier
   Zeichen müssen in der Gross- und Kleinschreibung übereinstimmen («ST» ist nicht «St.»);
2. `config/werke.tsv` und den vier Editionen des Netzes;
3. der Siglenliste des QW (`qw_print/config/sigla.tsv`).

Viele Siglen bedeuten in verschiedenen Bänden Verschiedenes («KB», «HB», «LB», «Meyer», «F.»). Das Blatt «Nach Band»
nennt für jede Sigle und jeden zitierenden Band die Auflösung aus dem Verzeichnis dieses Bandes; «Vorschläge
abweichend» im Hauptblatt zählt die abweichenden Auflösungen.

## Grenzen

- Die Erkennung ist eine Heuristik. In einer Stichprobe von 50 Siglen mit mindestens 3 Stellen waren etwa drei
  Viertel echte Siglen, Kurztitel oder Archivsignaturen; der Rest sind Wörter vor Zahlen («Fortsetzung», «Roß.»,
  «Charles IV»). Je häufiger eine Sigle, desto sicherer ist sie echt. In der Spalte «Art» genügt dann «kein Siglum».
- Nicht erfasst: Siglen ohne Locator («wird in den RQ Bern erfolgen»), Rückverweise («ib.», «a. a. O.»),
  Datumsangaben, Kolumnentitel, Beträge, Register-, Glossar- und Verzeichnisstücke.
- Archivsignaturen sind nach der Sigle zusammengefasst, nicht nach Bestand: «StALU RP» steht für alle Ratsprotokolle.
- e-periodica ist nicht durchsucht; Beispiele und Links stammen nur aus den eigenen Editionsseiten.

## Zuweisen und Recherche (18.12.2026)

Die 300 häufigsten Siglen lassen sich im Artefakt «Siglen zuweisen» auflösen (claude.ai, privat; Eingaben in dessen
Datenbank, Export als TSV). Zu 299 davon hat eine Recherche Auflösung, Art und Digitalisat-Kandidaten mit Sicherheit
(hoch/mittel/niedrig) vorgeschlagen: [`siglen-recherche.json`](siglen-recherche.json). 193 Siglen haben mindestens
eine Adresse, 73 eine mit Sicherheit «hoch»; 22 sind als «kein Siglum» erkannt. Von 160 Adressen antworteten 140
direkt; die übrigen liegen meist hinter Bot-Schutz (neue digitale Lesesäle der Staatsarchive LU, BE, SG, TG, ZG,
Porta Cultura GR) und sind in der Notiz so markiert. Die Vorschläge sind ungeprüft zu übernehmen.

## Zuweisungen (Stand 18.12.2026)

Die im Artefakt eingetragenen Zuweisungen stehen in [`siglen-zuweisung.tsv`](siglen-zuweisung.tsv) (32 Siglen, davon 31
erledigt, zusammen 40 666 Stellen). Wo eine Zuweisung ein Werk mit Digitalisat ergibt, ist es in `config/werke.tsv`
eingetragen und wird damit zum Verweis: Thurgauisches Urkundenbuch (neu auch «UB TG», Band → PDF des Historischen
Vereins), Feller, Geschichte Berns (Band → e-periodica), Dierauer, Topographischer Atlas (Blatt) und URZH. Die Spalte
`baende` von `werke.tsv` verlinkt einen Band direkt («UB TG VI, Nr. 2606» → Bd. 6); sonst führt der Link auf das Werk.

## Staatsarchiv Thurgau (18.12.2026)

Für StATG liegt ein Ausschnitt des Archivplans vor ([`config/archivplaene/statg.tsv`](../config/archivplaene/statg.tsv),
438 Einträge). Von 4 189 StATG-Zitaten (fast alle SSRQ TG und Bischofszell) betreffen 2 087 die Landvogtei (Abteilung 0);
2 056 davon lassen sich mindestens bis zur Serie auflösen, 696 bis zum Band und 256 bis zum einzelnen Mandat
([`statg-aufloesung.tsv`](statg-aufloesung.tsv)). Offen: die «Fremden älteren Archive» (7', 1 733 Zitate, nur die
Abteilung bekannt), die Sammlungen (Slg. 15, 316 Zitate), die nicht aufgeklappten Serien 0'03 Hoheitliche Akten und
0'08 Handbücher sowie die Mandate 0'01'0 XXII–XXXII und 0'01'1 10–12a.

## Neu erzeugen

`tools/siglen/README.md`. Die Arbeitsmappe wird dabei überschrieben: eine ausgefüllte Fassung vorher sichern bzw. die
Auflösungen in eine eigene Konfigurationsdatei überführen, sobald sie gebraucht werden.

## Ausbau der Werkliste (18.12.2026, abends)

Aus der Recherche zu den Siglen (`docs/siglen-recherche.json`) sind alle Werke mit einem freien Digitalisat in
`config/werke.tsv` eingegangen: 31 neue Werke (u. a. MDR, M. D. G., Mollat, Egger, JHGG, Rickenmann, Stettler, Boyve,
St. Galler Mitteilungen, Krüger, Pupikofer, LB Davos, Roder, Wartmann Kriessern und Widnau-Haslach, Mohr Reg. Schanfigg,
Rieder, Weech, Fürstenb. UB, Act. Helv., Hohenz. Mitt., Waldkirch, Ott, LRC, Grimm, Jahn, Acta pontif. Helv., RC, FEW,
Gerbert, ASR, Motta/Tagliabue, HLS/DHS); dazu Links und Muster für bestehende Werke (Mohr CD «CD IV», Basl. Chron.,
Tschudi, HBL, Urk. St. Gallen, Urk. Basel, An. Bern. Chron. → Justinger, MG Necr., Segesser RG LU, «F. IV. 425 Nr.» → FRB).
Ergebnis: 5 257 neue Verweise, keiner verloren. Nicht aufgenommen: Siglen nur mit Katalogeintrag (Wyssmann, Chronik von
Altstätten, Fässler, AppGesch, Merz Burganlagen), mehrdeutige (Meyer, HB) und SSRQ-interne (SDS BE/FR, Rqu. Bern, RQGR) —
diese gehören in die SSRQ-Siglen von `vv/refs/read.py`, nicht in die Werkliste.
