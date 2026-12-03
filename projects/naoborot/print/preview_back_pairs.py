"""Коллаж пар лицо-оборот из PDF."""
import sys
from pathlib import Path

import fitz
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent
doc = fitz.open(ROOT / "print" / "nochi-back-test.pdf")
imgs = []
for i in range(len(doc)):
    px = doc[i].get_pixmap(dpi=72)
    imgs.append(Image.frombytes("RGB", (px.width, px.height), px.samples))
gap = 16
w = sum(i.width for i in imgs) + gap * (len(imgs) - 1)
h = max(i.height for i in imgs)
combo = Image.new("RGB", (w, h), (16, 16, 18))
x = 0
for im in imgs:
    combo.paste(im, (x, 0))
    x += im.width + gap
out = ROOT / "tmp" / "nochi-back-test-preview.png"
combo.save(out)
print(out)
