"""Полная колода «Мои ночи»: обложка, оборот обложки, интро, 50 пар лицо-оборот.

Дуга градиента по времени ночи (00:41→04:48), фон синий→чёрный, светлые обороты
с градиентным naoborot.studio. Порядок слайдов — попарный, для двусторонней печати.
"""
import json
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Mm, Pt

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent
PRINT = ROOT / "print"

INK = "F3F0E9"
BG_TOP = "0E1A2B"
BG_BOTTOM = "05070C"
PAPER = "F3F0E9"
DARK = "0E1A2B"
DOMAIN = "naoborot.studio"
WARM_START = [("E8A33D", 0), ("E05A4B", 60000), ("D5689C", 100000)]

TIMES = [
    "00:41", "00:46", "00:51", "00:56", "01:01", "01:06", "01:11", "01:16",
    "01:21", "01:26", "01:31", "01:36", "01:41", "01:46", "01:51", "01:56",
    "02:01", "02:07", "02:14", "02:20", "02:26", "02:32", "02:38", "02:44",
    "02:50", "02:57", "03:03", "03:09", "03:16", "03:22", "03:28", "03:33",
    "03:39", "03:46", "03:52", "03:58", "04:04", "04:10", "04:16", "04:21",
    "04:26", "04:31", "04:35", "04:38", "04:40", "04:42", "04:44", "04:45",
    "04:46", "04:48",
]

ARC = [
    (0.68, [("E8A33D", 0), ("E05A4B", 60000), ("D5689C", 100000)]),
    (1.5, [("E05A4B", 0), ("D5689C", 45000), ("8F6BD8", 100000)]),
    (2.23, [("7A5CFF", 0), ("35D0C0", 45000), ("F0509E", 100000)]),
    (3.33, [("5B48D8", 0), ("2F7FD0", 50000), ("35D0C0", 100000)]),
    (4.1, [("35D0C0", 0), ("4A7FD8", 50000), ("9A6BD8", 100000)]),
    (4.8, [("7A6BD0", 0), ("B884C8", 50000), ("E8C87F", 100000)]),
]

INTRO_WHAT = ("Что это?", (
    "Набор для полуночников и тех, кто проснулся среди ночи и не может заснуть*, "
    "чтобы ненадолго выйти из привычного образа и что-нибудь учудить.\n"
    "Вытяни одну карточку.\nНе выбирай.\nНе превращай в список дел.\n"
    "Если сегодня ничего не захотелось — значит так и нужно.\n"
    "Верни карточку на место и просто полежи."
))
INTRO_MORE = ("Что ещё?", (
    "Карточками можно делиться, подарить или тайно подложить особенному человеку. "
    "С припиской или без.\n"
    "Для особенных ночей в комплекте есть блокнот «Что случилось этой ночью?»\n"
    "Выбери чистую страницу, поставь дату и напиши короткую заметку.\n"
    "Никому не показывай.\nИли расскажи всем."
))
DISCLAIMER = ("*Если у вас продолжительная бессонница или регулярные трудности "
              "с засыпанием, пожалуйста, обратитесь к специалисту.")


def parse_time(t: str) -> float:
    h, m = t.split(":")
    return int(h) + int(m) / 60


def lerp_hex(a: str, b: str, k: float) -> str:
    ar, ag, ab = int(a[:2], 16), int(a[2:4], 16), int(a[4:], 16)
    br, bg, bb = int(b[:2], 16), int(b[2:4], 16), int(b[4:], 16)
    return f"{round(ar + (br - ar) * k):02X}{round(ag + (bg - ag) * k):02X}{round(ab + (bb - ab) * k):02X}"


def arc_colors(t: float):
    if t <= ARC[0][0]:
        return ARC[0][1]
    for (t0, s0), (t1, s1) in zip(ARC, ARC[1:]):
        if t <= t1:
            k = (t - t0) / (t1 - t0)
            return [(lerp_hex(s0[i][0], s1[i][0], k), s0[i][1]) for i in range(3)]
    return ARC[-1][1]


def _set_alpha(clr_elm, pct: int):
    clr_elm.append(clr_elm.makeelement(qn("a:alpha"), {"val": str(pct * 1000)}))


def _grad_fill(spPr, stops, ang):
    for tag in ("a:solidFill", "a:gradFill"):
        for el in spPr.findall(qn(tag)):
            spPr.remove(el)
    grad = spPr.makeelement(qn("a:gradFill"), {})
    lst = grad.makeelement(qn("a:gsLst"), {})
    for hexv, pos in stops:
        gs = lst.makeelement(qn("a:gs"), {"pos": str(pos)})
        gs.append(gs.makeelement(qn("a:srgbClr"), {"val": hexv}))
        lst.append(gs)
    grad.append(lst)
    grad.append(grad.makeelement(qn("a:lin"), {"ang": ang, "scaled": "1"}))
    ln = spPr.find(qn("a:ln"))
    if ln is not None:
        spPr.insert(list(spPr).index(ln), grad)
    else:
        spPr.append(grad)


def grad_rect(slide, x, y, w, h, stops, alpha_pct=100, ang="0"):
    rect = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Mm(x), Mm(y), Mm(w), Mm(h))
    spPr = rect._element.spPr
    _grad_fill(spPr, stops, ang)
    if alpha_pct < 100:
        for gs in spPr.findall(qn("a:gradFill") + "/" + qn("a:gsLst") + "/" + qn("a:gs")):
            _set_alpha(gs.find(qn("a:srgbClr")), alpha_pct)
    rect.line.fill.background()
    rect.shadow.inherit = False
    return rect


def bg_grad(slide, prs):
    grad_rect(slide, 0, 0, 105, 148, [(BG_TOP, 0), (BG_BOTTOM, 100000)], ang="5400000")


def bg_solid(slide, prs, hexv):
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid()
    bg.fill.fore_color.rgb = RGBColor.from_string(hexv)
    bg.line.fill.background()
    bg.shadow.inherit = False


def run_grad(run, stops, glow_hex=None, glow_alpha=32):
    rPr = run._r.get_or_add_rPr()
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
    grad.append(grad.makeelement(qn("a:lin"), {"ang": "1050000", "scaled": "1"}))
    rPr.insert(0, grad)
    if glow_hex:
        eff = rPr.makeelement(qn("a:effectLst"), {})
        glow = eff.makeelement(qn("a:glow"), {"rad": "95250"})
        gclr = glow.makeelement(qn("a:srgbClr"), {"val": glow_hex})
        _set_alpha(gclr, glow_alpha)
        glow.append(gclr)
        eff.append(glow)
        rPr.append(eff)


def add_text(slide, x, y, w, h, text, size, spc, hexv, alpha=100, center=False,
             font="Century Gothic", bold=False, line_spacing=None, space_after=None):
    tb = slide.shapes.add_textbox(Mm(x), Mm(y), Mm(w), Mm(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    lines = text.split("\n")
    for i, chunk in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        if center:
            p.alignment = PP_ALIGN.CENTER
        if line_spacing:
            p.line_spacing = line_spacing
        if space_after:
            p.space_after = Pt(space_after)
        r = p.add_run()
        r.text = chunk
        f = r.font
        f.size = Pt(size)
        f.bold = bold
        f.name = font
        f.color.rgb = RGBColor.from_string(hexv)
        rPr = r._r.get_or_add_rPr()
        rPr.set("spc", str(int(spc * 100)))
        if alpha < 100:
            _set_alpha(rPr.find(qn("a:solidFill")).find(qn("a:srgbClr")), alpha)
        rPr.append(rPr.makeelement(qn("a:cs"), {"typeface": font}))
    return tb


def build_front(slide, prs, num, time, stops):
    bg_grad(slide, prs)
    add_text(slide, 11, 11, 60, 6, "МОИ НОЧИ", 9, 2.4, INK, 45)
    k = (num - 1) / 49
    y = 40 + (90 - 40) * k
    tb = slide.shapes.add_textbox(Mm(26.5), Mm(y), Mm(83), Mm(32))
    tf = tb.text_frame
    tf.word_wrap = False
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    r = p.add_run()
    r.text = time
    r.font.size = Pt(72)
    r.font.bold = True
    r.font.name = "Unbounded"
    run_grad(r, stops, stops[1][0])
    tb2 = add_text(slide, 11, 137, 83, 6, f"ночь № {num:02d}", 9, 2.4, INK, 50)
    tb2.text_frame.paragraphs[0].alignment = PP_ALIGN.RIGHT


def build_back(slide, prs, stops, text=""):
    tint = lerp_hex(PAPER, stops[1][0], 0.12)
    bg_solid(slide, prs, tint)
    if text:
        add_text(slide, 14, 58, 77, 34, text, 13, 0.5, DARK, center=True,
                 line_spacing=1.45)


def build_cover(slide, prs):
    bg_grad(slide, prs)
    add_text(slide, 8, 42, 89, 15, "МОИ НОЧИ", 26, 1.0, INK, center=True,
             font="Unbounded", bold=True)
    grad_rect(slide, 43.5, 60, 18, 0.4, WARM_START)
    add_text(slide, 12, 70, 81, 14, "50\nмаленьких вольностей", 11.5, 2.0, INK, 70,
             center=True, line_spacing=1.4)


def build_intro(slide, prs, title, body, disclaimer=None):
    """Калька А4: прозрачный фон, только текст и градиентные акценты, сплошные цвета."""
    add_text(slide, 25, 25, 100, 8, "МОИ НОЧИ", 10, 3.0, "3E4E63")
    add_text(slide, 25, 42, 160, 12, title, 20, 0.8, DARK, font="Unbounded", bold=True)
    grad_rect(slide, 25, 60, 30, 0.5, WARM_START)
    add_text(slide, 25, 72, 150, 180, body, 12.5, 0.3, "4E5E73", line_spacing=1.7,
             space_after=10)
    if disclaimer:
        add_text(slide, 25, 252, 160, 10, disclaimer, 8, 0.2, "6E7C8E", line_spacing=1.3)
    tb = add_text(slide, 25, 272, 160, 7, DOMAIN, 9, 1.5, DARK, center=True)
    run_grad(tb.text_frame.paragraphs[0].runs[0], WARM_START)


def build(pptx_path: Path):
    cards = json.loads((PRINT / "nochi-cards.json").read_text(encoding="utf-8"))
    cards = sorted(cards, key=lambda c: c["num"])
    assert len(cards) == len(TIMES), f"карточек {len(cards)}, времён {len(TIMES)}"

    prs = Presentation()
    prs.slide_width = Mm(105)
    prs.slide_height = Mm(148)
    blank = prs.slide_layouts[6]

    build_cover(prs.slides.add_slide(blank), prs)
    build_back(prs.slides.add_slide(blank), prs, WARM_START)

    for card, time in zip(cards, TIMES):
        num, text = card["num"], card["text"].strip()
        stops = arc_colors(parse_time(time))
        build_front(prs.slides.add_slide(blank), prs, num, time, stops)
        build_back(prs.slides.add_slide(blank), prs, stops, text)

    prs.save(pptx_path)
    print(pptx_path, "слайдов:", len(prs.slides._sldIdLst))


def build_intro_file(pptx_path: Path):
    prs = Presentation()
    prs.slide_width = Mm(210)
    prs.slide_height = Mm(297)
    blank = prs.slide_layouts[6]
    build_intro(prs.slides.add_slide(blank), prs, INTRO_WHAT[0], INTRO_WHAT[1], DISCLAIMER)
    build_intro(prs.slides.add_slide(blank), prs, INTRO_MORE[0], INTRO_MORE[1])
    prs.save(pptx_path)
    print(pptx_path)


if __name__ == "__main__":
    build(PRINT / "Ночи_колода_А6_дуга.pptx")
    build_intro_file(PRINT / "Ночи_интро_калька.pptx")
