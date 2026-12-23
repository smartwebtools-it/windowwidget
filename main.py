"""Window Widget - finestra, widget sul desktop, icona vicino all'orologio."""
import os, sys, tempfile, threading, time

from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QActionGroup, QColor, QCursor, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import (QAbstractButton, QApplication, QButtonGroup, QColorDialog, QDialog, QFrame, QGridLayout,
                               QHBoxLayout, QLabel, QLayout, QLineEdit, QMenu, QPushButton, QScrollArea, QSlider,
                               QStackedWidget, QSystemTrayIcon, QVBoxLayout, QWidget)

import core, i18n
from core import APP, WIN, Config, System, Weather
from i18n import T
from widgets import ACCENTS, KINDS, Ctx, font

BLUE = "#2F7DF6"
CSS = """
* { font-family: "Segoe UI Variable Text", "Segoe UI", "Inter", "Open Sans"; font-size: 14px; color: #FFFFFF; }
QWidget#root, QDialog, QStackedWidget, QScrollArea, QWidget#page { background: #17191D; border: none; }
QLabel { background: transparent; }
QLabel#h1 { font-size: 30px; font-weight: 600; }
QLabel#h2 { font-size: 20px; font-weight: 600; }
QLabel#h3 { font-size: 15px; font-weight: 600; }
QLabel#dim { color: #A9AFBA; }
QLabel#lead { color: #C9CED8; font-size: 16px; }
QFrame#card { background: #202329; border: 1px solid #2D3139; border-radius: 10px; }
QPushButton { background: #2D313A; border: none; border-radius: 6px; padding: 9px 16px; }
QPushButton:hover { background: #383D48; }
QPushButton:pressed { background: #262A32; }
QPushButton:focus { border: 2px solid #9CC4FF; padding: 7px 14px; }
QPushButton#seg:focus { padding: 5px 12px; }
QPushButton#nav:focus { padding: 7px 12px; }
QPushButton#result:focus { padding: 8px 12px; }
QPushButton#blue { background: #2F7DF6; font-weight: 600; }
QPushButton#blue:hover { background: #4A8FF8; }
QPushButton#blue:pressed { background: #2467CE; }
QPushButton#blue:disabled { background: #2A3345; color: #808999; }
QPushButton#flat { background: transparent; color: #C9CED8; }
QPushButton#flat:hover { background: #2A2E36; }
QPushButton#nav { background: transparent; color: #A9AFBA; padding: 9px 14px; }
QPushButton#nav:hover { background: #23272E; color: #FFFFFF; }
QPushButton#nav:checked { background: #2A2F39; color: #FFFFFF; font-weight: 600; }
QPushButton#seg { background: #2A2E36; color: #C9CED8; padding: 7px 14px; }
QPushButton#seg:checked { background: #2F7DF6; color: #FFFFFF; font-weight: 600; }
QPushButton#result { background: #24282F; text-align: left; padding: 10px 14px; }
QPushButton#result:hover { background: #2D323B; }
QPushButton#result:checked { background: #1F3A66; border: 1px solid #4A8FF8; }
QLineEdit { background: #202329; border: 1px solid #3A3F49; border-radius: 6px; padding: 9px 12px; selection-background-color: #2F7DF6; }
QLineEdit:focus { border: 1px solid #4A8FF8; }
QMenu { background: #24272E; border: 1px solid #3A3F49; padding: 6px; }
QMenu::item { padding: 8px 28px 8px 26px; border-radius: 4px; }
QMenu::item:selected { background: #353A45; }
QMenu::item:disabled { color: #7E8592; }
QMenu::separator { height: 1px; background: #3A3F49; margin: 6px 4px; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 0; }
QScrollBar::handle:vertical { background: #3F4450; border-radius: 4px; min-height: 40px; margin: 1px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
QSlider::groove:horizontal { height: 4px; background: #3A3F49; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #2F7DF6; border-radius: 2px; }
QSlider::handle:horizontal { width: 18px; height: 18px; margin: -7px 0; border-radius: 9px; background: #FFFFFF; }
QToolTip { background: #24272E; color: #FFFFFF; border: 1px solid #3A3F49; }
"""


def paint_logo(p, s):
    """Quadrato blu con tre riquadri: un orologio, un grafico e una riga."""
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(s / 64, s / 64)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(BLUE))
    p.drawRoundedRect(QRectF(2, 2, 60, 60), 14, 14)
    p.setBrush(QColor("#FFFFFF"))
    p.drawEllipse(QRectF(11, 11, 25, 25))
    p.drawRoundedRect(QRectF(11, 42, 42, 11), 5, 5)
    for i, h in enumerate((10, 24, 17)):
        p.drawRoundedRect(QRectF(40 + i * 5, 36 - h, 3.4, h), 1.6, 1.6)
    p.setPen(QPen(QColor(BLUE), 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPolyline([QPointF(23.5, 16.5), QPointF(23.5, 24), QPointF(29, 26.5)])


def logo(size):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    paint_logo(p, size)
    p.end()
    return pm


def app_icon():
    ic = QIcon()
    for s in (16, 20, 24, 32, 48, 64, 128, 256):
        ic.addPixmap(logo(s))
    return ic


def label(s, kind="", wrap=False):
    w = QLabel(s)
    w.setObjectName(kind)
    w.setWordWrap(wrap)
    w.setTextFormat(Qt.PlainText)
    return w


def button(s, kind="", slot=None):
    b = QPushButton(s)
    b.setObjectName(kind)
    b.setCursor(Qt.PointingHandCursor)
    if slot:
        b.clicked.connect(lambda *_: slot())
    return b


def clear(layout: QLayout):
    while layout.count():
        it = layout.takeAt(0)
        if it.widget():
            it.widget().hide()
            it.widget().deleteLater()
        elif it.layout():
            clear(it.layout())


def scroll(inner):
    inner.setObjectName("page")
    s = QScrollArea()
    s.setWidgetResizable(True)
    s.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    s.setWidget(inner)
    return s


class Switch(QAbstractButton):
    def __init__(self, on, slot, name=""):
        super().__init__()
        self.setCheckable(True)
        self.setChecked(on)
        self.setFixedSize(44, 24)
        self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName(name)
        self.toggled.connect(slot)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        on = self.isChecked()
        p.setPen(QPen(QColor("#9CC4FF"), 2) if self.hasFocus() else Qt.NoPen)
        p.setBrush(QColor(BLUE if on else "#454B57"))
        p.drawRoundedRect(QRectF(1, 1, 42, 22), 11, 11)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#FFFFFF"))
        p.drawEllipse(QRectF(24 if on else 5, 5, 14, 14))


class Swatch(QAbstractButton):
    def __init__(self, color, rainbow=False):
        super().__init__()
        self.color, self.rainbow = color, rainbow
        self.setCheckable(True)
        self.setFixedSize(30, 30)
        self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName(color)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if self.isChecked() or self.hasFocus():
            p.setPen(QPen(QColor("#FFFFFF"), 2))
            p.drawEllipse(QRectF(1.5, 1.5, 27, 27))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#3A3F49" if self.rainbow and not self.isChecked() else self.color))
        p.drawEllipse(QRectF(5, 5, 20, 20))
        if self.rainbow:
            p.setPen(QPen(QColor("#FFFFFF"), 1.8, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(15, 11, 15, 19)
            p.drawLine(11, 15, 19, 15)


class Segments(QWidget):
    def __init__(self, choices, value, slot):
        super().__init__()
        h = QHBoxLayout(self)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(6)
        g = QButtonGroup(self)
        for v, s in choices:
            b = button(T(s), "seg")
            b.setCheckable(True)
            b.setChecked(v == value)
            b.clicked.connect(lambda _=False, v=v: slot(v))
            g.addButton(b)
            h.addWidget(b)


class LangButton(QPushButton):
    def __init__(self, app):
        super().__init__("Language")
        self.setObjectName("flat")
        self.setCursor(Qt.PointingHandCursor)
        m = QMenu(self)
        g = QActionGroup(m)
        for code, name in i18n.LANGS:
            a = QAction(name, m, checkable=True, checked=code == i18n.lang())
            a.triggered.connect(lambda _=False, c=code: app.set_lang(c))
            g.addAction(a)
            m.addAction(a)
        self.menu_ = m
        self.clicked.connect(lambda: m.exec(self.mapToGlobal(QPoint(self.width() - m.sizeHint().width(), self.height() + 4))))


# ---------- widget sul desktop ----------
class DesktopWidget(QWidget):
    def __init__(self, app, conf):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint | Qt.WindowDoesNotAcceptFocus)
        self.app, self.conf, self.kind = app, conf, KINDS[conf["kind"]]
        self.state, self.drag, self.raised = {}, None, False
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setWindowTitle(APP)
        self.ctx = Ctx(app.system, app.weather, self.state)
        self.refit()

    @property
    def o(self): return self.conf["opts"]

    def refit(self):
        w, h = self.kind.size(self.o)
        k = self.o["scale"] / 100
        self.setFixedSize(round(w * k), round(h * k))
        self.update()

    def place(self):
        """Rimette il widget al suo posto; se quello schermo non c'e' piu', lo riporta in uno visibile."""
        x, y = self.conf["x"], self.conf["y"]
        r = QRect(x, y, self.width(), self.height())
        if not any(s.availableGeometry().intersected(r).width() >= 40 and s.availableGeometry().intersected(r).height() >= 40
                   for s in QApplication.screens()):
            a = QApplication.primaryScreen().availableGeometry()
            x = min(max(x, a.left()), a.right() - self.width())
            y = min(max(y, a.top()), a.bottom() - self.height())
        self.move(x, y)

    def showEvent(self, e):
        super().showEvent(e)
        QTimer.singleShot(0, self.sink)

    def sink(self):
        self.raised = False
        core.send_bottom(int(self.winId()))

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        k = self.o["scale"] / 100
        p.scale(k, k)
        self.kind.paint(p, self.o, self.ctx)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.drag = (e.globalPosition().toPoint(), self.pos(), e.position())
            self.moved = False

    def mouseMoveEvent(self, e):
        if not self.drag or self.app.cfg.data["locked"]:
            return
        d = e.globalPosition().toPoint() - self.drag[0]
        if self.moved or d.manhattanLength() > 5:
            self.moved = True
            self.move(self.drag[1] + d)

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton or not self.drag:
            return
        if self.moved:
            self.conf["x"], self.conf["y"] = self.x(), self.y()
            self.app.cfg.save()
        else:
            k, q = self.o["scale"] / 100, self.drag[2]
            if self.kind.click(q.x() / k, q.y() / k, self.o, self.state):
                self.update()
        self.drag = None
        if not self.raised:
            self.sink()

    def contextMenuEvent(self, e):
        m = QMenu()
        m.setStyleSheet(CSS)
        m.addAction(T("Modifica"), lambda: self.app.edit(self.conf["id"]))
        m.addAction(T("Rimuovi"), lambda: self.app.remove(self.conf["id"]))
        m.addSeparator()
        m.addAction(T("Apri Window Widget"), self.app.open)
        m.exec(e.globalPos())


# ---------- anteprima nella finestra ----------
class Preview(QWidget):
    def __init__(self, kind, opts, ctx, box=None):
        super().__init__()
        self.kind, self.opts, self.ctx = kind, opts, ctx
        if box:
            self.setFixedHeight(box)

    def paintEvent(self, _):
        w, h = self.kind.size(self.opts)
        k = min(1.0, (self.width() - 8) / w, (self.height() - 8) / h)
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        p.translate((self.width() - w * k) / 2, (self.height() - h * k) / 2)
        p.scale(k, k)
        self.kind.paint(p, self.opts, self.ctx)


# ---------- ricerca della citta' ----------
class CitySearch(QWidget):
    chosen = Signal(object)
    _found = Signal(int, object)

    def __init__(self, city=None):
        super().__init__()
        self.city, self.n = city, 0
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)
        self.edit = QLineEdit(city["name"] if city else "")
        self.edit.setPlaceholderText(T("Scrivi il nome della città"))
        self.edit.setClearButtonEnabled(True)
        v.addWidget(self.edit)
        self.box = QVBoxLayout()
        self.box.setSpacing(6)
        v.addLayout(self.box)
        self.wait = QTimer(self, singleShot=True, interval=350)
        self.wait.timeout.connect(self.search)
        self.edit.textEdited.connect(self.typed)
        self.edit.returnPressed.connect(self.search)
        self._found.connect(self.show_results)

    def typed(self, s):
        self.n += 1
        self.chosen.emit(None)
        clear(self.box)
        if len(s.strip()) >= 2:
            self.wait.start()
        else:
            self.wait.stop()

    def search(self):
        self.wait.stop()
        q = self.edit.text().strip()
        if len(q) < 2:
            return
        self.n += 1
        n = self.n
        clear(self.box)
        self.box.addWidget(label(T("Cerco…"), "dim"))

        def run():
            try:
                res = core.search_city(q)
            except Exception:
                res = None
            try:
                self._found.emit(n, res)
            except RuntimeError:  # finestra gia' chiusa
                pass
        threading.Thread(target=run, daemon=True).start()

    def show_results(self, n, res):
        if n != self.n:
            return
        clear(self.box)
        if not res:
            self.box.addWidget(label(T("Connessione assente. Controlla internet e riprova." if res is None else
                                       "Nessuna città con questo nome"), "dim", True))
            return
        g = QButtonGroup(self)
        for i, c in enumerate(res[:5]):
            b = button(f"{c['name']}   {c['where']}", "result")
            b.setCheckable(True)
            b.setChecked(i == 0)
            b.clicked.connect(lambda _=False, c=c: self.chosen.emit(c))
            g.addButton(b)
            self.box.addWidget(b)
        self.chosen.emit(res[0])


class Dialog(QDialog):
    def __init__(self, title, width):
        super().__init__()
        self.setWindowTitle(APP)
        self.setWindowIcon(app_icon())
        self.setStyleSheet(CSS)
        self.setFixedWidth(width)
        self.v = QVBoxLayout(self)
        self.v.setContentsMargins(24, 22, 24, 22)
        self.v.setSpacing(16)
        self.v.addWidget(label(title, "h2"))
        dark_title(self)


class CityDialog(Dialog):
    def __init__(self):
        super().__init__(T("In quale città sei?"), 440)
        self.city = None
        self.search = CitySearch()
        self.v.addWidget(self.search)
        self.v.addStretch()
        self.setMinimumHeight(420)
        h = QHBoxLayout()
        h.addStretch()
        no = button(T("Annulla"), "", self.reject)
        no.setAutoDefault(False)
        self.ok = button(T("Aggiungi"), "blue", self.accept)
        self.ok.setAutoDefault(False)
        self.ok.setEnabled(False)
        h.addWidget(no)
        h.addWidget(self.ok)
        self.v.addLayout(h)
        self.search.chosen.connect(self.pick)

    def pick(self, c):
        self.city = c
        self.ok.setEnabled(c is not None)


class EditDialog(Dialog):
    """Ogni modifica si vede subito, sul desktop e nell'anteprima."""

    def __init__(self, app, conf):
        kind = KINDS[conf["kind"]]
        super().__init__(kind.title(conf["opts"]), 480)
        self.app, self.conf, self.kind = app, conf, kind
        o = conf["opts"]
        self.head = self.v.itemAt(0).widget()
        self.prev = Preview(kind, o, Ctx(app.system, app.weather, {}, False), 214)
        self.v.addWidget(self.prev)
        app.system.tick.connect(self.prev.update)
        if kind.id == "meteo":
            self.v.addWidget(label(T("Città"), "h3"))
            s = CitySearch(o.get("city"))
            s.chosen.connect(lambda c: c and self.set("city", c))
            self.v.addWidget(s)
        for key, name, typ, choices, _ in kind.options:
            if typ == "bool":
                self.row(name, Switch(o[key], lambda v, k=key: self.set(k, v), T(name)))
            else:
                self.row(name, Segments(choices, o[key], lambda v, k=key: self.set(k, v)))
        self.row("Dimensione", Segments([(80, "Piccolo"), (100, "Medio"), (135, "Grande")], o["scale"],
                                        lambda v: self.set("scale", v)))
        self.row("Colore", self.colors())
        s = QSlider(Qt.Horizontal, minimum=35, maximum=100, value=o["opacity"])
        s.setFixedWidth(200)
        s.setAccessibleName(T("Opacità dello sfondo"))
        s.valueChanged.connect(lambda v: self.set("opacity", v))
        self.row("Opacità dello sfondo", s)
        h = QHBoxLayout()
        rm = button(T("Rimuovi"), "", self.kill)
        ok = button(T("Fatto"), "blue", self.accept)
        for b in (rm, ok):
            b.setAutoDefault(False)
        h.addWidget(rm)
        h.addStretch()
        h.addWidget(ok)
        self.v.addSpacing(4)
        self.v.addLayout(h)
        ok.setFocus()

    def row(self, name, w):
        h = QHBoxLayout()
        h.addWidget(label(T(name)))
        h.addStretch()
        h.addWidget(w)
        self.v.addLayout(h)

    def colors(self):
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(2)
        g, cur = QButtonGroup(w), self.conf["opts"]["accent"]
        for c in ACCENTS:
            b = Swatch(c)
            b.setChecked(c == cur)
            b.clicked.connect(lambda _=False, c=c: self.set("accent", c))
            g.addButton(b)
            h.addWidget(b)
        more = Swatch(cur, True)
        more.setChecked(cur not in ACCENTS)

        def pick():
            c = QColorDialog.getColor(QColor(self.conf["opts"]["accent"]), self, T("Colore"))
            if c.isValid():
                more.color = c.name()
                self.set("accent", c.name())
            else:
                for b in g.buttons():
                    b.setChecked(getattr(b, "color", "") == self.conf["opts"]["accent"])
        more.clicked.connect(lambda *_: pick())
        g.addButton(more)
        h.addWidget(more)
        return w

    def set(self, key, v):
        self.conf["opts"][key] = v
        self.head.setText(self.kind.title(self.conf["opts"]))
        self.prev.update()
        self.app.changed(self.conf["id"])

    def kill(self):
        self.reject()
        self.app.remove(self.conf["id"])


def dark_title(w):
    if WIN:
        import ctypes
        v = ctypes.c_int(1)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(int(w.winId())), 20, ctypes.byref(v), 4)


# ---------- finestra principale ----------
class Main(QWidget):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.setObjectName("root")
        self.setAttribute(Qt.WA_StyledBackground)
        self.setWindowTitle(APP)
        self.setWindowIcon(app_icon())
        self.setStyleSheet(CSS)
        self.setMinimumSize(760, 560)
        a = QApplication.primaryScreen().availableGeometry()
        self.resize(min(1040, a.width() - 40), min(780, a.height() - 60))
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(0, 0, 0, 0)
        self.page, self.query = "gallery", ""
        dark_title(self)
        self.build()

    def build(self):
        clear(self.lay)
        self.previews = []
        self.welcome() if not self.app.cfg.data["welcomed"] else self.home()

    def bar(self):
        h = QHBoxLayout()
        h.setContentsMargins(28, 16, 20, 8)
        h.setSpacing(6)
        pic = QLabel()
        pm = logo(56)
        pm.setDevicePixelRatio(2)
        pic.setPixmap(pm)
        h.addWidget(pic)
        h.addSpacing(4)
        h.addWidget(label(APP, "h3"))
        return h

    # benvenuto
    def welcome(self):
        w = QWidget(objectName="page")
        outer = QVBoxLayout(w)
        outer.setContentsMargins(0, 0, 0, 0)
        top = self.bar()
        top.addStretch()
        top.addWidget(LangButton(self.app))
        outer.addLayout(top)
        body = QWidget()
        v = QVBoxLayout(body)
        v.setContentsMargins(56, 14, 56, 16)
        v.setSpacing(8)
        v.addWidget(label(T("Benvenuto su Window Widget"), "h1"))
        v.addWidget(label(T("Riporta i widget sul desktop di Windows: piccoli riquadri sempre aggiornati, da mettere dove vuoi."), "lead", True))
        v.addSpacing(18)
        v.addWidget(label(T("I widget disponibili"), "h2"))
        g = QGridLayout()
        g.setHorizontalSpacing(24)
        g.setVerticalSpacing(14)
        for i, k in enumerate(KINDS.values()):
            c = QHBoxLayout()
            c.setSpacing(14)
            pv = Preview(k, k.defaults(), Ctx(preview=True))
            pv.setFixedSize(112, 76)
            self.previews.append(pv)
            t = QVBoxLayout()
            t.setSpacing(2)
            t.addStretch()
            t.addWidget(label(T(k.name), "h3"))
            t.addWidget(label(T(k.desc), "dim", True))
            t.addStretch()
            c.addWidget(pv)
            c.addLayout(t, 1)
            g.addLayout(c, i // 2, i % 2)
        g.setColumnStretch(0, 1)
        g.setColumnStretch(1, 1)
        v.addSpacing(4)
        v.addLayout(g)
        v.addSpacing(20)
        v.addWidget(label(T("Come funziona"), "h2"))
        g = QGridLayout()
        g.setHorizontalSpacing(24)
        g.setVerticalSpacing(12)
        for i, (a, b) in enumerate((
                ("Aggiungi", "Nella galleria premi «Aggiungi al desktop» sotto il widget che ti piace."),
                ("Sposta", "Trascinalo con il mouse: resta dove lo lasci, anche dopo un riavvio."),
                ("Modifica", "Clic destro sul widget, oppure sull'icona vicino all'orologio, e scegli «Modifica»."),
                ("Sempre attivo", "Parte da solo con Windows. Puoi disattivarlo nelle impostazioni."))):
            t = QVBoxLayout()
            t.setSpacing(2)
            t.addWidget(label(T(a), "h3"))
            t.addWidget(label(T(b), "dim", True))
            t.addStretch()
            g.addLayout(t, i // 2, i % 2)
        g.setColumnStretch(0, 1)
        g.setColumnStretch(1, 1)
        v.addSpacing(4)
        v.addLayout(g)
        v.addStretch()
        outer.addWidget(scroll(body), 1)
        foot = QHBoxLayout()
        foot.setContentsMargins(56, 12, 56, 24)
        foot.addStretch()
        go = button(T("Continua"), "blue", self.app.welcomed)
        go.setMinimumWidth(160)
        foot.addWidget(go)
        outer.addLayout(foot)
        self.lay.addWidget(w)

    # galleria, i miei widget, impostazioni
    def home(self):
        w = QWidget(objectName="page")
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        top = self.bar()
        top.addSpacing(18)
        g = QButtonGroup(w)
        for p, s in (("gallery", "Galleria"), ("mine", "I miei widget"), ("settings", "Impostazioni")):
            b = button(T(s), "nav")
            b.setCheckable(True)
            b.setChecked(p == self.page)
            b.clicked.connect(lambda _=False, p=p: self.go(p))
            g.addButton(b)
            top.addWidget(b)
        top.addStretch()
        top.addWidget(LangButton(self.app))
        v.addLayout(top)
        v.addWidget({"gallery": self.gallery, "mine": self.mine, "settings": self.settings}[self.page](), 1)
        self.lay.addWidget(w)

    def go(self, page):
        self.page = page
        self.build()

    def gallery(self):
        w = QWidget(objectName="page")
        v = QVBoxLayout(w)
        v.setContentsMargins(28, 8, 18, 0)
        v.setSpacing(12)
        q = QLineEdit(self.query)
        q.setPlaceholderText(T("Cerca un widget"))
        q.setClearButtonEnabled(True)
        q.setMaximumWidth(420)
        q.textChanged.connect(self.filter)
        v.addWidget(q)
        inner = QWidget()
        self.grid = QGridLayout(inner)
        self.grid.setContentsMargins(0, 4, 10, 24)
        self.grid.setSpacing(16)
        self.grid.setAlignment(Qt.AlignTop)
        v.addWidget(scroll(inner), 1)
        self.cards = [(k, self.card(k)) for k in KINDS.values()]
        self.none = label(T("Nessun widget trovato"), "dim")
        self.cols = 0
        self.filter(self.query)
        return w

    def card(self, k):
        f = QFrame(objectName="card")
        v = QVBoxLayout(f)
        v.setContentsMargins(16, 16, 16, 16)
        v.setSpacing(4)
        pv = Preview(k, k.defaults(), Ctx(preview=True), 170)
        self.previews.append(pv)
        v.addWidget(pv)
        v.addSpacing(8)
        v.addWidget(label(T(k.name), "h3"))
        d = label(T(k.desc), "dim", True)
        d.setMinimumHeight(40)
        d.setAlignment(Qt.AlignTop)
        v.addWidget(d)
        v.addSpacing(8)
        b = button(T("Aggiungi al desktop"), "blue")

        def add():
            if self.app.add(k.id):
                b.setText(T("Aggiunto"))
                QTimer.singleShot(1600, b, lambda: b.setText(T("Aggiungi al desktop")))
        b.clicked.connect(lambda *_: add())
        v.addWidget(b)
        return f

    def filter(self, s):
        self.query = s
        words = s.lower().split()
        self.shown = [c for k, c in self.cards
                      if all(x in f"{T(k.name)} {T(k.desc)} {T(k.words)}".lower() for x in words)]
        self.arrange()

    def arrange(self):
        while self.grid.count():
            self.grid.takeAt(0)
        n = self.cols = 3 if self.width() >= 960 else 2
        for i in range(3):
            self.grid.setColumnStretch(i, 1 if i < n else 0)
        for _, c in self.cards:
            c.setVisible(c in self.shown)
        for i, c in enumerate(self.shown):
            self.grid.addWidget(c, i // n, i % n)
        self.none.setVisible(not self.shown)
        if not self.shown:
            self.grid.addWidget(self.none, 0, 0)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self.app.cfg.data["welcomed"] and self.page == "gallery" and self.cols != (3 if self.width() >= 960 else 2):
            self.arrange()

    def mine(self):
        inner = QWidget()
        v = QVBoxLayout(inner)
        v.setContentsMargins(28, 12, 28, 24)
        v.setSpacing(10)
        v.setAlignment(Qt.AlignTop)
        for c in self.app.cfg.data["widgets"]:
            f = QFrame(objectName="card")
            h = QHBoxLayout(f)
            h.setContentsMargins(14, 10, 16, 10)
            h.setSpacing(16)
            k = KINDS[c["kind"]]
            pv = Preview(k, c["opts"], Ctx(self.app.system, self.app.weather))
            pv.setFixedSize(124, 84)
            self.previews.append(pv)
            h.addWidget(pv)
            h.addWidget(label(k.title(c["opts"]), "h3"), 1)
            h.addWidget(button(T("Modifica"), "", lambda i=c["id"]: self.app.edit(i)))
            h.addWidget(button(T("Rimuovi"), "flat", lambda i=c["id"]: self.app.remove(i)))
            v.addWidget(f)
        if not self.app.cfg.data["widgets"]:
            v.addSpacing(40)
            v.addWidget(label(T("Non hai ancora widget sul desktop"), "h2"), 0, Qt.AlignHCenter)
            v.addSpacing(8)
            v.addWidget(button(T("Apri la galleria"), "blue", lambda: self.go("gallery")), 0, Qt.AlignHCenter)
        return scroll(inner)

    def settings(self):
        inner = QWidget()
        v = QVBoxLayout(inner)
        v.setContentsMargins(28, 12, 28, 24)
        v.setSpacing(10)
        v.setAlignment(Qt.AlignTop)
        d = self.app.cfg.data
        for name, desc, w in (
                ("Avvia con Windows", "I widget tornano da soli quando accendi il PC.",
                 Switch(d["autostart"], self.app.set_autostart, T("Avvia con Windows"))),
                ("Blocca le posizioni", "Evita di spostare un widget per sbaglio.",
                 Switch(d["locked"], self.app.set_locked, T("Blocca le posizioni"))),
                ("Schermata di benvenuto", "Rivedi la spiegazione iniziale.", button(T("Apri"), "", self.app.show_welcome))):
            f = QFrame(objectName="card")
            h = QHBoxLayout(f)
            h.setContentsMargins(18, 14, 18, 14)
            t = QVBoxLayout()
            t.setSpacing(2)
            t.addWidget(label(T(name), "h3"))
            t.addWidget(label(T(desc), "dim", True))
            h.addLayout(t, 1)
            h.addWidget(w)
            v.addWidget(f)
        v.addSpacing(8)
        v.addWidget(label(f"{APP} {core.VERSION} · Smart Web Tools", "dim"))
        v.addWidget(label(T("Dati meteo di Open-Meteo.com"), "dim"))
        return scroll(inner)

    def closeEvent(self, e):
        e.ignore()
        self.hide()
        self.app.hint()


# ---------- programma ----------
class App:
    def __init__(self, qt, cfg, show=True):
        self.qt, self.cfg = qt, cfg
        i18n.set_lang(cfg.data.get("lang"))
        self.system, self.weather, self.live, self.dialog = System(), Weather(), {}, None
        good = []
        for c in cfg.data["widgets"]:
            if c["kind"] in KINDS:  # aggiunge le opzioni nate con versioni nuove
                c["opts"] = {**KINDS[c["kind"]].defaults(), **(c.get("opts") if isinstance(c.get("opts"), dict) else {})}
                c.setdefault("id", core.new_id())
                c["x"], c["y"] = int(c.get("x") or 0), int(c.get("y") or 0)
                good.append(c)
        cfg.data["widgets"] = good
        for c in good:
            self.spawn(c)
        self.system.tick.connect(self.refresh)
        self.weather.changed.connect(self.refresh)
        qt.screenAdded.connect(lambda _: QTimer.singleShot(800, self.replace))
        qt.screenRemoved.connect(lambda _: QTimer.singleShot(800, self.replace))
        self.watch = QTimer(interval=250)
        self.watch.timeout.connect(self.keep_on_desktop)
        self.watch.start()
        self.tray = QSystemTrayIcon(app_icon())
        self.tray.setToolTip(APP)
        self.menu = QMenu()
        self.menu.setStyleSheet(CSS)
        self.menu.aboutToShow.connect(self.fill_menu)
        self.fill_menu()
        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(lambda r: self.open() if r in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick) else None)
        self.tray.messageClicked.connect(self.open)
        self.tray.show()
        core.set_autostart(cfg.data["autostart"])
        self.main = Main(self)
        if show or not cfg.data["welcomed"]:
            self.open()

    # finestre
    def open(self):
        self.main.show()
        self.main.setWindowState(self.main.windowState() & ~Qt.WindowMinimized)
        self.main.raise_()
        self.main.activateWindow()

    def fill_menu(self):
        m = self.menu
        m.clear()
        m.addAction(T("Apri Window Widget"), self.open)
        sub = m.addMenu(T("Modifica widget"))
        for c in self.cfg.data["widgets"]:
            sub.addAction(KINDS[c["kind"]].title(c["opts"]), lambda i=c["id"]: self.edit(i))
        if not self.cfg.data["widgets"]:
            sub.addAction(T("Nessun widget")).setEnabled(False)
        a = m.addAction(T("Blocca le posizioni"))
        a.setCheckable(True)
        a.setChecked(self.cfg.data["locked"])
        a.toggled.connect(self.set_locked)
        m.addSeparator()
        m.addAction(T("Esci"), self.quit)

    def quit(self):
        self.tray.hide()
        self.qt.quit()

    def hint(self):
        if not self.cfg.data["tray_hint"]:
            self.cfg.data["tray_hint"] = True
            self.cfg.save()
            self.tray.showMessage(APP, T("Window Widget resta attivo qui, vicino all'orologio."), app_icon(), 6000)

    def rebuild(self):  # dopo il clic in corso, per non distruggere il pulsante premuto
        QTimer.singleShot(0, self.main.build)

    def welcomed(self):
        self.cfg.data["welcomed"] = True
        self.cfg.save()
        self.main.page = "gallery"
        self.rebuild()

    def show_welcome(self):
        self.cfg.data["welcomed"] = False  # non salvato: vale solo per questa volta
        self.rebuild()

    def set_lang(self, c):
        i18n.set_lang(c)
        self.cfg.data["lang"] = c
        self.cfg.save()
        self.fill_menu()
        self.refresh()
        self.rebuild()

    def set_autostart(self, on):
        self.cfg.data["autostart"] = on
        self.cfg.save()
        core.set_autostart(on)

    def set_locked(self, on):
        self.cfg.data["locked"] = on
        self.cfg.save()
        if self.main.page == "settings":
            self.rebuild()

    # widget
    def spawn(self, c):
        w = DesktopWidget(self, c)
        self.live[c["id"]] = w
        w.place()
        w.show()

    def add(self, kind):
        k = KINDS[kind]
        o = k.defaults()
        if kind == "meteo":
            d = CityDialog()
            d.setWindowModality(Qt.ApplicationModal)
            if d.exec() != QDialog.Accepted or not d.city:
                return False
            o["city"] = d.city
        x, y = self.free_spot(*k.size(o))
        c = {"id": core.new_id(), "kind": kind, "x": x, "y": y, "opts": o}
        self.cfg.data["widgets"].append(c)
        self.cfg.save()
        self.spawn(c)
        return True

    def free_spot(self, w, h):
        """Primo posto libero, partendo dall'angolo in alto a destra."""
        a = QApplication.primaryScreen().availableGeometry().adjusted(16, 16, -16, -16)
        used = [v.geometry().adjusted(-11, -11, 11, 11) for v in self.live.values()]
        for x in range(a.right() - w + 1, a.left() - 1, -12):
            for y in range(a.top(), a.bottom() - h + 2, 12):
                if not any(u.intersects(QRect(x, y, w, h)) for u in used):
                    return x, y
        return a.right() - w, a.top()

    def find(self, i):
        return next((c for c in self.cfg.data["widgets"] if c["id"] == i), None)

    def edit(self, i):
        c = self.find(i)
        if not c:
            return
        if self.dialog:
            self.dialog.close()
        self.dialog = d = EditDialog(self, c)
        d.setAttribute(Qt.WA_DeleteOnClose)

        def done(_):
            if self.dialog is d:
                self.dialog = None
            self.cfg.save()
            if self.main.page == "mine":
                self.rebuild()
        d.finished.connect(done)
        d.show()
        d.raise_()
        d.activateWindow()

    def changed(self, i):
        if i in self.live:
            self.live[i].refit()
        self.cfg.save()

    def remove(self, i):
        self.cfg.data["widgets"] = [c for c in self.cfg.data["widgets"] if c["id"] != i]
        self.cfg.save()
        w = self.live.pop(i, None)
        if w:
            w.hide()
            w.deleteLater()
        if self.dialog and self.dialog.conf["id"] == i:
            self.dialog.close()
        if self.main.page == "mine":
            self.rebuild()

    def replace(self):
        for w in self.live.values():
            w.place()

    def refresh(self):
        for w in self.live.values():
            w.update()
        if self.main.isVisible():
            for p in self.main.previews:
                p.update()

    def keep_on_desktop(self):
        """Con Mostra desktop (Win+D) Windows alza il desktop sopra a tutto: i widget lo seguono, poi tornano sotto."""
        desk = core.desktop_foreground()
        for w in self.live.values():
            if w.drag:
                continue
            if desk and not w.raised and core.is_below(int(w.winId()), desk):
                core.send_top(int(w.winId()))
                w.raised = True
            elif not desk and w.raised:
                w.sink()


def selftest(qt, out):
    """Prova automatica su GitHub: apre tutto, salva le immagini e controlla che i widget siano visibili."""
    os.makedirs(out, exist_ok=True)
    log = []
    cfg = Config(tempfile.mkdtemp())
    cfg.data["autostart"] = False
    app = App(qt, cfg)
    city = {"name": "Genova", "where": "Liguria, Italia", "lat": 44.405, "lon": 8.944}

    def step1():
        app.main.grab().save(f"{out}/1-benvenuto.png")
        app.welcomed()
        for k in KINDS.values():
            o = k.defaults()
            if k.id == "meteo":
                o["city"] = city
            x, y = app.free_spot(*k.size(o))
            c = {"id": core.new_id(), "kind": k.id, "x": x, "y": y, "opts": o}
            cfg.data["widgets"].append(c)
            app.spawn(c)
        QTimer.singleShot(6000, step2)

    def step2():
        app.main.grab().save(f"{out}/2-galleria.png")
        for w in app.live.values():
            w.grab().save(f"{out}/widget-{w.kind.id}.png")
            log.append(f"{w.kind.id} visibile={w.isVisible()} pos={w.x()},{w.y()}")
        got, _ = app.weather.get(city)
        log.append(f"meteo={'ok' if got else 'NESSUN DATO'}")
        try:
            log.append("ricerca citta=" + ", ".join(c["name"] for c in core.search_city("Genova")))
        except Exception as e:
            log.append(f"ricerca citta=ERRORE {e!r}")
        app.main.hide()
        if WIN:  # prova di Mostra desktop
            import ctypes
            u = ctypes.windll.user32
            for key, up in ((0x5B, 0), (0x44, 0), (0x44, 2), (0x5B, 2)):
                u.keybd_event(key, 0, up, 0)
        QTimer.singleShot(2500, step3)

    def step3():
        QApplication.primaryScreen().grabWindow(0).save(f"{out}/3-desktop.png")
        log.append(f"mostra desktop: alzati={[w.raised for w in app.live.values()]}")
        with open(f"{out}/esito.txt", "w", encoding="utf-8") as f:
            f.write("\n".join(log) + "\nFINITO\n")
        app.quit()
    QTimer.singleShot(2500, step1)
    return qt.exec()


def main():
    if WIN:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("SmartWebTools.WindowWidget")
    qt = QApplication(sys.argv)
    qt.setApplicationName(APP)
    qt.setQuitOnLastWindowClosed(False)
    qt.setStyle("Fusion")
    qt.setFont(font(14))
    if "--selftest" in sys.argv:
        return selftest(qt, sys.argv[sys.argv.index("--selftest") + 1])
    name = "WindowWidget-" + (os.environ.get("USERNAME") or "utente")
    s = QLocalSocket()
    s.connectToServer(name)
    if s.waitForConnected(300):  # gia' aperto: mostra la finestra di quello
        if "--background" not in sys.argv:
            s.write(b"open")
            s.waitForBytesWritten(500)
        return 0
    QLocalServer.removeServer(name)
    server = QLocalServer()
    server.listen(name)
    app = App(qt, Config(), "--background" not in sys.argv)

    def incoming():
        c = server.nextPendingConnection()
        c.readyRead.connect(lambda: app.open())
        c.disconnected.connect(c.deleteLater)
    server.newConnection.connect(incoming)
    return qt.exec()


if __name__ == "__main__":
    sys.exit(main())
