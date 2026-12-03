"""Кладёт на рабочий стол папку с файлами для копирки."""

import shutil
import subprocess
import sys
from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parents[3]
PRINT = ROOT / "projects/naoborot/print"
DESKTOP = Path.home() / "Desktop"
OUT = DESKTOP / "Наоборот — в печать"
OUT.mkdir(parents=True, exist_ok=True)

MM = 72 / 25.4
A4_W, A4_H = 297 * MM, 210 * MM
CARD_W, CARD_H = 148 * MM, 105 * MM

aligned_pptx = next(PRINT.glob("*выровненная.pptx"))
aligned_pdf = PRINT / "teplo-vnutri-editable - копия - выровненная.pdf"

subprocess.run([
    sys.executable,
    str(PRINT / "export_pptx_to_pdf.py"),
    str(aligned_pptx),
    str(aligned_pdf),
], check=True)

cards = fitz.open(aligned_pdf)
fronts, backs = fitz.open(), fitz.open()
for i in range(cards.page_count):
    (fronts if i % 2 == 0 else backs).insert_pdf(cards, from_page=i, to_page=i)

sheet = fitz.open()
targets = [
    fitz.Rect(0, 0, CARD_W, CARD_H),
    fitz.Rect(CARD_W, 0, 2 * CARD_W, CARD_H),
    fitz.Rect(0, CARD_H, CARD_W, 2 * CARD_H),
    fitz.Rect(CARD_W, CARD_H, 2 * CARD_W, 2 * CARD_H),
]
for start in range(0, fronts.page_count, 4):
    for doc in (fronts, backs):
        page = sheet.new_page(width=A4_W, height=A4_H)
        order = [0, 1, 2, 3] if doc is fronts else [1, 0, 3, 2]
        for slot, target in enumerate(targets):
            index = start + order[slot]
            if index < doc.page_count:
                page.show_pdf_page(target, doc, index, keep_proportion=False)
        shape = page.new_shape()
        shape.draw_line(fitz.Point(CARD_W, 0), fitz.Point(CARD_W, A4_H))
        shape.draw_line(fitz.Point(0, CARD_H), fitz.Point(A4_W, CARD_H))
        shape.finish(color=(0.35, 0.35, 0.35), width=0.35)
        shape.commit()

sheet.save(OUT / "01 Тепло внутри.pdf", garbage=4, deflate=True)
shutil.copyfile(PRINT / "test/a6-minsk-test.pdf", OUT / "02 Минск.pdf")
shutil.copyfile(PRINT / "test/a6-povody-test.pdf", OUT / "03 Приятные поводы.pdf")
shutil.copyfile(PRINT / "TEST-PRINT-BRIEF.docx", OUT / "Инструкция для копирки.docx")

print(OUT)
for f in sorted(OUT.iterdir()):
    print(f.name, round(f.stat().st_size / 1024), "KB")
print("teplo sheets:", sheet.page_count)
