"""Выгружает тексты всех слайдов исходной колоды."""
import sys
from pathlib import Path

from pptx import Presentation
from pptx.util import Emu

sys.stdout.reconfigure(encoding="utf-8")

src = Path(__file__).resolve().parent.parent / "Ночи_MVP_колода_А6_с_доменом.pptx"
prs = Presentation(src)
print(f"слайдов: {len(prs.slides)}, {prs.slide_width}x{prs.slide_height} EMU "
      f"({Emu(prs.slide_width).mm:.0f}x{Emu(prs.slide_height).mm:.0f} мм)")
for i, slide in enumerate(prs.slides, 1):
    if i > 6:
        break
    print(f"\n=== слайд {i} ===")
    for sh in slide.shapes:
        kind = sh.shape_type
        txt = sh.text_frame.text.strip() if sh.has_text_frame else ""
        print(f"- [{kind}] pos=({Emu(sh.left).mm:.1f},{Emu(sh.top).mm:.1f}) "
              f"size=({Emu(sh.width).mm:.1f}x{Emu(sh.height).mm:.1f}) {txt!r}")
