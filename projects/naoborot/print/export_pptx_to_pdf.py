import sys
from pathlib import Path

import pythoncom
import win32com.client


if len(sys.argv) >= 3:
    source = Path(sys.argv[1]).resolve()
    target = Path(sys.argv[2]).resolve()
else:
    folder = Path(__file__).resolve().parent
    source = next(folder.glob("*копия*.pptx")).resolve()
    target = folder / "teplo-vnutri-editable - копия - выровненная.pdf"
    target = target.resolve()
target.parent.mkdir(parents=True, exist_ok=True)

pythoncom.CoInitialize()
ppt = win32com.client.DispatchEx("PowerPoint.Application")
ppt.Visible = True
presentation = None
try:
    presentation = ppt.Presentations.Open(str(source), WithWindow=False, ReadOnly=True)
    presentation.SaveAs(str(target), 32)  # ppSaveAsPDF
finally:
    if presentation is not None:
        presentation.Close()
    ppt.Quit()
    pythoncom.CoUninitialize()

print(target)
