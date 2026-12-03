"""Превью полной колоды: ключевые слайды в один коллаж."""
import sys
from pathlib import Path

import fitz
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent
doc = fitz.open(ROOT / "print" / "Ночи_колода_А6_дуга.pdf")
pages = [1, 2, 3, 4, 5, 6, 41, 42, 103, 104]
imgs = []
for i in pages:
    px = doc[i - 1].get_pixmap(dpi=60)
    imgs.append(Image.frombytes("RGB", (px.width, px.height), px.samples))
gap = 12
per_row = 5
w = per_row * imgs[0].width + gap * (per_row - 1)
rows = (len(imgs) + per_row - 1) // per_row
h = rows * imgs[0].height + gap * (rows - 1)
combo = Image.new("RGB", (w, h), (16, 16, 18))
for k, im in enumerate(imgs):
    r, c = divmod(k, per_row)
    combo.paste(im, (c * (im.width + gap), r * (im.height + gap)))
out = ROOT / "tmp" / "nochi-deck-full-preview.png"
combo.save(out)
print(out)
