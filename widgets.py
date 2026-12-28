"""Window Widget - i sei widget: opzioni e disegno. Tutte le misure sono a scala 1."""
import calendar, math, os, time
from datetime import date, datetime, timedelta

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QImage, QImageReader, QLinearGradient, QPainter, QPainterPath, QPen

import i18n
from core import saver_on, weather_kind
from i18n import T

INK, DIM, FAINT = QColor("#FFFFFF"), QColor(255, 255, 255, 165), QColor(255, 255, 255, 34)
RED = QColor("#E5343F")
ACCENTS = ["#4CA3FF", "#3DD6C6", "#5BD66F", "#F5C542", "#FF8A4C", "#FF6FA5", "#A78BFA", "#E6E9EF"]
FAMILY = ["Segoe UI", "Inter", "Open Sans"]
L, C, R = Qt.AlignLeft | Qt.AlignVCenter, Qt.AlignCenter, Qt.AlignRight | Qt.AlignVCenter


def font(px, weight=400):
    f = QFont()
    f.setFamilies(FAMILY)
    f.setPixelSize(px)
    f.setWeight(QFont.Weight(weight))
    return f


def text(p, x, y, w, h, s, px, weight=400, color=INK, align=L):
    f = font(px, weight)
    s = QFontMetricsF(f).elidedText(s, Qt.ElideRight, w + 1)
    p.setFont(f)
    p.setPen(color)
    p.drawText(QRectF(x, y, w, h), align, s)


def card(p, w, h, o, fill=None):
    c = QColor(fill or "#1F2126")
    c.setAlphaF(max(0.35, min(1.0, o.get("opacity", 92) / 100)))
    p.setPen(QPen(QColor(255, 255, 255, 30), 1))
    p.setBrush(c)
    p.drawRoundedRect(QRectF(0.5, 0.5, w - 1, h - 1), 12, 12)


def alpha(c, a):
    c = QColor(c)
    c.setAlpha(a)
    return c


def ring(p, cx, cy, r, value, color, width=9):
    box = QRectF(cx - r, cy - r, 2 * r, 2 * r)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(FAINT, width))
    p.drawEllipse(box)
    if value > 0:
        p.setPen(QPen(color, width, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(box, 90 * 16, -int(360 * 16 * min(value, 100) / 100))


def graph(p, x, y, w, h, hist, color):
    p.setPen(QPen(FAINT, 1))
    for i in range(3):
        yy = y + h * i / 2
        p.drawLine(QPointF(x, yy), QPointF(x + w, yy))
    vals = list(hist)
    pts = [QPointF(x + w * i / (len(vals) - 1), y + h - h * min(v, 100) / 100) for i, v in enumerate(vals)]
    line = QPainterPath(pts[0])
    for q in pts[1:]:
        line.lineTo(q)
    area = QPainterPath(line)
    area.lineTo(x + w, y + h)
    area.lineTo(x, y + h)
    g = QLinearGradient(0, y, 0, y + h)
    g.setColorAt(0, alpha(color, 110))
    g.setColorAt(1, alpha(color, 10))
    p.fillPath(area, g)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(color, 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPath(line)


# ---------- icone del meteo ----------
def _cloud(p, x, y, s, color):
    q = QPainterPath()
    q.setFillRule(Qt.WindingFill)
    q.addRoundedRect(QRectF(x, y + s * .30, s, s * .32), s * .16, s * .16)
    q.addEllipse(QRectF(x + s * .16, y + s * .10, s * .40, s * .40))
    q.addEllipse(QRectF(x + s * .42, y, s * .44, s * .50))
    p.fillPath(q, color)


def _sun(p, cx, cy, r):
    c = QColor("#FFC83D")
    p.setPen(QPen(c, r * .26, Qt.SolidLine, Qt.RoundCap))
    for i in range(8):
        a = math.pi * i / 4
        p.drawLine(QPointF(cx + math.cos(a) * r * 1.42, cy + math.sin(a) * r * 1.42),
                   QPointF(cx + math.cos(a) * r * 1.75, cy + math.sin(a) * r * 1.75))
    p.setPen(Qt.NoPen)
    p.setBrush(c)
    p.drawEllipse(QPointF(cx, cy), r, r)


def _moon(p, cx, cy, r):
    a, b = QPainterPath(), QPainterPath()
    a.addEllipse(QPointF(cx, cy), r, r)
    b.addEllipse(QPointF(cx + r * .5, cy - r * .35), r * .85, r * .85)
    p.fillPath(a.subtracted(b), QColor("#C9D6F5"))


def weather_icon(p, x, y, s, kind, day=True):
    star = _sun if day else _moon
    if kind == "clear":
        star(p, x + s / 2, y + s / 2, s * .27 if day else s * .38)
        return
    if kind == "partly":
        star(p, x + s * .62, y + s * .34, s * .17 if day else s * .24)
        _cloud(p, x + s * .06, y + s * .36, s * .78, QColor("#E3E8F0"))
        return
    if kind == "cloud":
        _cloud(p, x + s * .28, y + s * .12, s * .66, QColor("#8D98A9"))
        _cloud(p, x + s * .04, y + s * .30, s * .80, QColor("#D5DCE6"))
        return
    _cloud(p, x + s * .08, y + s * .10, s * .84, QColor("#C3CCD9"))
    if kind == "fog":
        p.setPen(QPen(QColor("#C3CCD9"), s * .06, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(x + s * .16, y + s * .74), QPointF(x + s * .84, y + s * .74))
        p.drawLine(QPointF(x + s * .28, y + s * .88), QPointF(x + s * .72, y + s * .88))
    elif kind == "rain":
        p.setPen(QPen(QColor("#4CA3FF"), s * .07, Qt.SolidLine, Qt.RoundCap))
        for i in range(3):
            xx = x + s * (.32 + .20 * i)
            p.drawLine(QPointF(xx, y + s * .72), QPointF(xx - s * .07, y + s * .90))
    elif kind == "snow":
        p.setPen(Qt.NoPen)
        p.setBrush(INK)
        for i in range(3):
            p.drawEllipse(QPointF(x + s * (.30 + .20 * i), y + s * (.76 if i % 2 else .86)), s * .045, s * .045)
    elif kind == "storm":
        q = QPainterPath(QPointF(x + s * .54, y + s * .60))
        for a, b in ((.36, .82), (.49, .82), (.43, .99), (.66, .74), (.52, .74), (.60, .60)):
            q.lineTo(x + s * a, y + s * b)
        p.fillPath(q, QColor("#FFC83D"))


# ---------- i widget ----------
PALETTE = [("#FFFFFF", "Bianco"), ("#FF453A", "Rosso"), ("#FF9F0A", "Arancione"), ("#FFD60A", "Giallo"), ("#32D74B", "Verde"),
           ("#4CA3FF", "Blu"), ("#2F62E8", "Blu scuro"), ("#BF5AF2", "Viola"), ("#FF5FA2", "Rosa")]


def lighter(color, amount):
    """amount da 0 (colore pieno) a 100 (quasi bianco)"""
    c, k = QColor(color), max(0, min(100, amount)) * .85 / 100
    return QColor(*(round(v + (255 - v) * k) for v in (c.red(), c.green(), c.blue())))


class Opt:
    def __init__(self, key, name, typ, value, choices=None, when=None):
        self.key, self.name, self.typ, self.value, self.choices = key, name, typ, value, choices
        self.when = when or (lambda o: True)


BIG = lambda o: o["size"] != "s"


class Kind:
    id = name = desc = words = ""
    accent = ACCENTS[0]
    accent_name = "Colore"  # vuoto: il widget non usa un colore
    options = []
    sizes = ()              # tra s, m, l; vuoto: si ingrandisce tutto insieme
    size0 = "m"
    source = ""             # media, mixer, disks
    keyboard = False
    hint = ""               # cosa c'e' scritto nella casella vuota
    wheel = False
    city = False            # chiede la citta' prima di andare sul desktop
    moves = False           # si anima: frame() viene chiamata trenta volte al secondo
    hovers = False          # vuole sapere dove passa il mouse
    back = True             # ha uno sfondo

    def defaults(self):
        d = {"accent": self.accent, "opacity": 92, "scale": 100}
        if self.sizes:
            d["size"] = self.size0
        d.update({x.key: x.value for x in self.options})
        return d

    def upgrade(self, o):
        """Porta le impostazioni salvate da una versione precedente a quella attuale."""
        new = {**self.defaults(), **o}
        if self.sizes:
            new["scale"] = 100
            if new["size"] not in self.sizes:
                new["size"] = self.size0
        return new

    def title(self, o): return T(self.name)

    def scroll(self, st, step): return False

    def click(self, act, o, st, app): return False

    def double(self, act, o, st, app): return False

    def field(self, o, st=None):
        """Il posto della casella dove si scrive, o None se adesso non serve."""

    def typed(self, s, o, st, app):
        """Invio nella casella. Vero se va svuotata."""

    def typing(self, s, o, st, app): pass

    def hover(self, x, y, o, st, app): return False

    def frame(self, o, st, app): return False

    def tick(self, o, st, app):
        """Una volta al secondo. Vero se c'e' qualcosa da salvare."""

    def gone(self, st, app): pass

    def notice(self): return ""

    def steps(self, app, o, put):
        """Quello che il widget chiede prima di andare sul desktop: [(titolo, riquadro, funzione che dice se si puo' continuare)]."""
        return []

    def menu(self, act, o, st, app):
        """Voci in piu' del tasto destro: (elenco, vero se sostituiscono quelle normali)."""
        return [], False


def arrow(p, cx, cy, s, r=5, color=DIM):
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(color, 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    q = QPainterPath(QPointF(cx - r * .55 * s, cy - r))
    q.lineTo(cx + r * .55 * s, cy)
    q.lineTo(cx - r * .55 * s, cy + r)
    p.drawPath(q)


def pill(p, x, y, w, h, s, fill, color=INK, px=13, weight=600, r=8):
    p.setPen(Qt.NoPen)
    p.setBrush(fill)
    p.drawRoundedRect(QRectF(x, y, w, h), r, r)
    if s:
        text(p, x + 3, y, w - 6, h, s, px, weight, color, C)


def scrollbar(p, x, y, h, shown, total, first):
    if total > shown:
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 70))
        k = h * shown / total
        p.drawRoundedRect(QRectF(x, y + (h - k) * first / (total - shown), 3, k), 1.5, 1.5)


def paragraph(px, weight, width, s):
    """Righe di un testo che va a capo, anche nelle parole troppo lunghe."""
    m, rows, line = QFontMetricsF(font(px, weight)), [], ""
    for word in s.split():
        while m.horizontalAdvance(word) > width:
            n = next((i for i in range(len(word), 1, -1) if m.horizontalAdvance(word[:i]) <= width), 1)
            if line:
                rows.append(line)
                line = ""
            rows.append(word[:n])
            word = word[n:]
        t = f"{line} {word}".strip()
        if m.horizontalAdvance(t) > width:
            rows.append(line)
            t = word
        line = t
    return rows + [line] if line else rows


class Meteo(Kind):
    id, name = "meteo", "Meteo"
    desc = "Temperatura e previsioni della tua città, anche ora per ora."
    words = "tempo temperatura previsioni pioggia sole neve gradi città vento umidità"
    sizes, accent_name, wheel, city = ("s", "m", "l"), "", True, True
    options = [Opt("num", "Colore dei gradi", "color", "#4CA3FF"), Opt("light", "Chiarezza", "light", 0),
               Opt("bold", "Testo in grassetto", "bool", False),
               Opt("unit", "Temperatura", "choice", "c", [("c", "°C"), ("f", "°F")]),
               Opt("uv", "Mostra l'indice UV", "bool", False, when=BIG),
               Opt("hum", "Mostra l'umidità", "bool", True, when=BIG),
               Opt("feels", "Mostra la temperatura percepita", "bool", False, when=BIG)]

    def upgrade(self, o):
        if "size" not in o:
            o = {**o, "size": "m" if o.get("forecast", True) else "s"}
        if "num" not in o and o.get("accent"):
            o = {**o, "num": o["accent"]}
        return super().upgrade(o)

    def title(self, o):
        return f"{T(self.name)} · {o['city']['name']}" if o.get("city") else T(self.name)

    def menu(self, act, o, st, app):
        def go():
            st["asked"] = True
            app.weather.reload(o["city"])
            app.refresh()
        return ([(T("Aggiorna"), go)] if o.get("city") else []), False

    @staticmethod
    def extra(o): return BIG(o) and (o["uv"] or o["hum"] or o["feels"])

    def size(self, o):
        e = 22 if self.extra(o) else 0
        return {"s": (300, 116), "m": (300, 200 + e), "l": (360, 418 + e)}[o["size"]]

    def scroll(self, st, step):
        a = st.get("hour", 0)
        st["hour"] = max(0, min(16, a + step))
        return st["hour"] != a

    def click(self, act, o, st, app): return self.scroll(st, act[1])

    @staticmethod
    def sample():
        t = datetime.now().replace(minute=0, second=0, microsecond=0)
        tm = [14, 15, 15, 14, 13, 12, 11, 10]
        return {"temp": 14, "feels": 13, "hum": 62, "wind": 11, "code": 2, "day": True, "at": time.time(), "uv": 2, "shift": None,
                "hours": [{"at": (t + timedelta(hours=i)).isoformat(), "temp": tm[i % 8], "code": (2, 0, 0, 3, 61, 61, 3, 1)[i % 8], "day": True}
                          for i in range(24)],
                "days": [{"date": (t.date() + timedelta(i)).isoformat(), "code": c, "max": a, "min": b} for i, (c, a, b) in
                         enumerate([(2, 15, 9), (0, 16, 8), (61, 13, 9), (3, 12, 7), (1, 14, 6), (0, 15, 5), (80, 11, 6), (2, 12, 7)])]}

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        B = 200 if o["bold"] else 0
        tx = lambda x, y, ww, hh, s, px, weight=400, color=INK, align=L: text(p, x, y, ww, hh, s, px, min(900, weight + B), color, align)
        city = o.get("city") or {"name": T("La tua città")}
        if ctx.preview:
            d, failed = self.sample(), False
        else:
            d, failed = ctx.weather.get(city) if "lat" in city else (None, False)
        if not d:
            tx(18, 14, w - 36, 22, city["name"], 15, 600)
            tx(18, 40, w - 36, 22, T("Nessuna connessione, riprovo tra poco" if failed else "Carico il meteo…"), 13, color=DIM)
            return
        deg = lambda v: f"{round(v * 9 / 5 + 32 if o['unit'] == 'f' else v)}°"
        here = datetime.now() if d["shift"] is None else datetime.utcfromtimestamp(time.time() + d["shift"])  # ora di quella citta'
        days = [g for g in d["days"] if g["date"] >= here.date().isoformat()]
        kind, words = weather_kind(d["code"])
        tx(18, 13, w - 116, 20, city["name"], 14, 600)
        big = deg(d["temp"]) + o["unit"].upper()
        tx(16, 32, 170, 54, big, 42, 600, lighter(o["num"], o["light"]))
        x = 16 + QFontMetricsF(font(42, min(900, 600 + B))).horizontalAdvance(big) + 14
        if days:
            for y, s, v in ((40, -1, days[0]["max"]), (60, 1, days[0]["min"])):
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(DIM, 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                p.drawLine(QPointF(x + 4, y + 4.5), QPointF(x + 4, y + 13.5))
                p.drawPolyline([QPointF(x + .8, y + 9 + 1.3 * s), QPointF(x + 4, y + 9 + 4.5 * s), QPointF(x + 7.2, y + 9 + 1.3 * s)])
                tx(x + 13, y, 44, 18, deg(v), 14, 500)
        old = not ctx.preview and time.time() - d["at"] > 45 * 60
        busy = ctx.state.get("asked") and ctx.weather.key(city) in ctx.weather.busy
        if not busy:
            ctx.state["asked"] = False
        tx(18, 85, w - 36, 18, T("Aggiorno…") if busy else T("Dati delle") + " " + datetime.fromtimestamp(d["at"]).strftime("%H:%M") if old else
           f"{T(words)} · {T('vento')} {round(d['wind'])} km/h", 12, color=DIM)
        weather_icon(p, w - 88, 14, 68, kind, d["day"])
        if o["size"] == "s":
            return
        y = 107
        if self.extra(o):
            bits = []
            if o["uv"] and d.get("uv") is not None:
                bits.append(f"UV {round(d['uv'])}")
            if o["hum"]:
                bits.append(f"{T('Umidità')} {round(d['hum'])}%")
            if o["feels"]:
                bits.append(f"{T('Percepita')} {deg(d['feels'])}")
            tx(18, y - 2, w - 36, 18, " · ".join(bits), 12, color=DIM)
            y += 22
        line = lambda yy: (p.setPen(QPen(FAINT, 1)), p.drawLine(QPointF(18, yy), QPointF(w - 18, yy)))
        name = lambda g: i18n.day(date.fromisoformat(g["date"]).weekday())
        line(y + 5)
        if o["size"] == "m":
            some = days[1:5]
            cw = (w - 24) / max(1, len(some))
            for i, g in enumerate(some):
                x = 12 + cw * i
                tx(x, y + 10, cw, 18, name(g)[:3], 12, color=DIM, align=C)
                weather_icon(p, x + cw / 2 - 14, y + 30, 28, weather_kind(g["code"])[0])
                tx(x, y + 61, cw, 20, f"{deg(g['max'])} / {deg(g['min'])}", 12, 600, align=C)
            return
        # grande: ora per ora, poi sette giorni
        now = here.replace(minute=0, second=0, microsecond=0).isoformat()[:16]
        hours = [g for g in d["hours"] if g["at"][:16] >= now][:24]
        first = min(ctx.state.get("hour", 0), max(0, len(hours) - 8))
        some, cw = hours[first:first + 8], (w - 56) / 8
        if len(hours) > 8:
            for cx, s, on in ((15, -1, first > 0), (w - 15, 1, first < len(hours) - 8)):
                if on:
                    arrow(p, cx, y + 50, s)
                    ctx.hit(cx - 15, y + 14, 30, 72, "hour", 4 * s)
        if some:
            lo, hi = min(g["temp"] for g in some), max(g["temp"] for g in some)
            pts = [QPointF(28 + cw * (i + .5), y + 92 - 14 * ((g["temp"] - lo) / (hi - lo) if hi > lo else .5)) for i, g in enumerate(some)]
            for i, g in enumerate(some):
                x = 28 + cw * i
                tx(x - 3, y + 11, cw + 6, 16, T("Ora") if first + i == 0 else g["at"][11:13], 12, 600 if first + i == 0 else 400,
                   INK if first + i == 0 else DIM, C)
                weather_icon(p, x + cw / 2 - 12, y + 28, 24, weather_kind(g["code"])[0], g["day"])
                tx(x - 3, y + 54, cw + 6, 18, deg(g["temp"]), 13, 600, align=C)
            c = lighter(o["num"], o["light"])
            p.setPen(QPen(c, 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.setBrush(Qt.NoBrush)
            p.drawPolyline(pts)
            p.setPen(Qt.NoPen)
            p.setBrush(c)
            for q in pts:
                p.drawEllipse(q, 2.6, 2.6)
        y += 104
        line(y)
        week = days[:7]
        lo, hi = min(g["min"] for g in week), max(g["max"] for g in week)
        for i, g in enumerate(week):
            yy = y + 7 + 27 * i
            tx(18, yy, 92, 26, T("Oggi") if g["date"] == here.date().isoformat() else name(g).capitalize(), 13, 600 if i == 0 else 400)
            weather_icon(p, 112, yy + 1, 24, weather_kind(g["code"])[0])
            tx(142, yy, 40, 26, deg(g["min"]), 13, color=DIM, align=R)
            tx(w - 58, yy, 40, 26, deg(g["max"]), 13, 600, align=R)
            a, b, k = 192, w - 64, max(1, hi - lo)
            p.setPen(Qt.NoPen)
            p.setBrush(FAINT)
            p.drawRoundedRect(QRectF(a, yy + 11, b - a, 4), 2, 2)
            u, v = a + (b - a) * (g["min"] - lo) / k, a + (b - a) * (g["max"] - lo) / k
            grad = QLinearGradient(a, 0, b, 0)
            grad.setColorAt(0, QColor("#4CA3FF"))
            grad.setColorAt(1, QColor("#FFB03A"))
            p.setBrush(grad)
            p.drawRoundedRect(QRectF(u, yy + 11, max(5, v - u), 4), 2, 2)


class Batteria(Kind):
    id, name = "batteria", "Batteria"
    desc = "Carica del portatile, con una faccina che cambia umore."
    words = "carica percentuale portatile alimentazione corrente faccina"
    accent = "#5BD66F"
    options = [Opt('face', 'Mostra la faccina', 'bool', True),
               Opt('left', 'Mostra il tempo rimasto', 'bool', True),
               Opt('alert', 'Avviso sotto il 20%', 'bool', False)]

    def size(self, o): return (270, 116) if o["face"] else (190, 116)

    def click(self, act, o, st, app):
        app.save_energy()
        st["asked"] = time.time()
        return True

    def tick(self, o, st, app):
        """L'avviso sopra tutte le finestre compare una volta sola per ogni scarica."""
        b, told = app.system.battery, app.cfg.data.get("battery_told")
        if not b:
            return False
        if told and (b.power_plugged or b.percent > 25):
            app.cfg.data["battery_told"] = False
            return True
        if o["alert"] and not told and not b.power_plugged and round(b.percent) <= 20:
            app.cfg.data["battery_told"] = True
            app.battery_popup(lambda: st.update(asked=time.time()))
            return True
        return False

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        if ctx.preview:
            pct, plug, secs = 78, False, 3 * 3600 + 1200
        elif ctx.system.battery:
            b = ctx.system.battery
            pct, plug, secs = max(0, min(100, round(b.percent))), b.power_plugged, b.secsleft
        else:
            card(p, w, h, o)
            text(p, 18, 13, w - 36, 20, T("Batteria"), 14, 600)
            text(p, 18, 40, w - 36, 34, T("Nessuna batteria"), 17, 600)
            text(p, 18, 74, w - 36, 20, T("PC fisso"), 12, color=DIM)
            return
        alarm = pct <= 5 and not plug
        low = pct <= 20 and not plug and not alarm
        saving = low and (saver_on() or time.time() - ctx.state.get("asked", 0) < 5)
        warn = low and not saving  # giallo, finche' non si accende il risparmio energetico
        black = QColor("#17191D")
        color = INK if alarm else black if warn else QColor("#FF5A50") if low else QColor(o["accent"])
        card(p, w, h, {**o, "opacity": max(o["opacity"], 92)} if alarm or warn else o, "#B3202C" if alarm else "#F5C542" if warn else None)
        text(p, 18, 13, 150, 20, T("Batteria"), 14, 600, black if warn else INK)
        text(p, 16, 31, 150, 46, f"{pct}%", 36, 600, color)
        sub = T("In carica" if plug and pct < 100 else "Carica completa" if plug else "Collega il caricatore" if alarm else "A batteria")
        if not plug and not alarm and o["left"] and secs and 0 < secs < 48 * 3600:
            sub = T("Restano") + (f" {secs // 3600} h {secs % 3600 // 60} min" if secs >= 3600 else f" {secs // 60} min")
        bw = 154
        if warn:
            pill(p, 16, 78, bw, 28, T("Risparmio energetico"), QColor("#C42B37"), INK, 12, r=7)
            if not ctx.preview:
                ctx.hit(12, 74, bw + 8, 36, "save", 0)
            if o["face"]:
                self.face(p, 186, 24, 68, pct / 100, QColor("#FFF1BF"), False, False)
            return
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 60) if alarm else FAINT)
        p.drawRoundedRect(QRectF(18, 77, bw, 6), 3, 3)
        if pct:
            p.setBrush(color)
            p.drawRoundedRect(QRectF(18, 77, max(6, bw * pct / 100), 6), 3, 3)
        text(p, 18, 87, bw, 18, sub, 12, color=INK if alarm else DIM)
        if o["face"]:
            self.face(p, 186, 24, 68, pct / 100, color, alarm, plug)

    @staticmethod
    def face(p, x, y, s, v, color, alarm, plug):
        """Piu' la batteria e' scarica, piu' la faccina e' triste."""
        k = s / 200
        P = lambda a, b: QPointF(x + a * k, y + b * k)
        E = lambda a, b, w, h: p.drawEllipse(QRectF(x + a * k, y + b * k, w * k, h * k))
        ink = QColor("#B3202C") if alarm else QColor("#17191D")
        p.setPen(Qt.NoPen)
        p.setBrush(color)
        E(0, 0, 200, 200)
        p.setBrush(ink)
        E(56, 66, 24, 32)
        E(120, 66, 24, 32)
        m = 1 if plug else (v - .5) * 2
        q = QPainterPath(P(56, 138 - m * 14))
        q.quadTo(P(100, 138 + m * 44), P(144, 138 - m * 14))
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(ink, 12 * k, Qt.SolidLine, Qt.RoundCap))
        p.drawPath(q)
        if v < .2 and not plug:
            p.drawLine(P(46, 58), P(78, 44))
            p.drawLine(P(154, 58), P(122, 44))
        if alarm:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#2F9BFF"))
            for a, b, w, h in ((36, 102, 22, 34), (142, 102, 22, 34), (32, 144, 18, 28), (150, 144, 18, 28)):
                E(a, b, w, h)


class Sample:
    cpu = [18, 22, 19, 30, 42, 38, 25, 21, 28, 47, 58, 44, 33, 27, 24, 31, 36, 29, 23, 34]
    ram = [52, 52, 53, 53, 54, 55, 55, 54, 54, 56, 57, 57, 56, 56, 56, 57, 58, 58, 57, 57]


class Cpu(Kind):
    id, name = "cpu", "CPU"
    desc = "Quanto lavora il processore, con il grafico dell'ultimo minuto."
    words = "processore prestazioni uso grafico velocità"
    options = [Opt('graph', 'Mostra il grafico', 'bool', True)]

    def size(self, o): return (270, 140) if o["graph"] else (170, 92)

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        v, hist = (Sample.cpu[-1], Sample.cpu) if ctx.preview else (ctx.system.cpu, ctx.system.cpu_hist)
        c = QColor(o["accent"])
        text(p, 18, 13, 90, 20, "CPU", 14, 600)
        if o["graph"]:
            text(p, w - 118, 9, 100, 34, f"{round(v)}%", 26, 600, c, R)
            graph(p, 18, 52, w - 36, 68, hist, c)
        else:
            text(p, 16, 33, w - 32, 46, f"{round(v)}%", 36, 600, c)


class CpuRam(Kind):
    id, name = "cpuram", "CPU e RAM"
    desc = "Processore e memoria uno accanto all'altra, in due anelli."
    words = "processore memoria prestazioni uso anelli gigabyte"
    accent = "#3DD6C6"
    options = [Opt('gb', 'Mostra i GB di RAM usati', 'bool', True)]

    def size(self, o): return (270, 160)

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        if ctx.preview:
            cpu, ram, used, tot = 34, 57, 9.1, 16
        else:
            m = ctx.system.ram
            cpu, ram, used, tot = ctx.system.cpu, m.percent, (m.total - m.available) / 2**30, m.total / 2**30
        for i, (n, v, c) in enumerate((("CPU", cpu, QColor(o["accent"])), ("RAM", ram, QColor("#A78BFA")))):
            if i and QColor(o["accent"]).name() == "#a78bfa":
                c = QColor("#4CA3FF")
            cx = w * (.27 + .46 * i)
            ring(p, cx, 62, 39, v, c)
            text(p, cx - 36, 40, 72, 44, f"{round(v)}%", 21, 600, align=C)
            text(p, cx - 60, 112, 120, 18, n, 13, 600, align=C)
            if o["gb"]:
                used_s = f"{used:.1f}" if i18n.lang() == "en" else f"{used:.1f}".replace(".", ",")
                s = f"{used_s} {T('di')} {round(tot)} GB" if i else T("processore")
                text(p, cx - 60, 130, 120, 17, s, 12, color=DIM, align=C)


class Orologio(Kind):
    id, name = "orologio", "Orologio"
    desc = "L'ora esatta, digitale o con le lancette."
    words = "ora ore minuti secondi tempo analogico digitale lancette data"
    sizes, size0, accent_name = ("s", "l"), "s", "Colore dei secondi"
    options = [Opt("style", "Aspetto", "choice", "digital", [("digital", "Digitale"), ("analog", "Lancette")]),
               Opt("num", "Colore dell'ora", "color", "#FFFFFF"), Opt("light", "Chiarezza", "light", 0),
               Opt("thick", "Spessore dei numeri", "steps", 3, (1, 5), when=lambda o: o["style"] == "digital"),
               Opt("seconds", "Mostra i secondi", "bool", True),
               Opt("h24", "Formato 24 ore", "bool", True, when=lambda o: o["style"] == "digital"),
               Opt("date", "Mostra la data", "bool", True)]

    def upgrade(self, o):
        if "size" not in o:
            o = {**o, "size": "l" if o.get("scale", 100) > 100 else "s"}
        return super().upgrade(o)

    def size(self, o):
        big = o["size"] == "l"
        if o["style"] == "analog":
            a = 270 if big else 180
            return a, a + (32 if big else 26) * o["date"]
        return (420, 184 if o["date"] else 146) if big else (270, 116 if o["date"] else 92)

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        n, c, ink, k = datetime.now(), QColor(o["accent"]), lighter(o["num"], o["light"]), 1.6 if o["size"] == "l" else 1
        dot, wd = "." if i18n.lang() == "de" else "", i18n.day(n.weekday())
        if o["style"] == "digital":
            weight, extra = [(300, 0), (400, 0), (600, 0), (700, 0), (700, 2.6)][o["thick"] - 1]
            hh = f"{n.hour:02d}" if o["h24"] else str(n.hour % 12 or 12)
            s, f = f"{hh}:{n.minute:02d}", font(round(54 * k), weight)
            tail = f"{n.second:02d}" if o["seconds"] else ""
            if not o["h24"]:
                tail += (" " if tail else "") + ("AM" if n.hour < 12 else "PM")
            m = QFontMetricsF(f)
            digit, colon = max(m.horizontalAdvance(x) for x in "0123456789"), m.horizontalAdvance(":")
            x, base, q = 18 * k, 45 * k + m.capHeight() / 2, QPainterPath()
            for ch in s:  # cifre tutte larghe uguali: l'ora non balla
                cw = colon if ch == ":" else digit
                q.addText(QPointF(x + (cw - m.horizontalAdvance(ch)) / 2, base), f, ch)
                x += cw
            p.setBrush(ink)
            p.setPen(QPen(ink, extra * k, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin) if extra else Qt.NoPen)
            p.drawPath(q)
            text(p, x + 9 * k, base - 24 * k, w - x - 10 * k, 30 * k, tail, round(20 * k), 600, c)
            if o["date"]:
                day = f"{wd}{',' if dot else ''} {n.day}{dot} {i18n.month(n.month - 1)}"
                text(p, 19 * k, 79 * k, w - 36 * k, 22 * k, day[0].upper() + day[1:], round(14 * k), color=DIM)
            return
        k = w / 180
        cx = cy = w / 2
        r = w / 2 - 18 * k
        for i in range(60 if o["seconds"] else 12):
            a = math.tau * i / (60 if o["seconds"] else 12)
            big = i % 5 == 0 or not o["seconds"]
            p.setPen(QPen(ink if big else alpha(ink, 80), (2.2 if big else 1) * k, Qt.SolidLine, Qt.RoundCap))
            u = r - (8 if big else 4) * k
            p.drawLine(QPointF(cx + math.sin(a) * u, cy - math.cos(a) * u), QPointF(cx + math.sin(a) * r, cy - math.cos(a) * r))

        def hand(turn, length, width, col):
            a = math.tau * turn
            p.setPen(QPen(col, width * k, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(cx, cy), QPointF(cx + math.sin(a) * length, cy - math.cos(a) * length))
        hand((n.hour % 12 + n.minute / 60) / 12, r * .52, 5, ink)
        hand((n.minute + n.second / 60) / 60, r * .78, 3.5, ink)
        if o["seconds"]:
            hand(n.second / 60, r * .86, 1.6, c)
        p.setPen(Qt.NoPen)
        p.setBrush(c if o["seconds"] else ink)
        p.drawEllipse(QPointF(cx, cy), 4.5 * k, 4.5 * k)
        if o["date"]:
            text(p, 8, w - 6 * k, w - 16, 20 * k, f"{wd[:3]} {n.day}{dot} {i18n.month(n.month - 1)}", round(13 * k), color=DIM, align=C)


class Calendario(Kind):
    id, name = "calendario", "Calendario"
    desc = "Il giorno di oggi in grande e tutto il mese, da sfogliare."
    words = "mese giorno data settimana oggi anno"
    accent, sizes, wheel = "#FF8A4C", ("s", "m", "l"), True
    options = [Opt("first", "La settimana inizia di", "choice", 0, [(0, "Lunedì"), (6, "Domenica")])]

    def size(self, o): return {"s": (206, 252), "m": (400, 226), "l": (340, 452)}[o["size"]]

    def scroll(self, st, step):
        st["shift"] = max(-1200, min(1200, st.get("shift", 0) + (1 if step > 0 else -1)))
        return True

    def click(self, act, o, st, app):
        st["shift"] = 0 if act[0] == "today" else st.get("shift", 0) + act[1]
        return True

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        t, c, z = date.today(), QColor(o["accent"]), o["size"]
        dark = QColor("#101216")
        wd, mon = i18n.day(t.weekday()).capitalize(), i18n.month(t.month - 1)
        k = t.year * 12 + t.month - 1 + ctx.state.get("shift", 0)
        yy, mm = k // 12, k % 12 + 1
        # il foglio di oggi
        q = QPainterPath()
        if z == "s":
            text(p, 14, 10, 60, 40, str(t.day), 34, 700, c)
            x = 14 + QFontMetricsF(font(34, 700)).horizontalAdvance(str(t.day)) + 9
            text(p, x, 12, w - x - 8, 19, wd, 13, 600)
            text(p, x, 29, w - x - 8, 17, f"{mon} {t.year}", 12, color=DIM)
            gx, gy, cw, rh, px = 10, 54, (w - 20) / 7, 24, 12
        elif z == "m":
            q.addRoundedRect(QRectF(10, 10, 142, h - 20), 9, 9)
            p.fillPath(q, c)
            text(p, 16, 26, 130, 24, wd, 17, 600, dark, C)
            text(p, 16, 52, 130, 100, str(t.day), 84, 700, dark, C)
            text(p, 16, 158, 130, 22, f"{mon} {t.year}", 14, 600, dark, C)
            gx, gy, cw, rh, px = 164, 10, (w - 176) / 7, 26, 13
        else:
            q.addRoundedRect(QRectF(10, 10, w - 20, 138), 9, 9)
            p.fillPath(q, c)
            text(p, 24, 24, 130, 110, str(t.day), 92, 700, dark, C)
            text(p, 164, 52, w - 184, 28, wd, 21, 600, dark)
            text(p, 164, 80, w - 184, 24, f"{mon} {t.year}", 16, 600, dark)
            gx, gy, cw, rh, px = 14, 160, (w - 28) / 7, 38, 16
        # testata del mese
        head = 22 if z == "s" else 28 if z == "m" else 34
        gw, mid = cw * 7, gy + head / 2
        ctx_shift, step = ctx.state.get("shift", 0), 24 if z == "s" else 28
        for cx, s in ((gx + gw - step * 1.5, -1), (gx + gw - step / 2, 1)):
            arrow(p, cx, mid, s, 4.5 if z == "s" else 5.5)
            ctx.hit(cx - step / 2, gy - 3, step, head + 6, "month", s)
        room = gw - 2 * step - 4
        if ctx_shift:  # torna al mese attuale
            s = T("Oggi")
            pw = QFontMetricsF(font(12, 600)).horizontalAdvance(s) + 14
            bx = gx + gw - 2 * step - pw - 2
            pill(p, bx, mid - 10, pw, 20, s, c, dark, 12, r=6)
            ctx.hit(bx - 2, gy - 3, pw + 4, head + 6, "today", 0)
            room -= pw + 4
        name = i18n.month(mm - 1).capitalize()
        full = f"{name} {yy}"
        fx = 12 if z == "s" else 15 if z == "m" else 18
        fits = lambda s: QFontMetricsF(font(fx, 600)).horizontalAdvance(s) <= room
        text(p, gx + 4, gy, room, head, full if fits(full) else f"{name[:3]} {yy}" if fits(f"{name[:3]} {yy}") else f"{mm}/{yy % 100:02d}", fx, 600)
        y = gy + head + 2
        for i in range(7):
            text(p, gx + cw * i, y, cw, 18, i18n.day((i + o["first"]) % 7)[0].upper(), 12, 600, DIM, C)
        y += 19
        for r, week in enumerate(calendar.Calendar(o["first"]).monthdatescalendar(yy, mm)):
            for i, d in enumerate(week):
                if d.month != mm:
                    continue
                x = gx + cw * i
                if d == t:
                    p.setPen(Qt.NoPen)
                    p.setBrush(c)
                    e = min(cw, rh) / 2 - .5
                    p.drawEllipse(QPointF(x + cw / 2, y + rh * (r + .5)), e, e)
                col = dark if d == t else INK if d.weekday() < 6 else QColor("#FF8A8A")
                text(p, x, y + rh * r, cw, rh, str(d.day), px, 700 if d == t else 400, col, C)


def speed(v, bits):
    v, unit, k = (v * 8, "bit/s", 1000) if bits else (v, "B/s", 1024)
    for pre in ("", "k", "M", "G"):
        if v < k * .9995 or pre == "G":
            break
        v /= k
    s = f"{v:.0f}" if not pre or v >= 100 else f"{v:.1f}"
    if not pre:
        pre, s = "k", "0" if v < 50 else f"{v / k:.1f}"
    return (s if i18n.lang() == "en" else s.replace(".", ",")), pre + unit


class Rete(Kind):
    id, name = "rete", "Rete"
    desc = "Velocità di download e upload in tempo reale."
    words = "internet connessione velocità download upload wifi banda"
    accent, accent_name = "#3DD6C6", "Colore"
    options = [Opt("bits", "Unità di misura", "choice", False, [(False, "MB/s"), (True, "Mbit/s")]),
               Opt("graph", "Mostra il grafico", "bool", True)]

    def size(self, o): return (270, 160) if o["graph"] else (270, 92)

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        c, c2 = QColor(o["accent"]), QColor("#FF8A4C" if o["accent"].lower() != "#ff8a4c" else "#4CA3FF")
        if ctx.preview:
            dn, up = 11.8 * 2**20, 2.1 * 2**20
            hd, hu = [x * 2**20 for x in (3, 4, 4, 7, 9, 8, 6, 5, 7, 11, 12, 10, 8, 9, 12, 13, 11, 12)], [x * 2**19 for x in (2, 2, 3, 3, 2, 4, 5, 4, 3, 3, 4, 6, 5, 4, 3, 4, 5, 4)]
        else:
            s = ctx.system
            dn, up, hd, hu = s.down, s.up, s.down_hist, s.up_hist
        text(p, 18, 13, 200, 20, T("Rete"), 14, 600)
        for i, (v, col, way, nm) in enumerate(((dn, c, 1, "Download"), (up, c2, -1, "Upload"))):
            x = 18 + 122 * i
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(col, 2.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.drawLine(QPointF(x + 5, 43), QPointF(x + 5, 57))
            p.drawPolyline([QPointF(x, 50 + 2 * way), QPointF(x + 5, 50 + 7 * way), QPointF(x + 10, 50 + 2 * way)])
            a, b = speed(v, o["bits"])
            text(p, x + 17, 36, 96, 28, a, 22, 600)
            text(p, x + 17, 62, 96, 16, b, 12, color=DIM)
        if o["graph"]:
            top = max(max(hd), max(hu), 64 * 1024) * 1.1
            graph(p, 18, 90, w - 36, 54, [100 * v / top for v in hd], c)
            graph(p, 18, 90, w - 36, 54, [100 * v / top for v in hu], c2)


class Note(Kind):
    id, name = "note", "Note"
    desc = "Scrivi una nota, premi Invio e resta sul desktop."
    words = "appunti foglietto promemoria post-it scrivere lista"
    accent, sizes, keyboard, wheel, hint = "#F5C542", ("m", "l"), True, True, "Scrivi una nota e premi Invio"

    def defaults(self): return {**super().defaults(), "notes": []}

    def typed(self, s, o, st, app):
        o["notes"] = [s] + o["notes"]
        st["top"] = 0
        return True

    def size(self, o): return (300, 250) if o["size"] == "m" else (360, 420)

    def field(self, o, st=None):
        w, _ = self.size(o)
        return 14, 42, w - 28, 34

    def scroll(self, st, step):
        a = st.get("top", 0)
        st["top"] = max(0, min(st.get("max", 0), a + 40 * step))
        return st["top"] != a

    def click(self, act, o, st, app):
        o["notes"] = [n for i, n in enumerate(o["notes"]) if i != act[1]]
        app.cfg.save()
        return True

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        c = QColor(o["accent"])
        text(p, 18, 13, w - 36, 22, T("Note"), 15, 600)
        notes = o["notes"] or ([T("Comprare il latte"), T("Chiamare Marco alle 18")] if ctx.preview else [])
        if ctx.preview:
            x, y, ww, hh = self.field(o)
            pill(p, x, y, ww, hh, "", QColor(255, 255, 255, 20), r=6)
            text(p, x + 12, y, ww - 24, hh, T("Scrivi una nota e premi Invio"), 13, color=DIM)
        top, room = 86, h - 86 - 12
        if not notes:
            text(p, 18, top + 4, w - 36, 22, T("Nessuna nota"), 13, color=DIM)
            return
        m = 18
        blocks = [paragraph(14, 400, w - 86, n) for n in notes]
        tall = [len(b) * m + 16 for b in blocks]
        total = sum(tall) + 6 * (len(tall) - 1)
        ctx.state["max"] = max(0, total - room)
        off = ctx.state["top"] = min(ctx.state.get("top", 0), ctx.state["max"])
        p.save()
        p.setClipRect(QRectF(0, top, w, room))
        y = top - off
        for i, (b, t) in enumerate(zip(blocks, tall)):
            if y + t > top and y < top + room:
                pill(p, 14, y, w - 28, t, "", QColor(255, 255, 255, 18), r=6)
                p.setBrush(c)
                p.drawRoundedRect(QRectF(14, y + 8, 3, t - 16), 1.5, 1.5)
                for j, s in enumerate(b):
                    text(p, 26, y + 8 + m * j, w - 80, m, s, 14)
                cx, cy = w - 31, y + t / 2
                p.setPen(QPen(DIM, 1.8, Qt.SolidLine, Qt.RoundCap))
                p.drawLine(QPointF(cx - 4.5, cy - 4.5), QPointF(cx + 4.5, cy + 4.5))
                p.drawLine(QPointF(cx + 4.5, cy - 4.5), QPointF(cx - 4.5, cy + 4.5))
                a, z = max(top, cy - 16), min(top + room, cy + 16)
                if z > a:
                    ctx.hit(w - 48, a, 34, z - a, "del", i)
            y += t + 6
        p.restore()
        scrollbar(p, w - 8, top, room, room, total, off)


def clock_text(sec):
    sec = max(0, math.ceil(sec))
    return f"{sec // 3600}:{sec // 60 % 60:02d}:{sec % 60:02d}" if sec >= 3600 else f"{sec // 60:02d}:{sec % 60:02d}"


class Timer(Kind):
    id, name = "timer", "Timer"
    desc = "Timer pronti o su misura, con una musichetta alla fine."
    words = "tempo minuti countdown sveglia pausa cucina studio pomodoro"
    accent, sizes = "#FF8A4C", ("m", "l")

    def defaults(self): return {**super().defaults(), "run": None}

    def size(self, o): return (300, 164) if o["size"] == "m" else (300, 330)

    @staticmethod
    def left(run): return run["left"] if run["left"] is not None else run["end"] - time.time()

    def click(self, act, o, st, app):
        what, x = act
        r = o["run"]
        if what == "custom":
            app.ask_timer(o)
            return True
        if what == "start":
            o["run"] = {"end": time.time() + x, "left": None, "total": x, "rung": False}
        elif what == "pause" and r:
            o["run"] = {**r, "left": max(0, r["end"] - time.time())} if r["left"] is None else {**r, "left": None, "end": time.time() + r["left"]}
        elif what == "stop":
            o["run"] = None
            app.stop_sound()
        app.cfg.save()
        return True

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        c, big, r = QColor(o["accent"]), o["size"] == "l", o.get("run")
        dark = QColor("#101216")
        text(p, 18, 13, w - 36, 22, T("Timer"), 15, 600)
        soft = QColor(255, 255, 255, 28)
        if not r:
            ms = (5, 10, 20, 30)
            if big:
                bw = (w - 28 - 10) / 2
                for i, m in enumerate(ms):
                    x, y = 14 + (bw + 10) * (i % 2), 44 + 104 * (i // 2)
                    pill(p, x, y, bw, 94, "", soft, r=10)
                    text(p, x, y + 14, bw, 44, str(m), 36, 600, c, C)
                    text(p, x, y + 60, bw, 18, T("minuti"), 13, color=DIM, align=C)
                    ctx.hit(x, y, bw, 94, "start", m * 60)
                pill(p, 14, 256, w - 28, 58, T("Timer personalizzato"), soft, px=15, r=10)
                ctx.hit(14, 256, w - 28, 58, "custom", 0)
            else:
                bw = (w - 28 - 24) / 4
                for i, m in enumerate(ms):
                    x = 14 + (bw + 8) * i
                    pill(p, x, 44, bw, 58, "", soft, r=10)
                    text(p, x, 49, bw, 30, str(m), 23, 600, c, C)
                    text(p, x, 77, bw, 17, "min", 12, color=DIM, align=C)
                    ctx.hit(x, 44, bw, 58, "start", m * 60)
                pill(p, 14, 110, w - 28, 40, T("Timer personalizzato"), soft, px=14, r=10)
                ctx.hit(14, 110, w - 28, 40, "custom", 0)
            return
        left = self.left(r)
        done, paused = left <= 0, r["left"] is not None
        part = 100 * max(0, left) / max(1, r["total"])
        s = T("Tempo scaduto") if done else clock_text(left)
        if big:
            ring(p, w / 2, 148, 92, 100 if done else part, c, 12)
            text(p, w / 2 - 80, 118, 160, 60, s, 19 if done else 38 if left >= 3600 else 46, 600, align=C)
            if paused and not done:
                text(p, w / 2 - 70, 174, 140, 20, T("In pausa"), 13, color=DIM, align=C)
            y, bh = 266, 48
        else:
            text(p, 16, 34, w - 32, 54, s, 26 if done else 44, 600, c)
            if paused and not done:
                text(p, w - 128, 52, 110, 20, T("In pausa"), 13, color=DIM, align=R)
            p.setPen(Qt.NoPen)
            p.setBrush(FAINT)
            p.drawRoundedRect(QRectF(18, 92, w - 36, 6), 3, 3)
            p.setBrush(c)
            p.drawRoundedRect(QRectF(18, 92, max(6, (w - 36) * (100 if done else part) / 100), 6), 3, 3)
            y, bh = 110, 40
        if done:
            pill(p, 14, y, w - 28, bh, T("Chiudi"), c, dark, 15, r=10)
            ctx.hit(14, y, w - 28, bh, "stop", 0)
            return
        bw = (w - 38) / 2
        pill(p, 14, y, bw, bh, T("Riprendi" if paused else "Pausa"), c, dark, 15, r=10)
        ctx.hit(14, y, bw, bh, "pause", 0)
        pill(p, 24 + bw, y, bw, bh, T("Termina"), soft, px=15, r=10)
        ctx.hit(24 + bw, y, bw, bh, "stop", 0)


PHOTOS = (".jpg", ".jpeg", ".png", ".bmp", ".gif", ".webp")


class Foto(Kind):
    id, name = "foto", "Cornice di foto"
    desc = "Le foto di una tua cartella, una dopo l'altra."
    words = "immagini fotografie presentazione album cartella ricordi"
    sizes, accent_name = ("s", "m", "l"), ""
    options = [Opt("folder", "Cartella delle foto", "folder", ""),
               Opt("every", "Cambia foto", "choice", "click", [("click", "Con un clic"), ("hour", "Ogni ora"), ("day", "Ogni giorno")])]

    def defaults(self): return {**super().defaults(), "photo": "", "since": 0}

    def size(self, o):
        a = {"s": 180, "m": 280, "l": 420}[o["size"]]
        return a, a

    @staticmethod
    def files(folder):
        try:
            with os.scandir(folder) as d:
                return sorted((e.name for e in d if e.name.lower().endswith(PHOTOS) and e.is_file()), key=str.lower)
        except OSError:
            return []

    def advance(self, o):
        fs = self.files(o["folder"])
        old = o["photo"].lower()
        o["photo"] = next((f for f in fs if f.lower() > old), fs[0]) if fs else ""
        o["since"] = time.time()

    def refresh(self, o):
        """Vero se la foto e' cambiata."""
        if not o["folder"]:
            return False
        if not o["photo"] or not os.path.isfile(os.path.join(o["folder"], o["photo"])):
            if time.time() - o.get("since", 0) < 20 and not o["photo"]:
                return False
            self.advance(o)
            return True
        a, b = datetime.fromtimestamp(o["since"]), datetime.now()
        if o["every"] == "hour" and (b - a >= timedelta(hours=1)) or o["every"] == "day" and b.date() != a.date():
            self.advance(o)
            return True
        return False

    def click(self, act, o, st, app):
        if o["every"] != "click":
            return False
        self.advance(o)
        app.cfg.save()
        return True

    @staticmethod
    def load(path, side):
        r = QImageReader(path)
        r.setAutoTransform(True)  # rispetta la rotazione salvata dal telefono
        s = r.size()
        if s.isValid() and max(s.width(), s.height()) > side * 2:
            r.setScaledSize(s.scaled(side * 2, side * 2, Qt.KeepAspectRatioByExpanding))
        return r.read()

    def compose(self, img, side):
        """La foto si vede sempre intera: se non e' quadrata, dietro c'e' la stessa foto sfocata."""
        out = QImage(side, side, QImage.Format_ARGB32_Premultiplied)
        out.fill(QColor("#101216"))
        q = QPainter(out)
        q.setRenderHint(QPainter.SmoothPixmapTransform)
        iw, ih = img.width(), img.height()
        fill = lambda im: (lambda k: QRectF((side - im.width() * k) / 2, (side - im.height() * k) / 2, im.width() * k, im.height() * k))(
            max(side / im.width(), side / im.height()))
        if max(iw, ih) / min(iw, ih) < 1.12:
            q.drawImage(fill(img), img)
        else:
            tiny = img.scaled(14, 14, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            soft = tiny.scaled(90, 90, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            q.drawImage(fill(soft), soft)
            q.fillRect(0, 0, side, side, QColor(0, 0, 0, 90))
            z = img.scaled(side, side, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            q.drawImage((side - z.width()) // 2, (side - z.height()) // 2, z)
        q.end()
        return out

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        side = round(w * p.device().devicePixelRatioF() * (1 if not ctx.preview else 1))
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(1, 1, w - 2, h - 2), 11, 11)
        if ctx.preview and not o["folder"]:
            p.save()
            p.setClipPath(clip)
            g = QLinearGradient(0, 0, 0, h)
            g.setColorAt(0, QColor("#F7A35C"))
            g.setColorAt(.6, QColor("#F5C99A"))
            p.fillRect(QRectF(0, 0, w, h), g)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#FFF1D6"))
            p.drawEllipse(QPointF(w * .66, h * .40), w * .11, w * .11)
            for y, col, a, b in ((.58, "#8C5A86", .30, .46), (.72, "#4E3B70", .62, .60), (.86, "#241F47", .22, .74)):
                q = QPainterPath(QPointF(0, h * y))
                q.quadTo(w * a, h * (b - .1), w * .62, h * y)
                q.quadTo(w * .82, h * (y - .14), w, h * (y - .02))
                q.lineTo(w, h)
                q.lineTo(0, h)
                p.fillPath(q, QColor(col))
            p.restore()
            return
        path = os.path.join(o["folder"], o["photo"]) if o["photo"] else ""
        key = (path, side)
        if ctx.state.get("key") != key:
            img = self.load(path, side) if path else QImage()
            ctx.state["key"], ctx.state["img"] = key, None if img.isNull() else self.compose(img, side)
        img = ctx.state.get("img")
        ctx.hit(0, 0, w, h, "next", 0)
        if not img:
            for i, s in enumerate(paragraph(13, 400, w - 32, T("Nessuna foto in questa cartella" if not o["photo"] else "Non riesco ad aprire questa foto"))):
                text(p, 16, h / 2 - 20 + 19 * i, w - 32, 19, s, 13, color=DIM, align=C)
            return
        p.save()
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.setClipPath(clip)
        p.drawImage(QRectF(0, 0, w, h), img)
        p.restore()


class Musica(Kind):
    id, name = "musica", "Musica"
    desc = "La canzone che stai ascoltando, con i comandi per gestirla."
    words = "canzone spotify artista copertina play pausa brano lettore audio"
    accent, accent_name, sizes, source = "#FFFFFF", "", ("s", "m"), "media"

    def size(self, o): return (190, 252) if o["size"] == "s" else (380, 156)

    def click(self, act, o, st, app):
        app.sources["media"].send(act[0])
        return False

    @staticmethod
    def sign(p, cx, cy, what, k, color):
        """Triangoli e barre dei comandi."""
        p.setPen(QPen(color, 1.6 * k, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(color)
        tri = lambda x, s, r: p.drawPolygon([QPointF(x - .8 * r * s, cy - r), QPointF(x + .8 * r * s, cy), QPointF(x - .8 * r * s, cy + r)])
        bar = lambda x, w, r: p.drawRect(QRectF(x - w / 2, cy - r, w, 2 * r))
        if what == "play":
            tri(cx + 1.5 * k, 1, 9 * k)
        elif what == "pause":
            bar(cx - 5 * k, 3.4 * k, 8.5 * k)
            bar(cx + 5 * k, 3.4 * k, 8.5 * k)
        elif what == "stop":
            p.drawRect(QRectF(cx - 5.5 * k, cy - 5.5 * k, 11 * k, 11 * k))
        else:
            s = 1 if what == "next" else -1
            tri(cx - 5.5 * k * s, s, 6 * k)
            tri(cx + 4.5 * k * s, s, 6 * k)

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        small = o["size"] == "s"
        d = {"title": T("Titolo della canzone"), "artist": T("Artista"), "cover": None, "playing": True, "next": True, "prev": True,
             "stop": True} if ctx.preview else ctx.source("media")
        a = 112 if small else 124
        x, y = ((w - a) / 2, 16) if small else (16, 16)
        clip, img = QPainterPath(), None
        clip.addRoundedRect(QRectF(x, y, a, a), 9, 9)
        raw = d.get("cover") if d else None
        if raw:
            if ctx.state.get("raw") is not raw:
                im = QImage.fromData(raw)
                if not im.isNull():
                    im = im.scaled(a * 3, a * 3, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
                    im = im.copy((im.width() - a * 3) // 2, (im.height() - a * 3) // 2, a * 3, a * 3)
                ctx.state["raw"], ctx.state["img"] = raw, im
            img = ctx.state["img"]
        if img and not img.isNull():
            p.save()
            p.setClipPath(clip)
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            p.drawImage(QRectF(x, y, a, a), img)
            p.restore()
        else:
            g = QLinearGradient(x, y, x + a, y + a)
            g.setColorAt(0, QColor("#FF6FA5"))
            g.setColorAt(1, QColor("#7A5CF0"))
            p.fillPath(clip, g if d else QColor(255, 255, 255, 24))
            cx, cy, k = x + a / 2, y + a / 2, a / 100
            p.setPen(QPen(INK if d else DIM, 5 * k, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.setBrush(Qt.NoBrush)
            p.drawPolyline([QPointF(cx - 11 * k, cy + 17 * k), QPointF(cx - 11 * k, cy - 18 * k), QPointF(cx + 17 * k, cy - 24 * k), QPointF(cx + 17 * k, cy + 11 * k)])
            p.setPen(Qt.NoPen)
            p.setBrush(INK if d else DIM)
            p.drawEllipse(QPointF(cx - 17 * k, cy + 18 * k), 8 * k, 6.5 * k)
            p.drawEllipse(QPointF(cx + 11 * k, cy + 12 * k), 8 * k, 6.5 * k)
        tx, tw, al = (12, w - 24, C) if small else (x + a + 18, w - x - a - 34, L)
        ty = 136 if small else 26
        text(p, tx, ty, tw, 24, (d.get("title") or T("Senza titolo")) if d else T("Nessuna musica"), 16, 600, align=al)
        text(p, tx, ty + 23, tw, 20, d.get("artist", "") if d else T("Avvia una canzone"), 13, color=DIM, align=al)
        cy = 212 if small else 108
        n = 4
        step = (w - 24) / n if small else tw / n
        x0 = 12 if small else tx
        for i, (what, on) in enumerate((("prev", "prev"), ("play", None), ("next", "next"), ("stop", "stop"))):
            act = bool(d) and (on is None or d.get(on, False))
            cx = x0 + step * (i + .5)
            if what == "play":
                p.setPen(Qt.NoPen)
                p.setBrush(INK if act else FAINT)
                p.drawEllipse(QPointF(cx, cy), 21, 21)
                self.sign(p, cx, cy, "pause" if d and d.get("playing") else "play", .95, QColor("#17191D") if act else DIM)
            else:
                self.sign(p, cx, cy, what, 1.05, INK if act else QColor(255, 255, 255, 70))
            if act:
                ctx.hit(cx - step / 2, cy - 23, step, 46, "toggle" if what == "play" else what, 0)


def device_sign(p, cx, cy, k, what, color):
    """Piccoli disegni dei dispositivi, al centro dell'anello."""
    pen = QPen(color, 2 * k, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    R = lambda x, y, w, h, r: p.drawRoundedRect(QRectF(cx + x * k, cy + y * k, w * k, h * k), r * k, r * k)
    N = lambda a, b, c, d: p.drawLine(QPointF(cx + a * k, cy + b * k), QPointF(cx + c * k, cy + d * k))
    if what == "pc":
        R(-10, -9, 20, 14, 2)
        N(-13, 9, 13, 9)
    elif what == "mouse":
        R(-7, -11, 14, 22, 7)
        N(0, -7, 0, -3)
    elif what == "keyboard":
        R(-13, -8, 26, 16, 3)
        for i in range(4):
            N(-8 + 5.3 * i, -3, -8 + 5.3 * i, -3)
        N(-5, 3, 5, 3)
    elif what == "audio":
        p.drawArc(QRectF(cx - 10 * k, cy - 11 * k, 20 * k, 22 * k), 0, 180 * 16)
        R(-12, 0, 5, 9, 2)
        R(7, 0, 5, 9, 2)
    elif what == "phone":
        R(-6.5, -11, 13, 22, 3)
        N(-1.5, 7, 1.5, 7)
    elif what == "pad":
        R(-13, -7, 26, 14, 7)
        N(-8, 0, -3, 0)
        N(-5.5, -2.5, -5.5, 2.5)
        N(6, 0, 6, 0)
    else:
        q = QPainterPath(QPointF(cx - 5 * k, cy - 5 * k))  # simbolo generico senza fili
        q.lineTo(cx + 5 * k, cy + 5 * k)
        q.lineTo(cx, cy + 10 * k)
        q.lineTo(cx, cy - 10 * k)
        q.lineTo(cx + 5 * k, cy - 5 * k)
        q.lineTo(cx - 5 * k, cy + 5 * k)
        p.drawPath(q)


class Dispositivi(Kind):
    id, name = "dispositivi", "Batterie dei dispositivi"
    desc = "La carica del PC, delle cuffie, del mouse e della tastiera."
    words = "batteria carica bluetooth cuffie auricolari mouse tastiera controller wireless"
    accent, sizes, source, wheel = "#5BD66F", ("m", "l"), "devices", True
    rows = {"m": 4, "l": 6}

    def size(self, o): return (360, 158) if o["size"] == "m" else (320, 342)

    def scroll(self, st, step):
        a = st.get("top", 0)
        st["top"] = max(0, min(st.get("max", 0), a + step))
        return st["top"] != a

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        ds = []
        if ctx.preview:
            ds = [("pc", "PC", 78, False), ("audio", T("Cuffie"), 55, False), ("mouse", "Mouse", 90, False), ("keyboard", T("Tastiera"), 15, False)]
        else:
            b = ctx.system.battery
            if b:
                ds.append(("pc", "PC", max(0, min(100, round(b.percent))), bool(b.power_plugged)))
            ds += [(d["type"], d["name"], d["percent"], False) for d in ctx.source("devices") or []]
        text(p, 18, 13, w - 36, 20, T("Batterie"), 14, 600)
        if not ds:
            for i, s in enumerate(paragraph(13, 400, w - 36, T("Nessun dispositivo Bluetooth con batteria collegato in questo momento."))):
                text(p, 18, 44 + 19 * i, w - 36, 19, s, 13, color=DIM)
            return
        n = self.rows[o["size"]]
        ctx.state["max"] = max(0, len(ds) - n)
        first = ctx.state["top"] = min(ctx.state.get("top", 0), ctx.state["max"])
        tone = lambda v, on: QColor("#FF6B6B") if v <= 10 and not on else QColor("#FF9F43") if v <= 20 and not on else QColor(o["accent"])
        some, cw = ds[first:first + n], (w - 16) / 4
        for i, (what, name, v, on) in enumerate(some):
            c = tone(v, on)
            if o["size"] == "m":
                cx = 8 + cw * (i + .5)
                ring(p, cx, 70, 25, v, c, 6)
                device_sign(p, cx, 70, 1.05, what, INK)
                text(p, cx - cw / 2 + 3, 102, cw - 6, 20, f"{v}%", 15, 600, align=C)
                text(p, cx - cw / 2 + 3, 121, cw - 6, 17, name, 12, color=DIM, align=C)
                if on:
                    self.bolt(p, cx + 27, 112, c)
            else:
                y = 42 + 48 * i
                pill(p, 18, y + 3, 34, 34, "", QColor(255, 255, 255, 22), r=9)
                device_sign(p, 35, y + 20, .85, what, INK)
                text(p, 62, y, w - 140, 20, name, 13, 500)
                text(p, w - 78, y, 60, 20, f"{v}%", 14, 600, align=R)
                p.setPen(Qt.NoPen)
                p.setBrush(FAINT)
                p.drawRoundedRect(QRectF(62, y + 25, w - 80, 6), 3, 3)
                p.setBrush(c)
                p.drawRoundedRect(QRectF(62, y + 25, max(6, (w - 80) * v / 100), 6), 3, 3)
                if on:
                    self.bolt(p, w - 66, y + 10, c)
        if o["size"] == "l":
            scrollbar(p, w - 8, 42, h - 56, n, len(ds), first)
        elif len(ds) > n:
            for i in range(len(ds) - n + 1):
                p.setPen(Qt.NoPen)
                p.setBrush(INK if i == first else FAINT)
                p.drawEllipse(QPointF(w / 2 + 9 * (i - (len(ds) - n) / 2), 148), 2.4, 2.4)

    @staticmethod
    def bolt(p, x, y, c):
        q = QPainterPath(QPointF(x + 2, y - 7))
        for a, b in ((-4, 1), (0, 1), (-2, 7), (4, -1), (0, -1)):
            q.lineTo(x + a, y + b)
        q.closeSubpath()
        p.fillPath(q, c)


class AppRapide(Kind):
    id, name = "app", "App rapide"
    desc = "Le app che usi di più, da aprire con un clic."
    words = "applicazioni programmi collegamenti avvio veloce icone lanciatore start"
    sizes, size0, accent_name = ("s", "m", "l"), "s", ""
    COLS, ROWS = {"s": 4, "m": 6, "l": 8}, {"s": 2, "m": 3, "l": 4}
    options = [Opt("apps", "App nel widget", "apps", []),
               Opt("cols", "App per riga", "cols", 8),
               Opt("names", "Mostra i nomi sotto le app", "bool", True)]

    def defaults(self): return {**super().defaults(), "apps": []}

    def cols(self, o): return max(1, min(o["cols"], self.COLS[o["size"]]))

    def room(self, o): return self.cols(o) * self.ROWS[o["size"]]

    def cell(self, o): return (80, 84) if o["names"] else (66, 66)

    def shown(self, o): return o["apps"][:self.room(o)]

    def size(self, o):
        cw, ch = self.cell(o)
        n = len(self.shown(o)) or (self.cols(o) if not o["apps"] else 0)
        rows = max(1, -(-n // self.cols(o)))
        return 16 + cw * self.cols(o), 16 + ch * rows

    def click(self, act, o, st, app):
        a = o["apps"][act[1]]
        st["hot"] = (act[1], time.time())
        if not app.launch(a):
            st["bad"] = (act[1], time.time())
        return True

    def menu(self, act, o, st, app):
        if not act:
            return [], False
        a = o["apps"][act[1]]

        def drop():
            o["apps"] = [x for x in o["apps"] if x is not a]
            app.relayout(o)
        return [(f"{T('Apri')} {a['name']}", lambda: app.launch(a)), (T("Togli dal widget"), drop)], True

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        cw, ch = self.cell(o)
        n = self.cols(o)
        apps = self.shown(o)
        fake = not apps and ctx.preview
        if fake:
            apps = [{"id": "", "name": s} for s in ("Chrome", "Spotify", "Word", T("Foto"))[:n]]
        if not apps:
            text(p, 12, 0, w - 24, h, T("Trascina qui un'app"), 13, color=DIM, align=C)
            return
        for i, a in enumerate(apps):
            x, y = 8 + cw * (i % n), 8 + ch * (i // n)
            hot, bad = ctx.state.get("hot", (-1, 0)), ctx.state.get("bad", (-1, 0))
            if hot[0] == i and time.time() - hot[1] < 1.2:
                pill(p, x + 2, y + 2, cw - 4, ch - 4, "", QColor(255, 255, 255, 30), r=9)
            pic = None if fake else ctx.app.app_icon(a) if ctx.app else None
            ix, iy = x + (cw - 40) / 2, y + (12 if o["names"] else (ch - 40) / 2)
            if pic:
                p.save()
                p.setRenderHint(QPainter.SmoothPixmapTransform)
                p.drawPixmap(QRectF(ix, iy, 40, 40), pic, QRectF(pic.rect()))
                p.restore()
            else:
                pill(p, ix, iy, 40, 40, a["name"][:1].upper(), QColor(ACCENTS[(i * 3 + len(a["name"])) % 7]), QColor("#101216"), 20, 700, 10)
            if o["names"]:
                text(p, x + 3, y + 56, cw - 6, 20, T("Non trovata") if bad[0] == i and time.time() - bad[1] < 3 else a["name"], 12, align=C)
            if not fake:
                ctx.hit(x, y, cw, ch, "open", i)


class Appunti(Kind):
    id, name = "appunti", "Appunti"
    desc = "Le ultime cose che hai copiato, da riprendere con «Copia»."
    words = "copia incolla copiati clipboard testo link immagini cronologia"
    accent, sizes, source, wheel = "#4CA3FF", ("m",), "clips", True
    ROWS = 5

    def size(self, o): return 340, 330

    scroll = Dispositivi.scroll

    def click(self, act, o, st, app):
        s, (what, i) = app.sources["clips"], act
        if what == "copy" and i < len(s.data):
            a = s.data[i]
            s.copy(a)
            st["done"] = (id(a), time.time())
        elif what == "del":
            s.data = [a for j, a in enumerate(s.data) if j != i]
        elif what == "clear":
            s.data = []
        elif what == "pause":
            s.paused = not s.paused
        return True

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        c, s = QColor(o["accent"]), None if ctx.preview else ctx.app.sources["clips"]
        text(p, 18, 12, 90, 26, T("Appunti"), 15, 600)
        data = [{"text": "smartwebtools.dev"}, {"text": T("Ci vediamo domani alle 15 davanti alla stazione")}, {"text": "Via Garibaldi 12"}] if ctx.preview else s.data
        # svuota e pausa
        x = w - 14
        for word, act, on in ((T("Svuota"), "clear", bool(data)), (T("Riprendi") if s and s.paused else T("Pausa"), "pause", True)):
            pw = QFontMetricsF(font(12, 600)).horizontalAdvance(word) + 20
            x -= pw
            pill(p, x, 12, pw, 26, word, c if act == "pause" and s and s.paused else QColor(255, 255, 255, 28),
                 QColor("#101216") if act == "pause" and s and s.paused else INK if on else DIM, 12, r=7)
            if on:
                ctx.hit(x, 8, pw, 34, act, 0)
            x -= 6
        if not data:
            msg = "In pausa: non sto salvando quello che copi." if s.paused else "Quello che copi compare qui."
            for i, t in enumerate(paragraph(13, 400, w - 36, T(msg))):
                text(p, 18, 52 + 19 * i, w - 36, 19, t, 13, color=DIM)
            return
        ctx.state["max"] = max(0, len(data) - self.ROWS)
        first = ctx.state["top"] = min(ctx.state.get("top", 0), ctx.state["max"])
        copy, ok = T("Copia"), T("Copiato")
        bw = max(QFontMetricsF(font(12, 600)).horizontalAdvance(t) for t in (copy, ok)) + 18
        for i, a in enumerate(data[first:first + self.ROWS]):
            j, y = first + i, 48 + 55 * i
            pill(p, 14, y, w - 30, 49, "", QColor(255, 255, 255, 18), r=7)
            tw = w - 30 - bw - 50
            if "text" in a:
                link = a["text"].strip().lower().startswith(("http://", "https://", "www."))
                rows = paragraph(13, 400, tw, a["text"][:400])
                if len(rows) > 2:
                    rows = [rows[0], rows[1] + " " + rows[2]]  # il resto diventa puntini
                for k, t in enumerate(rows):
                    text(p, 24, y + (24.5 - 9 * len(rows)) + 18 * k, tw, 18, t, 13, color=lighter(o["accent"], 35) if link else INK)
            else:
                im = a["small"]
                k = min(70 / im.width(), 41 / im.height())
                p.drawImage(QRectF(22, y + (49 - im.height() * k) / 2, im.width() * k, im.height() * k), im)
                text(p, 22 + im.width() * k + 10, y, tw - im.width() * k - 8, 49, f"{a['size'][0]} × {a['size'][1]}", 12, color=DIM)
            did = ctx.state.get("done", (0, 0))
            now = did[0] == id(a) and time.time() - did[1] < 1.6
            bx = w - 16 - 32 - bw
            pill(p, bx, y + 11, bw, 27, ok if now else copy, QColor("#2E8B57") if now else c, INK if now else QColor("#101216"), 12, r=7)
            cx, cy = w - 32, y + 24.5
            p.setPen(QPen(DIM, 1.8, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(cx - 4, cy - 4), QPointF(cx + 4, cy + 4))
            p.drawLine(QPointF(cx + 4, cy - 4), QPointF(cx - 4, cy + 4))
            if not ctx.preview:
                ctx.hit(bx - 2, y + 4, bw + 2, 41, "copy", j)
                ctx.hit(w - 47, y + 4, 31, 41, "del", j)
        scrollbar(p, w - 9, 48, h - 60, self.ROWS, len(data), first)


def gb(v):
    v /= 2**30
    s, u = (f"{v / 1024:.2f}", "TB") if v >= 1000 else (f"{v:.0f}" if v >= 10 else f"{v:.1f}", "GB")
    return (s if i18n.lang() == "en" else s.replace(".", ",")) + " " + u


class Dischi(Kind):
    id, name = "dischi", "Dischi"
    desc = "Lo spazio libero su ogni disco del computer."
    words = "disco spazio libero occupato memoria ssd hard disk archiviazione"
    accent, sizes, source, wheel = "#4CA3FF", ("s", "m"), "disks", True
    options = [Opt("used", "Mostra lo spazio occupato", "bool", False)]
    rows = {"s": 2, "m": 4}

    def size(self, o): return (230, 158) if o["size"] == "s" else (320, 262)

    def scroll(self, st, step):
        a = st.get("top", 0)
        st["top"] = max(0, min(st.get("max", 0), a + step))
        return st["top"] != a

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        text(p, 18, 13, w - 36, 20, T("Dischi"), 14, 600)
        T1, G = 2**40, 2**30
        ds = [{"id": "C:", "name": "Windows", "total": 476 * G, "free": 187 * G, "used": 289 * G},
              {"id": "D:", "name": T("Archivio"), "total": 1.82 * T1, "free": 1.24 * T1, "used": .58 * T1}] if ctx.preview else ctx.source("disks")
        if not ds:
            text(p, 18, 42, w - 36, 22, T("Cerco i dischi…"), 13, color=DIM)
            return
        n = self.rows[o["size"]]
        ctx.state["max"] = max(0, len(ds) - n)
        first = ctx.state["top"] = min(ctx.state.get("top", 0), ctx.state["max"])
        for i, d in enumerate(ds[first:first + n]):
            y = 40 + 54 * i
            full = d["used"] / d["total"]
            nm = f"{d['name']} ({d['id']})" if d["name"] else d["id"]
            free = f"{gb(d['free'])} {T('liberi')}"
            text(p, 18, y, w - 36, 18, nm, 13, 600)
            p.setPen(Qt.NoPen)
            p.setBrush(FAINT)
            p.drawRoundedRect(QRectF(18, y + 20, w - 36, 7), 3.5, 3.5)
            p.setBrush(RED if full >= .9 else QColor(o["accent"]))
            p.drawRoundedRect(QRectF(18, y + 20, max(7, (w - 36) * full), 7), 3.5, 3.5)
            text(p, 18, y + 29, w - 36, 17, free, 12, color=DIM)
            if o["used"]:
                text(p, 18, y + 29, w - 36, 17, f"{gb(d['used'])} {T('usati' if o['size'] == 's' else 'occupati')}", 12, color=DIM, align=R)
        scrollbar(p, w - 8, 42, h - 56, n, len(ds), first)


class Volume(Kind):
    id, name = "volume", "Mixer volume"
    desc = "Il volume di ogni applicazione aperta, sempre a portata di mano."
    words = "audio suono app applicazioni muto cursore altoparlante"
    accent, sizes, source, wheel = "#4CA3FF", ("m", "l"), "mixer", True
    rows = {"m": 4, "l": 8}

    def size(self, o): return (340, 246) if o["size"] == "m" else (340, 438)

    scroll = Dischi.scroll

    def click(self, act, o, st, app):
        k, x = act[1]
        app.sources["mixer"].send("mute", k, x)
        st.setdefault("mine", {})[k] = (time.time(), None, x)
        return True

    def slide(self, act, frac, o, st, app):
        k = act[1]
        app.sources["mixer"].send("vol", k, frac)
        st.setdefault("mine", {})[k] = (time.time(), frac, False)

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        c = QColor(o["accent"])
        text(p, 18, 13, w - 36, 20, T("Mixer volume"), 14, 600)
        apps = [{"id": n, "exe": "", "name": n, "vol": v, "mute": m} for n, v, m in
                (("Spotify", .72, False), ("Google Chrome", .45, False), (T("Suoni di sistema"), .30, False), ("Discord", .85, True))
                ] if ctx.preview else ctx.source("mixer")
        if not apps:
            text(p, 18, 42, w - 36, 22, T("Nessuna app sta usando l'audio"), 13, color=DIM)
            return
        n = self.rows[o["size"]]
        ctx.state["max"] = max(0, len(apps) - n)
        first = ctx.state["top"] = min(ctx.state.get("top", 0), ctx.state["max"])
        mine = ctx.state.get("mine", {})
        for i, a in enumerate(apps[first:first + n]):
            y = 42 + 48 * i
            vol, mute = a["vol"], a["mute"]
            t, v, m = mine.get(a["id"], (0, None, None))
            if time.time() - t < 1.6:  # appena mosso: il valore letto da Windows arriva dopo
                vol, mute = vol if v is None else v, m
            pic = ctx.icon(a["exe"])
            if pic:
                p.drawPixmap(QRectF(18, y + 6, 28, 28), pic, QRectF(pic.rect()))
            else:
                pill(p, 18, y + 6, 28, 28, (a["name"] or "W")[0].upper(), QColor(255, 255, 255, 34), px=14, r=7)
            text(p, 56, y, w - 150, 18, a["name"] or T("Suoni di sistema"), 13, 500)
            text(p, w - 98, y, 44, 18, T("Muto") if mute else f"{round(vol * 100)}%", 12, color=DIM, align=R)
            x0, x1 = 56, w - 54
            p.setPen(Qt.NoPen)
            p.setBrush(FAINT)
            p.drawRoundedRect(QRectF(x0, y + 26, x1 - x0, 5), 2.5, 2.5)
            col = QColor(255, 255, 255, 90) if mute else c
            q = x0 + (x1 - x0) * vol
            p.setBrush(col)
            p.drawRoundedRect(QRectF(x0, y + 26, max(5, q - x0), 5), 2.5, 2.5)
            p.setBrush(QColor("#9AA1AD") if mute else INK)
            p.drawEllipse(QPointF(q, y + 28.5), 7, 7)
            ctx.hit(x0, y + 17, x1 - x0, 24, "slide", a["id"])
            self.speaker(p, w - 38, y + 20, mute)
            ctx.hit(w - 48, y + 4, 38, 36, "mute", (a["id"], not mute))
        scrollbar(p, w - 7, 42, h - 56, n, len(apps), first)

    @staticmethod
    def speaker(p, x, y, mute):
        col = RED if mute else DIM
        p.setPen(Qt.NoPen)
        p.setBrush(col)
        p.drawPolygon([QPointF(x, y - 3), QPointF(x + 4, y - 3), QPointF(x + 9, y - 7), QPointF(x + 9, y + 7), QPointF(x + 4, y + 3), QPointF(x, y + 3)])
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(col, 1.8, Qt.SolidLine, Qt.RoundCap))
        if mute:
            p.drawLine(QPointF(x + 13, y - 3.5), QPointF(x + 20, y + 3.5))
            p.drawLine(QPointF(x + 20, y - 3.5), QPointF(x + 13, y + 3.5))
        else:
            p.drawArc(QRectF(x + 6, y - 4.5, 9, 9), -55 * 16, 110 * 16)
            p.drawArc(QRectF(x + 5, y - 8.5, 17, 17), -55 * 16, 110 * 16)


from extra import Acqua, Caffe, FusiOrari, Oggi, Promemoria, SoleLuna, Stress  # noqa: E402  (usano le funzioni qui sopra)

KINDS = {k.id: k for k in (Meteo(), Orologio(), FusiOrari(), Calendario(), SoleLuna(), Note(), Promemoria(), Timer(), Oggi(), Caffe(), Acqua(), Stress(), Foto(), Musica(), Volume(), AppRapide(), Appunti(), Dispositivi(), Cpu(), CpuRam(), Rete(),
                           Dischi(), Batteria())}


class Ctx:
    """Tutto quello che serve per disegnare: dati, stato del widget e zone cliccabili."""

    def __init__(self, app=None, state=None, preview=False):
        self.app, self.preview = app, preview
        self.state = {} if state is None else state
        self.system, self.weather = (app.system, app.weather) if app else (None, None)
        self.hits = []

    def hit(self, x, y, w, h, what, arg):
        self.hits.append((QRectF(x, y, w, h), (what, arg)))

    def source(self, name): return self.app.sources[name].data

    def icon(self, exe): return self.app.icon(exe) if self.app and exe else None
