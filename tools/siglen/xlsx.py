"""Step 5: the workbook to fill in, the main sheet as TSV and every siglum as TSV (needs openpyxl).
xlsx.py docs/siglen-konkordanz.xlsx docs/siglen-konkordanz.tsv 3 docs/siglen-alle.tsv"""
# ruff: noqa: E501, SIM115, E741  (word lists and one-off pickles)

import csv
import os
import pickle
import sys

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

S = os.environ.get("SIGLEN_WORK", "data/cache/siglen")  # working files (gitignored)
main, byvol = pickle.load(open(f"{S}/konkordanz.pkl", "rb"))
out_xlsx, out_tsv, minimum = sys.argv[1], sys.argv[2], int(sys.argv[3])
MAIN = [
    "Nr.",
    "Sigle",
    "Archiv/Ort davor",
    "Varianten",
    "Stellen",
    "Stücke",
    "Bände",
    "Editionen",
    "Hauptbände",
    "Kategorie (Vorschlag)",
    "Auflösung (Vorschlag)",
    "Quelle des Vorschlags",
    "Vorschläge abweichend",
    "Bekanntes Werk",
    "Zitierform (Beispiele)",
    "Auflösung",
    "Art",
    "gilt für Bände",
    "Digitalisat (URL)",
    "Plattform",
    "Zielschema (Band/Seite/Nr. → URL)",
    "Priorität",
    "Bemerkung",
    "Beispiel 1",
    "Link 1",
    "Beispiel 2",
    "Link 2",
    "Beispiel 3",
    "Link 3",
]
FILL = {
    "Auflösung",
    "Art",
    "gilt für Bände",
    "Digitalisat (URL)",
    "Plattform",
    "Zielschema (Band/Seite/Nr. → URL)",
    "Priorität",
    "Bemerkung",
}
VOL = [
    "Nr.",
    "Sigle",
    "Archiv/Ort davor",
    "Band",
    "Edition",
    "Stellen",
    "Auflösung laut Band",
    "Fundort",
    "Auflösung (für diesen Band)",
    "Beispiel",
    "Link",
]
WID = {
    "Sigle": 22,
    "Archiv/Ort davor": 18,
    "Varianten": 22,
    "Hauptbände": 30,
    "Kategorie (Vorschlag)": 18,
    "Auflösung (Vorschlag)": 50,
    "Quelle des Vorschlags": 26,
    "Bekanntes Werk": 26,
    "Zitierform (Beispiele)": 18,
    "Auflösung": 40,
    "Art": 14,
    "gilt für Bände": 14,
    "Digitalisat (URL)": 34,
    "Plattform": 14,
    "Zielschema (Band/Seite/Nr. → URL)": 30,
    "Bemerkung": 30,
    "Beispiel 1": 60,
    "Beispiel 2": 60,
    "Beispiel 3": 60,
    "Link 1": 20,
    "Link 2": 20,
    "Link 3": 20,
    "Auflösung laut Band": 60,
    "Fundort": 30,
    "Auflösung (für diesen Band)": 40,
    "Beispiel": 70,
    "Link": 24,
    "Editionen": 18,
    "Band": 18,
}
head = Font(bold=True)
fillc = PatternFill("solid", fgColor="FFF2CC")
wrap = Alignment(wrap_text=False, vertical="top")


def sheet(ws, cols, data):
    ws.append(cols)
    for c, name in enumerate(cols, 1):
        cell = ws.cell(1, c)
        cell.font = head
        if name in FILL or name == "Auflösung (für diesen Band)":
            cell.fill = fillc
        ws.column_dimensions[cell.column_letter].width = WID.get(name, 9)
    for r in data:
        ws.append([r.get(c, "") for c in cols])
    for c, name in enumerate(cols, 1):
        if name.startswith("Link"):
            for i in range(2, ws.max_row + 1):
                cell = ws.cell(i, c)
                if cell.value:
                    cell.hyperlink = cell.value
                    cell.style = "Hyperlink"
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = ws.dimensions


wb = Workbook()
ws = wb.active
ws.title = "Siglen"
keep = [r for r in main if r["Stellen"] >= minimum]
sheet(ws, MAIN, keep)
dv = DataValidation(
    type="list",
    formula1='"Edition,Regesten,Literatur,Zeitschrift,Chronik,Lexikon/Atlas,Archivbestand,Handschrift,intern,kein Siglum,unklar"',
    allow_blank=True,
)
ws.add_data_validation(dv)
col = MAIN.index("Art") + 1
dv.add(f"{ws.cell(2, col).column_letter}2:{ws.cell(2, col).column_letter}{ws.max_row}")
dv2 = DataValidation(type="list", formula1='"1,2,3"', allow_blank=True)
ws.add_data_validation(dv2)
col = MAIN.index("Priorität") + 1
dv2.add(f"{ws.cell(2, col).column_letter}2:{ws.cell(2, col).column_letter}{ws.max_row}")
keys = {r["_key"] for r in keep}
sheet(wb.create_sheet("Nach Band"), VOL, [r for r in byvol if r["_key"] in keys])
with open(sys.argv[4], "w", newline="") as f:  # every siglum, also the rare ones
    w = csv.writer(f, delimiter="\t", lineterminator="\n")
    cols = ["Nr.", "Sigle", "Archiv/Ort davor", "Stellen", "Bände", "Hauptbände", "Kategorie (Vorschlag)", "Link 1"]
    w.writerow(cols)
    for r in main:
        w.writerow([str(r.get(c, "")).replace("\t", " ") for c in cols])
e = wb.create_sheet("Erläuterung", 0)
for line in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "erlaeuterung.txt")).read().splitlines():
    e.append([line])
e.column_dimensions["A"].width = 140
wb.save(out_xlsx)
with open(out_tsv, "w", newline="") as f:
    w = csv.writer(f, delimiter="\t", lineterminator="\n")
    cols = [c for c in MAIN if not c.startswith("Beispiel") and not c.startswith("Link")] + ["Beispiel 1", "Link 1"]
    w.writerow(cols)
    for r in keep:
        w.writerow([str(r.get(c, "")).replace("\t", " ") for c in cols])
print(len(keep), "Zeilen;", out_xlsx)
