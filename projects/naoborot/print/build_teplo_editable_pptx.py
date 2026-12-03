import ast
import re
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "projects/naoborot/source/teplo-vnutri-a5.html"
OUTPUT = ROOT / "projects/naoborot/print/teplo-vnutri-editable.pptx"

W = 148 / 25.4
H = 105 / 25.4
MM = 1 / 25.4

WINE = RGBColor(0x6B, 0x24, 0x30)
IVORY = RGBColor(0xFA, 0xF6, 0xEF)
INK = RGBColor(0x28, 0x22, 0x1C)
GOLD = RGBColor(0xB9, 0x8A, 0x3F)
MUTED = RGBColor(0x76, 0x6C, 0x60)


def extract_array(text, name):
    match = re.search(rf"const\s+{name}\s*=\s*", text)
    start = text.index("[", match.end())
    depth = 0
    quote = None
    escaped = False
    end = start
    while end < len(text):
        ch = text[end]
        if quote:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == quote:
                quote = None
        else:
            if ch in "'\"`":
                quote = ch
            elif ch == "[":
                depth += 1
            elif ch == "]":
                depth -= 1
                if depth == 0:
                    break
        end += 1
    return ast.literal_eval(text[start:end + 1])


def add_text(slide, text, x, y, w, h, size, color, font="Georgia", bold=False,
             align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, margin=0):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(margin)
    tf.margin_top = tf.margin_bottom = Inches(margin)
    tf.vertical_anchor = valign
    p = tf.paragraphs[0]
    p.alignment = align
    p.space_after = Pt(0)
    p.line_spacing = 1.15
    run = p.add_run()
    run.text = text
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return box


def add_background(slide, color):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(W), Inches(H))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    return shape


def add_body(slide, body, x, y, w, h):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for index, block in enumerate(body.split("\n\n")):
        lines = block.split("\n")
        bullet_lines = [line.strip() for line in lines if line.strip().startswith("•")]
        if bullet_lines:
            lead = [line for line in lines if line.strip() and not line.strip().startswith("•")]
            if lead:
                p = tf.paragraphs[0] if index == 0 else tf.add_paragraph()
                p.text = " ".join(lead)
                p.font.name = "Manrope"
                p.font.size = Pt(11.5)
                p.font.color.rgb = INK
                p.line_spacing = 1.25
            for bullet in bullet_lines:
                p = tf.add_paragraph()
                p.text = bullet.lstrip("• ")
                p.level = 0
                p.font.name = "Manrope"
                p.font.size = Pt(11.5)
                p.font.color.rgb = INK
                p.line_spacing = 1.25
                p.space_after = Pt(2)
        else:
            p = tf.paragraphs[0] if index == 0 else tf.add_paragraph()
            p.text = " ".join(line.strip() for line in lines if line.strip())
            p.font.name = "Manrope"
            p.font.size = Pt(11.5)
            p.font.color.rgb = INK
            p.line_spacing = 1.25
            p.space_after = Pt(6)
    return box


def add_front(prs, title):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_background(slide, WINE)
    add_text(slide, title, 15 * MM, H - 0.52 - 0.65, W - 30 * MM, 0.65, 29, IVORY,
             font="Literata", valign=MSO_ANCHOR.BOTTOM)
    return slide


def add_back(prs, title, body, recommendation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_background(slide, IVORY)
    add_text(slide, "✦", 12 * MM, 8 * MM, 0.22, 0.22, 16, WINE, font="Arial")
    add_text(slide, title, 12 * MM, 16 * MM, W - 24 * MM, 0.45, 19, WINE,
             font="Literata", bold=False)
    add_body(slide, body, 12 * MM, 25 * MM, W - 24 * MM, H - 42 * MM)
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(12 * MM), Inches(H - 18 * MM), Inches(W - 24 * MM), Inches(0.01))
    line.fill.solid()
    line.fill.fore_color.rgb = RGBColor(0xDE, 0xD4, 0xC7)
    line.line.fill.background()
    add_text(slide, "В ПАРУ", 12 * MM, H - 16 * MM, W - 24 * MM, 0.18, 7, GOLD,
             font="Arial", bold=True)
    add_text(slide, recommendation, 12 * MM, H - 14 * MM, W - 24 * MM, 0.3, 8.5, MUTED,
             font="Manrope")
    return slide


html = SOURCE.read_text(encoding="utf-8")
cards = extract_array(html, "cards")

prs = Presentation()
prs.slide_width = Inches(W)
prs.slide_height = Inches(H)
blank = prs.slide_layouts[6]
for slide in list(prs.slides):
    rId = slide.slide_id
    prs.part.drop_rel(prs.slides._sldIdLst[0].rId)
    prs.slides._sldIdLst.remove(prs.slides._sldIdLst[0])

for title, body, recommendation in cards:
    add_front(prs, title)
    add_back(prs, title, body, recommendation)

prs.save(OUTPUT)
print(OUTPUT)
print("slides", len(prs.slides), "size_in", round(W, 4), round(H, 4))
