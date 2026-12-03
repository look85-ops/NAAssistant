from pathlib import Path
import time

import win32com.client as win32


TARGET = Path(r"C:\Users\marcenuk\Desktop\Академия пути\АОС_М4\Индивидуальный рейтинг слушателей Академия пути_итог.xlsx")
OUTPUT = TARGET.parent / "нарезки"
SHEET = "Для рассылки М1-4"


def initials_name(name):
    parts = " ".join(str(name).replace("\n", " ").split()).split()
    return f"{parts[0]} {parts[1][0]}.{parts[2][0]}.jpg"


def copy_range(source, destination):
    source.Copy(destination)
    destination.Value = source.Value


OUTPUT.mkdir(parents=True, exist_ok=True)
for old_jpg in OUTPUT.glob("*.jpg"):
    old_jpg.unlink()

excel = win32.DispatchEx("Excel.Application")
excel.Visible = False
excel.DisplayAlerts = False
try:
    workbook = excel.Workbooks.Open(str(TARGET))
    source = workbook.Worksheets(1)

    try:
        workbook.Worksheets("__cut_export").Delete()
    except Exception:
        pass
    cut = workbook.Worksheets.Add(After=workbook.Worksheets(workbook.Worksheets.Count))
    cut.Name = "__cut_export"
    cut.Activate()
    cut.Application.ActiveWindow.DisplayGridlines = False

    for row in range(3, 7):
        cut.Rows(row).RowHeight = source.Rows(row).RowHeight
    for col, source_col in zip(range(1, 10), (4, 5, 36, 37, 38, 39, 40, 43, 44)):
        cut.Columns(col).ColumnWidth = source.Columns(source_col).ColumnWidth

    # Header: reproduce the merged structure from the source table.
    cut.Range("A3:A5").Merge()
    cut.Range("B3:B5").Merge()
    cut.Range("C3:I3").Merge()
    cut.Range("C4:C5").Merge()
    cut.Range("D4:E4").Merge()
    cut.Range("F4:G4").Merge()
    cut.Range("H4:H5").Merge()
    cut.Range("I4:I5").Merge()
    copy_range(source.Range("D3:D5"), cut.Range("A3:A5"))
    copy_range(source.Range("E3:E5"), cut.Range("B3:B5"))
    copy_range(source.Range("AJ3:AR3"), cut.Range("C3:I3"))
    copy_range(source.Range("AJ4:AJ5"), cut.Range("C4:C5"))
    copy_range(source.Range("AK4:AL4"), cut.Range("D4:E4"))
    copy_range(source.Range("AM4:AN4"), cut.Range("F4:G4"))
    copy_range(source.Range("AQ4:AQ5"), cut.Range("H4:H5"))
    copy_range(source.Range("AR4:AR5"), cut.Range("I4:I5"))

    for row in range(6, 29):
        cut.Range("A6:I6").ClearContents()

        copy_range(source.Range(f"D{row}"), cut.Range("A6"))
        copy_range(source.Range(f"E{row}"), cut.Range("B6"))
        copy_range(source.Range(f"AJ{row}:AN{row}"), cut.Range("C6:G6"))
        copy_range(source.Range(f"AQ{row}:AR{row}"), cut.Range("H6:I6"))
        cut.Rows(6).RowHeight = source.Rows(row).RowHeight

        name = source.Range(f"D{row}").Value
        output_path = OUTPUT / initials_name(name)
        if output_path.exists():
            output_path.unlink()

        area = cut.Range("A3:I6")
        cut.Activate()
        area.Select()
        area.CopyPicture(1, 2)
        time.sleep(0.5)
        chart = cut.ChartObjects().Add(0, 0, area.Width, area.Height)
        chart.Activate()
        chart.Chart.Paste()
        time.sleep(0.5)
        chart.Chart.Refresh()
        chart.Chart.Export(str(output_path), "JPG")
        chart.Delete()

    workbook.Worksheets("__cut_export").Delete()
    workbook.Close(False)
finally:
    excel.Quit()

print(f"exported {len(list(OUTPUT.glob('*.jpg')))} files to {OUTPUT}")
