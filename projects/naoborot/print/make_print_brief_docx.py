from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.shared import Mm, Pt


ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "projects/naoborot/print/TEST-PRINT-BRIEF.docx"

doc = Document()
section = doc.sections[0]
section.top_margin = Mm(18)
section.bottom_margin = Mm(18)
section.left_margin = Mm(20)
section.right_margin = Mm(20)

styles = doc.styles
styles["Normal"].font.name = "Arial"
styles["Normal"].font.size = Pt(10.5)

doc.add_heading("Тестовая печать «Наоборот»", level=0)
doc.add_paragraph(
    "Цель: получить от копирки готовые вырезанные образцы и проверить "
    "совмещение лица/оборота, фактический размер, читаемость и цвет."
)

doc.add_heading("Что отправить", level=1)
for text in [
    "test/a6-povody-test.pdf — 14 страниц A4: полный набор, 26 карточек + обложка и инструкция.",
    "test/a6-minsk-test.pdf — 14 страниц A4: полный набор, 25 карточек + обложка и инструкция.",
    "test/a6-teplo-test.pdf — 6 страниц A4 landscape: полный набор из 12 карточек.",
]:
    doc.add_paragraph(text, style="List Bullet")
doc.add_paragraph(
    "Файлы уже раскладывают карточки под резку. Не менять порядок страниц "
    "и не переставлять карточки вручную. На последнем листе маршрутов могут "
    "остаться пустые ячейки — это нормально."
)

doc.add_heading("Задание копирке", level=1)
for text in [
    "Напечатать каждый файл двусторонним способом, 100%, без «подогнать под страницу». Разворот страницы не масштабировать.",
    "Бумага: матовая 250–300 г/м². Если есть выбор, сначала напечатать один тестовый лист каждого набора.",
    "Для a6-povody-test.pdf и a6-minsk-test.pdf: дуплекс с переворотом по длинному краю.",
    "Для a6-teplo-test.pdf (A4 landscape): дуплекс с переворотом по короткому краю.",
    "Не добавлять поля, рамки, масштабирование или автоматическую центровку.",
    "Серые линии в центре листа — линии реза. После печати вырезать по ним и отдать готовые карточки, не только листы.",
]:
    doc.add_paragraph(text, style="List Bullet")

doc.add_heading("Что проверить после резки", level=1)
for i, text in enumerate([
    "Размер карточки: 105×148 мм. Допуск типографии уточнить до печати.",
    "Оборот каждой карточки не перевёрнут и совпадает с лицом.",
    "Ни один текст, QR-код или цветной фон не подрезан.",
    "Нет белых полос по краям после резки.",
    "Мелкий текст читается при обычном освещении.",
    "Цвета не слишком потемнели и не ушли в грязный оттенок.",
], 1):
    doc.add_paragraph(f"{i}. {text}")

doc.add_heading("Важно", level=1)
doc.add_paragraph(
    "Сначала нужен один тестовый лист каждого набора. Полный тираж не заказывать, "
    "пока не проверены реальные вырезанные карточки."
)

doc.save(OUT)
print(OUT)
