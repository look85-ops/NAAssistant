"""Скачивает статические Manrope + DM Sans (woff) в assets/fonts.

Зачем: браузерный экспорт в PDF не должен зависеть от сети и не должен молча
подменять шрифты на Arial. Важно: берём именно статические инстансы (CSS v1 +
старый User-Agent), иначе Google отдаёт вариативный шрифт, и в PDF все начертания
уходят в один ExtraLight.

DM Sans не содержит кириллицы — в стеке он первый, кириллица уходит в Manrope.
"""

import re
import urllib.request
from pathlib import Path

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/41.0.2228.0 Safari/537.36"
)
FAMILIES = {
    "manrope": "Manrope:400,500,600",
    "dm-sans": "DM+Sans:400,500,600",
}
KEEP = ("cyrillic-ext", "cyrillic", "latin-ext", "latin")

ROOT = Path(__file__).resolve().parents[1]
FONT_DIR = ROOT / "assets" / "fonts"
CSS_OUT = Path(__file__).resolve().parent / "fonts.css"


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()


faces = []
for slug, query in FAMILIES.items():
    css = fetch(f"https://fonts.googleapis.com/css?family={query}").decode("utf-8")
    blocks = re.findall(r"/\*\s*([a-z-]+)\s*\*/\s*@font-face\s*\{(.*?)\}", css, re.S)
    for subset, body in blocks:
        if subset not in KEEP:
            continue
        family = re.search(r"font-family:\s*'([^']+)'", body).group(1)
        weight = re.search(r"font-weight:\s*(\d+)", body).group(1)
        url = re.search(r"url\((https://[^)]+)\)", body).group(1)
        urange = re.search(r"unicode-range:\s*([^;]+);", body).group(1).strip()
        FONT_DIR.mkdir(parents=True, exist_ok=True)
        name = f"{slug}-{subset}-{weight}.woff"
        dest = FONT_DIR / name
        if not dest.exists() or dest.stat().st_size < 1000:
            dest.write_bytes(fetch(url))
        faces.append((family, weight, subset, name, urange, dest.stat().st_size))

for old in FONT_DIR.glob("*.woff2"):
    old.unlink()

lines = ["/* Сгенерировано print/fetch_fonts.py. Не править руками. */"]
for family, weight, subset, name, urange, size in faces:
    lines.append(
        "@font-face{font-family:'%s';font-style:normal;font-weight:%s;font-display:block;"
        "src:url('../assets/fonts/%s') format('woff');unicode-range:%s}"
        % (family, weight, name, urange)
    )
CSS_OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")

total = sum(f[5] for f in faces)
print(f"{len(faces)} файлов, {total / 1024:.0f} KB -> {FONT_DIR}")
print(f"css -> {CSS_OUT}")
