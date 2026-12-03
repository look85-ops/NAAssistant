import hashlib
from pathlib import Path

from pptx import Presentation


ROOT = Path(__file__).resolve().parents[3]
PRINT = ROOT / "projects/naoborot/print"
SOURCE = next(PRINT.glob("*копия*.pptx"))
OUTPUT = PRINT / "teplo-vnutri-editable - копия - выровненная.pptx"
EMU_PER_INCH = 914400


def text_hash(prs):
    text = []
    for slide in prs.slides:
        for shape in slide.shapes:
            if hasattr(shape, "text"):
                text.append(shape.text)
    return hashlib.sha256("\n".join(text).encode("utf-8")).hexdigest()


def inches(value):
    return value / EMU_PER_INCH


prs = Presentation(SOURCE)
before = text_hash(prs)

# Geometry of the user's edited "Варенье" back: keep its spacing as the ruler.
reference = prs.slides[1]
ref_title = next(shape for shape in reference.shapes if getattr(shape, "text", "").strip() == "Варенье")
ref_body = next(shape for shape in reference.shapes if getattr(shape, "text", "").startswith("Есть особое удовольствие"))
ref_gap = inches(ref_body.top - (ref_title.top + ref_title.height))

changed = []
for slide_number in range(1, len(prs.slides), 2):
    slide = prs.slides[slide_number]
    text_shapes = [
        shape for shape in slide.shapes
        if hasattr(shape, "text") and shape.text.strip() and shape.text.strip() not in {"✦", "В ПАРУ"}
    ]
    title = next((shape for shape in text_shapes if inches(shape.top) < 0.9), None)
    body = next((shape for shape in text_shapes if inches(shape.top) >= 0.9 and inches(shape.height) > 0.5), None)
    if title is None or body is None:
        raise RuntimeError(f"Не нашла заголовок/текст на слайде {slide_number + 1}")

    title.left = ref_title.left
    title.top = ref_title.top
    title.width = ref_title.width
    body.left = ref_body.left
    body.width = ref_body.width
    body.top = title.top + title.height + int(ref_gap * EMU_PER_INCH)
    changed.append(slide_number + 1)

after = text_hash(prs)
if before != after:
    raise RuntimeError("Текст изменился при выравнивании")

prs.save(OUTPUT)
print("source:", SOURCE)
print("output:", OUTPUT)
print("aligned slides:", changed)
print("text hash:", before)
