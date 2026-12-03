from pathlib import Path

import openpyxl
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt


SOURCE = Path(r"C:\Users\marcenuk\Desktop\Академия пути\АОС_М4\Индивидуальный рейтинг слушателей Академия пути_итог.xlsx")
OUTPUT = SOURCE.parent / "Таблица_писем_индивидуальный_рейтинг.docx"


def first_name(full_name):
    return " ".join(str(full_name).replace("\n", " ").split()).split()[1]


def greeting_text(name, place, score):
    person = first_name(name)
    if place <= 3:
        opening = "Поздравляем с высоким результатом и достойным местом в рейтинге!"
    else:
        opening = "Благодарим за участие в программе и вклад в общий результат."
    return (
        f"{person}, добрый день!\n\n"
        "Во вложении направляем результаты индивидуального рейтинга по итогам программы "
        "повышения квалификации «Академия пути».\n\n"
        f"{opening} Ваш итоговый результат — {score:.1f} балла, место в рейтинге — {place}.\n\n"
        "Желаем дальнейших профессиональных успехов и новых возможностей для развития!"
    )


wb = openpyxl.load_workbook(SOURCE, data_only=True)
sheet_name = next(name for name in wb.sheetnames if name.startswith("Для рассылки"))
ws = wb[sheet_name]
participants = []
for row in range(6, 29):
    name = ws.cell(row, 3).value
    if not name:
        continue
    participants.append(
        {
            "name": name,
            "place": int(ws.cell(row, 44).value),
            "score": float(ws.cell(row, 43).value),
        }
    )

document = Document()
section = document.sections[0]
section.orientation = WD_ORIENT.LANDSCAPE
section.page_width, section.page_height = section.page_height, section.page_width
section.top_margin = Cm(1.2)
section.bottom_margin = Cm(1.2)
section.left_margin = Cm(1.2)
section.right_margin = Cm(1.2)

title = document.add_paragraph()
run = title.add_run("Письма для индивидуальной рассылки")
run.bold = True
run.font.size = Pt(14)

subtitle = document.add_paragraph(f"Лист: {sheet_name}. Электронную почту заполнить вручную.")
subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
subtitle.runs[0].font.size = Pt(9)

table = document.add_table(rows=1, cols=5)
table.style = "Table Grid"
table.autofit = False
headers = ["ФИО", "Электронная почта", "Место", "Итоговый балл", "Текст письма"]
widths = [Cm(4.2), Cm(4.0), Cm(1.5), Cm(2.0), Cm(15.0)]
for cell, header, width in zip(table.rows[0].cells, headers, widths):
    cell.text = header
    cell.width = width
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    for paragraph in cell.paragraphs:
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in paragraph.runs:
            run.bold = True
            run.font.size = Pt(9)

for participant in participants:
    cells = table.add_row().cells
    values = [
        participant["name"],
        "",
        str(participant["place"]),
        f"{participant['score']:.1f}",
        greeting_text(participant["name"], participant["place"], participant["score"]),
    ]
    for cell, value, width in zip(cells, values, widths):
        cell.text = value
        cell.width = width
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
        for paragraph in cell.paragraphs:
            paragraph.paragraph_format.space_after = Pt(0)
            for run in paragraph.runs:
                run.font.size = Pt(8)
        if cell is cells[1]:
            cell.text = "\n\n"

document.save(OUTPUT)
print(f"created {OUTPUT} participants={len(participants)}")
