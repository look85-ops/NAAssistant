"""Прототип оборота: слоновая кость + линия-эхо своим цветом ночи + домен."""
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Mm, Pt

sys.stdout.reconfigure(encoding="utf-8")

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_nochi_deck_arc import arc_colors, parse_time, run_grad, BG_TOP, BG_BOTTOM, INK

PAPER = "F3F0E9"
DARK = "0E1A2B"
DOMAIN = "naoborot.studio"

PAIRS = [
    (1, "00:41", "Запиши на диктофон 30 секунд ночной тишины твоей квартиры. Никогда не слушай эту запись."),
    (19, "02:14", "Подойди к зеркалу и посмотри себе в глаза, так долго как сможешь."),
    (50, "04:48", "Набери воды в раковину и пусти бумажный кораблик. Наблюдай, пока он не размокнет."),
]


def _set_alpha(clr_elm, pct: int):
    clr_elm.append(clr_elm.makeelement(qn("a:alpha"), {"val": str(pct * 1000)}))


def add_bg(slide, prs, hexv):
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid()
    bg.fill.fore_color.rgb = RGBColor.from_string(hexv)
    bg.line.fill.background()
    bg.shadow.inherit = False


def add_grad_rect(slide, x, y, w, h, stops, alpha_pct=100, ang="0"):
    rect = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Mm(x), Mm(y), Mm(w), Mm(h))
    spPr = rect._element.spPr
    for tag in ("a:solidFill", "a:gradFill"):
        for el in spPr.findall(qn(tag)):
            spPr.remove(el)
    grad = spPr.makeelement(qn("a:gradFill"), {})
    lst = grad.makeelement(qn("a:gsLst"), {})
    for hexv, pos in stops:
        gs = lst.makeelement(qn("a:gs"), {"pos": str(pos)})
        clr = gs.makeelement(qn("a:srgbClr"), {"val": hexv})
        if alpha_pct < 100:
            _set_alpha(clr, alpha_pct)
        gs.append(clr)
        lst.append(gs)
    grad.append(lst)
    grad.append(grad.makeelement(qn("a:lin"), {"ang": ang, "scaled": "1"}))
    ln = spPr.find(qn("a:ln"))
    spPr.insert(list(spPr).index(ln), grad) if ln is not None else spPr.append(grad)
    rect.line.fill.background()
    rect.shadow.inherit = False
    return rect


def add_text(slide, x, y, w, h, text, size, spc, hexv, alpha=100, center=False):
    tb = slide.shapes.add_textbox(Mm(x), Mm(y), Mm(w), Mm(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    if center:
        p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = text
    f = r.font
    f.size = Pt(size)
    f.name = "Century Gothic"
    f.color.rgb = RGBColor.from_string(hexv)
    rPr = r._r.get_or_add_rPr()
    rPr.set("spc", str(int(spc * 100)))
    if alpha < 100:
        _set_alpha(rPr.find(qn("a:solidFill")).find(qn("a:srgbClr")), alpha)
    rPr.append(rPr.makeelement(qn("a:cs"), {"typeface": "Century Gothic"}))
    return tb


def build_front(slide, prs, num, time, text, stops):
    add_grad_rect(slide, 0, 0, 105, 148, [(BG_TOP, 0), (BG_BOTTOM, 100000)], ang="5400000")
    add_text(slide, 11, 11, 83, 8, f"ночь № {num:02d}", 9, 2.4, INK, 50)
    tb = slide.shapes.add_textbox(Mm(11), Mm(24), Mm(83), Mm(20))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    r = tf.paragraphs[0].add_run()
    r.text = time
    r.font.size = Pt(40)
    r.font.bold = True
    r.font.name = "Unbounded"
    run_grad(r, stops, stops[1][0])
    add_text(slide, 11, 96, 83, 34, text, 9.5, 0.5, INK, 72)
    add_grad_rect(slide, 11, 133, 83, 0.1, [(INK, 0), (INK, 100000)], alpha_pct=18)
    add_text(slide, 11, 136, 83, 7, "ПОСТАВЬ ВРЕМЯ:  __ : __", 7.5, 1.8, INK, 55)


def _grad_run(r, stops):
    rPr = r._r.get_or_add_rPr()
    for tag in ("a:solidFill", "a:gradFill", "a:effectLst"):
        for el in rPr.findall(qn(tag)):
            rPr.remove(el)
    grad = rPr.makeelement(qn("a:gradFill"), {})
    lst = grad.makeelement(qn("a:gsLst"), {})
    for hexv, pos in stops:
        gs = lst.makeelement(qn("a:gs"), {"pos": str(pos)})
        gs.append(gs.makeelement(qn("a:srgbClr"), {"val": hexv}))
        lst.append(gs)
    grad.append(lst)
    grad.append(grad.makeelement(qn("a:lin"), {"ang": "0", "scaled": "1"}))
    rPr.insert(0, grad)


def build_back(slide, prs, time, stops):
    add_bg(slide, prs, PAPER)
    tb = add_text(slide, 8, 133.1, 89, 5.6, DOMAIN, 8, 1.5, DARK, center=True)
    _grad_run(tb.text_frame.paragraphs[0].runs[0], stops)


def main(pptx_path: Path):
    prs = Presentation()
    prs.slide_width = Mm(105)
    prs.slide_height = Mm(148)
    blank = prs.slide_layouts[6]
    for num, time, text in PAIRS:
        stops = arc_colors(parse_time(time))
        build_front(prs.slides.add_slide(blank), prs, num, time, text, stops)
        build_back(prs.slides.add_slide(blank), prs, time, stops)
    prs.save(pptx_path)
    print(pptx_path)


if __name__ == "__main__":
    main(Path(__file__).resolve().parent / "nochi-back-test.pptx")
