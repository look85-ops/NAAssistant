"""Build A6 files by scaling the approved A5 source designs.

The decks deliberately keep their own source HTML: each collection has its
own palette, cover, front, back and content treatment.
"""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "projects/naoborot/source"
OUTPUT = ROOT / "projects/naoborot/print"

DECKS = {
    "teplo": {
        "source": "teplo-vnutri-a5.html",
        "label": "Тепло внутри",
        "source_width": 216,
        "source_height": 154,
        "trim_width": 148,
        "trim_height": 105,
        "page_width": 164,
        "page_height": 121,
        "raise_css": ".front{padding-bottom:25mm}",
        "type_css": "",
    },
    "minsk": {
        "source": "minsk.html",
        "label": "Минск, который станет нашим",
        "source_width": 154,
        "source_height": 216,
        "trim_width": 105,
        "trim_height": 148,
        "page_width": 121,
        "page_height": 164,
        "raise_css": ".front:not(.cover) h2{margin-bottom:16mm}",
        "type_css": ".back dl{font-size:14px}.back dt{font-size:12px}.back .soundtrack{font-size:14px}.back .soundtrack b{font-size:10px}",
    },
    "povody": {
        "source": "povody.html",
        "label": "Приятные поводы",
        "source_width": 154,
        "source_height": 216,
        "trim_width": 105,
        "trim_height": 148,
        "page_width": 121,
        "page_height": 164,
        "raise_css": ".front:not(.cover) h2{margin-bottom:16mm}",
        "type_css": ".back dl{font-size:14px}.back dt{font-size:12px}.back .soundtrack{font-size:14px}.back .soundtrack b{font-size:10px}",
    },
}


def crop_script(deck):
    return f"""
<script>
const trimWidth = {deck['trim_width']};
const trimHeight = {deck['trim_height']};
const trimOffset = 8;
const cropLength = 4;
document.querySelectorAll('.sheet').forEach(sheet => {{
  sheet.querySelectorAll('.crop-mark').forEach(mark => mark.remove());
  const marks = [
    [trimOffset - cropLength, trimOffset, cropLength, .2],
    [trimOffset, trimOffset - cropLength, .2, cropLength],
    [trimOffset + trimWidth, trimOffset, cropLength, .2],
    [trimOffset + trimWidth, trimOffset - cropLength, .2, cropLength],
    [trimOffset - cropLength, trimOffset + trimHeight, cropLength, .2],
    [trimOffset, trimOffset + trimHeight, .2, cropLength],
    [trimOffset + trimWidth, trimOffset + trimHeight, cropLength, .2],
    [trimOffset + trimWidth, trimOffset + trimHeight, .2, cropLength]
  ];
  marks.forEach(([left, top, width, height]) => {{
    const mark = document.createElement('i');
    mark.className = 'crop-mark';
    mark.style.cssText = `left:${{left}}mm;top:${{top}}mm;width:${{width}}mm;height:${{height}}mm`;
    sheet.appendChild(mark);
  }});
}});
</script>
"""


def build(key, deck):
    html = (SOURCE / deck["source"]).read_text(encoding="utf-8")

    # These assets live beside the generated print files, not beside source/.
    html = html.replace('src="qr-playlist.png"', 'src="../assets/qr-playlist.png"')
    for name in ("moscow-skolkovo-qr.svg", "moscow-exlibris-qr.svg", "moscow-hlebozavod-qr.svg"):
        html = html.replace(f'src="{name}"', f'src="../assets/{name}"')

    scale_x = deck["trim_width"] / deck["source_width"]
    scale_y = deck["trim_height"] / deck["source_height"]
    overrides = f"""
@page{{size:{deck['page_width']}mm {deck['page_height']}mm;margin:0}}
html,body{{background:#fff}}
.instructions{{display:none}}
.sheet{{position:relative;width:{deck['page_width']}mm;height:{deck['page_height']}mm;margin:0;padding:0;display:block;overflow:hidden}}
.card,.postcard,.recommendations{{position:absolute;left:8mm;top:8mm;margin:0;transform-origin:top left;transform:scaleX({scale_x:.9f}) scaleY({scale_y:.9f})}}
.crop-mark{{position:absolute;display:block;background:#202229;z-index:20}}
{deck['raise_css']}
{deck['type_css']}
"""
    html = html.replace("</style>", overrides + "</style>", 1)
    html = html.replace("</body>", crop_script(deck) + "</body>")
    output = OUTPUT / f"a6-{key}.html"
    output.write_text(html, encoding="utf-8")
    print(f"{output.name}: {deck['label']} A6 {deck['trim_width']}×{deck['trim_height']} mm")


for deck_key, deck_config in DECKS.items():
    build(deck_key, deck_config)
