import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Pt


ROOT = Path(__file__).resolve().parents[3]
CARDS = ROOT / "projects" / "naoborot" / "print" / "nochi-cards.json"
COVER = Path(r"C:\Users\marcenuk\Desktop\def27719-15dc-48fe-96d7-e791df523f66.jpeg")
OUTPUT = ROOT / "projects" / "naoborot" / "Ночи_MVP_колода_А6.pptx"

MM = 36000
W, H = 105 * MM, 148 * MM

PAPER = RGBColor(0xF3, 0xF0, 0xE9)
INK = RGBColor(0x1A, 0x1C, 0x1F)
NAVY = RGBColor(0x0E, 0x1A, 0x2B)
NAVY_LINE = RGBColor(0x33, 0x45, 0x5E)
MUTED = RGBColor(0x6B, 0x62, 0x57)
IVORY = RGBColor(0xF3, 0xF0, 0xE9)
DIM = RGBColor(0x8A, 0x96, 0xA6)

SERIF = "Constantia"
DECO = "Century Gothic"


def mm(value):
    return Emu(int(value * MM))


def add_text(slide, text, x, y, w, h, size, color, font=SERIF, bold=False,
             align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE, spacing=None,
             line_spacing=1.25):
    box = slide.shapes.add_textbox(mm(x), mm(y), mm(w), mm(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    frame.vertical_anchor = valign
    paragraph = frame.paragraphs[0]
    paragraph.alignment = align
    paragraph.line_spacing = line_spacing
    run = paragraph.add_run()
    run.text = text
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    if spacing is not None:
        run.font._rPr.set("spc", str(int(spacing * 100)))
    return box


def add_rect(slide, x, y, w, h, color):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, mm(x), mm(y), mm(w), mm(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    shape.shadow.inherit = False
    return shape


def paint(slide, color):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def body_size(text):
    length = len(text)
    if length <= 40:
        return 23
    if length <= 80:
        return 20
    if length <= 120:
        return 17
    if length <= 170:
        return 15
    return 13.5


def cover(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.shapes.add_picture(str(COVER), 0, 0, width=W, height=H)
    add_text(slide, "МОИ НОЧИ", 8, 56, 89, 15, 26, NAVY, font=DECO, bold=True,
             align=PP_ALIGN.CENTER, spacing=5)
    add_rect(slide, 43.5, 73.5, 18, 0.4, NAVY)


def front(prs, number, text):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    paint(slide, PAPER)
    add_text(slide, f"{number:02d}", 18, 14, 16, 8, 10.5, NAVY_LINE, font=DECO,
             spacing=3, valign=MSO_ANCHOR.TOP)
    add_rect(slide, 18, 23.5, 11, 0.32, NAVY_LINE)
    add_text(slide, text, 18, 42, 69, 70, body_size(text), INK, line_spacing=1.3)
    add_text(slide, "МОИ НОЧИ", 18, 128, 69, 6, 7, MUTED, font=DECO, spacing=3,
             align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.BOTTOM)


def back(prs, number):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    paint(slide, NAVY)
    add_text(slide, f"{number:02d}", 18, 14, 16, 8, 10.5, DIM, font=DECO,
             spacing=3, valign=MSO_ANCHOR.TOP)
    add_text(slide, "если это нужнее тебе —\nоставь себе", 16, 52, 73, 22, 14,
             IVORY, align=PP_ALIGN.CENTER, line_spacing=1.45)
    add_rect(slide, 30, 84, 45, 0.3, NAVY_LINE)
    add_text(slide, "ВРЕМЯ", 16, 88, 73, 6, 7.5, DIM, font=DECO, spacing=4,
             align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.TOP)
    add_text(slide, "МОИ НОЧИ · НАОБОРОТ", 16, 128, 73, 6, 7, DIM, font=DECO,
             spacing=3, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.BOTTOM)


def back_cover(prs, count):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    paint(slide, NAVY)
    add_text(slide, "МОИ НОЧИ", 8, 42, 89, 15, 24, IVORY, font=DECO, bold=True,
             align=PP_ALIGN.CENTER, spacing=5)
    add_rect(slide, 43.5, 60, 18, 0.4, NAVY_LINE)
    add_text(slide, f"{count} маленьких нарушений\nдневного порядка", 12, 66, 81, 22,
             11.5, RGBColor(0xC9, 0xD0, 0xD9), align=PP_ALIGN.CENTER, line_spacing=1.5)
    add_text(slide, "Наоборот · Минск", 12, 122, 81, 8, 8, DIM, font=DECO,
             spacing=3, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.TOP)


def main():
    items = json.loads(CARDS.read_text(encoding="utf-8"))
    prs = Presentation()
    prs.slide_width = W
    prs.slide_height = H

    cover(prs)
    for item in items:
        front(prs, item["num"], item["text"])
        back(prs, item["num"])
    back_cover(prs, len(items))

    prs.save(OUTPUT)
    print(f"out={OUTPUT}")
    print(f"cards={len(items)} slides={len(prs.slides)}")


if __name__ == "__main__":
    main()
