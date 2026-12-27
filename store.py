"""Window Widget - Widget Store: elenco su GitHub, scaricamento, controllo e caricamento dei widget aggiuntivi."""
import base64, hashlib, importlib.util, json, os, re, shutil, sys, threading, urllib.request

from PySide6.QtCore import QObject, Qt, Signal

import core, i18n
from core import WIN

BASE = "https://raw.githubusercontent.com/smartwebtools-it/windowwidget-store/main/"
GOOD_ID = re.compile(r"[a-z][a-z0-9_]{1,30}")
GOOD_FILE = re.compile(r"[a-z0-9_]+/[A-Za-z0-9_.-]+")


def fetch(path, limit=8_000_000):
    req = urllib.request.Request(BASE + path, headers={"User-Agent": f"WindowWidget/{core.VERSION}"})
    with urllib.request.urlopen(req, timeout=15) as r:
        d = r.read(limit + 1)
    if len(d) > limit:
        raise ValueError("file troppo grande")
    return d


def valid(a):
    """Una riga dell'elenco si usa solo se e' scritta come ci si aspetta."""
    return (isinstance(a, dict) and GOOD_ID.fullmatch(str(a.get("id"))) and GOOD_FILE.fullmatch(str(a.get("file")))
            and re.fullmatch(r"[0-9a-f]{64}", str(a.get("sha256"))) and re.fullmatch(r"\d+\.\d+\.\d+", str(a.get("version")))
            and isinstance(a.get("name"), dict) and isinstance(a.get("desc"), dict) and "it" in a["name"] and "it" in a["desc"])


def local(d):
    """Il testo dell'elenco nella lingua scelta."""
    return d.get(i18n.lang()) or d["it"]


class Store(QObject):
    changed = Signal()
    installed = Signal(str)
    _raw = Signal(str, str)

    def __init__(self, folder):
        super().__init__()
        self.folder = folder
        self.items, self.state, self.busy, self.bad, self.pics, self.asked = [], "", set(), set(), {}, set()
        self.have = {}  # id -> versione scaricata
        self._raw.connect(self._relay, Qt.QueuedConnection)

    def _relay(self, what, arg): getattr(self, what).emit(*([arg] if arg else []))

    # elenco e anteprime
    def refresh(self):
        if self.state != "loading":
            self.state = "loading"
            self.changed.emit()
            threading.Thread(target=self._refresh, daemon=True).start()

    def _refresh(self):
        try:
            rows = json.loads(fetch("index.json", 1_000_000).decode("utf-8"))["widgets"]
            self.items, self.state = [a for a in rows if valid(a)], "ok"
        except Exception:
            self.state = "error"
        self._raw.emit("changed", "")

    def picture(self, a):
        """I byte dell'anteprima, o None finche' non arriva."""
        path = str(local(a["preview"])) if isinstance(a.get("preview"), dict) and "it" in a["preview"] else ""
        if GOOD_FILE.fullmatch(path) and path not in self.asked:
            self.asked.add(path)

            def run():
                try:
                    self.pics[path] = fetch(path)
                    self._raw.emit("changed", "")
                except Exception:
                    self.asked.discard(path)
            threading.Thread(target=run, daemon=True).start()
        return self.pics.get(path)

    def too_new(self, a): return core.newer(str(a.get("min", "0.0.0")))

    def newer(self, a): return a["id"] in self.have and core.newer(a["version"], self.have[a["id"]])

    # scaricamento
    def get(self, a):
        if a["id"] not in self.busy:
            self.busy.add(a["id"])
            self.bad.discard(a["id"])
            self.changed.emit()
            threading.Thread(target=self._get, args=(a,), daemon=True).start()

    def _get(self, a):
        try:
            self.save(a, fetch(a["file"]))
        except Exception:
            self.bad.add(a["id"])
            self.busy.discard(a["id"])
            self._raw.emit("changed", "")
            return
        self.busy.discard(a["id"])
        self._raw.emit("installed", a["id"])

    def save(self, a, code):
        if hashlib.sha256(code).hexdigest() != a["sha256"]:
            raise ValueError("file non integro")
        d = os.path.join(self.folder, a["id"])
        os.makedirs(d, exist_ok=True)
        for name, data in (("widget.py", code), ("info.json", json.dumps({"id": a["id"], "version": a["version"], "sha256": a["sha256"]}).encode())):
            with open(os.path.join(d, name + ".tmp"), "wb") as f:
                f.write(data)
        for name in ("widget.py", "info.json"):
            os.replace(os.path.join(d, name + ".tmp"), os.path.join(d, name))

    def downloaded(self):
        try:
            return sorted(n for n in os.listdir(self.folder) if GOOD_ID.fullmatch(n))
        except OSError:
            return []

    def load(self, i):
        """Il modulo del widget gia' scaricato. Se il file e' rovinato solleva un errore."""
        d = os.path.join(self.folder, i)
        with open(os.path.join(d, "info.json"), encoding="utf-8") as f:
            info = json.load(f)
        path = os.path.join(d, "widget.py")
        with open(path, "rb") as f:
            if hashlib.sha256(f.read()).hexdigest() != info["sha256"]:
                raise ValueError("file non integro")
        spec = importlib.util.spec_from_file_location("ww_" + i, path)
        m = importlib.util.module_from_spec(spec)
        keep, sys.dont_write_bytecode = sys.dont_write_bytecode, True
        try:
            spec.loader.exec_module(m)
        finally:
            sys.dont_write_bytecode = keep
        if m.KIND.id != i:
            raise ValueError("nome diverso dall'elenco")
        i18n.TEXTS.update({k: v for k, v in getattr(m, "TEXTS", {}).items() if k not in i18n.TEXTS})
        self.have[i] = info["version"]
        return m

    def drop(self, i):
        self.have.pop(i, None)
        shutil.rmtree(os.path.join(self.folder, i), ignore_errors=True)


# ---------- password: cifrate da Windows, leggibili solo da questo utente su questo PC ----------
def _dpapi(data, seal):
    import ctypes
    from ctypes import wintypes

    class Blob(ctypes.Structure):
        _fields_ = [("n", wintypes.DWORD), ("p", ctypes.c_void_p)]
    buf = ctypes.create_string_buffer(data, len(data))
    a, b = Blob(len(data), ctypes.cast(buf, ctypes.c_void_p)), Blob()
    c = ctypes.WinDLL("crypt32")
    f = c.CryptProtectData if seal else c.CryptUnprotectData
    f.argtypes = [ctypes.c_void_p] * 5 + [wintypes.DWORD, ctypes.c_void_p]
    if not f(ctypes.byref(a), None, None, None, None, 1, ctypes.byref(b)):
        raise OSError("cifratura non riuscita")
    try:
        return ctypes.string_at(b.p, b.n)
    finally:
        k = ctypes.WinDLL("kernel32")
        k.LocalFree.argtypes = [ctypes.c_void_p]
        k.LocalFree(b.p)


def seal(s):
    if not WIN:
        raise OSError("solo su Windows")
    return base64.b64encode(_dpapi(s.encode("utf-8"), True)).decode()


def unseal(s):
    return _dpapi(base64.b64decode(s), False).decode("utf-8") if WIN else ""
