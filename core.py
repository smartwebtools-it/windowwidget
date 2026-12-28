"""Window Widget - configurazione, dati di sistema, meteo e funzioni di Windows."""
import glob, hashlib, json, math, os, queue, shutil, struct, subprocess, sys, tempfile, threading, time, urllib.parse, urllib.request, uuid, wave
from collections import deque
from datetime import timedelta

import psutil
import i18n
from PySide6.QtCore import QObject, Qt, QTimer, Signal

APP = "Window Widget"
VERSION = "2.2.0"
WIN = sys.platform == "win32"


# ---------- configurazione ----------
class Config:
    def __init__(self, folder=None):
        base = folder or os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~/.config"), "WindowWidget")
        os.makedirs(base, exist_ok=True)
        self.path = os.path.join(base, "config.json")
        self.data = {"welcomed": False, "lang": "it", "locked": False, "autostart": True, "auto_update": False, "tray_hint": False, "seen": [], "widgets": []}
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
        self.down, self.up, self._net, self._net_at = 0.0, 0.0, {}, 0.0
        self.down_hist, self.up_hist = deque([0.0] * 60, 60), deque([0.0] * 60, 60)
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
        self.network()
        try:
            self.battery = psutil.sensors_battery()
        except Exception:
            self.battery = None


    def network(self):
        """Byte al secondo della scheda piu' attiva: sommarle conterebbe due volte VPN e macchine virtuali."""
        now, new = time.monotonic(), {}
        try:
            new = {k: (v.bytes_recv, v.bytes_sent) for k, v in psutil.net_io_counters(pernic=True).items()
                   if not k.lower().startswith(("lo", "loopback"))}
        except Exception:
            pass
        dt = now - self._net_at
        best = (0.0, 0.0)
        if self._net and 0 < dt < 10:
            for k, (a, b) in new.items():
                if k in self._net:
                    d = (max(0, a - self._net[k][0]) / dt, max(0, b - self._net[k][1]) / dt)
                    best = max(best, d, key=sum)
        self.down, self.up = best
        self._net, self._net_at = new, now
        self.down_hist.append(best[0])
        self.up_hist.append(best[1])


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
        out.append({"name": r["name"], "where": where, "lat": round(r["latitude"], 3), "lon": round(r["longitude"], 3),
                    "tz": r.get("timezone") or ""})
    return out


def parse_forecast(d):
    c, day, h = d["current"], d["daily"], d["hourly"]
    return {
        "uv": c.get("uv_index"), "shift": d.get("utc_offset_seconds", 0),
        "hours": [{"at": a, "temp": t, "code": int(k), "day": bool(y)} for a, t, k, y in
                  zip(h["time"], h["temperature_2m"], h["weather_code"], h["is_day"]) if t is not None and k is not None],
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

    def reload(self, city):
        """Aggiorna chiesto a mano."""
        self.next[self.key(city)] = 0
        self.get(city)

    def _fetch(self, k, city):
        q = urllib.parse.urlencode({
            "latitude": city["lat"], "longitude": city["lon"], "timezone": "auto", "forecast_days": 8, "timeformat": "iso8601",
            "current": "temperature_2m,apparent_temperature,relative_humidity_2m,is_day,weather_code,wind_speed_10m,uv_index",
            "hourly": "temperature_2m,weather_code,is_day",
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


# ---------- aggiornamenti ----------
REPO = "smartwebtools-it/windowwidget"
PAGE = f"https://github.com/{REPO}/releases/latest"


def newer(a, b=VERSION):
    try:
        n = lambda v: tuple(int(x) for x in v.lstrip("v").split("."))
        return n(a) > n(b)
    except ValueError:
        return False


def swap_exe(new, exe):
    """Windows lascia rinominare un programma aperto: il vecchio diventa .old, il nuovo prende il suo nome."""
    old = exe + ".old"
    if os.path.exists(old):
        os.remove(old)
    os.rename(exe, old)
    try:
        os.rename(new, exe)
    except OSError:
        os.rename(old, exe)
        raise


def start_exe(exe, *args):
    env = {**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"}
    subprocess.Popen([exe, *args], env=env, close_fds=True, cwd=os.path.dirname(exe))


def clean_old():
    def run():
        for _ in range(20):
            try:
                os.remove(sys.executable + ".old")
                return
            except FileNotFoundError:
                return
            except OSError:
                time.sleep(1)
    if WIN and getattr(sys, "frozen", False):
        threading.Thread(target=run, daemon=True).start()


class Updater(QObject):
    """Controlla una volta al giorno; scarica e sostituisce il programma solo quando si preme Aggiorna."""
    changed = Signal()
    ready = Signal()
    _raw = Signal(str)

    def __init__(self):
        super().__init__()
        self.version, self.url, self.sha, self.state = "", "", "", ""
        self._raw.connect(self._relay, Qt.QueuedConnection)
        self.timer = QTimer(self, interval=24 * 3600 * 1000)
        self.timer.timeout.connect(self.check)

    def _relay(self, what): getattr(self, what).emit()

    def begin(self):
        if WIN and getattr(sys, "frozen", False):
            self.timer.start()
            QTimer.singleShot(15000, self.check)

    def check(self):
        if self.state in ("checking", "loading"):
            return
        self.state = "checking"
        self.changed.emit()
        threading.Thread(target=self._check, daemon=True).start()

    def _check(self):
        try:
            d = get_json(f"https://api.github.com/repos/{REPO}/releases/latest")
            a = next(x for x in d["assets"] if x["name"] == "WindowWidget.exe")
            if newer(d["tag_name"]):
                self.version, self.url = d["tag_name"].lstrip("v"), a["browser_download_url"]
                self.sha = (a.get("digest") or "").removeprefix("sha256:")
                self.state = "new"
            else:
                self.state = "latest"
        except Exception:
            self.state = "error"
        self._raw.emit('changed')

    def auto(self):
        """Aggiornamento automatico all'accensione: se manca la rete si riprova per qualche minuto, poi si lascia stare."""
        self.tries = 6

        def step():
            if self.state == "new":
                self.changed.disconnect(step)
                self.install()
            elif self.state in ("latest", "failed") or self.tries <= 0:
                self.changed.disconnect(step)
            elif self.state == "error":
                self.tries -= 1
                QTimer.singleShot(45000, self.check)
        self.changed.connect(step)

    def install(self):
        if self.state == "loading" or not self.url:
            return
        self.state = "loading"
        self.changed.emit()
        threading.Thread(target=self._install, daemon=True).start()

    def _install(self):
        new = sys.executable + ".new"
        try:
            if not self.sha:
                raise ValueError("impronta mancante")
            h = hashlib.sha256()
            req = urllib.request.Request(self.url, headers={"User-Agent": f"WindowWidget/{VERSION}"})
            with urllib.request.urlopen(req, timeout=30) as r, open(new, "wb") as f:
                while b := r.read(1 << 18):
                    h.update(b)
                    f.write(b)
            if h.hexdigest() != self.sha:
                raise ValueError("file non integro")
            swap_exe(new, sys.executable)
        except Exception:
            try:
                os.remove(new)
            except OSError:
                pass
            self.state = "failed"
            self._raw.emit('changed')
            return
        self._raw.emit('ready')


# ---------- suoni (composti qui, nessun file esterno) ----------
RATE = 22050


def wav(name, make):
    """Scrive una volta sola un suono tra i file temporanei. make() restituisce i campioni."""
    path = os.path.join(tempfile.gettempdir(), f"WindowWidget-{name}.wav")
    if not os.path.isfile(path) or os.path.getsize(path) < 1000:
        buf = make()
        top = max(map(abs, buf)) or 1
        with wave.open(path + ".tmp", "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(b"".join(struct.pack("<h", int(v / top * 21000)) for v in buf))
        os.replace(path + ".tmp", path)
    return path


def tune(notes, length, fade=4.2):
    """Note come (frequenza, secondo in cui parte), con il timbro di un piccolo carillon."""
    buf = [0.0] * int(RATE * length)
    for f, t in notes:
        a = int(t * RATE)
        for i in range(min(int(RATE * 1.3), len(buf) - a)):
            x = i / RATE
            buf[a + i] += math.exp(-fade * x) * min(1, i / 60) * (
                math.sin(math.tau * f * x) + .35 * math.sin(math.tau * 2 * f * x) + .12 * math.sin(math.tau * 3 * f * x))
    return buf


def play(name, make):
    def run():
        try:
            p = wav(name, make)
            if WIN:
                import winsound
                winsound.PlaySound(p, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
        except Exception:
            pass
    threading.Thread(target=run, daemon=True).start()


def play_melody():
    play("timer", lambda: tune([(659, 0), (784, .18), (988, .36), (1319, .54), (988, .90), (1319, 1.08),
                                (659, 1.8), (784, 1.98), (988, 2.16), (1319, 2.34), (1175, 2.70), (1319, 2.88)], 4.4))


def play_chime():
    play("promemoria", lambda: tune([(784, 0), (988, .16), (1175, .32), (988, .9), (1175, 1.06)], 2.4))


def stop_melody():
    if WIN:
        import winsound
        winsound.PlaySound(None, 0)


class Voice:
    """La voce di Windows nella lingua scelta. Se quella lingua non ha una voce installata, resta in silenzio."""
    LANGS = {"it": ("410",), "en": ("409", "809"), "fr": ("40C",), "es": ("C0A", "40A", "80A"), "de": ("407",)}

    def __init__(self):
        self.todo, self.thread, self.error, self.used = queue.Queue(), None, "", ""

    def say(self, s, then=None):
        """then(vero o falso) arriva, da un altro filo, quando ha finito di parlare: vero se ha letto tutto."""
        if WIN:
            if not self.thread:
                self.thread = threading.Thread(target=self.run, daemon=True)
                self.thread.start()
            self.todo.put((i18n.lang(), s, then))
        elif then:
            then(False)

    def stop(self):
        if self.thread:
            self.todo.put(("", "", None))

    def find(self, make, lang):
        """Prima le voci nuove di Windows, poi quelle classiche."""
        for where in (r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech_OneCore\Voices", r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech\Voices"):
            for code in self.LANGS.get(lang, ()):
                try:
                    c = make("SAPI.SpObjectTokenCategory", dynamic=True)
                    c.SetId(where, False)
                    found = c.EnumerateTokens("Language=" + code)
                    if found.Count:
                        return found.Item(0)
                except Exception:
                    continue
        return None

    def run(self):
        then = None
        try:
            import comtypes, comtypes.client
            comtypes.CoInitialize()
            make = comtypes.client.CreateObject
            v, known = make("SAPI.SpVoice", dynamic=True), {}
            while True:
                lang, s, then = self.todo.get()
                if lang and lang not in known:
                    known[lang] = self.find(make, lang)
                if lang and not known[lang]:
                    self.used = ""
                    if then:
                        then(False)
                    continue
                if lang:
                    v.Voice = known[lang]
                    v.Rate = -2
                    self.used = known[lang].GetDescription()
                v.Speak(s, 19)  # senza aspettare, fermando la frase di prima, e leggendo il testo cosi' com'e'
                if then:
                    end = time.monotonic() + 90
                    while not (done := v.WaitUntilDone(100)) and self.todo.empty() and time.monotonic() < end:
                        pass
                    then(bool(done))
                    then = None
        except Exception as e:
            self.error, self.thread = repr(e), None
            if then:
                then(False)


class Ear:
    """Il microfono, solo quando serve: riconosce una frase tra quelle date, sul PC, e poi si spegne."""
    TAGS = {"it": "it-IT", "en": "en-US", "fr": "fr-FR", "es": "es-ES", "de": "de-DE"}

    def __init__(self, post):
        self.post, self.now, self.error, self.heard, self.ready = post, None, "", "", ""

    def stop(self):
        self.now = None

    def listen(self, phrases, back, seconds=8):
        """back(valore della frase, o None) nel filo della finestra."""
        me, lang = object(), i18n.lang()
        self.now = me
        self.error = self.heard = ""

        def run():
            res = None
            try:
                import asyncio
                from winrt.runtime import ApartmentType, init_apartment
                init_apartment(ApartmentType.MULTI_THREADED)
                res = asyncio.run(self.hear(phrases, seconds, me, lang))
            except Exception as e:
                self.error = repr(e)
            self.post(lambda r: back(r if self.now is me else None), res)
        threading.Thread(target=run, daemon=True).start()

    async def hear(self, phrases, seconds, me, lang):
        import asyncio
        from winrt.windows.globalization import Language
        from winrt.windows.media.speechrecognition import SpeechRecognitionListConstraint, SpeechRecognizer
        tags = [x.language_tag for x in SpeechRecognizer.supported_grammar_languages]
        tag = next((x for x in tags if x.lower() == self.TAGS[lang].lower()), None) or next((x for x in tags if x.lower().startswith(lang)), None)
        if not tag:
            raise LookupError(f"nessun riconoscimento per {lang}: {tags}")
        end = time.monotonic() + seconds
        with SpeechRecognizer(Language(tag)) as r:
            r.constraints.append(SpeechRecognitionListConstraint(list(phrases)))
            got = await r.compile_constraints_async()
            if int(got.status):
                raise RuntimeError(f"frasi non accettate: {int(got.status)}")
            r.timeouts.initial_silence_timeout = timedelta(seconds=seconds)
            r.timeouts.end_silence_timeout = timedelta(seconds=.6)
            self.ready = tag
            while self.now is me and time.monotonic() < end:
                task = asyncio.ensure_future(r.recognize_async())
                while not task.done() and self.now is me and time.monotonic() < end:
                    await asyncio.wait([task], timeout=.2)
                if not task.done():  # tempo finito, o si e' gia' risposto con il mouse
                    try:
                        await r.stop_recognition_async()
                    except OSError:
                        pass
                    await asyncio.wait([task], timeout=2)
                if not task.done() or task.cancelled():
                    return None
                x = task.result()
                self.heard += f"[{int(x.status)} {x.text} {int(x.confidence)}]"
                if int(x.status) == 0 and x.text:
                    value = next((v for k, v in phrases.items() if k.lower() == x.text.lower().strip(" .")), None)
                    if value and int(x.confidence) <= 1:  # sicuro o quasi
                        return value
                await asyncio.sleep(.05)
        return None


APP_ID = "SmartWebTools.WindowWidget"
APP_KEY = r"Software\Classes\AppUserModelId" + "\\" + APP_ID


class Toasts:
    """Le notifiche di Windows con un pulsante: restano finche' non si risponde. Se non si puo', fail() e se ne occupa l'icona."""

    def __init__(self, icon):
        self.icon, self.todo, self.live, self.thread, self.error, self.shown, self.said = icon, queue.Queue(), {}, None, "", 0, deque(maxlen=20)

    def show(self, key, words, button, act, fail, gone):
        if not WIN:
            return fail()
        if not self.thread:
            self.thread = threading.Thread(target=self.run, daemon=True)
            self.thread.start()
        self.todo.put((key, words, button, act, fail, gone))

    def hide(self, key):
        if self.thread:
            self.todo.put((key,))

    def run(self):
        """Sempre lo stesso filo: finche' e' vivo, i pulsanti delle notifiche rispondono."""
        fail = None
        try:
            import winreg
            from winrt.runtime import ApartmentType, init_apartment
            from winrt.windows.ui.notifications import ToastNotificationManager
            init_apartment(ApartmentType.MULTI_THREADED)
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, APP_KEY) as k:
                winreg.SetValueEx(k, "DisplayName", 0, winreg.REG_SZ, APP)
                winreg.SetValueEx(k, "IconUri", 0, winreg.REG_SZ, self.icon)
            sender = ToastNotificationManager.create_toast_notifier(APP_ID)
        except Exception as e:
            self.error, sender = repr(e), None
        while True:
            key, *rest = self.todo.get()
            try:
                if not rest:
                    t = self.live.pop(key, None)
                    if t:
                        sender.hide(t)
                    continue
                words, button, act, fail, gone = rest
                if not sender:
                    raise RuntimeError(self.error)
                try:
                    off = int(sender.setting)
                except OSError:  # la prima volta Windows non conosce ancora il programma
                    off = 0
                if off:
                    raise RuntimeError(f"notifiche spente: {off}")
                t = self.live[key] = self.make(key, words, button, act, fail, gone)
                sender.show(t)
                self.shown += 1
            except Exception as e:
                self.error = repr(e)
                if rest:
                    fail()

    def make(self, key, words, button, act, fail, gone):
        from xml.sax.saxutils import escape, quoteattr
        from winrt.windows.data.xml.dom import XmlDocument
        from winrt.windows.ui.notifications import ToastActivatedEventArgs, ToastNotification
        words = "".join(c for c in words if c >= " ")
        d = XmlDocument()
        d.load_xml('<toast scenario="reminder"><visual><binding template="ToastGeneric">'
                   f'<text>{escape(i18n.T("Promemoria"))}</text><text>{escape(words)}</text></binding></visual><audio silent="true"/><actions>'
                   f'<action content={quoteattr(button)} arguments="later" activationType="foreground"/>'
                   f'<action content={quoteattr(i18n.T("Ignora"))} arguments="ignore" activationType="foreground"/></actions></toast>')
        t = ToastNotification(d)

        def pressed(_, e):
            try:
                what = e.as_(ToastActivatedEventArgs).arguments
                self.said.append(what)
                if what == "later":
                    act()
                elif what == "ignore":
                    gone()
            except Exception as x:
                self.error = repr(x)

        def refused(_, e):
            self.error = f"notifica rifiutata: {e.error_code}"
            fail()
        def closed(_, e):
            try:
                why = int(e.reason)
                self.said.append(why)
                if key in self.live and why != 2:  # chiusa da chi la guarda (la X), non scaduta ne' tolta da noi
                    gone()
            except Exception as x:
                self.error = repr(x)
        t.add_activated(pressed)
        t.add_dismissed(closed)
        t.add_failed(refused)
        return t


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


# ---------- installazione ----------
def home_dir():
    """La cartella dei programmi dell'utente: non chiede l'amministratore e gli aggiornamenti restano automatici."""
    return os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "Programs", APP)


def home_exe(): return os.path.join(home_dir(), "WindowWidget.exe")
def shortcut(): return os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), r"Microsoft\Windows\Start Menu\Programs", APP + ".lnk")
def same(a, b): return os.path.normcase(os.path.realpath(a)) == os.path.normcase(os.path.realpath(b))
def is_installed(): return same(sys.executable, home_exe())


def installed_version():
    """Versione gia' installata nella cartella dei programmi, oppure una stringa vuota."""
    if not (WIN and os.path.isfile(home_exe())):
        return ""
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, APPS) as k:
            if same(winreg.QueryValueEx(k, "InstallLocation")[0], home_dir()):
                return str(winreg.QueryValueEx(k, "DisplayVersion")[0])
    except OSError:
        pass
    return ""


def close_others(wait=8):
    """Chiude le altre copie aperte di Window Widget (anche quelle vecchie nei Download). Le impostazioni sono gia' salvate."""
    mine = {os.getpid(), os.getppid()}  # l'exe e' fatto di due processi: quello che lo apre e il programma vero
    found = []
    for p in psutil.process_iter(["pid", "name"]):
        try:
            if p.info["pid"] not in mine and (p.info["name"] or "").lower().startswith("windowwidget") and p.username() == psutil.Process().username():
                found.append(p)
        except psutil.Error:
            pass
    ids = {p.pid for p in found}
    inner = []
    for p in found:
        try:
            if p.ppid() in ids:
                inner.append(p)
        except psutil.Error:
            pass
    for group in (inner, found):  # prima il programma, cosi' chi lo ha aperto fa pulizia e si chiude da solo
        for p in group:
            try:
                p.terminate()
            except psutil.Error:
                pass
        _, found = psutil.wait_procs(found, timeout=wait if group is inner and inner else 3)
        if not found:
            return


def make_shortcut():
    """Collegamento nel menu Start: senza, il programma nella sua cartella non si troverebbe."""
    import comtypes, comtypes.client
    from comtypes.persist import IPersistFile
    from comtypes.shelllink import IShellLinkW, ShellLink
    comtypes.CoInitialize()
    k = comtypes.client.CreateObject(ShellLink, interface=IShellLinkW)
    k.SetPath(home_exe())
    k.SetWorkingDirectory(home_dir())
    k.SetIconLocation(home_exe(), 0)
    k.SetDescription(APP)
    os.makedirs(os.path.dirname(shortcut()), exist_ok=True)
    k.QueryInterface(IPersistFile).Save(shortcut(), True)


def install():
    """Copia questo file nella cartella dei programmi. Se la copia fallisce, quello che c'era prima resta com'era."""
    exe, new = home_exe(), home_exe() + ".new"
    os.makedirs(home_dir(), exist_ok=True)
    shutil.copyfile(sys.executable, new)
    try:
        if os.path.getsize(new) != os.path.getsize(sys.executable):
            raise OSError("copia incompleta")
        close_others()
        if os.path.exists(exe):
            swap_exe(new, exe)
        else:
            os.rename(new, exe)
    except Exception:
        try:
            os.remove(new)
        except OSError:
            pass
        raise
    try:
        make_shortcut()
    except Exception:
        pass  # il programma funziona lo stesso
    return exe


def drop_origin(path):
    """Dopo un aggiornamento dalla versione che girava nei Download: il programma e' stato spostato, quindi il vecchio file si toglie."""
    name = os.path.basename(path).lower()
    if not (WIN and os.path.isabs(path) and name.startswith("windowwidget") and name.endswith(".exe")) or same(path, home_exe()):
        return

    def run():
        for f in (path, path + ".old"):
            for _ in range(20):
                try:
                    os.remove(f)
                    break
                except FileNotFoundError:
                    break
                except OSError:
                    time.sleep(1)
    threading.Thread(target=run, daemon=True).start()


# ---------- disinstallazione ----------
APPS = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\WindowWidget"


def register_app():
    """Fa comparire il programma in Impostazioni di Windows > App installate, con il suo «Disinstalla»."""
    if not (WIN and getattr(sys, "frozen", False)):
        return
    import winreg
    exe = sys.executable
    try:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, APPS) as k:
            for n, v in (("DisplayName", APP), ("DisplayVersion", VERSION), ("Publisher", "Smart Web Tools"), ("DisplayIcon", exe),
                         ("InstallLocation", os.path.dirname(exe)), ("URLInfoAbout", "https://smartwebtools.dev/software/"),
                         ("UninstallString", f'"{exe}" --uninstall'), ("QuietUninstallString", f'"{exe}" --uninstall --yes')):
                winreg.SetValueEx(k, n, 0, winreg.REG_SZ, v)
            for n, v in (("NoModify", 1), ("NoRepair", 1), ("EstimatedSize", os.path.getsize(exe) // 1024)):
                winreg.SetValueEx(k, n, 0, winreg.REG_DWORD, v)
    except OSError:
        pass


def remove_all(cfg):
    """Toglie avvio automatico, voce in App installate, impostazioni e il programma stesso. Nient'altro."""
    set_autostart(False)
    cfg.save = lambda: None  # da qui in poi non si riscrive piu' niente
    folder = os.path.dirname(cfg.path)
    if os.path.basename(folder) == "WindowWidget":
        shutil.rmtree(folder, ignore_errors=True)
    if isinstance(cfg.data.get("saver"), int):  # si rimette la soglia del risparmio energetico com'era
        saver_level(cfg.data["saver"])
    for f in glob.glob(os.path.join(glob.escape(tempfile.gettempdir()), "WindowWidget-*.wav")):
        try:
            os.remove(f)
        except OSError:
            pass
    if not (WIN and getattr(sys, "frozen", False)):
        return
    import winreg
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, APPS)
    except OSError:
        pass
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, APP_KEY)
    except OSError:
        pass
    try:
        os.remove(shortcut())
    except OSError:
        pass
    # un programma aperto non puo' cancellarsi: lo fa Windows appena si e' chiuso. La cartella si toglie solo se e' vuota
    env = {**os.environ, "WW_EXE": sys.executable, "WW_DIR": home_dir() if is_installed() else os.path.join(tempfile.gettempdir(), "WindowWidget-niente")}
    subprocess.Popen('cmd /d /c for /l %i in (1,1,60) do @if exist "%WW_EXE%" (ping -n 2 127.0.0.1 >nul & del /f /q "%WW_EXE%" "%WW_EXE%.old" 2>nul) & rd "%WW_DIR%" 2>nul',
                     env=env, cwd=tempfile.gettempdir(), creationflags=0x08000000, close_fds=True)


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

    def foreground():
        return _u.GetForegroundWindow()

    def desktop_foreground():
        """HWND del desktop se e' lui la finestra attiva, altrimenti None."""
        h = _u.GetForegroundWindow()
        if not h:
            return None
        b = ctypes.create_unicode_buffer(64)
        _u.GetClassNameW(h, b, 64)
        return h if b.value in ("WorkerW", "Progman") else None

    class _Idle(ctypes.Structure):
        _fields_ = [("size", wintypes.UINT), ("time", wintypes.DWORD)]

    def idle_seconds():
        """Da quanti secondi nessuno tocca mouse e tastiera."""
        a = _Idle(ctypes.sizeof(_Idle), 0)
        if not _u.GetLastInputInfo(ctypes.byref(a)):
            return 0.0
        now = ctypes.windll.kernel32.GetTickCount() & 0xFFFFFFFF
        return ((now - a.time) & 0xFFFFFFFF) / 1000

    class _Power(ctypes.Structure):
        _fields_ = [("ac", ctypes.c_ubyte), ("flag", ctypes.c_ubyte), ("pct", ctypes.c_ubyte), ("saver", ctypes.c_ubyte),
                    ("left", wintypes.DWORD), ("full", wintypes.DWORD)]

    def saver_on():
        a = _Power()
        return bool(ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(a)) and a.saver == 1)

    def saver_level(new=None):
        """La percentuale sotto cui Windows accende il risparmio energetico; con new la cambia. 100 vuol dire subito. None se non si puo'."""
        w, scheme, v = ctypes.WinDLL("powrprof"), ctypes.c_void_p(), wintypes.DWORD()
        group, item = (ctypes.create_string_buffer(uuid.UUID(x).bytes_le) for x in ("de830923-a562-41af-a086-e3a2c6bad2da", "e69653ca-cf7f-4f05-aa73-cb833fa90ad4"))
        if w.PowerGetActiveScheme(None, ctypes.byref(scheme)):
            return None
        try:
            if new is not None and (w.PowerWriteDCValueIndex(None, scheme, group, item, wintypes.DWORD(new)) or w.PowerSetActiveScheme(None, scheme)):
                return None
            return None if w.PowerReadDCValueIndex(None, scheme, group, item, ctypes.byref(v)) else v.value
        finally:
            ctypes.windll.kernel32.LocalFree(scheme)

    _u.IsWindow.argtypes = _u.IsWindowVisible.argtypes = _u.IsIconic.argtypes = [wintypes.HWND]
    _u.MonitorFromWindow.argtypes, _u.MonitorFromWindow.restype = [wintypes.HWND, wintypes.DWORD], wintypes.HMONITOR

    def monitors():
        return _u.GetSystemMetrics(80)

    def on_screen(hwnd):
        """False se Windows ha nascosto, ridotto a icona, distrutto o lasciato fuori da ogni monitor la finestra."""
        return bool(_u.IsWindow(hwnd) and _u.IsWindowVisible(hwnd) and not _u.IsIconic(hwnd) and _u.MonitorFromWindow(hwnd, 0))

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
    def foreground(): return None
    def desktop_foreground(): return None
    def is_below(hwnd, other): return False
    def monitors(): return 1
    def on_screen(hwnd): return True
    def idle_seconds(): return 0.0
    def saver_on(): return False
    def saver_level(new=None): return None
