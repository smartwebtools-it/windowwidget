"""Window Widget - cose di Windows: elenco delle app installate, icone, avvio, batterie Bluetooth."""
import os, re, sys

from core import WIN

ROOT = "shell:AppsFolder\\"

if WIN:
    import ctypes
    import uuid
    from ctypes import wintypes as W

    class GUID(ctypes.Structure):
        _fields_ = [("b", ctypes.c_ubyte * 16)]

        def __init__(self, s):
            super().__init__((ctypes.c_ubyte * 16)(*uuid.UUID(s).bytes_le))

    class SIZE(ctypes.Structure):
        _fields_ = [("cx", ctypes.c_long), ("cy", ctypes.c_long)]

    class PKEY(ctypes.Structure):
        _fields_ = [("fmt", GUID), ("pid", W.ULONG)]

    P = ctypes.c_void_p
    sh, ole, gdi, cfg = ctypes.WinDLL("shell32"), ctypes.WinDLL("ole32"), ctypes.WinDLL("gdi32"), ctypes.WinDLL("cfgmgr32")
    user = ctypes.WinDLL("user32")
    ole.CoTaskMemFree.argtypes = [P]
    sh.SHGetKnownFolderItem.argtypes = [P, W.DWORD, W.HANDLE, P, P]
    sh.SHCreateItemFromParsingName.argtypes = [W.LPCWSTR, P, P, P]
    gdi.GetObjectW.argtypes = [W.HANDLE, ctypes.c_int, P]
    gdi.GetDIBits.argtypes = [W.HDC, W.HANDLE, W.UINT, W.UINT, P, P, W.UINT]
    gdi.DeleteObject.argtypes = [W.HANDLE]
    user.GetDC.argtypes, user.GetDC.restype = [W.HWND], W.HDC
    user.ReleaseDC.argtypes = [W.HWND, W.HDC]
    ITEM, ENUM = GUID("43826d1e-e718-42ee-bc55-a1e261c37bfe"), GUID("70629033-e363-4a28-a567-0db78006e6d7")
    IMAGE, BHID = GUID("bcc18b79-ba16-442f-80c4-8a59c30c463b"), GUID("94f60519-2850-4924-aa5a-d15e84868039")
    APPSFOLDER = GUID("1e87508d-89c2-42f0-8a7e-645a0f50ca58")

    def call(obj, n, types, *args):
        """Chiama il metodo numero n di un oggetto COM."""
        table = ctypes.cast(ctypes.cast(obj, ctypes.POINTER(P))[0], ctypes.POINTER(P))
        return ctypes.WINFUNCTYPE(ctypes.c_long, P, *types)(table[n])(obj, *args)

    def release(obj):
        if obj:
            call(obj, 2, ())

    def item_name(it, how):
        s = P()
        if call(it, 5, (ctypes.c_uint, P), how, ctypes.byref(s)) < 0 or not s:
            return ""
        t = ctypes.wstring_at(s.value)
        ole.CoTaskMemFree(s)
        return t


def list_apps():
    """Le stesse app del menu Start, comprese quelle dello Store: [{id, name}]"""
    if not WIN:
        return []
    out, folder, en = {}, P(), P()
    if sh.SHGetKnownFolderItem(ctypes.byref(APPSFOLDER), 0, None, ctypes.byref(ITEM), ctypes.byref(folder)) < 0:
        return []
    try:
        if call(folder, 3, (P, P, P, P), None, ctypes.byref(BHID), ctypes.byref(ENUM), ctypes.byref(en)) < 0:
            return []
        while True:
            it, got = P(), W.ULONG()
            if call(en, 3, (W.ULONG, P, P), 1, ctypes.byref(it), ctypes.byref(got)) != 0 or not got.value:
                break
            name, key = item_name(it, 0), item_name(it, 0x80018001)
            release(it)
            if name and key and not key.lower().startswith(("http:", "https:")):
                out.setdefault(key, {"id": key, "name": name})
    finally:
        release(en)
        release(folder)
    return sorted(out.values(), key=lambda a: a["name"].lower())


def app_image(a, size=64):
    """L'icona vera dell'app (o del file), come la mostra Windows."""
    from PySide6.QtGui import QImage
    if not WIN:
        return QImage()
    obj, bmp = P(), W.HANDLE()
    if sh.SHCreateItemFromParsingName(a["id"] if a.get("file") else ROOT + a["id"], None, ctypes.byref(IMAGE), ctypes.byref(obj)) < 0:
        return QImage()
    try:
        if call(obj, 3, (SIZE, ctypes.c_int, P), SIZE(size, size), 0x4, ctypes.byref(bmp)) < 0:  # solo l'icona, niente anteprima
            return QImage()
    finally:
        release(obj)

    class HEAD(ctypes.Structure):
        _fields_ = [("size", W.DWORD), ("w", W.LONG), ("h", W.LONG), ("planes", W.WORD), ("bits", W.WORD), ("comp", W.DWORD),
                    ("image", W.DWORD), ("x", W.LONG), ("y", W.LONG), ("used", W.DWORD), ("imp", W.DWORD), ("pad", W.DWORD * 4)]
    info = (ctypes.c_long * 8)()  # BITMAP: tipo, larghezza, altezza...
    gdi.GetObjectW(bmp, 32, info)
    w, h = info[1], abs(info[2])
    if not w or not h:
        gdi.DeleteObject(bmp)
        return QImage()
    head, buf, dc = HEAD(40, w, -h, 1, 32, 0), ctypes.create_string_buffer(w * h * 4), user.GetDC(None)
    gdi.GetDIBits(dc, bmp, 0, h, buf, ctypes.byref(head), 0)
    user.ReleaseDC(None, dc)
    gdi.DeleteObject(bmp)
    return QImage(buf.raw, w, h, w * 4, QImage.Format_ARGB32_Premultiplied).copy()


def launch(a):
    if not WIN:
        return False
    k = ctypes.windll.kernel32
    inside = getattr(sys, "_MEIPASS", None)
    if inside:  # le app aperte non devono ereditare le librerie di questo programma
        k.SetDllDirectoryW(None)
    try:
        os.startfile(a["id"] if a.get("file") else ROOT + a["id"])
        return True
    except OSError:
        return False
    finally:
        if inside:
            k.SetDllDirectoryW(ctypes.c_wchar_p(inside))


# ---------- batterie dei dispositivi Bluetooth ----------
def device_type(name, cod):
    n = name.lower()
    major, minor = cod >> 8 & 31, cod >> 6 & 3
    if re.search(r"mouse|\bmx (master|anywhere|ergo)|trackball", n): return "mouse"
    if re.search(r"keyboard|tastiera|\bkeys\b|clavier|teclado|tastatur|folio", n): return "keyboard"
    if re.search(r"controller|gamepad|xbox|dualsense|dualshock|joy-con", n): return "pad"
    if re.search(r"buds|pods|head|cuffi|earphone|auricolar|\bw[hf]-|beats|bose|jabra|speaker|soundcore", n): return "audio"
    if major == 5: return "keyboard" if minor == 1 else "mouse" if minor == 2 else "other"
    return "audio" if major == 4 else "phone" if major == 2 else "other"


def bluetooth_batteries():
    """Livello che Windows riceve dai dispositivi Bluetooth collegati: [{name, percent, type}]"""
    if not WIN:
        return []
    KEYS = {"battery": ("104ea319-6ee2-4701-bd47-8ddbf425bbe5", 2), "box": ("8c7ed206-3f8a-4827-b3ab-ae9e1faefc6c", 2),
            "name": ("a45c254e-df1c-4efd-8020-67d146a850e0", 14), "on": ("83da6326-97a6-4088-9453-a1923f573b29", 15),
            "cod": ("2bd67d8b-8beb-48d5-87e0-6cda3428040a", 10)}
    keys = {k: PKEY(GUID(g), n) for k, (g, n) in KEYS.items()}

    def prop(node, k):
        kind, size = W.ULONG(), W.ULONG(0)
        cfg.CM_Get_DevNode_PropertyW(node, ctypes.byref(keys[k]), ctypes.byref(kind), None, ctypes.byref(size), 0)
        if not size.value:
            return None
        b = ctypes.create_string_buffer(size.value)
        return b.raw if cfg.CM_Get_DevNode_PropertyW(node, ctypes.byref(keys[k]), ctypes.byref(kind), b, ctypes.byref(size), 0) == 0 else None
    boxes = {}
    for enum in ("BTHENUM", "BTHLE", "BTHLEDEVICE", "BTHHFENUM"):
        n = W.ULONG()
        if cfg.CM_Get_Device_ID_List_SizeW(ctypes.byref(n), enum, 0x101) or n.value < 2:
            continue
        b = ctypes.create_unicode_buffer(n.value)
        if cfg.CM_Get_Device_ID_ListW(enum, b, n, 0x101):
            continue
        for ident in b[:].split("\0"):
            node = W.DWORD()
            if not ident or cfg.CM_Locate_DevNodeW(ctypes.byref(node), ident, 0):
                continue
            box = prop(node, "box") or ident.encode()
            d = boxes.setdefault(box, {"name": "", "percent": None, "on": None, "cod": 0, "main": False})
            v = prop(node, "battery")
            if v and v[0] <= 100:
                d["percent"] = v[0]
            main = "\\DEV_" in ident.upper()  # il nodo del dispositivo intero, col nome vero
            v = prop(node, "name")
            if v and (main or not d["name"]) and not (d["main"] and not main):
                d["name"], d["main"] = v.decode("utf-16-le", "ignore").rstrip("\0"), main
            v = prop(node, "on")
            if v and main:
                d["on"] = v[0] != 0
            v = prop(node, "cod")
            if v and len(v) >= 4:
                d["cod"] = int.from_bytes(v[:4], "little")
    return sorted(({"name": d["name"], "percent": d["percent"], "type": device_type(d["name"], d["cod"])}
                   for d in boxes.values() if d["percent"] is not None and d["on"] is not False and d["name"]), key=lambda d: d["name"].lower())
