"""Crea icon.ico (disegnata dal programma stesso) e le informazioni di versione dell'exe."""
import os, struct
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QBuffer
from PySide6.QtGui import QGuiApplication
from core import APP, VERSION
from main import logo

app = QGuiApplication([])
pics = []
for s in (16, 24, 32, 48, 64, 128, 256):
    b = QBuffer()
    b.open(QBuffer.ReadWrite)
    logo(s).save(b, "PNG")
    pics.append((s, bytes(b.data())))
off, head, body = 6 + 16 * len(pics), struct.pack("<HHH", 0, 1, len(pics)), b""
for s, d in pics:
    head += struct.pack("<BBBBHHII", s % 256, s % 256, 0, 0, 1, 32, len(d), off + len(body))
    body += d
open("icon.ico", "wb").write(head + body)

v = tuple(int(x) for x in VERSION.split(".")) + (0,)
rows = {"CompanyName": "Smart Web Tools", "FileDescription": APP, "ProductName": APP, "FileVersion": VERSION,
        "ProductVersion": VERSION, "OriginalFilename": "WindowWidget.exe", "LegalCopyright": "Matteo Altamura"}
items = ", ".join(f"StringStruct({k!r}, {x!r})" for k, x in rows.items())
open("version.txt", "w", encoding="utf-8").write(
    f"VSVersionInfo(ffi=FixedFileInfo(filevers={v}, prodvers={v}, mask=0x3f, flags=0, OS=0x40004, fileType=1, subtype=0, "
    f"date=(0, 0)), kids=[StringFileInfo([StringTable('041004B0', [{items}])]), "
    f"VarFileInfo([VarStruct('Translation', [0x0410, 1200])])])\n")
