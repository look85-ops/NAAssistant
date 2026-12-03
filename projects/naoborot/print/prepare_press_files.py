"""Собирает постраничные файлы с вылетами из проверенных A4-раскладок."""

import shutil
from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parents[3]
PRINT = ROOT / "projects/naoborot/print"
DESKTOP = Path.home() / "Desktop" / "Наоборот — в печать"
DESKTOP.mkdir(parents=True, exist_ok=True)

MM = 72 / 25.4
BLEED = 3
INSET = 0.2  # прячем серую линию реза внутрь кропа


def build(src: Path, out: Path, card_w: float, card_h: float, swap_back: bool = False):
    doc = fitz.open(src)
    pages = []
    for page in doc:
        cells = []
        for row in (0, 1):
            for col in (0, 1):
                x0 = (col * card_w + INSET) * MM
                y0 = (row * card_h + INSET) * MM
                cells.append(fitz.Rect(x0, y0,
                                       x0 + (card_w - 2 * INSET) * MM,
                                       y0 + (card_h - 2 * INSET) * MM))
        pages.append((page.number, cells))

    result = fitz.open()
    pw, ph = (card_w + 2 * BLEED) * MM, (card_h + 2 * BLEED) * MM
    for page_number, cells in pages:
        for cell in cells:
            pix = doc[page_number].get_pixmap(clip=cell, dpi=18, alpha=False)
            data = pix.samples
            if all(v >= 250 for v in data):
                continue
            new = result.new_page(width=pw, height=ph)
            new.show_pdf_page(new.rect, doc, page_number, clip=cell, keep_proportion=False)
    result.save(out, garbage=4, deflate=True)
    return result.page_count


# «Тепло»: листы A4 landscape, карточка 148x105, 4 на лист.
teplo_sheets = DESKTOP / "старые" / "01.pdf"
teplo_src = next(PRINT.glob("*выровненная.pdf"))

teplo = fitz.open()
for page in fitz.open(teplo_src):
    new = teplo.new_page(width=(148 + 2 * BLEED) * MM, height=(105 + 2 * BLEED) * MM)
    new.show_pdf_page(new.rect, fitz.open(teplo_src), page.number, keep_proportion=False)
teplo.save(DESKTOP / "01 Тепло внутри.pdf", garbage=4, deflate=True)

# «Минск» и «Поводы»: A4-листы по 4 карточки 105x148.
minsk_pages = build(PRINT / "test/a6-minsk-test.pdf", DESKTOP / "02 Минск.pdf", 105, 148)
povody_pages = build(PRINT / "test/a6-povody-test.pdf", DESKTOP / "03 Приятные поводы.pdf", 105, 148)

print("teplo", teplo.page_count, "minsk", minsk_pages, "povody", povody_pages)

for name in ["01 Тепло внутри.pdf", "02 Минск.pdf", "03 Приятные поводы.pdf"]:
    f = DESKTOP / name
    d = fitz.open(f)
    p = d[0]
    pix = p.get_pixmap(dpi=72, alpha=False)
    w, h, c = pix.width, pix.height, pix.n
    s = pix.samples

    def px(x, y):
        i = (y * w + x) * c
        return (s[i], s[i + 1], s[i + 2])

    print(name, round(p.rect.width / 72 * 25.4, 1), "x", round(p.rect.height / 72 * 25.4, 1),
          "corners", px(1, 1), px(w - 2, 1), px(1, h - 2), px(w - 2, h - 2))
