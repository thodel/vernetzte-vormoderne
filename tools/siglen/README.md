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
