# -*- coding: utf-8 -*-
"""Вариант «текст внизу + мелкие звёзды сверху» (цвет текста).
Оригинал не трогаем: сохраняем как Ночи_MVP_колода_А6_с_доменом_звёзды.pptx."""
import os
from pptx import Presentation
from pptx.util import Mm
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
SRC = os.path.join(PROJ, "Ночи_MVP_колода_А6_с_доменом.pptx")
OUT = os.path.join(PROJ, "Ночи_MVP_колода_А6_с_доменом_звёзды.pptx")

INK = RGBColor(0xF3, 0xF0, 0xE9)

prs = Presentation(SRC)
slide = prs.slides[0]

# 1. Текст уходит вниз: заголовок 104, линия 122, подпись 132
by_name = {sh.name: sh for sh in slide.shapes}
by_name["TextBox 1"].top = Mm(104)
by_name["Rectangle 2"].top = Mm(122)
by_name["TextBox 3"].top = Mm(132)

# 2. Мелкие звёзды сверху, цвет текста, немного
stars = [
    (72, 14, 2.2, 15), (86, 24, 1.6, -20), (60, 20, 1.4, 40),
    (92, 34, 2.4, 10), (78, 8, 1.4, -35), (14, 18, 1.8, -15),
]
dots = [(80, 28, 0.7), (66, 8, 0.6), (24, 10, 0.6)]

for x, y, size, rot in stars:
    sh = slide.shapes.add_shape(MSO_SHAPE.STAR_4_POINT, Mm(x), Mm(y), Mm(size), Mm(size))
    sh.fill.solid()
    sh.fill.fore_color.rgb = INK
    sh.line.fill.background()
    sh.rotation = rot
    sh.shadow.inherit = False

for x, y, size in dots:
    sh = slide.shapes.add_shape(MSO_SHAPE.OVAL, Mm(x), Mm(y), Mm(size), Mm(size))
    sh.fill.solid()
    sh.fill.fore_color.rgb = INK
    sh.line.fill.background()
    sh.shadow.inherit = False

prs.save(OUT)
print("saved:", OUT)
