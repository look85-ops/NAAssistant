"""Собирает дугу «Мои ночи» в PPTX: градиентное время + свечение, зерно, A6."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Mm, Pt

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent
PRINT = ROOT / "print"

CARDS = [
    ("ночь № 01", "22:41", "Запиши на диктофон 30 секунд ночной тишины твоей квартиры. Никогда не слушай эту запись.",
     [("E8A33D", 0), ("E05A4B", 60000), ("D5689C", 100000)], "E07850"),
    ("ночь № 05", "00:00", "Оденься так, будто выходишь в свет. Никуда не ходи.",
     [("E05A4B", 0), ("D5689C", 45000), ("8F6BD8", 100000)], "B45AB4"),
    ("ночь № 02", "02:14", "Подойди к зеркалу и посмотри себе в глаза, так долго как сможешь.",
     [("7A5CFF", 0), ("35D0C0", 45000), ("F0509E", 100000)], "6E50FF"),
    ("ночь № 07", "03:33", "Завари чай. Не пей. Нарисуй им натюрморт на кухонном столе. Теперь здесь выставка.",
     [("5B48D8", 0), ("2F7FD0", 50000), ("35D0C0", 100000)], "3C6EDC"),
    ("ночь № 10", "04:50", "Возьми монету, загадай несбыточное и брось в окно.",
     [("35D0C0", 0), ("4A7FD8", 50000), ("9A6BD8", 100000)], "3C96C8"),
    ("ночь № 11", "06:12", "Прочитай вслух стихотворение, которое помнишь наизусть.",
     [("9A6BD8", 0), ("F0509E", 50000), ("E8A33D", 100000)], "C8648C"),
]

INK = "F3F0E9"
BG = "0A0B0E"


def make_grain(path: Path) -> None:
    img = Image.effect_noise((1240, 1748), 22).convert("L")
    rgba = img.convert("RGBA")
    px = rgba.load()
    for y in range(1748):
        for x in range(1240):
            r, g, b, _ = px[x, y]
            px[x, y] = (r, g, b, 26)
    draw = ImageDraw.Draw(rgba)
    for x0, y0, x1, y1, a in ((75, 210, 105, 1120, 55), (760, 105, 790, 880, 40), (215, 2130, 1380, 2040, 30)):
        draw.line((x0, y0, x1, y1), fill=(170, 172, 180, a), width=2)
    rgba.save(path)


def _set_alpha(clr_elm, pct: int):
    a = clr_elm.makeelement(qn("a:alpha"), {"val": str(pct * 1000)})
    clr_elm.append(a)


def run_grad(run, stops, glow_hex, glow_alpha=32):
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:solidFill", "a:gradFill", "a:effectLst"):
        for el in rPr.findall(qn(tag)):
            rPr.remove(el)
    grad = rPr.makeelement(qn("a:gradFill"), {})
    lst = grad.makeelement(qn("a:gsLst"), {})
    for hexv, pos in stops:
        gs = lst.makeelement(qn("a:gs"), {"pos": str(pos)})
        clr = gs.makeelement(qn("a:srgbClr"), {"val": hexv})
        gs.append(clr)
        lst.append(gs)
    lin = grad.makeelement(qn("a:lin"), {"ang": "1050000", "scaled": "1"})
    grad.append(lst)
    grad.append(lin)
    rPr.insert(0, grad)
    eff = rPr.makeelement(qn("a:effectLst"), {})
    glow = eff.makeelement(qn("a:glow"), {"rad": "95250"})
    gclr = glow.makeelement(qn("a:srgbClr"), {"val": glow_hex})
    _set_alpha(gclr, glow_alpha)
    glow.append(gclr)
    eff.append(glow)
    rPr.append(eff)


def run_style(run, size, bold, spc, hexv, alpha_pct=100):
    f = run.font
    f.size = Pt(size)
    f.bold = bold
    f.name = "Century Gothic"
    f.color.rgb = RGBColor.from_string(hexv)
    rPr = run._r.get_or_add_rPr()
    rPr.set("spc", str(int(spc * 100)))
    if alpha_pct < 100:
        fill = rPr.find(qn("a:solidFill"))
        clr = fill.find(qn("a:srgbClr"))
        _set_alpha(clr, alpha_pct)
    for tag in ("a:cs",):
        el = rPr.makeelement(qn(tag), {"typeface": "Century Gothic"})
        rPr.append(el)


def add_box(slide, x, y, w, h):
    tb = slide.shapes.add_textbox(Mm(x), Mm(y), Mm(w), Mm(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    return tf


def build(pptx_path: Path, grain_path: Path) -> None:
    prs = Presentation()
    prs.slide_width = Mm(105)
    prs.slide_height = Mm(148)
    blank = prs.slide_layouts[6]

    for num, time, text, stops, glow in CARDS:
        slide = prs.slides.add_slide(blank)
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
        bg.fill.solid()
        bg.fill.fore_color.rgb = RGBColor.from_string(BG)
        bg.line.fill.background()
        bg.shadow.inherit = False

        slide.shapes.add_picture(str(grain_path), 0, 0, prs.slide_width, prs.slide_height)

        tf = add_box(slide, 11, 11, 83, 8)
        p = tf.paragraphs[0]
        r = p.add_run(); r.text = num
        run_style(r, 9, False, 2.4, INK, 50)

        tf = add_box(slide, 11, 24, 83, 20)
        p = tf.paragraphs[0]
        r = p.add_run(); r.text = time
        r.font.size = Pt(40)
        r.font.bold = True
        r.font.name = "Unbounded"
        run_grad(r, stops, glow)

        tf = add_box(slide, 11, 96, 83, 34)
        p = tf.paragraphs[0]
        p.line_spacing = 1.5
        r = p.add_run(); r.text = text
        run_style(r, 9.5, False, 0.5, INK, 72)

        line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Mm(11), Mm(133), Mm(83), Emu(9525))
        line.fill.solid()
        line.fill.fore_color.rgb = RGBColor.from_string(INK)
        spPr = line._element.spPr
        _set_alpha(spPr.find(qn("a:solidFill")).find(qn("a:srgbClr")), 18)
        line.line.fill.background()
        line.shadow.inherit = False

        tf = add_box(slide, 11, 136, 83, 7)
        p = tf.paragraphs[0]
        r = p.add_run(); r.text = "ПОСТАВЬ ВРЕМЯ:  __ : __"
        run_style(r, 7.5, False, 1.8, INK, 55)

    prs.save(pptx_path)
    print(pptx_path)


if __name__ == "__main__":
    grain = PRINT / "nochi-grain-overlay.png"
    make_grain(grain)
    build(PRINT / "nochi-arc-test.pptx", grain)
