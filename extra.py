"""Window Widget - i widget nati con la versione 2: fusi orari, sole e luna, promemoria, accadde oggi, caffe', acqua e stress."""
import math, re, time
from collections import deque
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from PySide6.QtCore import QPointF, QRectF, Qt, QUrl
from PySide6.QtGui import QColor, QCursor, QDesktopServices, QGuiApplication, QLinearGradient, QPainterPath, QPen, QRadialGradient

import core, i18n
from i18n import T
from widgets import C, DIM, FAINT, INK, R, Kind, Opt, card, paragraph, pill, scrollbar, text

DARK = QColor("#101216")


def zone(name):
    """Il fuso di una citta'; se il nome non si conosce, quello del PC."""
    try:
        return ZoneInfo(name)
    except Exception:
        return datetime.now().astimezone().tzinfo


def cross(p, cx, cy, r=4.5):
    p.setPen(QPen(DIM, 1.8, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(cx - r, cy - r), QPointF(cx + r, cy + r))
    p.drawLine(QPointF(cx + r, cy - r), QPointF(cx - r, cy + r))


def bar(p, x, y, w, frac, color, h=7):
    p.setPen(Qt.NoPen)
    p.setBrush(FAINT)
    p.drawRoundedRect(QRectF(x, y, w, h), h / 2, h / 2)
    if frac > 0:
        p.setBrush(color)
        p.drawRoundedRect(QRectF(x, y, max(h, w * min(1, frac)), h), h / 2, h / 2)


# ---------- fusi orari ----------
class FusiOrari(Kind):
    id, name = "fusi", "Fusi orari"
    desc = "Che ore sono adesso nelle città che scegli tu."
    words = "ora mondo città estero viaggio fuso orologio paesi"
    accent, sizes, keyboard, hint = "#4CA3FF", ("m", "l"), True, "Scrivi il nome della città"
    options = [Opt("h24", "Formato 24 ore", "bool", True)]
    ROOM, ROW, FOOT = {"m": 3, "l": 6}, 60, 48

    def defaults(self): return {**super().defaults(), "zones": []}

    def size(self, o): return (280, 44 + self.ROW * self.ROOM[o["size"]] + self.FOOT)

    def shown(self, o): return o["zones"][:self.ROOM[o["size"]]]

    def field(self, o, st=None):
        w, h = self.size(o)
        return (14, h - 42, w - 28 - 40, 32) if st and st.get("adding") else None

    def typing(self, s, o, st, app):
        q = st["query"] = s.strip()
        st["found"] = None
        if len(q) >= 2:
            def back(res):
                if st.get("query") == q:
                    st["found"], st["bad"] = res or [], res is None
                    app.refresh()
            app.later.go(lambda: core.search_city(q), back)

    def typed(self, s, o, st, app):
        found = [c for c in st.get("found") or [] if c.get("tz")]
        if found:
            self.take(found[0], o, st)

    def take(self, c, o, st):
        if len(o["zones"]) < self.ROOM[o["size"]]:
            o["zones"] = o["zones"] + [{"name": c["name"], "tz": c["tz"]}]
        st.update(adding=False, found=None, query="")

    def click(self, act, o, st, app):
        what, x = act
        if what == "add":
            st.update(adding=True, found=None, query="")
        elif what == "stop":
            st.update(adding=False, found=None, query="")
        elif what == "take":
            self.take(x, o, st)
        elif what == "del":
            o["zones"] = [z for i, z in enumerate(o["zones"]) if i != x]
        app.cfg.save()
        return True

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        c, n = QColor(o["accent"]), self.ROOM[o["size"]]
        text(p, 18, 12, w - 36, 22, T("Fusi orari"), 15, 600)
        zones = self.shown(o)
        if ctx.preview and not zones:
            zones = [{"name": a, "tz": b} for a, b in (("New York", "America/New_York"), ("Londra", "Europe/London"), ("Tokyo", "Asia/Tokyo"),
                                                       ("Sydney", "Australia/Sydney"), ("Dubai", "Asia/Dubai"), ("Los Angeles", "America/Los_Angeles"))][:n]
        if ctx.state.get("adding"):
            self.suggest(p, w, h, ctx)
            return
        here = datetime.now().astimezone()
        for i, z in enumerate(zones):
            y = 40 + self.ROW * i
            t = datetime.now(zone(z["tz"]))
            days = (t.date() - here.date()).days
            diff = (t.utcoffset() - here.utcoffset()).total_seconds() / 3600
            text(p, 18, y, w - 60, 18, T(z["name"]), 13, color=DIM)
            s = t.strftime("%H:%M") if o["h24"] else f"{t.hour % 12 or 12}:{t.minute:02d} {'AM' if t.hour < 12 else 'PM'}"
            text(p, 17, y + 17, w - 120, 36, s, 29, 600, INK if 7 <= t.hour < 20 else c)
            k = f"{diff:+.1f}".rstrip("0").rstrip(".").replace("-", "−")
            text(p, w - 130, y + 15, 112, 18, T("Stessa ora") if not diff else f"{k if i18n.lang() == 'en' else k.replace('.', ',')} h", 12, 600, align=R)
            text(p, w - 130, y + 33, 112, 17, T("Domani" if days > 0 else "Ieri" if days < 0 else "Oggi"), 12, color=DIM, align=R)
            if not ctx.preview:
                cross(p, w - 24, y + 8, 3.6)
                ctx.hit(w - 42, y - 6, 38, 28, "del", i)
        if not zones:
            for i, s in enumerate(paragraph(13, 400, w - 36, T("Aggiungi le città che ti interessano."))):
                text(p, 18, 44 + 19 * i, w - 36, 19, s, 13, color=DIM)
        full = len(o["zones"]) >= n
        pill(p, 14, h - 42, w - 28, 32, f"{T('Massimo')} {n} {T('città')}" if full else T("Aggiungi fuso orario"), QColor(255, 255, 255, 14 if full else 30), DIM if full else INK, 13)
        if not full and not ctx.preview:
            ctx.hit(14, h - 46, w - 28, 40, "add", 0)

    def suggest(self, p, w, h, ctx):
        """Le citta' trovate, al posto dei fusi, mentre si scrive."""
        st, found = ctx.state, ctx.state.get("found")
        if found:
            for i, a in enumerate([a for a in found if a.get("tz")][:3]):
                y = 42 + 52 * i
                pill(p, 14, y, w - 28, 46, "", QColor(255, 255, 255, 24), r=7)
                text(p, 26, y + 5, w - 52, 19, a["name"], 14, 600)
                text(p, 26, y + 24, w - 52, 17, a["where"], 12, color=DIM)
                ctx.hit(14, y, w - 28, 50, "take", a)
        else:
            s = "Scrivi una città e scegli quella giusta." if len(st.get("query") or "") < 2 else "Cerco…" if found is None else \
                "Connessione assente. Controlla internet e riprova." if st.get("bad") else "Nessuna città con questo nome"
            for i, r in enumerate(paragraph(13, 400, w - 36, T(s))):
                text(p, 18, 44 + 19 * i, w - 36, 19, r, 13, color=DIM)
        pill(p, w - 14 - 34, h - 42, 34, 32, "", QColor(255, 255, 255, 30))
        cross(p, w - 31, h - 26)
        ctx.hit(w - 52, h - 46, 48, 42, "stop", 0)


# ---------- sole e luna ----------
def sun_times(day, lat, lon):
    """Alba e tramonto in tempo universale (formule NOAA, precise al minuto). None se il sole non sorge o non tramonta."""
    n = (day - date(2000, 1, 1)).days
    out = []
    for side in (-1, 1):
        t = n - lon / 360 + (.25 if side > 0 else -.25)
        for _ in range(3):
            g = math.radians((357.5291 + .98560028 * t) % 360)
            lam = math.radians((math.degrees(g) + 1.9148 * math.sin(g) + .02 * math.sin(2 * g) + .0003 * math.sin(3 * g) + 282.9372) % 360)
            dec = math.asin(math.sin(lam) * math.sin(math.radians(23.4393)))
            cos = (math.sin(math.radians(-.833)) - math.sin(math.radians(lat)) * math.sin(dec)) / (math.cos(math.radians(lat)) * math.cos(dec))
            if abs(cos) > 1:
                return None, None, dec * lat > 0
            t = n - lon / 360 + .0053 * math.sin(g) - .0069 * math.sin(2 * lam) + side * math.degrees(math.acos(cos)) / 360
        out.append(datetime(2000, 1, 1, 12, tzinfo=timezone.utc) + timedelta(days=t))
    return out[0], out[1], None


def moon_age(when):
    """Quanto la luna e' avanti rispetto al sole, in gradi: 0 nuova, 90 primo quarto, 180 piena, 270 ultimo quarto."""
    d = (when - datetime(2000, 1, 1, 12, tzinfo=timezone.utc)).total_seconds() / 86400
    S = lambda a: math.sin(math.radians(a))
    m, ms, dd, f = 134.963 + 13.064993 * d, 357.529 + .98560028 * d, 297.850 + 12.190749 * d, 93.272 + 13.229350 * d
    moon = 218.316 + 13.176396 * d + 6.289 * S(m) - 1.274 * S(m - 2 * dd) + .658 * S(2 * dd) - .186 * S(ms) + .214 * S(2 * m) - .114 * S(2 * f)
    sun = 280.459 + .98564736 * d + 1.915 * S(ms) + .02 * S(2 * ms)
    return (moon - sun) % 360


PHASES = ["Luna nuova", "Falce crescente", "Primo quarto", "Gibbosa crescente", "Luna piena", "Gibbosa calante", "Ultimo quarto", "Falce calante"]


def phase_name(a):
    """Le quattro fasi principali valgono per il giorno in cui cadono, le altre per i giorni in mezzo."""
    k = round(a / 90) % 4
    return PHASES[2 * k] if abs((a - 90 * k + 180) % 360 - 180) < 6.5 else PHASES[2 * int(a // 90) + 1]


def draw_moon(p, cx, cy, r, age, south=False):
    p.save()
    p.translate(cx, cy)
    if south:
        p.rotate(180)
    disc = QPainterPath()
    disc.addEllipse(QPointF(0, 0), r, r)
    p.fillPath(disc, QColor("#2B303A"))
    lit, k = QPainterPath(), math.cos(math.radians(age))  # il bordo della luce e' mezza ellisse
    lit.moveTo(0, -r)
    side = 1 if age < 180 else -1
    lit.arcTo(QRectF(-r, -r, 2 * r, 2 * r), 90, -180 * side)
    e = abs(k) * r
    lit.arcTo(QRectF(-e, -r, 2 * e, 2 * r), 270, 180 * side * (1 if k > 0 else -1))
    lit.closeSubpath()
    g = QRadialGradient(QPointF(-r * .25, -r * .3), r * 1.5)
    g.setColorAt(0, QColor("#FBF6E6"))
    g.setColorAt(1, QColor("#CDC5AE"))
    p.setClipPath(disc)
    p.fillPath(lit, g)
    p.setClipPath(lit, Qt.IntersectClip)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(150, 143, 122, 90))
    for x, y, s in ((-.35, -.35, .27), (.1, -.5, .16), (.38, -.12, .2), (-.12, .08, .17), (-.5, .2, .13), (.2, .45, .22), (-.25, .58, .12), (.62, .3, .1)):
        p.drawEllipse(QPointF(x * r, y * r), s * r, s * r)
    p.restore()


class SoleLuna(Kind):
    id, name = "sole", "Sole e Luna"
    desc = "La luna di stasera, con alba e tramonto nella tua città."
    words = "alba tramonto fase lunare luna piena sole notte cielo"
    accent, accent_name, sizes, size0, city = "#FFC83D", "", ("s",), "s", True

    def title(self, o): return f"{T(self.name)} · {o['city']['name']}" if o.get("city") else T(self.name)

    def size(self, o): return 190, 218

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        a = o.get("city") or {"name": T("La tua città"), "lat": 44.405, "lon": 8.944, "tz": "Europe/Rome"}
        z = zone(a.get("tz") or "")
        now = datetime.now(z)
        age = 75 if ctx.preview else moon_age(now.astimezone(timezone.utc))
        text(p, 12, 10, w - 24, 18, a["name"], 13, 600, align=C)
        draw_moon(p, w / 2, 78, 42, age, a["lat"] < 0)
        text(p, 8, 126, w - 16, 22, T(phase_name(age)), 15, 600, align=C)
        up, down, always = sun_times(now.date(), a["lat"], a["lon"])
        if up is None:
            for i, s in enumerate(paragraph(13, 400, w - 28, T("Oggi il sole non tramonta" if always else "Oggi il sole non sorge"))):
                text(p, 14, 160 + 18 * i, w - 28, 18, s, 13, color=DIM, align=C)
            return
        for i, (t, s) in enumerate(((up, "Alba"), (down, "Tramonto"))):
            x = 12 + (w - 24) / 2 * i
            self.sun(p, x + (w - 24) / 4, 166, i == 0)
            text(p, x, 176, (w - 24) / 2, 18, t.astimezone(z).strftime("%H:%M"), 14, 600, align=C)
            text(p, x, 193, (w - 24) / 2, 16, T(s), 12, color=DIM, align=C)

    @staticmethod
    def sun(p, x, y, up):
        c = QColor("#FFC83D" if up else "#FF8A4C")
        p.setPen(Qt.NoPen)
        p.setBrush(c)
        p.drawPie(QRectF(x - 7, y - 7, 14, 14), 0, 180 * 16)
        p.setPen(QPen(c, 1.8, Qt.SolidLine, Qt.RoundCap))
        for d in (0, 45, 90, 135, 180):
            a = math.radians(d)
            p.drawLine(QPointF(x + math.cos(a) * 9.5, y - math.sin(a) * 9.5), QPointF(x + math.cos(a) * 12, y - math.sin(a) * 12))
        p.drawLine(QPointF(x - 13, y + 3), QPointF(x + 13, y + 3))


# ---------- accadde oggi ----------
class Oggi(Kind):
    id, name = "oggi", "Accadde oggi"
    desc = "Ogni giorno un fatto successo in questa data, da Wikipedia."
    words = "storia fatto storico ricorrenza anniversario curiosità wikipedia"
    accent, sizes, source, wheel = "#F5A742", ("m", "l"), "today", True
    SHOW = {"m": 1, "l": 3}

    def size(self, o): return (340, 176) if o["size"] == "m" else (360, 404)

    def scroll(self, st, step):
        a = st.get("top", 0)
        st["top"] = max(0, min(st.get("max", 0), a + step))
        return st["top"] != a

    def click(self, act, o, st, app):
        if act[1].startswith("https://"):
            QDesktopServices.openUrl(QUrl(act[1]))
        return False

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        c, n, t = QColor(o["accent"]), self.SHOW[o["size"]], date(2026, 12, 28) if ctx.preview else date.today()
        dot = "." if i18n.lang() == "de" else ""
        text(p, 18, 12, 200, 22, T("Accadde oggi"), 15, 600)
        text(p, w - 150, 12, 132, 22, f"{t.day}{dot} {i18n.month(t.month - 1)}", 13, color=DIM, align=R)
        d = {"facts": [{"year": y, "text": T(s), "url": ""} for y, s in ((1895, "A Parigi i fratelli Lumière proiettano i primi film davanti a un pubblico pagante."),
             (1065, "A Londra viene consacrata l'abbazia di Westminster."), (1973, "Negli Stati Uniti nasce la legge che protegge le specie in pericolo."))]} if ctx.preview else ctx.source("today")
        facts = (d or {}).get("facts")
        if not facts:
            text(p, 18, 44, w - 36, 20, T("Nessuna connessione, riprovo tra poco" if not ctx.preview and ctx.app.sources["today"].error else "Cerco cosa è successo…"), 13, color=DIM)
            return
        ctx.state["max"] = max(0, len(facts) - n)
        first = ctx.state["top"] = min(ctx.state.get("top", 0), ctx.state["max"])
        rh = (h - 46 - 26) / n
        for i, a in enumerate(facts[first:first + n]):
            y = 42 + rh * i
            text(p, 18, y, 150, 28, str(a["year"]) if a["year"] > 0 else f"{-a['year']} {T('a.C.')}", 22, 700, c)
            rows, room = paragraph(14, 400, w - 40, a["text"]), 4 if n == 1 else 4
            if len(rows) > room:
                rows = rows[:room - 1] + [" ".join(rows[room - 1:])]
            for j, s in enumerate(rows):
                text(p, 18, y + 29 + 18.5 * j, w - 36, 18, s, 14)
            if a["url"]:
                ctx.hit(10, y, w - 20, rh - 2, "open", a["url"])
        text(p, 18, h - 24, w - 36, 16, "Wikipedia", 11, color=DIM)
        scrollbar(p, w - 8, 44, h - 76, n, len(facts), first)


# ---------- caffe' e acqua ----------
class Drink(Kind):
    """Un clic sulla tazzina e il conto sale. Di lato oggi e questa settimana."""
    sizes, moves = ("m",), True
    goal_name, goal, goals, each = "", 4, (1, 10), ""

    def __init__(self):
        self.options = [Opt("goal", self.goal_name, "steps", self.goal, self.goals)]

    def defaults(self): return {**super().defaults(), "log": {}}

    def size(self, o): return 320, 150

    def click(self, act, o, st, app):
        self.add(o, 1)
        st["sip"] = time.monotonic()
        app.cfg.save()
        return True

    @staticmethod
    def add(o, n):
        t = date.today()
        log = {k: v for k, v in o["log"].items() if k >= (t - timedelta(14)).isoformat()}
        log[t.isoformat()] = max(0, log.get(t.isoformat(), 0) + n)
        o["log"] = log

    def menu(self, act, o, st, app):
        def undo():
            self.add(o, -1)
            app.cfg.save()
            app.refresh()
        return ([(T("Togli l'ultimo"), undo)] if o["log"].get(date.today().isoformat()) else []), False

    def frame(self, o, st, app): return time.monotonic() - st.get("sip", -9) < 1.4

    @staticmethod
    def counts(o):
        t = date.today()
        days = [(t - timedelta(i)).isoformat() for i in range(t.weekday() + 1)]
        return o["log"].get(t.isoformat(), 0), sum(o["log"].get(d, 0) for d in days)

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        a = min(1, (time.monotonic() - ctx.state.get("sip", -9)) / 1.3)
        level = abs(1 - 2 * a) if a < 1 else 1  # si beve e si riempie di nuovo
        text(p, 18, 12, w - 36, 22, T(self.name), 15, 600)
        self.cup(p, 68, 90, level)
        ctx.hit(12, 38, 112, h - 44, "drink", 0)
        c = QColor(o["accent"])
        day, week = (2, 9) if ctx.preview else self.counts(o)
        over = self.id == "caffe" and day > o["goal"]
        for i, (s, n, top) in enumerate((("Bevuti oggi", day, o["goal"]), ("Questa settimana", week, o["goal"] * 7))):
            y = 44 + 48 * i
            text(p, 138, y, 126, 18, T(s), 13, color=DIM)
            text(p, w - 68, y - 5, 50, 26, str(n), 20, 700, QColor("#FF6B61") if over and not i else INK, R)
            bar(p, 138, y + 24, w - 156, n / top, QColor("#FF6B61") if over and not i else c)


class Caffe(Drink):
    id, name = "caffe", "Contatore caffè"
    desc = "Un clic sulla tazzina ogni volta che bevi un caffè."
    words = "caffè tazzina espresso conta bevuti giornata"
    accent, goal_name, goal, goals = "#D08A4E", "Caffè al giorno da non superare", 4, (1, 10)

    def cup(self, p, x, y, level):
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 60))
        p.drawEllipse(QRectF(x - 44, y + 26, 88, 16))
        p.setBrush(QColor("#E9EDF3"))
        p.drawEllipse(QRectF(x - 44, y + 22, 88, 16))
        p.setBrush(QColor("#C6CDD8"))
        p.drawEllipse(QRectF(x - 28, y + 25, 56, 9))
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor("#DCE2EA"), 6))
        p.drawEllipse(QRectF(x + 20, y - 16, 22, 24))
        q = QPainterPath(QPointF(x - 32, y - 22))
        q.cubicTo(QPointF(x - 32, y + 14), QPointF(x - 20, y + 30), QPointF(x, y + 30))
        q.cubicTo(QPointF(x + 20, y + 30), QPointF(x + 32, y + 14), QPointF(x + 32, y - 22))
        g = QLinearGradient(x - 32, 0, x + 32, 0)
        g.setColorAt(0, QColor("#FFFFFF"))
        g.setColorAt(1, QColor("#D3DAE4"))
        p.fillPath(q, g)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#F6F8FB"))
        p.drawEllipse(QRectF(x - 32, y - 31, 64, 18))
        p.setBrush(QColor("#B9C1CD"))
        p.drawEllipse(QRectF(x - 28, y - 28.5, 56, 13))
        if level > .04:
            k = .55 + .45 * level
            p.setBrush(QColor("#4A2A17"))
            p.drawEllipse(QRectF(x - 28 * k, y - 22 + 5 * (1 - level) - 6.5 * k, 56 * k, 13 * k))
            p.setBrush(QColor("#8A5530"))
            p.drawEllipse(QRectF(x - 20 * k, y - 22 + 5 * (1 - level) - 4 * k, 34 * k, 7 * k))
        if level > .9:
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(255, 255, 255, 80), 2.4, Qt.SolidLine, Qt.RoundCap))
            for d in (-11, 1, 13):
                s = QPainterPath(QPointF(x + d, y - 35))
                s.cubicTo(QPointF(x + d - 6, y - 40), QPointF(x + d + 6, y - 44), QPointF(x + d, y - 50))
                p.drawPath(s)


class Acqua(Drink):
    id, name = "acqua", "Contatore acqua"
    desc = "Un clic sul bicchiere ogni volta che bevi un po' d'acqua."
    words = "acqua bicchiere bere idratazione conta salute"
    accent, goal_name, goal, goals = "#4CA3FF", "Bicchieri al giorno da raggiungere", 8, (1, 16)

    def cup(self, p, x, y, level):
        X = lambda s, k: x + s * (22 + 9 * k)  # k: 0 in basso, 1 in alto
        top, low = y - 44, y + 34
        glass = QPainterPath(QPointF(X(-1, 1), top))
        glass.lineTo(X(-1, 0), low)
        glass.quadTo(QPointF(x, low + 9), QPointF(X(1, 0), low))
        glass.lineTo(X(1, 1), top)
        p.fillPath(glass, QColor(255, 255, 255, 26))
        k = .82 * level
        if k > .03:
            yy = low - (low - top) * k
            r = X(1, k) - x - 3
            water = QPainterPath(QPointF(x - r, yy))
            water.lineTo(X(-1, 0) + 3, low - 2)
            water.quadTo(QPointF(x, low + 6), QPointF(X(1, 0) - 3, low - 2))
            water.lineTo(x + r, yy)
            g = QLinearGradient(0, yy, 0, low)
            g.setColorAt(0, QColor("#6CBBFF"))
            g.setColorAt(1, QColor("#2D7DE0"))
            p.fillPath(water, g)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#A9D8FF"))
            p.drawEllipse(QRectF(x - r, yy - 4.5, 2 * r, 9))
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(255, 255, 255, 190), 2.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPath(glass)
        p.drawEllipse(QRectF(X(-1, 1), top - 6, 2 * (X(1, 1) - x), 12))
        p.setPen(QPen(QColor(255, 255, 255, 90), 3, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(X(-1, .75) + 9, y - 22), QPointF(X(-1, .3) + 9, y + 12))


# ---------- stress ----------
class Stress(Kind):
    """Guarda solo quanto si agita il cursore. Le posizioni non si salvano e non escono dal PC."""
    id, name = "stress", "Stress"
    desc = "Se muovi il mouse freneticamente ti invita a respirare un minuto."
    words = "calma respirazione relax rilassarsi ansia pausa mouse"
    accent, sizes, size0, moves = "#5BD6B4", ("s",), "s", True
    options = [Opt("voice", "Voce che ti guida", "bool", True),
               Opt("sense", "Sensibilità", "choice", "m", [("s", "Bassa"), ("m", "Media"), ("l", "Alta")])]
    SPEED = {"s": 1.5, "m": 1.0, "l": .6}  # larghezze di schermo al secondo
    STEPS = (("Inspira", 4), ("Trattieni", 2), ("Espira", 6))
    ROUNDS = 5

    def size(self, o): return 190, 200

    def click(self, act, o, st, app):
        if act[0] == "go":
            st.update(start=time.monotonic(), said=None, alert=False)
        else:
            st["start"] = None
            app.voice.stop()
        return True

    def gone(self, st, app):
        if st.get("start"):
            app.voice.stop()

    def breath(self, st):
        """(fase, quanto ne e' passato da 0 a 1, giro) oppure None se l'esercizio e' finito."""
        t = time.monotonic() - st["start"]
        turn = sum(n for _, n in self.STEPS)
        r, t = int(t // turn), t % turn
        if r >= self.ROUNDS:
            return None
        for i, (_, n) in enumerate(self.STEPS):
            if t < n:
                return i, t / n, r
            t -= n

    @staticmethod
    def frantic(path, turns, width, need):
        """Un secondo e' frenetico se il cursore fa tanta strada cambiando direzione piu' volte."""
        return path > need * width and turns >= 3

    def watch(self, st, x, y, width, need, now):
        """Un campione alla volta: dieci al secondo. Vero quando per un minuto quasi ogni secondo e' stato frenetico."""
        a = st.setdefault("watch", {"at": now, "pos": (x, y), "dir": (0, 0), "path": 0, "turns": 0, "sec": now, "log": deque(maxlen=62)})
        dx, dy = x - a["pos"][0], y - a["pos"][1]
        a["pos"], a["path"] = (x, y), a["path"] + math.hypot(dx, dy)
        if abs(dx) + abs(dy) > 8:
            if dx * a["dir"][0] + dy * a["dir"][1] < 0:
                a["turns"] += 1
            a["dir"] = (dx, dy)
        if now - a["sec"] >= 1:
            a["log"].append(self.frantic(a["path"], a["turns"], width, need))
            a.update(sec=now, path=0, turns=0)
            if len(a["log"]) >= 61 and sum(a["log"]) >= 46:
                a["log"].clear()
                return True
        return False

    def frame(self, o, st, app):
        now = time.monotonic()
        if st.get("start"):
            b = self.breath(st)
            if b is None:
                st.update(start=None, done=now)
                if o["voice"]:
                    app.voice.say(T("Ottimo lavoro"))
            elif st.get("said") != (b[2], b[0]):
                st["said"] = (b[2], b[0])
                if o["voice"]:
                    app.voice.say(T(self.STEPS[b[0]][0]))
            return True
        if now - st.get("last", 0) >= .1:
            st["last"] = now
            q, s = QCursor.pos(), QGuiApplication.primaryScreen()
            if self.watch(st, q.x(), q.y(), s.geometry().width() if s else 1920, self.SPEED[o["sense"]], now):
                st.update(alert=True, since=now)
                return True
            if st.get("alert") and now - st["since"] > 900:  # dopo un quarto d'ora l'invito sparisce da solo
                st["alert"] = False
                return True
        return False

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        st, c = ctx.state, QColor(o["accent"])
        run = st.get("start") and self.breath(st)
        alert = st.get("alert") and not run
        card(p, w, h, o, "#B3202C" if alert else None)
        text(p, 14, 11, w - 28, 20, T("Stress"), 14, 600)
        cx, cy = w / 2, 92
        if run:
            i, k, r = run
            k = k * k * (3 - 2 * k)
            size = 24 + 26 * (k if i == 0 else 1 if i == 1 else 1 - k)
            for e, a in ((9, 40), (4, 70), (0, 255)):
                p.setPen(Qt.NoPen)
                q = QColor(c)
                q.setAlpha(a)
                p.setBrush(q)
                p.drawEllipse(QPointF(cx, cy), size + e, size + e)
            text(p, cx - 60, cy - 12, 120, 24, T(self.STEPS[i][0]), 14, 700, DARK, C)
            for j in range(self.ROUNDS):
                p.setPen(Qt.NoPen)
                p.setBrush(c if j <= r else FAINT)
                p.drawEllipse(QPointF(cx + 13 * (j - 2), 158), 3.4, 3.4)
            pill(p, 34, 168, w - 68, 24, T("Basta così"), QColor(255, 255, 255, 28), px=12, r=7)
            ctx.hit(30, 164, w - 60, 32, "stop", 0)
            return
        self.face(p, cx, 78, 32, c, alert)
        happy = time.monotonic() - st.get("done", -99) < 12
        text(p, 6, 118, w - 12, 20, T("Sei un po' agitato?" if alert else "Ottimo lavoro" if happy else "Tutto tranquillo"), 13, 600, align=C)
        pill(p, 14, 148, w - 28, 38, T("Rilassati" if alert else "Respira un minuto"), INK if alert else QColor(255, 255, 255, 28), QColor("#B3202C") if alert else INK, 14, 700 if alert else 600, 10)
        if not ctx.preview:
            ctx.hit(10, 144, w - 20, 46, "go", 0)

    @staticmethod
    def face(p, x, y, r, c, alert):
        p.setPen(Qt.NoPen)
        p.setBrush(INK if alert else c)
        p.drawEllipse(QPointF(x, y), r, r)
        ink = QColor("#B3202C") if alert else QColor("#17191D")
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(ink, 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        k = r / 32
        for s in (-1, 1):
            if alert:  # occhi stretti
                p.drawPolyline([QPointF(x + s * 17 * k, y - 11 * k), QPointF(x + s * 8 * k, y - 6 * k), QPointF(x + s * 17 * k, y - 1 * k)])
            else:  # occhi chiusi, sereni
                p.drawArc(QRectF(x + s * 12 * k - 5 * k, y - 9 * k, 10 * k, 8 * k), 180 * 16, 180 * 16)
        if alert:
            p.drawPolyline([QPointF(x + d * k, y + (12 + 4 * (i % 2)) * k) for i, d in enumerate((-12, -6, 0, 6, 12))])
        else:
            p.drawArc(QRectF(x - 11 * k, y - 1 * k, 22 * k, 16 * k), 200 * 16, 140 * 16)


# ---------- promemoria ----------
WORDS = {  # per ogni lingua: oggi, domani, dopodomani, stasera, fra N minuti/ore/giorni, alle N, mattina, pomeriggio o sera
    "it": (r"oggi", r"domani", r"dopodomani", r"stasera|stanotte", r"(?:tra|fra)\s+", r"minut[oi]|min", r"or[ae]", r"giorn[oi]", r"(?:alle|all'|all’|ore|h|per le|dalle)\s*",
           r"(?:di|del|la)\s*(?:mattin[ao]|mattinata)|stamattina|mattina", r"(?:di|del|la|nel)?\s*(?:pomeriggio|sera)|stasera"),
    "en": (r"today", r"tomorrow", r"day after tomorrow", r"tonight", r"in\s+", r"min(?:ute)?s?", r"hours?", r"days?", r"at\s*", r"in the morning|a\.?m\.?\b", r"in the (?:afternoon|evening)|p\.?m\.?\b|tonight"),
    "fr": (r"aujourd['’]hui", r"demain", r"après[- ]demain", r"ce soir", r"dans\s+", r"min(?:ute)?s?", r"heures?", r"jours?", r"(?:à|a|vers)\s*", r"du matin|ce matin", r"de l['’]après-midi|du soir|ce soir"),
    "es": (r"hoy", r"mañana", r"pasado mañana", r"esta noche", r"(?:en|dentro de)\s+", r"min(?:uto)?s?", r"horas?", r"días?", r"a las?\s*", r"de la mañana", r"de la (?:tarde|noche)|esta (?:tarde|noche)"),
    "de": (r"heute", r"morgen", r"übermorgen", r"heute abend", r"in\s+", r"min(?:ute[n]?)?", r"stunden?", r"tage?n?", r"(?:um|gegen)\s*", r"morgens|vormittags|früh", r"nachmittags|abends|(?:heute|morgen) abend"),
}
ONE = {"un": 1, "uno": 1, "una": 1, "un'": 1, "a": 1, "an": 1, "one": 1, "une": 1, "ein": 1, "eine": 1, "einer": 1, "einem": 1, "mezz'": .5}


def read_when(s, now=None, lang=None):
    """«chiamare il nonno domani alle 18» -> la data e l'ora. None se nel testo non ci sono."""
    now, lang = now or datetime.now(), lang or i18n.lang()
    today, tomorrow, after, tonight, inn, mins, hours, days, at, morning, evening = WORDS[lang]
    s = " " + " ".join(s.lower().replace("’", "'").split()) + " "
    if lang == "it":
        s = s.replace(" all'una ", " alle 13 ")
    has = lambda r: re.search(rf"(?<!\w)(?:{r})(?!\w)", s)
    # fra dieci minuti, fra un'ora e mezza, fra due giorni
    if lang == "it" and has(r"(?:tra|fra) mezz'ora"):
        return now + timedelta(minutes=30)
    m = re.search(rf"(?<!\w){inn}(\d+|{'|'.join(ONE)})\s*({mins}|{hours}|{days})(?!\w)( e mezz[ao])?", s)
    if m:
        n = ONE[m[1]] if m[1] in ONE else int(m[1])
        if n > 5000:
            return None
        if re.fullmatch(mins, m[2]):
            return now + timedelta(minutes=n)
        if re.fullmatch(hours, m[2]):
            return now + timedelta(hours=n + (.5 if m[3] else 0))
    ahead = n if m else None
    # il giorno
    day, rest = None, s
    if ahead is not None:
        day = now.date() + timedelta(ahead)
        rest = s.replace(m[0], " ")
    elif has(after):
        day = now.date() + timedelta(2)
    elif has(tomorrow) and not (lang == "es" and not re.search(r"(?<!la )mañana", s)):
        day = now.date() + timedelta(1)
    elif has(today) or has(tonight):
        day = now.date()
    if day is None:
        for i, names in enumerate(i18n.MONTHS[lang].lower().split()):
            x = re.search(rf"(?<!\d)(\d{{1,2}})(?:\.|°|º|st|nd|rd|th|er)?\s*(?:de\s+|of\s+)?{names}(?!\w)(?:\s+(?:de\s+)?(20\d\d))?", s) or \
                re.search(rf"(?<!\w){names}\s+(\d{{1,2}})(?:st|nd|rd|th)?(?![\d:])(?:,?\s+(20\d\d))?", s)
            if x:
                day = real_day(now, int(x[1]), i + 1, x[2])
                rest = s.replace(x[0], " ")
                if day is None:  # 30 febbraio
                    return None
                break
    if day is None:
        x = re.search(r"(?<![\d:.])(\d{1,2})[/.-](\d{1,2})(?:[/.-](\d{2,4}))?(?![\d:])", s)
        if x and int(x[2]) <= 12 and ("/" in x[0] or x[3] or lang == "de"):
            day = real_day(now, int(x[1]), int(x[2]), x[3])
            rest = s.replace(x[0], " ")
            if day is None:
                return None
    if day is None:
        for i, name in enumerate(i18n.DAYS[lang].lower().split()):
            if has(name) or lang == "it" and has(name.replace("ì", "i'").replace("ì", "i")) or lang == "it" and has(name.replace("ì", "i")):
                day = now.date() + timedelta((i - now.weekday() - 1) % 7 + 1)
    # l'ora
    h = mi = None
    num = r"(\d{1,2})(?:\s*(?:[:.,h]|uhr|h)\s*(\d{2}))?"
    x = re.search(rf"(?<!\w){at}{num}(?!\d)(?!\s*(?:%|euro|€))( e mezz[ao]| e un quarto)?", rest) or re.search(r"(?<![\d/.])(\d{1,2})\s*(?::|h)\s*(\d{2})(?!\d)", rest) \
        or re.search(r"(?<![\d/.])(\d{1,2})\s*()(?=[ap]\.?m\.?\b|uhr|h\b|heures)", rest)
    if x:
        h, mi = int(x[1]), int(x[2] or 0)
        if x.re.groups >= 3 and x[3]:
            mi = 30 if "mezz" in x[3] else 15
        if h < 12 and has(evening):
            h += 12
        elif h == 12 and has(morning):
            h = 0
    elif has(r"mezzogiorno|noon|midi|mediodía|mittags?"):
        h, mi = 12, 0
    elif has(r"mezzanotte|midnight|minuit|medianoche|mitternacht"):
        h, mi = 0, 0
        day = (day or now.date()) + timedelta(1)
    elif has(tonight):
        h, mi = 21, 0
    if h is None:
        if day is None:
            return None
        h, mi = (9, 0) if day > now.date() else (None, None)  # solo il giorno: alle nove di mattina
        if h is None:
            return None
    if h > 23 or mi > 59:
        return None
    if day is None:
        t = datetime(now.year, now.month, now.day, h, mi)
        if t <= now and h < 12 and t + timedelta(hours=12) > now and not has(morning):  # «alle 6» detto alle 15 vuol dire le 18
            t += timedelta(hours=12)
        return t if t > now else t + timedelta(1)
    return datetime(day.year, day.month, day.day, h, mi)


def real_day(now, d, m, y):
    try:
        if y:
            return date(int(y) + (2000 if int(y) < 100 else 0), m, d)
        t = date(now.year, m, d)
        return t if t >= now.date() else date(now.year + 1, m, d)
    except ValueError:
        return None


def say_when(t, now=None):
    """«Oggi 18:00», «Domani 9:00», «Venerdì 18:00», «5 gennaio 18:00»."""
    now = now or datetime.now()
    n = (t.date() - now.date()).days
    dot = "." if i18n.lang() == "de" else ""
    d = T("Oggi") if n == 0 else T("Domani") if n == 1 else T("Ieri") if n == -1 else i18n.day(t.weekday()).capitalize() if 1 < n < 7 else \
        f"{t.day}{dot} {i18n.month(t.month - 1)}" + (f" {t.year}" if t.year != now.year else "")
    return f"{d} {t.strftime('%H:%M')}"


class Promemoria(Kind):
    id, name = "promemoria", "Promemoria rapidi"
    desc = "Scrivi «chiamare il nonno alle 18»: all'ora giusta ti avvisa."
    words = "ricorda avviso notifica sveglia impegni appuntamento cose da fare"
    accent, sizes, keyboard, wheel, moves, hint = "#A78BFA", ("m", "l"), True, True, True, "Es. chiamare il nonno alle 18"
    options = [Opt("sound", "Suono all'ora giusta", "bool", True)]

    def defaults(self): return {**super().defaults(), "todo": []}

    def notice(self): return T("Ricordati di specificare anche il giorno e l'orario nel testo del tuo promemoria.")

    def size(self, o): return (320, 250) if o["size"] == "m" else (360, 420)

    def field(self, o, st=None):
        w, h = self.size(o)
        return 14, h - 48, w - 28, 34

    def scroll(self, st, step):
        a = st.get("top", 0)
        st["top"] = max(0, min(st.get("max", 0), a + 40 * step))
        return st["top"] != a

    def typed(self, s, o, st, app):
        t = read_when(s)
        now = datetime.now()
        if t is None or t < now - timedelta(minutes=1):
            st["help"] = "Non ho capito quando. Scrivi anche il giorno e l'ora, per esempio «domani alle 18»." if t is None else "Quest'ora è già passata. Scrivine una che deve ancora arrivare."
            return False
        st["help"] = ""
        o["todo"] = sorted(o["todo"] + [{"text": s, "at": t.timestamp(), "rung": False}], key=lambda a: a["at"])
        return True

    def typing(self, s, o, st, app): st["help"] = ""

    def click(self, act, o, st, app):
        o["todo"] = [a for i, a in enumerate(o["todo"]) if i != act[1]]
        app.cfg.save()
        return True

    def tick(self, o, st, app):
        now = time.time()
        due = [a for a in o["todo"] if not a["rung"] and now >= a["at"]]
        for a in due:
            a["rung"] = True
            app.notify(a["text"], 15000)
        if due:
            st["top"] = 0
            if o["sound"]:
                core.play_chime()
        return bool(due)

    def frame(self, o, st, app):
        st["skip"] = (st.get("skip", 0) + 1) % 3
        return not st["skip"] and any(a["rung"] for a in o["todo"])

    def paint(self, p, o, ctx):
        w, h = self.size(o)
        card(p, w, h, o)
        c, st = QColor(o["accent"]), ctx.state
        now = datetime.now()
        todo = o["todo"]
        if ctx.preview and not todo:
            t = now.replace(hour=18, minute=0)
            todo = [{"text": T("Chiamare il nonno alle 18"), "at": t.timestamp(), "rung": False}, {"text": T("Dentista venerdì alle 10"), "at": (t.replace(hour=10) + timedelta((3 - t.weekday()) % 7 + 1)).timestamp(), "rung": False}]
        ring = any(a["rung"] for a in todo)
        glow = .5 + .5 * math.sin(time.monotonic() * 3.2)
        if ring:
            q = QColor(c)
            q.setAlpha(int(120 + 135 * glow))
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(q, 3))
            p.drawRoundedRect(QRectF(2, 2, w - 4, h - 4), 11, 11)
        text(p, 18, 12, w - 36, 22, T("Promemoria rapidi"), 15, 600)
        if ctx.preview:
            x, y, ww, hh = self.field(o)
            pill(p, x, y, ww, hh, "", QColor(255, 255, 255, 20), r=6)
            text(p, x + 12, y, ww - 24, hh, T(self.hint), 13, color=DIM)
        top, room = 42, h - 42 - 56
        words = st.get("help") or (T("Scrivi qui sotto cosa vuoi ricordare, con il giorno e l'ora.") if not todo else "")
        if words:
            rows = paragraph(13, 400, w - 36, T(words))
            for i, s in enumerate(rows):
                text(p, 18, top + 19 * i, w - 36, 19, s, 13, color=QColor("#FFB3AB") if st.get("help") else DIM)
            top, room = top + 19 * len(rows) + 8, room - 19 * len(rows) - 8
        blocks = [paragraph(14, 600 if a["rung"] else 400, w - 86, a["text"]) for a in todo]
        tall = [18 * len(b) + 34 for b in blocks]
        total = sum(tall) + 6 * max(0, len(tall) - 1)
        st["max"] = max(0, total - room)
        off = st["top"] = min(st.get("top", 0), st["max"])
        p.save()
        p.setClipRect(QRectF(0, top, w, room))
        y = top - off
        for i, (a, b, t) in enumerate(zip(todo, blocks, tall)):
            if y + t > top and y < top + room:
                q = QColor(c if a["rung"] else INK)
                q.setAlpha(int(60 + 60 * glow) if a["rung"] else 18)
                pill(p, 14, y, w - 28, t, "", q, r=6)
                for j, s in enumerate(b):
                    text(p, 26, y + 7 + 18 * j, w - 84, 18, s, 14, 600 if a["rung"] else 400)
                text(p, 26, y + t - 24, w - 84, 17, say_when(datetime.fromtimestamp(a["at"]), now), 12, 600, INK if a["rung"] else c)
                if a["rung"]:  # spunta: fatto
                    p.setPen(QPen(INK, 2.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                    p.setBrush(Qt.NoBrush)
                    p.drawPolyline([QPointF(w - 39, y + t / 2), QPointF(w - 34, y + t / 2 + 5), QPointF(w - 25, y + t / 2 - 6)])
                else:
                    cross(p, w - 32, y + t / 2, 4.2)
                u, v = max(top, y), min(top + room, y + t)
                if v > u and not ctx.preview:
                    ctx.hit(w - 52, u, 38, v - u, "del", i)
            y += t + 6
        p.restore()
        scrollbar(p, w - 8, top, room, room, total, off)
