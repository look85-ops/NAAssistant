"""Превью дуги: 6 вех ночи из PDF в один коллаж."""
import sys
from pathlib import Path

import fitz
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent
pdf = ROOT / "print" / "Ночи_колода_А6_дуга.pdf"
out = ROOT / "tmp" / "nochi-deck-arc-preview.png"

slides = [1, 13, 23, 30, 40, 50]
doc = fitz.open(pdf)
pixes = [doc[i - 1].get_pixmap(dpi=72) for i in slides]
imgs = [Image.frombytes("RGB", (p.width, p.height), p.samples) for p in pixes]
gap = 16
w = sum(i.width for i in imgs) + gap * (len(imgs) - 1)
h = max(i.height for i in imgs)
combo = Image.new("RGB", (w, h), (16, 16, 18))
x = 0
for im in imgs:
    combo.paste(im, (x, 0))
    x += im.width + gap
out.parent.mkdir(exist_ok=True)
combo.save(out)
print(out)
