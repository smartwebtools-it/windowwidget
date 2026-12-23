"""Window Widget - configurazione, dati di sistema, meteo e funzioni di Windows."""
import json, os, sys, threading, time, urllib.parse, urllib.request, uuid
from collections import deque

import psutil
import i18n
from PySide6.QtCore import QObject, QTimer, Signal

APP = "Window Widget"
VERSION = "1.0.0"
WIN = sys.platform == "win32"


# ---------- configurazione ----------
class Config:
    def __init__(self, folder=None):
        base = folder or os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~/.config"), "WindowWidget")
        os.makedirs(base, exist_ok=True)
        self.path = os.path.join(base, "config.json")
        self.data = {"welcomed": False, "lang": "it", "locked": False, "autostart": True, "tray_hint": False, "widgets": []}
        try:
            with open(self.path, encoding="utf-8") as f:
                saved = json.load(f)
            if not isinstance(saved, dict):
                raise ValueError("formato non valido")
            self.data.update(saved)
        except FileNotFoundError:
            pass
        except (OSError, ValueError):
            try:  # file rovinato: ne tengo una copia e riparto da zero
                os.replace(self.path, self.path + ".rovinato")
            except OSError:
                pass
        ws = self.data.get("widgets")
        self.data["widgets"] = [w for w in ws if isinstance(w, dict) and w.get("kind")] if isinstance(ws, list) else []

    def save(self):
        tmp = self.path + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=1)
            os.replace(tmp, self.path)
        except OSError:
            pass


def new_id():
    return uuid.uuid4().hex[:8]


# ---------- CPU, RAM e batteria ----------
class System(QObject):
    tick = Signal()

    def __init__(self):
        super().__init__()
        self.cpu, self.ram, self.battery = 0.0, None, None
        self.cpu_hist, self.ram_hist = deque([0.0] * 60, 60), deque([0.0] * 60, 60)
        psutil.cpu_percent()
        self.sample()
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self._run)
        self._arm()

    def _arm(self):  # allineato al cambio del secondo, cosi' l'orologio e' preciso
        self.timer.start(1000 - int(time.time() * 1000) % 1000 + 8)

    def _run(self):
        self.sample()
        self._arm()
        self.tick.emit()

    def sample(self):
        self.cpu = psutil.cpu_percent()
        self.ram = psutil.virtual_memory()
        self.cpu_hist.append(self.cpu)
        self.ram_hist.append(self.ram.percent)
        try:
            self.battery = psutil.sensors_battery()
        except Exception:
            self.battery = None


# ---------- meteo (Open-Meteo, senza chiave) ----------
def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": f"WindowWidget/{VERSION}"})
    with urllib.request.urlopen(req, timeout=12) as r:
        return json.loads(r.read().decode("utf-8"))


def search_city(name):
    q = urllib.parse.urlencode({"name": name, "count": 6, "language": i18n.lang(), "format": "json"})
    out = []
    for r in get_json("https://geocoding-api.open-meteo.com/v1/search?" + q).get("results") or []:
        where = ", ".join(x for x in (r.get("admin1"), r.get("country")) if x and x != r["name"])
        out.append({"name": r["name"], "where": where, "lat": round(r["latitude"], 3), "lon": round(r["longitude"], 3)})
    return out


def parse_forecast(d):
    c, day = d["current"], d["daily"]
    return {
        "temp": c["temperature_2m"], "feels": c["apparent_temperature"], "hum": c["relative_humidity_2m"],
        "wind": c["wind_speed_10m"], "code": int(c["weather_code"]), "day": bool(c["is_day"]),
        "days": [{"date": a, "code": int(b), "max": x, "min": n} for a, b, x, n in
                 zip(day["time"], day["weather_code"], day["temperature_2m_max"], day["temperature_2m_min"])],
        "at": time.time(),
    }


class Weather(QObject):
    changed = Signal()
    _done = Signal(str, object)
    EVERY, RETRY = 15 * 60, 60

    def __init__(self):
        super().__init__()
        self.data, self.next, self.busy, self.failed = {}, {}, set(), set()
        self._done.connect(self._store)

    @staticmethod
    def key(city):
        return f"{city['lat']},{city['lon']}"

    def get(self, city):
        k = self.key(city)
        if k not in self.busy and time.time() >= self.next.get(k, 0):
            self.busy.add(k)
            threading.Thread(target=self._fetch, args=(k, city), daemon=True).start()
        return self.data.get(k), k in self.failed

    def _fetch(self, k, city):
        q = urllib.parse.urlencode({
            "latitude": city["lat"], "longitude": city["lon"], "timezone": "auto", "forecast_days": 5,
            "current": "temperature_2m,apparent_temperature,relative_humidity_2m,is_day,weather_code,wind_speed_10m",
            "daily": "weather_code,temperature_2m_max,temperature_2m_min"}, safe=",")
        try:
            res = parse_forecast(get_json("https://api.open-meteo.com/v1/forecast?" + q))
        except Exception:
            res = None
        self._done.emit(k, res)

    def _store(self, k, res):
        self.busy.discard(k)
        self.next[k] = time.time() + (self.EVERY if res else self.RETRY)
        if res:
            self.data[k] = res
            self.failed.discard(k)
        else:
            self.failed.add(k)
        self.changed.emit()


def weather_kind(code):
    """codice WMO -> (disegno, descrizione)"""
    if code == 0: return "clear", "Sereno"
    if code == 1: return "partly", "Quasi sereno"
    if code == 2: return "partly", "Poco nuvoloso"
    if code == 3: return "cloud", "Coperto"
    if code in (45, 48): return "fog", "Nebbia"
    if code in (56, 57, 66, 67): return "rain", "Pioggia gelata"
    if 51 <= code <= 55: return "rain", "Pioviggine"
    if code in (61, 80): return "rain", "Pioggia debole"
    if code in (63, 81): return "rain", "Pioggia"
    if code in (65, 82): return "rain", "Pioggia forte"
    if 71 <= code <= 77 or code in (85, 86): return "snow", "Neve"
    if code >= 95: return "storm", "Temporale"
    return "cloud", "Nuvoloso"


# ---------- Windows: avvio automatico e posto sul desktop ----------
RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"


def set_autostart(on):
    if not (WIN and getattr(sys, "frozen", False)):
        return
    import winreg
    try:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN) as k:
            if on:
                winreg.SetValueEx(k, "WindowWidget", 0, winreg.REG_SZ, f'"{sys.executable}" --background')
            else:
                try:
                    winreg.DeleteValue(k, "WindowWidget")
                except FileNotFoundError:
                    pass
    except OSError:
        pass


if WIN:
    import ctypes
    from ctypes import wintypes
    _u = ctypes.WinDLL("user32")
    _u.GetForegroundWindow.restype = wintypes.HWND
    _u.GetWindow.argtypes, _u.GetWindow.restype = [wintypes.HWND, wintypes.UINT], wintypes.HWND
    _u.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    _u.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND] + [ctypes.c_int] * 4 + [wintypes.UINT]
    _BOTTOM, _TOPMOST, _NOTOPMOST = 1, wintypes.HWND(-1), wintypes.HWND(-2)
    _FLAGS = 0x0001 | 0x0002 | 0x0010 | 0x0200  # NOSIZE NOMOVE NOACTIVATE NOOWNERZORDER

    def send_bottom(hwnd):
        _u.SetWindowPos(hwnd, _NOTOPMOST, 0, 0, 0, 0, _FLAGS)
        _u.SetWindowPos(hwnd, _BOTTOM, 0, 0, 0, 0, _FLAGS)

    def send_top(hwnd):
        _u.SetWindowPos(hwnd, _TOPMOST, 0, 0, 0, 0, _FLAGS)

    def desktop_foreground():
        """HWND del desktop se e' lui la finestra attiva, altrimenti None."""
        h = _u.GetForegroundWindow()
        if not h:
            return None
        b = ctypes.create_unicode_buffer(64)
        _u.GetClassNameW(h, b, 64)
        return h if b.value in ("WorkerW", "Progman") else None

    def is_below(hwnd, other):
        """True se hwnd sta sotto other nell'ordine delle finestre."""
        h, n = _u.GetWindow(other, 2), 0
        while h and n < 3000:
            if h == hwnd:
                return True
            h, n = _u.GetWindow(h, 2), n + 1
        return False
else:
    def send_bottom(hwnd): pass
    def send_top(hwnd): pass
    def desktop_foreground(): return None
    def is_below(hwnd, other): return False
