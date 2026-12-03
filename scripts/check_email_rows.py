from pathlib import Path
import openpyxl

source = next(p for p in Path(r"C:\Users\marcenuk\Desktop\Академия пути\АОС_М4").glob("*.xlsx") if "итог" in p.name.lower())
wb = openpyxl.load_workbook(source, data_only=True)
print('source', source, 'sheets', wb.sheetnames)
for name in wb.sheetnames:
    if name.startswith("Для рассылки"):
        ws = wb[name]
        print(name, [(r, ws.cell(r, 3).value, ws.cell(r, 44).value) for r in range(6, 31)])
