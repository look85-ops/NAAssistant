import json
import shutil
from pathlib import Path

import win32com.client as win32

DESKTOP = Path(r"C:\Users\marcenuk\Desktop")
TARGET = next(p for p in DESKTOP.glob("*.xlsx") if p.name.startswith("Индивидуальный рейтинг слушателей") and p.name.endswith("копия.xlsx"))
BACKUP = Path(r"C:\Users\marcenuk\AppData\Local\Temp\opencode\backup_individual-rating-v2.xlsx")
OUT = Path(r"C:\Users\marcenuk\AppData\Local\Temp\opencode\apply_vlookup.txt")

lines = []
def out(t=""):
    lines.append(str(t))


excel = win32.DispatchEx("Excel.Application")
excel.Visible = False
excel.DisplayAlerts = False
try:
    wb = excel.Workbooks.Open(str(TARGET))
    ws = wb.Worksheets("Итоговый рейтинг")
    tech = wb.Worksheets("Тех лист")

    tech_map = {}
    tech_raw = []
    for r in range(5, 27):
        name = tech.Range(f"A{r}").Value
        val = tech.Range(f"B{r}").Value
        tech_raw.append(name)
        if name is not None:
            tech_map[name] = float(val) if val is not None else 0.0

    rating_raw = [(r, ws.Range(f"D{r}").Value) for r in range(6, 29)]

    exact = 0
    not_found = []
    for r, name in rating_raw:
        if name in tech_map:
            exact += 1
        else:
            not_found.append((r, name))
    out(f"EXACT string matches (with line breaks): {exact} of {len(rating_raw)}")
    out("NOT FOUND exactly: " + json.dumps(not_found, ensure_ascii=False))

    before = {}
    for r, _ in rating_raw:
        before[r] = (
            ws.Range(f"AO{r}").Value,
            ws.Range(f"AQ{r}").Value,
            ws.Range(f"AR{r}").Value,
        )

    for r, _ in rating_raw:
        ws.Range(f"AO{r}").Formula = f"=IFERROR(VLOOKUP($D{r},'Тех лист'!$A$5:$B$26,2,FALSE),0)"

    excel.CalculateFullRebuild()

    problems = []
    for r, name in rating_raw:
        ao, aq, ar = (
            ws.Range(f"AO{r}").Value or 0,
            ws.Range(f"AQ{r}").Value,
            ws.Range(f"AR{r}").Value,
        )
        bao, baq, bar = before[r]
        if abs(float(ao) - float(bao or 0)) > 1e-9:
            problems.append(("ao_changed", r, name, bao, ao))
        if abs(float(aq) - float(baq or 0)) > 1e-9:
            problems.append(("aq_changed", r, name, baq, ao))
        if float(ar) != float(bar):
            problems.append(("ar_changed", r, name, bar, ar))
        out(f"  R{r} {name!r}: AO={ao} AQ={aq} AR={ar}")

    out("problems: " + json.dumps(problems, ensure_ascii=False))
    out("formula AO6 = " + ws.Range("AO6").Formula)

    wb.Save()
    wb.Close(False)
finally:
    excel.Quit()

OUT.write_text("\n".join(lines), encoding="utf-8")
print("done")
