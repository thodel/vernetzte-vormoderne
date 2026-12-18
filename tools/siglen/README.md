# Konkordanz der ungelesenen Siglen

Sammelt Zitate der Form «Sigle + Band/Seite/Nr.» in SSRQ, QW, QSG und EA, die das Verweisnetz nicht liest, und
macht daraus eine Liste zum Ausfüllen (`docs/siglen-konkordanz.xlsx`). Beschreibung: `docs/siglen-konkordanz.md`.

    export VV_REPOS=…  SIGLEN_WORK=data/cache/siglen  PYTHONPATH=.
    mkdir -p $SIGLEN_WORK
    .venv/bin/python tools/siglen/scan.py $SIGLEN_WORK/siglen_roh.pkl      # ~30 min
    python3 tools/siglen/listen.py $SIGLEN_WORK/abk2.pkl
    python3 tools/siglen/analyse.py
    python3 tools/siglen/konkordanz.py
    python3 tools/siglen/xlsx.py docs/siglen-konkordanz.xlsx docs/siglen-konkordanz.tsv 3 docs/siglen-alle.tsv   # mit openpyxl

`xlsx.py` überschreibt die Arbeitsmappe: eine schon ausgefüllte Fassung vorher sichern.

## Archivpläne

`config/archivplaene/statg.tsv` ist ein Ausschnitt des Archivplans des Staatsarchivs Thurgau (Landvogtei, Abteilung 0,
mit den Mandaten 0'01 auf Stückebene), am 18.12.2026 aus Screenshots von archivportal.tg.ch abgeschrieben; «…» heisst
im Screenshot abgeschnitten. `statg.py` löst damit die StATG-Zitate auf (`docs/statg-aufloesung.tsv`).

    python3 tools/siglen/statg.py config/archivplaene/statg.tsv $SIGLEN_WORK/siglen_rows.pkl docs/statg-aufloesung.tsv
