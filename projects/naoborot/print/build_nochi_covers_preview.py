# -*- coding: utf-8 -*-
"""Обложки «Мои ночи» v3: фон и шрифты как в Ночи_MVP_колода_А6_с_доменом.pptx.
Заголовок Constantia #F3F0E9, подпись Century Gothic #C9D0D9."""
import os
from pptx import Presentation
from pptx.util import Mm, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
OUT = os.path.join(PROJ, "Ночи_обложки_v3.pptx")

INK = RGBColor(0xF3, 0xF0, 0xE9)   # заголовок
MUTED = RGBColor(0xC9, 0xD0, 0xD9)  # подпись
GOLD = RGBColor(0xC9, 0xA3, 0x5F)   # месяц

prs = Presentation()
prs.slide_width = Mm(105)
prs.slide_height = Mm(148)
blank = prs.slide_layouts[6]

# (файл, заголовок сверху Y, подпись текст/None)
variants = [
    ("nochi-cover-d.png", Mm(118), "колода маленьких нарушений дневного порядка"),
    ("nochi-cover-e.png", Mm(58),  "колода маленьких нарушений дневного порядка"),
    ("nochi-cover-f.png", Mm(34),  None),
]

for fname, title_top, sub in variants:
    slide = prs.slides.add_slide(blank)
    slide.shapes.add_picture(os.path.join(HERE, fname), 0, 0, width=Mm(105), height=Mm(148))

    tb = slide.shapes.add_textbox(Mm(10), title_top, Mm(85), Mm(16))
    tf = tb.text_frame
    tf.word_wrap = False
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = "мои ночи"
    f = r.font
    f.name = "Constantia"
    f.size = Pt(24)
    f.color.rgb = INK

    if sub:
        sb = slide.shapes.add_textbox(Mm(8), title_top + Mm(11), Mm(89), Mm(8))
        sp = sb.text_frame.paragraphs[0]
        sp.alignment = PP_ALIGN.CENTER
        sr = sp.add_run()
        sr.text = sub
        sf = sr.font
        sf.name = "Century Gothic"
        sf.size = Pt(8)
        sf.color.rgb = MUTED

prs.save(OUT)
print("saved:", OUT)
