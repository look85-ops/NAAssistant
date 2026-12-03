"""Make true-A6, four-up test sheets from approved source PDFs."""

from pathlib import Path

import fitz


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "projects/minsk-map"
OUT = ROOT / "projects/naoborot/print/test"
OUT.mkdir(parents=True, exist_ok=True)

MM = 72 / 25.4
A4_W, A4_H = 210 * MM, 297 * MM
A6_W, A6_H = 105 * MM, 148 * MM


def rects_for_route():
    # The ready route PDFs use a 2x2 A4 imposition of 95x135 mm cards.
    w, h, gap = 95 * MM, 135 * MM, 5 * MM
    left, top = 7.5 * MM, 8.5 * MM
    return [
        fitz.Rect(left, top, left + w, top + h),
        fitz.Rect(left + w + gap, top, left + 2 * w + gap, top + h),
        fitz.Rect(left, top + h + gap, left + w, top + 2 * h + gap),
        fitz.Rect(left + w + gap, top + h + gap, left + 2 * w + gap, top + 2 * h + gap),
    ]


def place(page, source_doc, source_page, crop, target):
    page.show_pdf_page(target, source_doc, source_page, keep_proportion=False, overlay=True, clip=crop)


def cut_guides(page, landscape=False):
    x = (148 if landscape else 105) * MM
    y = (105 if landscape else 148) * MM
    shape = page.new_shape()
    shape.draw_line(fitz.Point(x, 0), fitz.Point(x, page.rect.height))
    shape.draw_line(fitz.Point(0, y), fitz.Point(page.rect.width, y))
    shape.finish(color=(0.35, 0.35, 0.35), width=0.35)
    shape.commit()


def make_route(name):
    source = fitz.open(SOURCE / f"{name}.pdf")
    output = fitz.open()
    crops = rects_for_route()
    targets = [
        fitz.Rect(0, 0, A6_W, A6_H),
        fitz.Rect(A6_W, 0, 2 * A6_W, A6_H),
        fitz.Rect(0, A6_H, A6_W, 2 * A6_H),
        fitz.Rect(A6_W, A6_H, 2 * A6_W, 2 * A6_H),
    ]
    def add_sheet(front_refs, back_refs):
        output.new_page(width=A4_W, height=A4_H)
        output.new_page(width=A4_W, height=A4_H)
        front = output.load_page(output.page_count - 2)
        back = output.load_page(output.page_count - 1)
        for position, ref in enumerate(front_refs):
            if ref is not None:
                page_index, crop_index = ref
                place(front, source, page_index, crops[crop_index], targets[position])
        for position, ref in enumerate(back_refs):
            if ref is not None:
                page_index, crop_index = ref
                place(back, source, page_index, crops[crop_index], targets[position])
        cut_guides(front)
        cut_guides(back)

    def card_ref(card_index, side):
        # Cards begin on source pages 3/4 (zero-based 2/3), four cards per pair.
        crop_index = card_index % 4
        if side:
            crop_index = [1, 0, 3, 2][crop_index]
        return 2 + (card_index // 4) * 2 + side, crop_index

    # Cover + instruction share a sheet with the first three cards.
    add_sheet(
        [(0, 0), card_ref(0, 0), card_ref(1, 0), card_ref(2, 0)],
        [(1, 1), card_ref(0, 1), card_ref(1, 1), card_ref(2, 1)],
    )

    # Remaining cards are packed four-up without empty slots.
    total_cards = 26 if name == "cards-moscow" else 25
    for start in range(3, total_cards, 4):
        indices = list(range(start, min(start + 4, total_cards)))
        add_sheet(
            [card_ref(i, 0) for i in indices],
            [card_ref(i, 1) for i in indices],
        )
    output_name = "a6-povody-test.pdf" if name == "cards-moscow" else "a6-minsk-test.pdf"
    output.save(OUT / output_name, garbage=4, deflate=True)
    print(name, len(output), "pages")


def make_teplo():
    press_source = ROOT / "projects/naoborot/print/teplo-vnutri-a5-mvp-readable.pdf"
    source = fitz.open(press_source)
    output = fitz.open()
    # Readable A5 source is landscape with 3 mm bleed. Crop to its 210x148 trim.
    bleed = 3 * MM
    crop = fitz.Rect(bleed, bleed, source[0].rect.width - bleed, source[0].rect.height - bleed)
    teplo_w, teplo_h = 148 * MM, 105 * MM
    targets = [
        fitz.Rect(0, 0, teplo_w, teplo_h),
        fitz.Rect(teplo_w, 0, 2 * teplo_w, teplo_h),
        fitz.Rect(0, teplo_h, teplo_w, 2 * teplo_h),
        fitz.Rect(teplo_w, teplo_h, 2 * teplo_w, 2 * teplo_h),
    ]
    for start in range(0, len(source), 8):
        front_index = output.page_count
        output.new_page(width=A4_H, height=A4_W)
        output.new_page(width=A4_H, height=A4_W)
        front = output.load_page(front_index)
        back = output.load_page(front_index + 1)
        for position in range(4):
            front_index = start + position * 2
            back_index = start + position * 2 + 1
            if front_index < len(source):
                place(front, source, front_index, crop, targets[position])
            if back_index < len(source):
                place(back, source, back_index, crop, targets[position])
        cut_guides(front, landscape=True)
        cut_guides(back, landscape=True)
    output.save(OUT / "a6-teplo-test.pdf", garbage=4, deflate=True)
    print("teplo", len(output), "pages")


import sys

ONLY = set(sys.argv[1:])
if not ONLY or "povody" in ONLY:
    make_route("cards-moscow")
if not ONLY or "minsk" in ONLY:
    make_route("cards-enhanced-cover-route")
if not ONLY or "teplo" in ONLY:
    make_teplo()
