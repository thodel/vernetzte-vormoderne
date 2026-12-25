# Was der gemeinsame Text ist

Stand 25.12.2026. Code: `vv/arten.py`, Issue [#6](https://github.com/thodel/vernetzte-vormoderne/issues/6).

Der Vergleich des Wortlauts (`docs/textstellen.md`) sagt nur, dass zwei Texte Wortlaut teilen. Gleicher Text heisst
aber nicht immer gleiches Dokument. `vv/arten.py` teilt jedes Paar in eine von acht Arten ein. Es braucht dafür nur,
was über beide Dokumente bekannt ist: Jahr, Länge, Band, Anteil des gemeinsamen Texts und wie selten dieser Text ist. Die
Art wird beim Bau der Karte berechnet und steht dort bei jedem Gegenstück. Für die Editionen steht sie zudem in `links/gegenstuecke/` ([docs/gegenstuecke.md](gegenstuecke.md)).

Alle Arten sind **maschinell bestimmt**. Gelesen wurden Stichproben.

## Regeln

Die Regeln gelten in dieser Reihenfolge; die erste, die zutrifft, bestimmt die Art.

| Art | Bedingung |
|---|---|
| Formel | weniger als 65 % des gemeinsamen Texts stehen in höchstens vier Dokumenten (bei `wortlaut`: weniger als 30 %), und die längste Stelle hat weniger als 60 Wörter |
| ganz in einem längeren Text | `wortlaut`, und der kürzere Text ist nicht halb so lang wie der längere; das Datum zählt nicht |
| Datum fehlt | eines der beiden Dokumente hat kein Jahr |
| Parallelstück im selben Band | `wortlaut`, höchstens ein Jahr auseinander, beide im selben Band derselben Edition |
| gleicher Text, gleiche Zeit | `wortlaut`, höchstens ein Jahr auseinander, in zwei Bänden oder zwei Editionen |
| gleicher Text, andere Zeit | `wortlaut`, weiter auseinander |
| gemeinsame Stelle, gleiche Zeit | `stelle`, höchstens ein Jahr auseinander |
| gemeinsame Stelle, andere Zeit | `stelle`, weiter auseinander |

**Formel:** Formeln werden nicht mehr weggelassen, sondern als solche bezeichnet. Weggelassen wird wie bisher nur, was in
mehr als zwölf Dokumenten steht (`docs/textstellen.md`). Eine kurze, oft kopierte Urkunde teilt viele Folgen mit ihren
Abschriften. So liegen etwa die monatlich verlängerten Waffenstillstände von 1318/19 bei 38 bis 44 % seltenem Text, und
die Herausgeber nennen sie dasselbe Stück. Deshalb gilt für `wortlaut` die tiefere Schwelle.

**Parallelstück im selben Band:** Als Band gilt `extra.volume` bei SSRQ, EA, QSG und Quellenwerk. Königsfelden, die
Briefwechsel und die Turmbücher gelten je als ein Band. Eine Edition druckt dasselbe Stück kaum zweimal im selben Band,
wohl aber gleichlautende Urkunden und Briefe an mehrere Parteien hintereinander. Von den 734 Paaren «gleicher Text,
gleiche Zeit» innerhalb einer Quelle liegen 420 im selben Band. Keines davon nennen die Herausgeber dasselbe Stück. Bei
den übrigen 314 tun sie es 38-mal, zwischen zwei Quellen 46-mal.

**Ganz in einem längeren Text ohne Datum:** Ein Urbar oder ein Kopialbuch ist nach seinem Anfang datiert, der Eintrag
nach seinem eigenen Jahr. Eine eingerückte Urkunde ist älter als die Urkunde, die sie wiedergibt. Bei diesen Paaren sagt
der Abstand der Jahre nichts.

## Ergebnis

| Art | zwischen zwei Quellen | innerhalb einer Quelle |
|---|---|---|
| gleicher Text, gleiche Zeit | 1 076 | 314 |
| Parallelstück im selben Band | 0 | 420 |
| ganz in einem längeren Text | 587 | 904 |
| gleicher Text, andere Zeit | 54 | 552 |
| gemeinsame Stelle, gleiche Zeit | 553 | 2 302 |
| gemeinsame Stelle, andere Zeit | 570 | 5 158 |
| Formel | 358 | 2 927 |
| Datum fehlt | 128 | 344 |
| zusammen | 3 326 | 12 921 |

## Prüfung an den Verweisen der Herausgeber

292 Paare mit gemeinsamem Wortlaut nennen die Herausgeber selbst dasselbe Stück (Druck, Regest, gleicher Text;
`docs/verweisnetz.md`). Davon sind 213 (73 %) als «gleicher Text, gleiche Zeit» oder «ganz in einem längeren Text»
eingeteilt, keines als «Parallelstück im selben Band». 70 sind «gemeinsame Stelle»: Meist druckt eine der beiden Editionen nur einen Teil. Je 2 sind «Formel» und
«Datum fehlt», 5 «gleicher Text, andere Zeit». Diese fünf stammen aus Abschriften und Fassungen, die die Herausgeber
anders datieren als das Original, etwa der Geschworene Brief von Luzern (1252, zweite Fassung 1257).

## Stichproben

Gelesen wurden die längste gemeinsame Stelle, Titel, Datum und Länge beider Dokumente, nicht die ganzen Texte. Die
Paare zwischen zwei Quellen sind gleichmässig über die Quellpaare verteilt. Seltene Quellpaare wiegen deshalb so viel wie
häufige, und die Anteile gelten nicht für die ganze Liste.

**Zwischen zwei Quellen**

| Art | gelesen | Ergebnis |
|---|---|---|
| gleicher Text, gleiche Zeit | 15 | 15 dasselbe Stück. In einer ersten Stichprobe: 11 von 12 dasselbe Stück, 1 Parallelurkunde (Bund mit Glarus 1352: die Urkunde Zürichs und die der Waldstätte) |
| ganz in einem längeren Text | 15 | 14 dasselbe Stück, ganz oder als Auszug in einem Abschied, Brief, Chronik oder Urbar oder unter einer Sammelnummer; 1 erneuertes Mandat |
| gleicher Text, andere Zeit | 15 | 9 Erneuerung, Fassung oder gleiches Formular; 6 dasselbe Stück, von den Editionen verschieden datiert |
| gemeinsame Stelle, gleiche Zeit | 15 | 12 dasselbe Stück in Teilen oder dieselbe Sache (Brief und Abschied, Entwurf und Vertrag); 3 Formel oder Formular |
| gemeinsame Stelle, andere Zeit | 15 | 11 übernommene Stelle (Bündnisklauseln, wiederholte Mandate, Erbrecht in einem späteren Brief); 2 Bibelzitat; 2 Formel |
| Formel | 15 | 11 Formel oder Kanzleiformular; 4 echte gemeinsame Stelle, davon 1 dasselbe Stück |
| Datum fehlt | 10 | 9 dasselbe Stück oder übernommene Stelle; 1 Formel |

Die Schwelle für die Formel wurde an der ersten Stichprobe zu «gemeinsame Stelle, andere Zeit» gesetzt: Dort waren
6 von 15 päpstliche oder kaiserliche Kanzleiformeln. Mit der Schwelle bei 50 % statt 65 % blieben sie dort. Die
Zahlen oben stammen aus einer zweiten Stichprobe; 3 ihrer Paare standen schon in der ersten. «Gemeinsame Stelle,
gleiche Zeit» wurde vor dieser Änderung gelesen.

**Innerhalb einer Quelle**

| Art | gelesen | Ergebnis |
|---|---|---|
| gleicher Text, gleiche Zeit, vor der Trennung nach Band | 10 | 5 Parallelurkunden (gleicher Text an verschiedene Empfänger), 3 dasselbe Stück zweimal, 2 wiederholter Brief |
| Parallelstück im selben Band | 18 | 15 Parallelstück: gleichlautend an mehrere Parteien, Urkunde und Gegenbrief, zwei Ausfertigungen, Statuten zweier Zünfte, Rundbrief; 2 dasselbe Urteil oder Verhör zweimal im Turmbuch; 1 unklar (Thun, Titel und Datum widersprechen sich) |
| gleicher Text, gleiche Zeit, in zwei Bänden | 10 | 6 dasselbe Stück in zwei Bänden; 3 Parallelstück (Zollfreiheit für Thun und für Frutigen, Bannerprivileg für Mellingen und Willisau, Zollvertrag mit Bremgarten und mit Mellingen); 1 dasselbe Mandat, in zwei Kantonen veröffentlicht |
| gemeinsame Stelle, andere Zeit | 10 | 5 übernommene oder wiederholte Stelle, 5 Formel (Anrede, Titel, Schenkungsformel) |

Die Trennung nach Band trifft also, was die erste Stichprobe zeigte: Eine Edition druckt dasselbe Stück selten zweimal,
Parallelstücke aber oft hintereinander. Im selben Band bleibt die Turmbücher-Ausnahme: Ein Urteil oder Verhör kann dort
zweimal eingetragen sein.

## Grenzen

- **Parallelstücke in zwei Bänden** bleiben «gleicher Text, gleiche Zeit», in der Stichprobe 3 von 10. Sie zu trennen,
  bräuchte die Empfänger. Der gemeinsame Index kennt die genannten Personen und Orte nur für einen Teil der Quellen, und
  deren Ids gelten je Quelle. Zwischen zwei Quellen sind sie selten (1 von 27 gelesenen Paaren).
- **Verschieden datiert:** «gleicher Text, andere Zeit» ist zwischen zwei Quellen oft dasselbe Stück, das eine Edition
  anders datiert als die andere.
- **Thuner Missiven:** Bei 834 von 2 160 Briefen weicht das Jahr im Datum vom Jahr im Titel ab. Gelesen wurden nur
  Einzelfälle, etwa «druezehenhundert jar darnach in dem einliften und drissigosten» (1331), datiert auf 1341. Die
  Einteilung nach Zeit ist für Thun deshalb unsicher, ebenso der gleiche Tag in `docs/dasselbe.md`.
- **Bibelzitate** und andere oft zitierte Texte erscheinen als «gemeinsame Stelle».
- **Nicht gelesen:** 50 Paare je Art und Quellpaar, wie in #6 vorgesehen. Gelesen wurden 15 je Art über alle Quellpaare.
