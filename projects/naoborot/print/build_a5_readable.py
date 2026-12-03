"""Экспорт A5-версии «Тепло внутри» в PDF с локальными шрифтами."""

import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "projects/naoborot/source/teplo-vnutri-a5.html"
CSS = Path(__file__).resolve().parent / "fonts-a5.css"
OUT = ROOT / "projects/naoborot/print/teplo-vnutri-a5-mvp-readable.pdf"
COPY = ROOT / "projects/naoborot/print/teplo-vnutri-a5-mvp-readable — копия.pdf"
TMP = Path(__file__).resolve().parent / "_a5-readableView.html"
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

html = SRC.read_text(encoding="utf-8")
html = re.sub(r"@import url\('https://fonts\.googleapis\.com[^']*'\);", "", html)
html = html.replace("</style>", CSS.read_text(encoding="utf-8") + "\n</style>", 1)
TMP.write_text(html, encoding="utf-8")

subprocess.run([
    EDGE, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
    f"--print-to-pdf={OUT}", TMP.resolve().as_uri(),
], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

TMP.unlink(missing_ok=True)
shutil.copyfile(OUT, COPY)
print(OUT)
