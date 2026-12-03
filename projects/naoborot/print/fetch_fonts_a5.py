"""Локальные Fraunces + Inter для A5-версии «Тепло внутри» (детерминированный PDF)."""

import re
import urllib.request
from pathlib import Path

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/41.0.2228.0 Safari/537.36"
)
ROOT = Path(__file__).resolve().parents[3]
FONT_DIR = ROOT / "projects/naoborot/assets/fonts"
CSS_OUT = Path(__file__).resolve().parent / "fonts-a5.css"

FAMILIES = {
    "fraunces": "Fraunces:300,400,500",
    "inter": "Inter:400,500",
}
KEEP = ("cyrillic-ext", "cyrillic", "latin-ext", "latin")


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()


faces = []
for slug, query in FAMILIES.items():
    css = fetch(f"https://fonts.googleapis.com/css?family={query}").decode("utf-8")
    for subset, body in re.findall(r"/\*\s*([a-z-]+)\s*\*/\s*@font-face\s*\{(.*?)\}", css, re.S):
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
        faces.append((family, weight, name, urange))

lines = ["/* Сгенерировано print/fetch_fonts_a5.py. Не править руками. */"]
for family, weight, name, urange in faces:
    lines.append(
        "@font-face{font-family:'%s';font-style:normal;font-weight:%s;font-display:block;"
        "src:url('../assets/fonts/%s') format('woff');unicode-range:%s}"
        % (family, weight, name, urange)
    )
CSS_OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"{len(faces)} файлов -> {CSS_OUT}")
