"""Window Widget - musica in ascolto, volume delle app e dischi. Ognuno lavora in un suo filo, solo se serve."""
import os, queue, random, threading, time
from datetime import date

import psutil
from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtGui import QGuiApplication

import i18n
from core import WIN, get_json


class Source(QObject):
    changed = Signal()
    _raw = Signal()

    def __init__(self):
        super().__init__()
        self.data, self.error, self.on = None, "", False
        self.todo, self.thread = queue.Queue(), None
        self._raw.connect(self._relay, Qt.QueuedConnection)  # il resto del programma vive in un altro filo

    def _relay(self): self.changed.emit()

    def want(self, on):
        """Si accende quando sul desktop c'e' un widget che lo usa, si spegne quando non serve piu'."""
        if on and not self.on:
            self.on = True
            self.thread = threading.Thread(target=self._guard, daemon=True)
            self.thread.start()
        elif not on and self.on:
            self.on = False
            self.todo.put(None)

    def alive(self):
        return self.on and self.thread is threading.current_thread()

    def send(self, *what):
        self.todo.put(what)

    def push(self, data, error=""):
        self.data, self.error = data, error
        try:
            self._raw.emit()
        except RuntimeError:
            pass  # programma in chiusura

    def wait(self, seconds):
        """Aspetta un comando fino al prossimo giro."""
        try:
            return self.todo.get(timeout=seconds)
        except queue.Empty:
            return None

    def _guard(self):
        while self.alive():
            try:
                self.run()
            except Exception as e:
                self.push(None, repr(e))
                time.sleep(3)

    def run(self):
        pass


# ---------- dischi ----------
def volume_name(root):
    if not WIN:
        return ""
    import ctypes
    b = ctypes.create_unicode_buffer(261)
    ctypes.windll.kernel32.GetVolumeInformationW(root, b, 261, None, None, None, None, 0)
    return b.value


class Disks(Source):
    def run(self):
        while self.alive():
            out = []
            for p in psutil.disk_partitions(all=False):
                if "cdrom" in p.opts or not p.fstype:
                    continue
                try:
                    u = psutil.disk_usage(p.mountpoint)
                except OSError:
                    continue
                if u.total:
                    out.append({"id": p.mountpoint.rstrip("\\") or "/", "name": volume_name(p.mountpoint),
                                "total": u.total, "free": u.free, "used": u.total - u.free})
            self.push(out)
            self.wait(10)


# ---------- batterie dei dispositivi ----------
class Devices(Source):
    def run(self):
        from shell import bluetooth_batteries
        while self.alive():
            self.push(bluetooth_batteries())
            self.wait(20)


# ---------- appunti ----------
class Clips(QObject):
    """Le ultime cose copiate. Restano solo in memoria: niente su disco, e spariscono chiudendo il programma."""
    changed = Signal()
    MAX = 40
    SECRET = ("ExcludeClipboardContentFromMonitorProcessing", "Clipboard Viewer Ignore")

    def __init__(self):
        super().__init__()
        self.data, self.error, self.on, self.paused, self.board = [], "", False, False, None
        self.later = QTimer(self, singleShot=True, interval=120)  # chi ha copiato deve prima finire
        self.later.timeout.connect(self.read)

    def want(self, on):
        if on and not self.on:
            self.board = QGuiApplication.clipboard()
            self.board.dataChanged.connect(self.later.start)
        elif not on and self.on:
            self.board.dataChanged.disconnect(self.later.start)
            self.data = []
        self.on = on

    def secret(self, m):
        """I gestori di password segnano cosi' quello che non va conservato."""
        for f in m.formats():
            if any(x in f for x in self.SECRET):
                return True
            if "CanIncludeInClipboardHistory" in f and not any(bytes(m.data(f).data())[:4]):
                return True
        if WIN:
            import ctypes
            u = ctypes.windll.user32
            return any(u.IsClipboardFormatAvailable(u.RegisterClipboardFormatW(x)) for x in self.SECRET)
        return False

    def read(self):
        if self.paused or not self.on:
            return
        m = self.board.mimeData()
        if not m or self.secret(m):
            return
        if m.hasText() and m.text().strip():
            new = {"text": m.text()[:200000]}
        elif m.hasImage():
            im = self.board.image()
            if im.isNull():
                return
            new = {"image": im, "small": im.scaled(160, 90, Qt.KeepAspectRatio, Qt.SmoothTransformation), "size": (im.width(), im.height())}
        else:
            return
        same = lambda a: a["text"] == new["text"] if "text" in a and "text" in new else "image" in a and "image" in new and a["image"] == new["image"]
        self.data = [new] + [a for a in self.data if not same(a)]
        images = [a for a in self.data if "image" in a][8:]  # le immagini pesano: solo le ultime otto
        self.data = [a for a in self.data if not any(a is b for b in images)][:self.MAX]
        self.changed.emit()

    def copy(self, a):
        self.board.setText(a["text"]) if "text" in a else self.board.setImage(a["image"])


# ---------- musica (i controlli multimediali di Windows: Spotify, browser, lettori...) ----------
class Media(Source):
    def run(self):
        if not WIN:
            self.push({}, "")
            while self.alive():
                self.wait(1)
            return
        import asyncio
        from winrt.runtime import ApartmentType, init_apartment
        init_apartment(ApartmentType.MULTI_THREADED)
        asyncio.run(self.loop())

    async def loop(self):
        import asyncio
        from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as Manager
        manager = await Manager.request_async()
        key, cover, tries = None, None, 0
        while self.alive():
            s = manager.get_current_session()
            data = {}
            if s:
                try:
                    p, info = await s.try_get_media_properties_async(), s.get_playback_info()
                    k = (s.source_app_user_model_id, p.title, p.artist)
                    if k != key:
                        key, cover, tries = k, None, 0
                    if cover is None and tries < 6:  # la copertina spesso arriva un attimo dopo il titolo
                        tries += 1
                        cover = await self.cover(p.thumbnail)
                    c = info.controls
                    data = {"title": p.title or "", "artist": p.artist or p.album_artist or "", "cover": cover,
                            "playing": int(info.playback_status) == 4, "next": c.is_next_enabled,
                            "prev": c.is_previous_enabled, "stop": c.is_stop_enabled or c.is_pause_enabled}
                except OSError:  # il lettore si e' chiuso proprio adesso
                    data = {}
            self.push(data)
            cmd = await asyncio.to_thread(self.wait, 1.0)
            while cmd and s:
                try:
                    if cmd[0] == "toggle":
                        await s.try_toggle_play_pause_async()
                    elif cmd[0] == "next":
                        await s.try_skip_next_async()
                    elif cmd[0] == "prev":
                        await s.try_skip_previous_async()
                    elif cmd[0] == "stop" and not await s.try_stop_async():
                        await s.try_pause_async()  # alcune app non hanno lo stop
                except OSError:
                    pass
                await asyncio.sleep(.25)
                cmd = None if self.todo.empty() else self.todo.get()

    @staticmethod
    async def cover(ref):
        if not ref:
            return None
        from winrt.windows.storage.streams import Buffer, InputStreamOptions
        try:
            st = await ref.open_read_async()
            size = min(st.size, 8_000_000)
            if not size:
                return None
            b = await st.read_async(Buffer(size), size, InputStreamOptions.READ_AHEAD)
            return bytes(memoryview(b))[:b.length] or None
        except (OSError, TypeError, ValueError):
            return None


# ---------- volume di ogni app ----------
def app_name(exe):
    """Il nome leggibile scritto dentro il programma, per esempio «Google Chrome»."""
    import ctypes
    from ctypes import wintypes
    v = ctypes.windll.version
    n = v.GetFileVersionInfoSizeW(exe, None)
    if n:
        b = ctypes.create_string_buffer(n)
        p, size = ctypes.c_void_p(), wintypes.UINT()
        if v.GetFileVersionInfoW(exe, 0, n, b) and v.VerQueryValueW(b, "\\VarFileInfo\\Translation", ctypes.byref(p), ctypes.byref(size)) and size.value >= 4:
            lang, code = ctypes.cast(p, ctypes.POINTER(wintypes.WORD * 2)).contents
            if v.VerQueryValueW(b, f"\\StringFileInfo\\{lang:04x}{code:04x}\\FileDescription", ctypes.byref(p), ctypes.byref(size)) and size.value > 1:
                s = ctypes.wstring_at(p.value, size.value).split("\0")[0].strip()
                if s:
                    return s
    return os.path.splitext(os.path.basename(exe))[0]


class Mixer(Source):
    def run(self):
        if not WIN:
            self.push([])
            while self.alive():
                self.wait(1)
            return
        import sys
        sys.coinit_flags = 0  # stessa modalita' anche per l'inizializzazione fatta da comtypes
        import comtypes
        comtypes.CoInitializeEx(comtypes.COINIT_MULTITHREADED)
        try:
            self.loop()
        finally:
            comtypes.CoUninitialize()

    def loop(self):
        from pycaw.pycaw import AudioUtilities
        names = {}
        while self.alive():
            apps, vols, err = {}, {}, ""
            try:
                sessions = AudioUtilities.GetAllSessions()
            except Exception as e:  # nessuna uscita audio collegata
                sessions, err = [], repr(e)
            for s in sessions:
                try:
                    if s.State == 2:
                        continue
                    pid, exe = s.ProcessId, ""
                    if pid:
                        try:
                            exe = psutil.Process(pid).exe()
                        except psutil.AccessDenied:
                            exe = ""
                        except psutil.Error:
                            continue
                    k = exe.lower() or f"pid{pid}"
                    if k not in names:
                        names[k] = app_name(exe) if exe else ("" if not pid else psutil.Process(pid).name())
                    v = s.SimpleAudioVolume
                    a = apps.setdefault(k, {"id": k, "exe": exe, "name": names[k], "vol": 0.0, "mute": True})
                    a["vol"] = max(a["vol"], v.GetMasterVolume())
                    a["mute"] = a["mute"] and bool(v.GetMute())
                    vols.setdefault(k, []).append(v)
                except Exception:
                    continue
            self.push(sorted(apps.values(), key=lambda a: (not a["name"], a["name"].lower())), err)
            end = time.monotonic() + 1
            while self.alive() and (left := end - time.monotonic()) > 0:
                cmd = self.wait(left)
                if cmd:
                    what, k, x = cmd
                    for v in vols.get(k, []):
                        try:
                            if what == "vol":
                                v.SetMasterVolume(max(0.0, min(1.0, x)), None)
                                if x > 0:
                                    v.SetMute(0, None)
                            else:
                                v.SetMute(int(x), None)
                        except Exception:
                            pass


# ---------- accadde oggi ----------
class Today(Source):
    """I fatti storici del giorno da Wikipedia, nella lingua scelta. data: {giorno, lingua, facts: [{year, text, url}]}."""

    @staticmethod
    def pick(rows):
        """Prima i fatti raccontati in poche parole, sparsi nel tempo; l'ordine e' lo stesso per tutto il giorno."""
        out = []
        for a in rows:
            s = " ".join(str(a.get("text") or "").split())
            if s and isinstance(a.get("year"), int):
                urls = [p.get("content_urls", {}).get("desktop", {}).get("page", "") for p in a.get("pages") or []]
                out.append({"year": a["year"], "text": s[:1].upper() + s[1:], "url": next((u for u in urls if u.startswith("https://")), "")})
        random.Random(len(out)).shuffle(out)
        return sorted(out, key=lambda a: (len(a["text"]) > 150, not a["url"]))[:30]

    def run(self):
        while self.alive():
            d, l = date.today(), i18n.lang()
            old = self.data or {}
            if (old.get("day"), old.get("lang")) != (d.isoformat(), l):
                try:
                    rows = get_json(f"https://{l}.wikipedia.org/api/rest_v1/feed/onthisday/events/{d.month:02d}/{d.day:02d}")["events"]
                    self.push({"day": d.isoformat(), "lang": l, "facts": self.pick(rows)})
                except (OSError, ValueError, KeyError) as e:
                    self.push(self.data, repr(e))
                    self.wait(60)
                    continue
            self.wait(20)
