"""Типографский пакет «Наоборот»: карточки с вылетами + раскладка SRA3+.

Вход: исходные A5-макеты в projects/naoborot/source.
Выход:
  print/cards-<deck>-fronts.pdf — по одной лицевой стороне на страницу, trim+3 мм
  print/cards-<deck>-backs.pdf  — то же для оборотов
  print/<deck>-sra3.pdf         — 8 карточек на лист 330×487 мм, дуплекс
"""

import json
import re
import subprocess
import sys
from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "projects/naoborot/source"
OUT = ROOT / "projects/naoborot/print/press"
OUT.mkdir(parents=True, exist_ok=True)
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

MM = 72 / 25.4
BLEED = 3
GUTTER = 6
SHEET_W, SHEET_H = 487 * MM, 330 * MM

DECKS = {
    "teplo": {"file": "teplo-vnutri-a5.html", "sw": 216, "sh": 154, "raise": ".front{padding-bottom:25mm}.text{font-size:10.9pt;line-height:1.32}.text p{margin-bottom:1.2mm}"},
    "minsk": {"file": "minsk.html", "sw": 154, "sh": 216, "raise": ".front:not(.cover) h2{margin-bottom:16mm}"},
    "povody": {"file": "povody.html", "sw": 154, "sh": 216, "raise": ".front:not(.cover) h2{margin-bottom:16mm}"},
}

OVER = """
@page{{size:{bw}mm {bh}mm;margin:0}}
html,body{{background:#fff}}
.instructions{{display:none}}
.sheet{{position:relative;width:{bw}mm;height:{bh}mm;margin:0;padding:0;display:block;overflow:hidden}}
.card,.postcard,.recommendations{{position:absolute;left:{ox}mm;top:{oy}mm;margin:0;transform-origin:top left;transform:scale({s:.6f})}}
"""

AUTOFIT = """
<script>
document.querySelectorAll('.postcard.back .copy, .card.back').forEach(function (box) {
  var text = box.querySelector('.text');
  if (!text) return;
  var size = parseFloat(getComputedStyle(text).fontSize);
  var guard = 0;
  while (text.scrollHeight > text.clientHeight + 1 && size > 6 && guard++ < 80) {
    size -= 0.05;
    text.style.fontSize = size + 'px';
  }
});
</script>
"""


def build_single_cards(deck: str, cfg: dict):
    trim_w, trim_h = (148, 105) if deck == "teplo" else (105, 148)
    bw, bh = trim_w + BLEED * 2, trim_h + BLEED * 2
    scale = max(bw / cfg["sw"], bh / cfg["sh"])
    ox = (bw - cfg["sw"] * scale) / 2
    oy = (bh - cfg["sh"] * scale) / 2
    html = (SOURCE / cfg["file"]).read_text(encoding="utf-8")
    if deck == "teplo":
        fonts_a5 = (OUT.parent / "fonts-a5.css").read_text(encoding="utf-8")
        html = re.sub(r"@import url\('https://fonts\.googleapis\.com[^']*'\);", "", html)
        html = html.replace("</style>", fonts_a5 + "\n</style>", 1)
    for name in ("qr-playlist.png", "moscow-skolkovo-qr.svg", "moscow-exlibris-qr.svg", "moscow-hlebozavod-qr.svg"):
        html = html.replace(f'src="{name}"', f'src="../../assets/{name}"')
    html = html.replace("</style>", OVER.format(bw=bw, bh=bh, s=scale, ox=ox, oy=oy) + cfg["raise"] + "</style>", 1)
    html = html.replace("</body>", AUTOFIT + "</body>")
    tmp = OUT / f"_cards-{deck}.html"
    tmp.write_text(html, encoding="utf-8")

    dst = OUT / f"cards-{deck}.pdf"
    subprocess.run([
        EDGE, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
        f"--print-to-pdf={dst}", Path(tmp).resolve().as_uri(),
    ], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    tmp.unlink(missing_ok=True)
    return fitz.open(dst), bw, bh


def split_faces(doc: fitz.Document):
    fronts, backs = fitz.open(), fitz.open()
    for i, page in enumerate(doc):
        target = fronts if i % 2 == 0 else backs
        target.insert_pdf(doc, from_page=i, to_page=i)
    return fronts, backs


def marks(page, rects, trim_w, trim_h, bleed):
    """Короткие метки реза по краям листа: по ним режут лист на карточки."""
    shape = page.new_shape()
    xs, ys = set(), set()
    for r in rects:
        xs.update([r.x0 + bleed, r.x1 - bleed])
        ys.update([r.y0 + bleed, r.y1 - bleed])
    for x in xs:
        shape.draw_line(fitz.Point(x, 0), fitz.Point(x, 4 * MM))
        shape.draw_line(fitz.Point(x, page.rect.height - 4 * MM), fitz.Point(x, page.rect.height))
    for y in ys:
        shape.draw_line(fitz.Point(0, y), fitz.Point(4 * MM, y))
        shape.draw_line(fitz.Point(page.rect.width - 4 * MM, y), fitz.Point(page.rect.width, y))
    shape.finish(color=(0, 0, 0), width=0.25)
    shape.commit()


def impose(fronts: fitz.Document, backs: fitz.Document, deck: str, trim_w, trim_h):
    bw, bh = (trim_w + 2 * BLEED) * MM, (trim_h + 2 * BLEED) * MM
    cols, rows = 4, 2
    block_w = cols * bw + (cols - 1) * GUTTER * MM
    block_h = rows * bh + (rows - 1) * GUTTER * MM
    mx, my = (SHEET_W - block_w) / 2, (SHEET_H - block_h) / 2

    out = fitz.open()
    total = fronts.page_count
    for start in range(0, total, cols * rows):
        cells = list(range(start, min(start + cols * rows, total)))
        for side, src in (("front", fronts), ("back", backs)):
            page = out.new_page(width=SHEET_W, height=SHEET_H)
            rects = []
            for slot, index in enumerate(cells):
                row, col = divmod(slot, cols)
                if side == "back":
                    col = cols - 1 - col  # зеркально: дуплекс по длинному краю
                x0 = mx + col * (bw + GUTTER * MM)
                y0 = my + row * (bh + GUTTER * MM)
                rect = fitz.Rect(x0, y0, x0 + bw, y0 + bh)
                if index < src.page_count:
                    sp = src[index].rect
                    page.show_pdf_page(rect, src, index, keep_proportion=False, clip=sp)
                    rects.append(rect)
            marks(page, rects, trim_w, trim_h, BLEED)
    dst = OUT / f"{deck}-sra3.pdf"
    out.save(dst, garbage=4, deflate=True)
    return len(out) // 2, total


report = {}
ONLY = set(sys.argv[1:])
for deck, cfg in DECKS.items():
    if ONLY and deck not in ONLY:
        continue
    doc, bw, bh = build_single_cards(deck, cfg)
    trim_w, trim_h = (148, 105) if deck == "teplo" else (105, 148)
    fronts, backs = split_faces(doc)
    fronts.save(OUT / f"cards-{deck}-fronts.pdf")
    backs.save(OUT / f"cards-{deck}-backs.pdf")
    sheets, cards = impose(fronts, backs, deck, trim_w, trim_h)
    report[deck] = {"cards": cards, "sheets": sheets, "page_mm": [round(bw, 1), round(bh, 1)]}

print(json.dumps(report, ensure_ascii=False, indent=2))
