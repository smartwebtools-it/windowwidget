"""Window Widget - i sei widget: opzioni e disegno. Tutte le misure sono a scala 1."""
import calendar, math, time
from datetime import date, datetime, timedelta

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QLinearGradient, QPainter, QPainterPath, QPen

import i18n
from core import weather_kind
from i18n import T

INK, DIM, FAINT = QColor("#FFFFFF"), QColor(255, 255, 255, 165), QColor(255, 255, 255, 34)
RED = QColor("#E5343F")
ACCENTS = ["#4CA3FF", "#3DD6C6", "#5BD66F", "#F5C542", "#FF8A4C", "#FF6FA5", "#A78BFA", "#E6E9EF"]
FAMILY = ["Segoe UI Variable Display", "Segoe UI", "Inter", "Open Sans"]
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
class Kind:
    id = name = desc = words = ""
    accent = ACCENTS[0]
    options = []  # (chiave, etichetta, tipo, scelte, valore iniziale)

    def defaults(self):
        d = {"accent": self.accent, "opacity": 92, "scale": 100}
        d.update({k: v for k, _, _, _, v in self.options})
        return d

    def title(self, o): return T(self.name)
    def click(self, x, y, o, st): return False


class Meteo(Kind):
    id, name = "meteo", "Meteo"
    desc = "Temperatura, vento, umidità e previsioni della tua città."
    words = "tempo temperatura previsioni pioggia sole neve gradi città vento umidità"
    options = [("unit", "Temperatura", "choice", [("c", "°C"), ("f", "°F")], "c"),
               ("forecast", "Mostra i prossimi giorni", "bool", None, True)]
    sample = {"temp": 14, "feels": 13, "hum": 62, "wind": 11, "code": 2, "day": True, "at": 0, "days": None}

    def title(self, o):
        return f"{T(self.name)} · {o['city']['name']}" if o.get("city") else T(self.name)

    def size(self, o): return (300, 200) if o["forecast"] else (300, 116)

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        city = o.get("city") or {"name": T("La tua città")}
        if ctx.preview:
            t = date.today()
            d, failed = dict(self.sample), False
            d["days"] = [{"date": (t + timedelta(i)).isoformat(), "code": c, "max": a, "min": b}
                         for i, (c, a, b) in enumerate([(2, 15, 9), (0, 16, 8), (61, 13, 9), (3, 12, 7), (1, 14, 6)])]
        else:
            d, failed = ctx.weather.get(city) if "lat" in city else (None, False)
        if not d:
            text(p, 18, 14, w - 36, 22, city["name"], 15, 600)
            text(p, 18, 40, w - 36, 22, T("Nessuna connessione, riprovo tra poco" if failed else "Carico il meteo…"), 13,
                 color=DIM)
            return
        deg = lambda v: f"{round(v * 9 / 5 + 32 if o['unit'] == 'f' else v)}°"
        kind, words = weather_kind(d["code"])
        old = not ctx.preview and time.time() - d["at"] > 45 * 60
        text(p, 18, 13, 170, 20, city["name"], 14, 600)
        text(p, 16, 32, 150, 54, deg(d["temp"]) + o["unit"].upper(), 42, 600, QColor(o["accent"]))
        text(p, 18, 85, 264, 18, T("Dati delle") + " " + datetime.fromtimestamp(d["at"]).strftime("%H:%M") if old else
             f"{T(words)} · {T('vento')} {round(d['wind'])} km/h · {T('umidità')} {round(d['hum'])}%", 12, color=DIM)
        weather_icon(p, w - 88, 14, 68, kind, d["day"])
        if o["forecast"]:
            p.setPen(QPen(FAINT, 1))
            p.drawLine(QPointF(18, 112), QPointF(w - 18, 112))
            days = d["days"][1:5]
            cw = (w - 24) / max(1, len(days))
            for i, g in enumerate(days):
                x = 12 + cw * i
                text(p, x, 117, cw, 18, i18n.day(date.fromisoformat(g["date"]).weekday())[:3], 12, color=DIM, align=C)
                weather_icon(p, x + cw / 2 - 14, 137, 28, weather_kind(g["code"])[0])
                text(p, x, 168, cw, 20, f"{deg(g['max'])} / {deg(g['min'])}", 12, 600, align=C)


class Batteria(Kind):
    id, name = "batteria", "Batteria"
    desc = "Carica del portatile, con una faccina che cambia umore."
    words = "carica percentuale portatile alimentazione corrente faccina"
    accent = "#5BD66F"
    options = [("face", "Mostra la faccina", "bool", None, True),
               ("left", "Mostra il tempo rimasto", "bool", None, True)]

    def size(self, o): return (270, 116) if o["face"] else (190, 116)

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
        color = INK if alarm else QColor("#FF9F43") if pct <= 20 and not plug else QColor(o["accent"])
        card(p, w, h, o, "#B3202C" if alarm else None)
        text(p, 18, 13, 150, 20, T("Batteria"), 14, 600)
        text(p, 16, 31, 150, 46, f"{pct}%", 36, 600, color)
        sub = T("In carica" if plug and pct < 100 else "Carica completa" if plug else "Collega il caricatore" if alarm else "A batteria")
        if not plug and not alarm and o["left"] and secs and 0 < secs < 48 * 3600:
            sub = T("Restano") + (f" {secs // 3600} h {secs % 3600 // 60} min" if secs >= 3600 else f" {secs // 60} min")
        bw = 154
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
    options = [("graph", "Mostra il grafico", "bool", None, True)]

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
    options = [("gb", "Mostra i GB di RAM usati", "bool", None, True)]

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
    options = [("style", "Aspetto", "choice", [("digital", "Digitale"), ("analog", "Lancette")], "digital"),
               ("seconds", "Mostra i secondi", "bool", None, True),
               ("h24", "Formato 24 ore", "bool", None, True),
               ("date", "Mostra la data", "bool", None, True)]

    def size(self, o):
        if o["style"] == "analog":
            return (180, 206 if o["date"] else 180)
        return (270, 116 if o["date"] else 92)

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        n, c = datetime.now(), QColor(o["accent"])
        dot = "." if i18n.lang() == "de" else ""
        day = f"{i18n.day(n.weekday())}{',' if dot else ''} {n.day}{dot} {i18n.month(n.month - 1)}"
        if o["style"] == "digital":
            hh = f"{n.hour:02d}" if o["h24"] else str(n.hour % 12 or 12)
            s, f = f"{hh}:{n.minute:02d}", font(54, 600)
            tail = f"{n.second:02d}" if o["seconds"] else ""
            if not o["h24"]:
                tail += (" " if tail else "") + ("AM" if n.hour < 12 else "PM")
            digits = QFontMetricsF(f).horizontalAdvance("0")
            wide = QFontMetricsF(f).horizontalAdvance(":") + digits * (len(s) - 1)
            x = 18
            p.setFont(f)
            p.setPen(INK)
            for ch in s:  # cifre tutte larghe uguali: l'ora non balla
                cw = digits if ch != ":" else wide - digits * (len(s) - 1)
                p.drawText(QRectF(x - 4, 14, cw + 8, 62), C, ch)
                x += cw
            text(p, x + 9, 38, w - x - 12, 30, tail, 20, 600, c)
            if o["date"]:
                text(p, 19, 79, w - 36, 22, day[0].upper() + day[1:], 14, color=DIM)
            return
        cx = cy = w / 2
        r = w / 2 - 18
        for i in range(60 if o["seconds"] else 12):
            a = math.tau * i / (60 if o["seconds"] else 12)
            big = i % 5 == 0 or not o["seconds"]
            p.setPen(QPen(INK if big else QColor(255, 255, 255, 80), 2.2 if big else 1, Qt.SolidLine, Qt.RoundCap))
            k = r - (8 if big else 4)
            p.drawLine(QPointF(cx + math.sin(a) * k, cy - math.cos(a) * k), QPointF(cx + math.sin(a) * r, cy - math.cos(a) * r))

        def hand(turn, length, width, col):
            a = math.tau * turn
            p.setPen(QPen(col, width, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(cx, cy), QPointF(cx + math.sin(a) * length, cy - math.cos(a) * length))
        hand((n.hour % 12 + n.minute / 60) / 12, r * .52, 5, INK)
        hand((n.minute + n.second / 60) / 60, r * .78, 3.5, INK)
        if o["seconds"]:
            hand(n.second / 60, r * .86, 1.6, c)
        p.setPen(Qt.NoPen)
        p.setBrush(c)
        p.drawEllipse(QPointF(cx, cy), 4.5, 4.5)
        if o["date"]:
            text(p, 8, 174, w - 16, 20, f"{i18n.day(n.weekday())[:3]} {n.day}{dot} {i18n.month(n.month - 1)}", 13, color=DIM, align=C)


class Calendario(Kind):
    id, name = "calendario", "Calendario"
    desc = "Il mese intero con il giorno di oggi in evidenza."
    words = "mese giorno data settimana oggi anno"
    accent = "#4CA3FF"
    options = [("first", "La settimana inizia di", "choice", [(0, "Lunedì"), (6, "Domenica")], 0)]

    def size(self, o): return (270, 262)

    @staticmethod
    def month(st):
        t, k = date.today(), st.get("shift", 0)
        i = t.year * 12 + t.month - 1 + k
        return i // 12, i % 12 + 1

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        t, c = date.today(), QColor(o["accent"])
        y, m = self.month(ctx.state)
        text(p, 18, 13, 170, 24, f"{i18n.month(m - 1).capitalize()} {y}", 16, 600)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(DIM, 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        for cx, s in ((w - 58, -1), (w - 28, 1)):
            q = QPainterPath(QPointF(cx - 3 * s, 19))
            q.lineTo(cx + 3 * s, 25)
            q.lineTo(cx - 3 * s, 31)
            p.drawPath(q)
        cw = (w - 24) / 7
        for i in range(7):
            text(p, 12 + cw * i, 44, cw, 20, i18n.day((i + o["first"]) % 7)[0].upper(), 12, 600, DIM, C)
        for r, week in enumerate(calendar.Calendar(o["first"]).monthdatescalendar(y, m)):
            for i, d in enumerate(week):
                if d.month != m:
                    continue
                x, yy = 12 + cw * i, 67 + 30 * r
                if d == t:
                    p.setPen(Qt.NoPen)
                    p.setBrush(c)
                    p.drawEllipse(QPointF(x + cw / 2, yy + 15), 14, 14)
                col = QColor("#101216") if d == t else INK if d.weekday() < 6 else QColor("#FF8A8A")
                text(p, x, yy, cw, 30, str(d.day), 13, 700 if d == t else 400, col, C)

    def click(self, x, y, o, st):
        w = self.size(o)[0]
        if y > 42:
            return False
        if x > w - 43:
            st["shift"] = st.get("shift", 0) + 1
        elif x > w - 76:
            st["shift"] = st.get("shift", 0) - 1
        elif st.get("shift"):
            st["shift"] = 0  # un clic sul nome del mese riporta a oggi
        else:
            return False
        return True


KINDS = {k.id: k for k in (Meteo(), Batteria(), Cpu(), CpuRam(), Orologio(), Calendario())}


class Ctx:
    def __init__(self, system=None, weather=None, state=None, preview=False):
        self.system, self.weather, self.state, self.preview = system, weather, state or {}, preview
