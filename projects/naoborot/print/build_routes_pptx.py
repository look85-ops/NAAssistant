"""Редактируемые PPTX для «Минска» и «Приятных поводов» (A6, 105x148)."""

import ast
import re
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "projects/naoborot/source"
OUT = ROOT / "projects/naoborot/print"

W_MM, H_MM = 105, 148
MM = 1 / 25.4
W, H = W_MM * MM, H_MM * MM

MINSK = {
    "title": "Минск, который станет нашим",
    "cover": ("Колода прогулок · Минск", "Минск,\nкоторый\nстанет\nнашим", "маршруты, музыка, выходные"),
    "about_title": "Двадцать пять поводов\nвыйти из дома",
    "about_text": "Маршруты по Минску: прогулки, завтраки, театры и маленькие поездки.",
    "about_steps": [
        "В понедельник вытяните одну карточку.",
        "Посмотрите маршрут и выберите подходящий выходной.",
        "Включите саундтрек и отправляйтесь без спешки.",
        "После прогулки положите карточку отдельно.",
    ],
    "meta": [("Куда", 2), ("Остановки", 5), ("Ритм дня", 3)],
    "ink": RGBColor(0x20, 0x22, 0x29),
    "milk": RGBColor(0xF2, 0xF2, 0xEA),
    "blue": RGBColor(0xCC, 0xD5, 0xFF),
    "sage": RGBColor(0xC3, 0xD6, 0xA8),
    "coral": RGBColor(0xFC, 0x8B, 0x69),
    "cover_bg": RGBColor(0xCC, 0xD5, 0xFF),
    "tones": {
        "вечер": "coral", "вид": "coral", "ужин": "coral",
        "поездка": "sage", "воздух": "sage", "природа": "sage",
        "искусство": "milk", "винтаж": "milk",
        "прогулка": "milk", "исследование": "milk",
    },
    "default_tone": "blue",
    "footer": "Минск, который станет нашим",
    "source": "minsk.html",
    "var": "cards",
}

POVODY = {
    "title": "Приятные поводы",
    "cover": ("Колода прогулок · Москва", "Приятные\nповоды", "для Глеба и Кати"),
    "about_title": "Двадцать шесть\nприятных поводов",
    "about_text": "Москва и вокруг: театры, технологии, прогулки, музеи, кафе и выезды.",
    "about_steps": [
        "Вытяните одну карточку.",
        "Выберите день и темп.",
        "Отправляйтесь вдвоём.",
        "После прогулки положите карточку отдельно.",
    ],
    "meta": [("Куда", 2), ("Остановки", 5), ("Ритм дня", 3)],
    "ink": RGBColor(0x25, 0x22, 0x1F),
    "paper": RGBColor(0xF3, 0xEF, 0xE5),
    "brick": RGBColor(0xB9, 0x54, 0x3D),
    "pine": RGBColor(0x29, 0x48, 0x3D),
    "ochre": RGBColor(0xD6, 0xA3, 0x3F),
    "cover_bg": RGBColor(0x29, 0x48, 0x3D),
    "tones": {
        "театр": "brick", "музыка": "brick",
        "выезд": "pine", "усадьба": "pine", "парк": "pine", "усадьбы": "pine",
        "технологии": "ochre", "транспорт": "ochre", "спорт": "ochre",
        "искусство": "paper", "архитектура": "paper", "литература": "paper", "еда": "paper",
    },
    "default_tone": "brick",
    "footer": "Приятные поводы",
    "source": "povody.html",
    "var": "sourceCards",
}


def extract(text, name):
    m = re.search(rf"const\s+{name}\s*=\s*", text)
    start = text.index("[", m.end())
    depth, quote, esc, end = 0, None, False, start
    while end < len(text):
        ch = text[end]
        if quote:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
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


def bg(slide, color):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(W), Inches(H))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    return shape


def box(slide, text, x, y, w, h, size, color, font="Manrope", bold=False,
        align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.15):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = spacing
    for i, chunk in enumerate(str(text).split("\n")):
        if i:
            p = tf.add_paragraph()
            p.alignment = align
            p.line_spacing = spacing
        run = p.add_run()
        run.text = chunk
        run.font.name = font
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color
    return tb


def tone_color(cfg, category):
    key = cfg["tones"].get(category, cfg["default_tone"])
    return cfg[key]


def build(cfg, items, out_path):
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    blank = prs.slide_layouts[6]

    # обложка
    s = prs.slides.add_slide(blank)
    bg(s, cfg["cover_bg"])
    label, title, sub = cfg["cover"]
    box(s, label.upper(), 8 * MM, 10 * MM, W - 16 * MM, 0.2, 6.5, cfg["ink"])
    box(s, title, 8 * MM, 1.05, W - 16 * MM, 1.5, 26, cfg["ink"], font="Literata", spacing=0.92)
    box(s, sub.upper(), 8 * MM, H - 0.42, W - 16 * MM, 0.2, 6.5, cfg["ink"])

    # инструкция
    s = prs.slides.add_slide(blank)
    bg(s, cfg["milk"] if "milk" in cfg else cfg["paper"])
    box(s, "КАК ПОЛЬЗОВАТЬСЯ КОЛОДОЙ", 8 * MM, 10 * MM, W - 16 * MM, 0.2, 6, cfg["ink"])
    box(s, cfg["about_title"], 8 * MM, 0.62, W - 16 * MM, 0.75, 17, cfg["ink"], font="Literata", spacing=0.95)
    box(s, cfg["about_text"], 8 * MM, 1.45, W - 16 * MM, 0.6, 8.5, cfg["ink"])
    box(s, "\n\n".join(f"{i}. {t}" for i, t in enumerate(cfg["about_steps"], 1)),
        8 * MM, 2.15, W - 16 * MM, 1.3, 8.5, cfg["ink"], spacing=1.3)

    for row in items:
        title_c, category, where, rhythm, desc, stops, track, mood = row[:8]
        color = tone_color(cfg, category)
        tone_key = cfg["tones"].get(category, cfg["default_tone"])
        dark = tone_key in {"brick", "pine"}
        front_ink = RGBColor(0xFF, 0xFF, 0xFF) if dark else cfg["ink"]

        # лицо
        s = prs.slides.add_slide(blank)
        bg(s, color)
        box(s, category.upper(), 8 * MM, 10 * MM, 2.2, 0.2, 6.5, front_ink)
        pill = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(W - 8 * MM - 0.85), Inches(9 * MM), Inches(0.85), Inches(0.24))
        pill.fill.background()
        pill.line.color.rgb = front_ink
        pill.line.width = Pt(0.75)
        tf = pill.text_frame
        tf.margin_left = tf.margin_right = 0
        tf.margin_top = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = rhythm
        r.font.name = "Manrope"
        r.font.size = Pt(5.5)
        r.font.color.rgb = front_ink
        box(s, title_c, 8 * MM, 0.95, W - 16 * MM, 1.0, 19, front_ink, font="Literata", spacing=0.95)
        box(s, mood, 8 * MM, 2.0, W - 16 * MM, 0.45, 8.5, front_ink)
        box(s, cfg["footer"].upper(), 8 * MM, H - 0.42, W - 16 * MM, 0.2, 6, front_ink)

        # оборот
        s = prs.slides.add_slide(blank)
        bg(s, RGBColor(0xFF, 0xFF, 0xFF))
        box(s, category.upper(), 8 * MM, 10 * MM, W - 16 * MM, 0.2, 6, RGBColor(0x62, 0x67, 0x73))
        box(s, title_c, 8 * MM, 0.62, W - 16 * MM, 0.55, 14, cfg["ink"], font="Literata", spacing=0.95)
        box(s, desc, 8 * MM, 1.2, W - 16 * MM, 0.62, 8.5, cfg["ink"], spacing=1.25)
        y = 1.9
        for label, index in cfg["meta"]:
            box(s, label.upper(), 8 * MM, y, W - 16 * MM, 0.14, 5.5, RGBColor(0x62, 0x67, 0x73))
            box(s, row[index], 8 * MM, y + 0.14, W - 16 * MM, 0.5, 8.5, cfg["ink"], spacing=1.2)
            y += 0.55
        block = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(8 * MM), Inches(H - 0.95), Inches(W - 16 * MM), Inches(0.62))
        block.fill.solid()
        block.fill.fore_color.rgb = color
        block.line.color.rgb = cfg["ink"]
        block.line.width = Pt(0.5)
        box(s, "САУНДТРЕК", 9 * MM, H - 0.92, W - 18 * MM, 0.14, 5.5, front_ink, bold=True)
        box(s, f"{track}\n{mood}", 9 * MM, H - 0.78, W - 18 * MM, 0.42, 7.5, front_ink, spacing=1.15)

    prs.save(out_path)
    return len(prs.slides)


for cfg in (MINSK, POVODY):
    html = (SRC / cfg["source"]).read_text(encoding="utf-8")
    items = extract(html, cfg["var"])
    if cfg is POVODY:
        order = extract(html, "cards")
        items = [items[i] for i in order]
    name = "minsk" if cfg is MINSK else "povody"
    count = build(cfg, items, OUT / f"{name}-editable.pptx")
    print(name, count, "slides")
