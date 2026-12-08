"""Дамп слайдов 5 и 6: позиции, шрифты, цвета, градиенты."""
import sys
from pathlib import Path

from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.util import Emu

sys.stdout.reconfigure(encoding="utf-8")

src = Path(__file__).resolve().parent.parent / "print" / "Ночи_колода_А6_дуга.pptx"
prs = Presentation(src)


def describe_run(r):
    rPr = r._r.find(qn("a:rPr"))
    info = {}
    if rPr is not None:
        info["spc"] = rPr.get("spc")
        fill = rPr.find(qn("a:solidFill"))
        if fill is not None:
            clr = fill.find(qn("a:srgbClr"))
            if clr is not None:
                al = clr.find(qn("a:alpha"))
                info["color"] = clr.get("val") + (f"@{al.get('val')}" if al is not None else "")
        grad = rPr.find(qn("a:gradFill"))
        if grad is not None:
            stops = [gs.find(qn("a:srgbClr")).get("val") for gs in grad.findall(qn("a:gsLst") + "/" + qn("a:gs"))]
            info["grad"] = stops
    f = r.font
    info["font"] = f"{f.name} {f.size.pt if f.size else '?'}pt bold={f.bold}"
    return info


for idx in (4, 5):  # слайды 5 и 6 (0-based)
    slide = prs.slides[idx]
    print(f"\n=== слайд {idx + 1} ===")
    for sh in slide.shapes:
        print(f"- [{sh.shape_type}] pos=({Emu(sh.left).mm:.1f},{Emu(sh.top).mm:.1f}) "
              f"size=({Emu(sh.width).mm:.1f}x{Emu(sh.height).mm:.1f})")
        spPr = getattr(sh._element, "spPr", None)
        if spPr is not None:
            fill = spPr.find(qn("a:gradFill"))
            if fill is not None:
                stops = [(gs.get("pos"), gs.find(qn("a:srgbClr")).get("val"))
                         for gs in fill.findall(qn("a:gsLst") + "/" + qn("a:gs"))]
                print(f"  shape grad: {stops}")
            solid = spPr.find(qn("a:solidFill"))
            if solid is not None:
                clr = solid.find(qn("a:srgbClr"))
                if clr is not None:
                    al = clr.find(qn("a:alpha"))
                    print(f"  shape solid: {clr.get('val')}" + (f"@{al.get('val')}" if al is not None else ""))
        if sh.has_text_frame:
            for p in sh.text_frame.paragraphs:
                for r in p.runs:
                    print(f"  run {r.text[:40]!r}: {describe_run(r)}")
