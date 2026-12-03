import json
import shutil
from pathlib import Path

import win32com.client as win32

DESKTOP = Path(r"C:\Users\marcenuk\Desktop")
TARGET = next(p for p in DESKTOP.glob("*.xlsx") if p.name.startswith("Индивидуальный рейтинг слушателей") and p.name.endswith("копия.xlsx"))
BACKUP = Path(r"C:\Users\marcenuk\AppData\Local\Temp\opencode\backup_individual-rating-v3.xlsx")
OUT = Path(r"C:\Users\marcenuk\AppData\Local\Temp\opencode\sort_apply.txt")

SHEET = "Для рассылки_М1-4"
FIRST, LAST = 7, 29
COLS = ["F", "G", "H", "I", "J", "L", "M", "N", "O", "P", "Q", "R",
        "T", "U", "V", "W", "X", "Y", "Z", "AB", "AC", "AD", "AE", "AF",
        "AG", "AH", "AJ", "AK", "AL", "AM", "AN", "AO", "AP", "AQ", "AR"]

lines = []
def out(t=""):
    lines.append(str(t))


BACKUP.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(TARGET, BACKUP)

excel = win32.DispatchEx("Excel.Application")
excel.Visible = False
excel.DisplayAlerts = False
try:
    wb = excel.Workbooks.Open(str(TARGET))
    ws = wb.Worksheets(SHEET)

    def row_tops():
        return {r: ws.Rows(r).Top for r in range(FIRST, LAST + 1)}

    tops = row_tops()
    heights = {r: ws.Rows(r).RowHeight for r in range(FIRST, LAST + 1)}

    # 1. Снимок данных по людям
    before = {}
    for r in range(FIRST, LAST + 1):
        name = ws.Range(f"C{r}").Value
        before[name] = {c: ws.Range(f"{c}{r}").Value for c in COLS}

    # 2. Привязка фото к человеку по ближайшей строке
    photo_plan = []
    for i in range(1, ws.Shapes.Count + 1):
        sh = ws.Shapes(i)
        top = float(sh.Top)
        near = min(range(FIRST, LAST + 1), key=lambda r: abs(top - tops[r]))
        offset = top - tops[near]
        photo_plan.append({
            "name": sh.Name,
            "person": ws.Range(f"C{near}").Value,
            "offset": offset,
            "height": float(sh.Height),
        })

    out("PHOTO ASSIGNMENT (photo -> person, offset):")
    for p in photo_plan:
        out(f"  {p['name']} -> {p['person']} (offset {p['offset']:.2f}, h {p['height']:.1f})")

    # 3. Сортировка: место по возрастанию, при равенстве — балл по убыванию
    ws.Range(f"A{FIRST}:AR{LAST}").Sort(
        Key1=ws.Range(f"AR{FIRST}"), Order1=1,
        Key2=ws.Range(f"AQ{FIRST}"), Order2=2,
        Header=2,
    )
    excel.CalculateFullRebuild()

    # 4. Проверка целостности значений
    order = []
    after = {}
    for r in range(FIRST, LAST + 1):
        name = ws.Range(f"C{r}").Value
        order.append(name)
        after[name] = {c: ws.Range(f"{c}{r}").Value for c in COLS}

    broken = []
    for name, b in before.items():
        a = after.get(name)
        if a is None:
            broken.append({"person": name, "issue": "missing"})
            continue
        for c in COLS:
            vb, va = b[c], a[c]
            if isinstance(vb, (int, float)) and isinstance(va, (int, float)):
                if abs(float(vb) - float(va)) > 1e-9:
                    broken.append({"person": name, "col": c, "before": vb, "after": va})
            elif vb != va:
                broken.append({"person": name, "col": c, "before": vb, "after": va})
    out("")
    out("VALUE INTEGRITY broken: " + json.dumps(broken, ensure_ascii=False))

    # 5. Позиционируем фото по их человеку
    new_tops = row_tops()
    row_of = {ws.Range(f"C{r}").Value: r for r in range(FIRST, LAST + 1)}
    for p in photo_plan:
        r = row_of.get(p["person"])
        if r is None:
            out(f"  WARN person not found for {p['name']}: {p['person']}")
            continue
        h = p["height"]
        row_h = heights[r]
        offset = p["offset"]
        if offset < 0 or offset + h > row_h - 0.5:
            offset = max(0.0, (row_h - h) / 2)
        sh = ws.Shapes(p["name"])
        sh.Top = new_tops[r] + offset

    excel.CalculateFullRebuild()

    # 6. Проверка: по одному фото в каждой строке
    new_tops = row_tops()
    per_row = {r: [] for r in range(FIRST, LAST + 1)}
    for i in range(1, ws.Shapes.Count + 1):
        sh = ws.Shapes(i)
        center = float(sh.Top) + float(sh.Height) / 2
        r = min(range(FIRST, LAST + 1), key=lambda rr: abs(center - (new_tops[rr] + heights[rr] / 2)))
        per_row[r].append(sh.Name)
    out("")
    out("PHOTOS PER ROW:")
    for r in range(FIRST, LAST + 1):
        out(f"  R{r} {ws.Range(f'C{r}').Value}: {per_row[r]}")
    out("rows with !=1 photo: " + json.dumps({r: v for r, v in per_row.items() if len(v) != 1}, ensure_ascii=False))

    out("")
    out("FINAL ORDER (row | place | score | name | N):")
    for r in range(FIRST, LAST + 1):
        out(f"  {r} | {ws.Range(f'AR{r}').Value} | {ws.Range(f'AQ{r}').Value} | {ws.Range(f'C{r}').Value} | {ws.Range(f'A{r}').Value}")

    wb.Save()
    wb.Close(False)
finally:
    excel.Quit()

OUT.write_text("\n".join(lines), encoding="utf-8")
print("done")
