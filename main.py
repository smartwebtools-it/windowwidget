"""Window Widget - finestra, widget sul desktop, icona vicino all'orologio."""
import os, sys, tempfile, threading, time

from PySide6.QtCore import QEvent, QFileInfo, QMimeData, QObject, QPoint, QPointF, QRect, QRectF, QSize, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QAction, QActionGroup, QColor, QDesktopServices, QIcon, QImage, QLinearGradient, QPainter, QPen, QPixmap
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import (QAbstractButton, QApplication, QButtonGroup, QCheckBox, QColorDialog, QDialog, QFileDialog, QFileIconProvider, QFrame, QGridLayout,
                               QHBoxLayout, QLabel, QLayout, QLineEdit, QListWidget, QListWidgetItem, QMenu, QProgressBar, QPushButton, QScrollArea, QSlider,
                               QSpinBox, QStackedWidget, QSystemTrayIcon, QVBoxLayout, QWidget)

import core, i18n, shell, store
from core import APP, WIN, Config, System, Updater, Weather
from i18n import T
from sources import Clips, Devices, Disks, Media, Mixer, Today
from widgets import ACCENTS, KINDS, PALETTE, Ctx, font

sys.modules.setdefault("main", sys.modules[__name__])  # i widget dello store usano i riquadri di questo file, anche dentro l'exe
BLUE = "#2F7DF6"
CSS = """
* { font-family: "Segoe UI", "Inter", "Open Sans"; font-size: 14px; color: #FFFFFF; }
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
QPushButton#nav:focus { border: none; border-bottom: 3px solid #9CC4FF; padding: 9px 4px 6px 4px; }
QPushButton#result:focus { padding: 8px 12px; }
QPushButton#blue { background: #2F7DF6; font-weight: 600; }
QPushButton#blue:hover { background: #4A8FF8; }
QPushButton#blue:pressed { background: #2467CE; }
QPushButton#blue:disabled { background: #2A3345; color: #808999; }
QPushButton#red { background: #C42B37; font-weight: 600; }
QPushButton#red:hover { background: #D83A46; }
QPushButton#flat { background: transparent; color: #C9CED8; }
QPushButton#flat:hover { background: #2A2E36; }
QPushButton#nav { background: transparent; color: #A9AFBA; padding: 9px 4px 6px 4px; margin: 0 8px; border-radius: 0; border-bottom: 3px solid transparent; }
QPushButton#nav:hover { color: #FFFFFF; }
QPushButton#nav:checked { color: #6AA9FF; font-weight: 600; border-bottom: 3px solid #2F7DF6; }
QPushButton#seg { background: #2A2E36; color: #C9CED8; padding: 7px 14px; }
QPushButton#seg:checked { background: #2F7DF6; color: #FFFFFF; font-weight: 600; }
QPushButton#result { background: #24282F; text-align: left; padding: 10px 14px; }
QPushButton#result:hover { background: #2D323B; }
QPushButton#result:checked { background: #1F3A66; border: 1px solid #4A8FF8; }
QLineEdit { background: #202329; border: 1px solid #3A3F49; border-radius: 6px; padding: 9px 12px; selection-background-color: #2F7DF6; }
QLineEdit:focus { border: 1px solid #4A8FF8; }
QSpinBox { background: #202329; border: 1px solid #3A3F49; border-radius: 6px; padding: 0 4px; font-size: 22px; font-weight: 600; }
QSpinBox:focus { border: 1px solid #4A8FF8; }
QFrame#news { background: #1B3764; border-radius: 10px; }
QLineEdit#big { border-radius: 10px; padding: 14px 16px; font-size: 18px; border: 2px solid #3A3F49; }
QLineEdit#big:focus { border: 2px solid #4A8FF8; }
QListWidget { background: #1C1F24; border: 1px solid #2D3139; border-radius: 8px; padding: 4px; outline: none; }
QListWidget::item { padding: 6px 8px; border-radius: 5px; color: #FFFFFF; }
QListWidget::item:hover { background: #2A2E36; }
QListWidget::item:selected { background: #2A2E36; }
QListWidget::indicator { width: 16px; height: 16px; border-radius: 4px; border: 2px solid #6B7280; background: transparent; }
QListWidget::indicator:checked { background: #2F7DF6; border: 2px solid #9CC4FF; }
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
QProgressBar { background: #2A2E36; border: none; border-radius: 3px; }
QProgressBar::chunk { background: #2F7DF6; border-radius: 3px; }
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


def lens():
    pm = QPixmap(64, 64)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor("#C9CED8"), 6, Qt.SolidLine, Qt.RoundCap))
    p.drawEllipse(QRectF(10, 10, 32, 32))
    p.drawLine(QPointF(39, 39), QPointF(54, 54))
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
        g, self.bs = QButtonGroup(self), {}
        for v, s in choices:
            b = self.bs[v] = button(T(s), "seg")
            b.setCheckable(True)
            b.setChecked(v == value)
            b.clicked.connect(lambda _=False, v=v: slot(v))
            g.addButton(b)
            h.addWidget(b)

    def pick(self, v): self.bs[v].click()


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
        kind = KINDS[conf["kind"]]
        flags = Qt.Tool | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint
        super().__init__(None, flags if kind.keyboard else flags | Qt.WindowDoesNotAcceptFocus)
        self.app, self.conf, self.kind = app, conf, kind
        self.state, self.drag, self.raised, self.sliding, self.moved = {}, None, False, None, False
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setWindowTitle(APP)
        self.ctx = Ctx(app, self.state)
        self.setAcceptDrops(kind.id == "app")
        self.edit = None
        if kind.keyboard:
            e = self.edit = QLineEdit(self)
            e.setMaxLength(400)
            e.setContextMenuPolicy(Qt.NoContextMenu)
            e.setStyleSheet('QLineEdit { background: rgba(255,255,255,20); border: 1px solid rgba(255,255,255,40); border-radius: 6px; '
                            'padding: 0 10px; color: white; font-family: "Segoe UI","Inter"; font-size: 14px; } '
                            'QLineEdit:focus { border: 1px solid #4A8FF8; }')
            e.returnPressed.connect(self.write)
            e.textEdited.connect(self.typing)
            self.words()
        self.setMouseTracking(kind.hovers)
        self.refit()

    def words(self):
        if self.edit:
            self.edit.setPlaceholderText(T(self.kind.hint))

    def write(self):
        s = " ".join(self.edit.text().split())
        if s and self.kind.typed(s, self.o, self.state, self.app):
            self.edit.clear()
        self.app.cfg.save()
        self.update()

    def typing(self, s):
        self.kind.typing(s, self.o, self.state, self.app)
        self.update()

    def field(self):
        """La casella segue il widget: qualcuno la mostra solo quando serve."""
        box = self.kind.field(self.o, self.state)
        if box:
            k = self.o["scale"] / 100
            box = QRect(*(round(v * k) for v in box))
            if box != self.edit.geometry():
                self.edit.setGeometry(box)
        if bool(box) == self.edit.isHidden():
            self.edit.setVisible(bool(box))
            if box:
                self.edit.clear()
                self.activateWindow()
                self.edit.setFocus()

    @property
    def o(self): return self.conf["opts"]

    def refit(self):
        w, h = self.kind.size(self.o)
        k = self.o["scale"] / 100
        w, h = round(w * k), round(h * k)
        self.setMinimumSize(0, 0)
        self.setMaximumSize(16777215, 16777215)
        self.resize(w, h)
        self.setFixedSize(w, h)
        if self.edit and self.kind.field(self.o, self.state):
            self.edit.setGeometry(*(round(v * k) for v in self.kind.field(self.o, self.state)))
        self.update()

    def event(self, e):
        if e.type() == QEvent.WindowDeactivate and self.edit:
            self.edit.clearFocus()
            self.sink()
        return super().event(e)

    def spot(self):
        """Il posto del widget; se quello schermo non c'e' piu', il punto piu' vicino in uno visibile."""
        x, y = self.conf["x"], self.conf["y"]
        r = QRect(x, y, self.width(), self.height())
        if not any(s.availableGeometry().intersected(r).width() >= 40 and s.availableGeometry().intersected(r).height() >= 40
                   for s in QApplication.screens()):
            a = QApplication.primaryScreen().availableGeometry()
            x = min(max(x, a.left()), a.right() - self.width())
            y = min(max(y, a.top()), a.bottom() - self.height())
        return QPoint(x, y)

    def place(self):
        self.move(self.spot())

    def keep_inside(self):
        """Diventando piu' grande potrebbe uscire dallo schermo: in quel caso rientra."""
        s = QApplication.screenAt(self.geometry().center()) or self.screen()
        a = s.availableGeometry()
        x = max(a.left(), min(self.x(), a.right() - self.width() + 1))
        y = max(a.top(), min(self.y(), a.bottom() - self.height() + 1))
        if (x, y) != (self.x(), self.y()):
            self.move(x, y)
            self.conf["x"], self.conf["y"] = x, y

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
        self.ctx.hits.clear()
        self.kind.paint(p, self.o, self.ctx)
        p.end()
        if self.edit and bool(self.kind.field(self.o, self.state)) == self.edit.isHidden():
            QTimer.singleShot(0, self, self.field)

    def target(self, pos):
        q = pos / (self.o["scale"] / 100)
        return next(((box, act) for box, act in reversed(self.ctx.hits) if box.contains(q)), None)

    def slide(self, pos):
        box, act = self.sliding
        x = pos.x() / (self.o["scale"] / 100)
        self.kind.slide(act, max(0.0, min(1.0, (x - box.x()) / box.width())), self.o, self.state, self.app)
        self.update()

    def wheelEvent(self, e):
        d = e.angleDelta().y() or e.angleDelta().x()
        if self.kind.wheel and d and self.kind.scroll(self.state, -1 if d > 0 else 1):
            self.update()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            t = self.target(e.position())
            if t and t[1][0] == "slide":  # un cursore: si regola, non si sposta il widget
                self.sliding = t
                self.slide(e.position())
                return
            self.drag = (e.globalPosition().toPoint(), self.pos(), e.position())
            self.moved = False

    def mouseMoveEvent(self, e):
        if self.sliding:
            self.slide(e.position())
            return
        if not self.drag and self.kind.hovers:
            q = e.position() / (self.o["scale"] / 100)
            if self.kind.hover(q.x(), q.y(), self.o, self.state, self.app):
                self.update()
        if not self.drag or self.app.cfg.data["locked"]:
            return
        d = e.globalPosition().toPoint() - self.drag[0]
        if self.moved or d.manhattanLength() > 5:
            self.moved = True
            self.move(self.drag[1] + d)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.sliding:
            self.sliding = None
            return
        if e.button() != Qt.LeftButton or not self.drag:
            return
        if self.moved:
            self.conf["x"], self.conf["y"] = self.x(), self.y()
            self.app.cfg.save()
        else:
            t = self.target(self.drag[2])
            if t and self.kind.click(t[1], self.o, self.state, self.app):
                self.update()
        self.drag = None
        if not self.raised and not (self.edit and self.isActiveWindow()):
            self.sink()

    def dragEnterEvent(self, e):
        if any(u.isLocalFile() for u in e.mimeData().urls()):
            e.setDropAction(Qt.LinkAction)
            e.accept()

    dragMoveEvent = dragEnterEvent

    def dropEvent(self, e):
        """Un programma, un file o un collegamento trascinato dentro App rapide."""
        have = {a["id"].lower() for a in self.o["apps"]}
        for u in e.mimeData().urls():
            f = os.path.normpath(u.toLocalFile()) if u.isLocalFile() else ""
            if f and f.lower() not in have and len(self.o["apps"]) < self.kind.room(self.o):
                self.o["apps"] = self.o["apps"] + [{"id": f, "name": os.path.splitext(os.path.basename(f))[0] or f, "file": True}]
        e.setDropAction(Qt.LinkAction)
        e.accept()
        self.app.relayout(self.o)

    def mouseDoubleClickEvent(self, e):
        t = self.target(e.position()) if e.button() == Qt.LeftButton else None
        if t and self.kind.double(t[1], self.o, self.state, self.app):
            self.drag = None
            self.update()
        else:
            super().mouseDoubleClickEvent(e)

    def contextMenuEvent(self, e):
        m = QMenu()
        m.setStyleSheet(CSS)
        t = self.target(QPointF(e.pos()))
        extra, only = self.kind.menu(t and t[1], self.o, self.state, self.app)
        for name, slot in extra:
            m.addAction(name, slot)
        if only:
            m.exec(e.globalPos())
            return
        m.addAction(T("Impostazioni widget"), lambda: self.app.edit(self.conf["id"]))
        m.addAction(T("Rimuovi"), lambda: self.app.remove(self.conf["id"]))
        m.addSeparator()
        m.addAction(T("Apri Window Widget"), self.app.open)
        m.addAction(T("Verifica aggiornamenti"), self.app.check_updates)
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
        self.ctx.hits.clear()
        k = min(self.opts.get("scale", 100) / 100, (self.width() - 8) / w, (self.height() - 8) / h)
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
        self.head = label(title, "h2")
        self.v.addWidget(self.head)
        dark_title(self)

    def buttons(self, yes, slot, left=None):
        h = QHBoxLayout()
        if left:
            h.addWidget(left)
        h.addStretch()
        no = button(T("Annulla"), "", self.reject)
        self.ok = button(yes, "blue", slot)
        for b in (no, self.ok) + ((left,) if left else ()):
            b.setAutoDefault(False)
        h.addWidget(no)
        h.addWidget(self.ok)
        self.v.addLayout(h)


SIZES = {"s": "Piccolo", "m": "Medio", "l": "Grande"}


def size_choices(kind):
    return [(k, SIZES[k]) for k in kind.sizes]


class FolderPick(QWidget):
    chosen = Signal(str)

    def __init__(self, folder="", photos=True):
        super().__init__()
        self.folder, self.photos = folder, photos
        h = QHBoxLayout(self)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(12)
        self.lab = label("", "dim", True)
        h.addWidget(self.lab, 1)
        b = button(T("Scegli la cartella"), "", self.pick)
        b.setAutoDefault(False)
        h.addWidget(b)
        self.show_name()

    def show_name(self):
        if self.folder and not self.photos:
            self.lab.setText(os.path.basename(self.folder) or self.folder)
            return
        n = len(KINDS["foto"].files(self.folder)) if self.folder else 0
        self.lab.setText(f"{os.path.basename(self.folder) or self.folder}: {n} {T('foto')}" if self.folder else T("Nessuna cartella scelta"))

    def pick(self):
        d = QFileDialog.getExistingDirectory(self, T("Scegli la cartella"), self.folder)
        if d:
            self.folder = d
            self.show_name()
            self.chosen.emit(d)


def too_many(o):
    n = KINDS["app"].room(o)
    return f"{T('In questa dimensione ci stanno solo le prime')} {n}." if len(o["apps"]) > n else ""


class Cols(QWidget):
    """Quante app per riga: 4, 6 o 8 al massimo, secondo la dimensione."""

    def __init__(self, o, slot):
        super().__init__()
        h = QHBoxLayout(self)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(12)
        self.s = QSlider(Qt.Horizontal, minimum=1)
        self.s.setFixedSize(200, 26)
        self.s.setAccessibleName(T("App per riga"))
        self.n = label("", "h3")
        self.n.setFixedWidth(16)
        h.addWidget(self.s)
        h.addWidget(self.n)
        h.addStretch()
        self.limit(o)
        self.s.valueChanged.connect(lambda v: (self.n.setText(str(v)), slot(v)))

    def limit(self, o):
        k = KINDS["app"]
        self.s.blockSignals(True)
        self.s.setMaximum(k.COLS[o["size"]])
        self.s.setValue(k.cols(o))
        self.s.blockSignals(False)
        self.n.setText(str(k.cols(o)))


class AppPick(QWidget):
    """L'elenco delle app di Windows, con la ricerca. L'ordine e' quello in cui si scelgono."""
    chosen = Signal(object)
    MAX = 32

    def __init__(self, app, apps=()):
        super().__init__()
        self.app, self.apps = app, list(apps)
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(10)
        self.find = QLineEdit(objectName="big")
        self.find.setPlaceholderText(T("Cerca un'app"))
        self.find.setClearButtonEnabled(True)
        self.find.textChanged.connect(self.filter)
        v.addWidget(self.find)
        self.list = QListWidget()
        self.list.setIconSize(QSize(28, 28))
        self.list.setVerticalScrollMode(QListWidget.ScrollPerPixel)
        self.list.setFixedHeight(300)
        self.list.itemClicked.connect(self.toggle)
        v.addWidget(self.list)
        self.count = label("", "dim")
        v.addWidget(self.count)
        self.icons = QTimer(self, interval=0)
        self.icons.timeout.connect(self.next_icon)
        self.say()
        QTimer.singleShot(30, self, self.fill)

    def fill(self):
        known = {a["id"] for a in self.app.all_apps()}
        for a in [x for x in self.apps if x["id"] not in known] + self.app.all_apps():
            it = QListWidgetItem(a["name"])
            it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            it.setData(Qt.UserRole, a)
            it.setSizeHint(QSize(100, 42))
            self.list.addItem(it)
        self.marks()
        self.filter(self.find.text())
        self.todo = list(range(self.list.count()))
        self.icons.start()

    def next_icon(self):
        """Le icone arrivano una alla volta, prima quelle che si vedono."""
        if not self.todo:
            self.icons.stop()
            return
        box = self.list.viewport().rect()
        n = next((i for i in self.todo if not self.list.item(i).isHidden() and self.list.visualItemRect(self.list.item(i)).intersects(box)), self.todo[0])
        self.todo.remove(n)
        pm = self.app.app_icon(self.list.item(n).data(Qt.UserRole))
        if pm:
            self.list.item(n).setIcon(QIcon(pm))

    def filter(self, s):
        words = s.lower().split()
        for i in range(self.list.count()):
            it = self.list.item(i)
            it.setHidden(not all(x in it.text().lower() for x in words))

    def toggle(self, it):
        a = it.data(Qt.UserRole)
        if any(x["id"] == a["id"] for x in self.apps):
            self.apps = [x for x in self.apps if x["id"] != a["id"]]
        elif len(self.apps) < self.MAX:
            self.apps.append(dict(a))
        self.marks()
        self.say()
        self.chosen.emit(list(self.apps))

    def marks(self):
        on = {a["id"] for a in self.apps}
        for i in range(self.list.count()):
            it = self.list.item(i)
            it.setCheckState(Qt.Checked if it.data(Qt.UserRole)["id"] in on else Qt.Unchecked)

    def say(self): self.count.setText(f"{T('App scelte')}: {len(self.apps)} / {self.MAX}")


class AppsButton(QWidget):
    """Nelle impostazioni: quante app ci sono e il pulsante per cambiarle."""
    chosen = Signal(object)

    def __init__(self, app, apps):
        super().__init__()
        self.app, self.apps = app, list(apps)
        h = QHBoxLayout(self)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(12)
        self.lab = label(str(len(apps)), "dim")
        h.addWidget(self.lab)
        b = button(T("Scegli le app"), "", self.pick)
        b.setAutoDefault(False)
        h.addWidget(b)

    def pick(self):
        d = Dialog(T("Quali app vuoi a portata di mano?"), 480)
        w = AppPick(self.app, self.apps)
        d.v.addWidget(w)
        d.buttons(T("Fatto"), d.accept)
        d.setWindowModality(Qt.ApplicationModal)
        if d.exec() == QDialog.Accepted:
            self.apps = w.apps
            self.lab.setText(str(len(w.apps)))
            self.chosen.emit(list(w.apps))


class AddDialog(Dialog):
    """Quello che un widget chiede prima di andare sul desktop: citta', cartella, dimensione."""

    def __init__(self, app, kind):
        super().__init__({"meteo": T("In quale città sei?"), "foto": T("Quali foto vuoi vedere?"), "app": T("Quali app vuoi a portata di mano?")}.get(kind.id, T("Di quale città?" if kind.city else kind.name)), 480)
        self.kind, self.o = kind, kind.defaults()
        self.steps, self.asks = QStackedWidget(), []
        self.v.addWidget(self.steps)
        for title, w, ready in kind.steps(app, self.o, self.put):
            self.asks.append((title, ready))
            self.steps.addWidget(w)
        if self.asks:
            self.head.setText(self.asks[0][0])
        if kind.city:
            w = QWidget()
            v = QVBoxLayout(w)
            v.setContentsMargins(0, 0, 0, 0)
            self.search = CitySearch()
            self.search.chosen.connect(lambda c: self.put("city", c))
            v.addWidget(self.search)
            v.addStretch()
            w.setMinimumHeight(290)
            self.steps.addWidget(w)
        elif kind.id == "foto":
            w = QWidget()
            v = QVBoxLayout(w)
            v.setContentsMargins(0, 0, 0, 0)
            v.setSpacing(14)
            v.addWidget(label(T("Scegli una cartella del computer: il widget mostra le foto che ci sono dentro, una dopo l'altra."), "dim", True))
            f = FolderPick()
            f.chosen.connect(lambda d: self.put("folder", d))
            v.addWidget(f)
            v.addStretch()
            self.steps.addWidget(w)
        elif kind.id == "app":
            self.pick = AppPick(app)
            self.pick.chosen.connect(lambda x: self.put("apps", x))
            self.steps.addWidget(self.pick)
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(12)
        self.prev = Preview(kind, self.o, Ctx(app, preview=True), 230)
        v.addWidget(self.prev)
        if kind.id == "foto":
            v.addWidget(label(T("Cambia foto"), "h3"))
            v.addWidget(Segments(kind.options[1].choices, self.o["every"], lambda x: self.put("every", x)))
        if len(kind.sizes) > 1:
            v.addWidget(label(T("Dimensione"), "h3"))
            v.addWidget(Segments(size_choices(kind), self.o["size"], lambda x: self.put("size", x)))
        self.note = label("", "dim", True)
        v.addWidget(self.note)
        if kind.id == "app":
            v.addWidget(label(T("App per riga"), "h3"))
            self.cols = Cols(self.o, lambda x: self.put("cols", x))
            v.addWidget(self.cols)
        v.addStretch()
        self.steps.addWidget(w)
        self.buttons(T("Aggiungi"), self.go)
        self.check()

    def put(self, k, x):
        self.o[k] = x
        if k == "folder":
            self.o["photo"] = ""
            self.kind.advance(self.o)
        if self.kind.id == "app":
            if k == "size":
                self.cols.limit(self.o)
            self.note.setText(too_many(self.o))
        self.prev.update()
        self.check()

    def last(self): return self.steps.currentIndex() == self.steps.count() - 1

    def check(self):
        self.ok.setText(T("Aggiungi" if self.last() else "Continua"))
        self.ok.setEnabled(self.last() or bool(self.asks[self.steps.currentIndex()][1]() if self.asks else
                                               self.o.get("city" if self.kind.city else {"foto": "photo", "app": "apps"}[self.kind.id])))

    def go(self):
        if self.last():
            self.accept()
            return
        w = self.steps.currentWidget()
        if hasattr(w, "leave"):  # il riquadro ha qualcosa da controllare prima di andare avanti
            self.ok.setEnabled(False)
            w.leave(lambda good: self.next() if good else self.check())
        else:
            self.next()

    def next(self):
        self.steps.setCurrentIndex(self.steps.currentIndex() + 1)
        if self.asks and not self.last():
            self.head.setText(self.asks[self.steps.currentIndex()][0])
            self.check()
            return
        if self.kind.id == "app":  # parte dalla dimensione piu' piccola in cui ci stanno tutte
            n = len(self.o["apps"])
            z = "s" if n <= 8 else "m" if n <= 18 else "l"
            self.steps.currentWidget().findChild(Segments).pick(z)
        self.head.setText(self.kind.title(self.o))
        self.check()


class TimerDialog(Dialog):
    def __init__(self):
        super().__init__(T("Timer personalizzato"), 420)
        h = QHBoxLayout()
        h.setSpacing(14)
        self.boxes = []
        for name, top, v in (("Ore", 23, 0), ("Minuti", 59, 15), ("Secondi", 59, 0)):
            g = QVBoxLayout()
            g.setSpacing(6)
            s = QSpinBox(maximum=top, value=v)
            s.setButtonSymbols(QSpinBox.NoButtons)
            s.setFixedHeight(54)
            s.setAlignment(Qt.AlignCenter)
            s.setAccessibleName(T(name))
            s.valueChanged.connect(self.check)
            r = QHBoxLayout()
            r.setSpacing(6)
            for t, d in (("−", -1), ("+", 1)):
                b = button(t, "seg", lambda s=s, d=d: s.stepBy(d))
                b.setAutoDefault(False)
                b.setAutoRepeat(True)
                r.addWidget(b)
            t = label(T(name), "dim")
            t.setAlignment(Qt.AlignCenter)
            g.addWidget(t)
            g.addWidget(s)
            g.addLayout(r)
            h.addLayout(g, 1)
            self.boxes.append(s)
        self.v.addLayout(h)
        self.buttons(T("Avvia"), self.accept)
        self.ok.setDefault(True)

    def seconds(self): return self.boxes[0].value() * 3600 + self.boxes[1].value() * 60 + self.boxes[2].value()

    def check(self, *_): self.ok.setEnabled(self.seconds() > 0)


class EditDialog(Dialog):
    """Le modifiche si vedono subito nell'anteprima; sul desktop arrivano con Salva."""
    def __init__(self, app, conf):
        kind = KINDS[conf["kind"]]
        super().__init__(kind.title(conf["opts"]), 900)
        self.app, self.conf, self.kind, self.o, self.touched = app, conf, kind, dict(conf["opts"]), set()
        body = QHBoxLayout()
        body.setSpacing(28)
        self.v.addLayout(body)
        self.prev = Preview(kind, self.o, Ctx(app, {}))
        self.prev.setFixedSize(340, 400)
        body.addWidget(self.prev, 0, Qt.AlignTop)
        app.system.tick.connect(self.prev.update)
        inner = QWidget()
        self.rows = QVBoxLayout(inner)
        self.rows.setContentsMargins(0, 0, 14, 0)
        self.rows.setSpacing(16)
        self.whens = []
        if kind.city:
            self.rows.addWidget(label(T("Città"), "h3"))
            s = CitySearch(self.o.get("city"))
            s.chosen.connect(lambda c: c and self.put("city", c))
            self.rows.addWidget(s)
        if len(kind.sizes) > 1:
            self.row("Dimensione", Segments(size_choices(kind), self.o["size"], lambda v: self.put("size", v)))
        for x in kind.options:
            self.option(x)
        if not kind.sizes:
            self.row("Dimensione", Segments([(80, "Piccolo"), (100, "Medio"), (135, "Grande")], self.o["scale"], lambda v: self.put("scale", v)))
        if kind.accent_name:
            self.row(kind.accent_name, self.colors("accent", ACCENTS))
        self.solid = None
        if kind.id != "foto" and kind.back:
            self.solid = self.slider("opacity", 35, 100, "Opacità dello sfondo")
            self.row("Opacità dello sfondo", self.solid)
        self.note = label("", "dim", True)
        if kind.id == "app":
            self.note.setMinimumHeight(38)
            self.rows.addWidget(self.note)
        self.every = QSlider(Qt.Horizontal, minimum=0, maximum=65, value=100 - max(35, min(100, self.o["opacity"])))
        self.every.setFixedSize(200, 26)
        self.every.setAccessibleName(T("Trasparenza di tutti i widget"))
        self.every.valueChanged.connect(self.all_clear)
        self.rows.addSpacing(6)
        self.row("Trasparenza di tutti i widget", self.every)
        self.rows.addStretch()
        self.all = None
        sc = scroll(inner)
        screen = QApplication.primaryScreen().availableGeometry().height()
        sc.setFixedHeight(max(300, min(inner.sizeHint().height() + 8, 560, screen - 230)))
        body.addWidget(sc, 1)
        self.buttons(T("Salva"), self.save, button(T("Rimuovi"), "", self.kill))
        self.show_rows()
        self.ok.setFocus()

    def option(self, x):
        cur = self.o[x.key]
        if x.typ == "bool":
            w = Switch(cur, lambda v: self.put(x.key, v), T(x.name))
        elif x.typ == "choice":
            w = Segments(x.choices, cur, lambda v: self.put(x.key, v))
        elif x.typ == "steps":
            w = self.slider(x.key, *x.choices, x.name)
        elif x.typ == "light":
            w = self.slider(x.key, 0, 100, x.name)
        elif x.typ == "cols":
            w = self.cols = Cols(self.o, lambda v: self.put(x.key, v))
        elif x.typ == "apps":
            w = AppsButton(self.app, cur)
            w.chosen.connect(lambda v: self.put(x.key, v))
        elif x.typ == "color":
            w = self.colors(x.key, [c for c, _ in PALETTE], [n for _, n in PALETTE])
        else:
            w = FolderPick(cur, x.typ != "dir")
            w.chosen.connect(lambda d: self.put(x.key, d))
        self.whens.append((self.row(x.name, w), x.when))

    def slider(self, key, a, b, name):
        s = QSlider(Qt.Horizontal, minimum=a, maximum=b, value=self.o[key])
        s.setFixedSize(200, 26)
        s.setAccessibleName(T(name))
        s.valueChanged.connect(lambda v: self.put(key, v))
        return s

    def row(self, name, w):
        f = QWidget()
        h = QHBoxLayout(f)
        h.setContentsMargins(0, 0, 0, 0)
        h.addWidget(label(T(name)))
        h.addStretch()
        h.addWidget(w, 1 if isinstance(w, FolderPick) else 0)
        self.rows.addWidget(f)
        return f

    def show_rows(self):
        if self.kind.id == "app":
            self.note.setText(too_many(self.o))
        for f, when in self.whens:
            f.setVisible(bool(when(self.o)))

    def colors(self, key, palette, names=None):
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(2)
        g, cur = QButtonGroup(w), self.o[key]
        for i, c in enumerate(palette):
            b = Swatch(c)
            if names:
                b.setToolTip(T(names[i]))
                b.setAccessibleName(T(names[i]))
            b.setChecked(c == cur)
            b.clicked.connect(lambda _=False, c=c: self.put(key, c))
            g.addButton(b)
            h.addWidget(b)
        more = Swatch(cur, True)
        more.setChecked(cur not in palette)
        more.setToolTip(T("Altro colore"))

        def pick():
            c = QColorDialog.getColor(QColor(self.o[key]), self, T("Altro colore"))
            if c.isValid():
                more.color = c.name()
                self.put(key, c.name())
            else:
                for b in g.buttons():
                    b.setChecked(b.color == self.o[key])
        more.clicked.connect(lambda *_: pick())
        g.addButton(more)
        h.addWidget(more)
        return w

    def all_clear(self, v):
        """La barra che vale per tutti: qui si vede sull'anteprima, sugli altri widget arriva con Salva."""
        self.all = 100 - v
        if self.solid:
            self.solid.setValue(self.all)
        self.put("opacity", self.all)

    def put(self, key, v):
        self.o[key] = v
        self.touched.add(key)
        if key == "size" and self.kind.id == "app":
            self.cols.limit(self.o)
        if key == "folder":
            self.touched |= {"photo", "since"}
            self.o["photo"] = ""
            self.kind.advance(self.o)
        self.head.setText(self.kind.title(self.o))
        self.show_rows()
        self.prev.update()

    def save(self):
        old, new = self.conf["opts"], dict(self.o)
        new.update({k: v for k, v in old.items() if k not in self.touched})  # quello che e' cambiato nel frattempo resta
        old.clear()
        old.update(new)
        if self.all is not None:
            self.app.all_opacity(self.all)
        self.app.changed(self.conf["id"])
        self.accept()

    def kill(self):
        self.reject()
        self.app.remove(self.conf["id"])


class UpdateDialog(Dialog):
    """Controlla subito; se c'e' una versione nuova, Installa la scarica e riavvia il programma."""

    def __init__(self, app):
        super().__init__(T("Aggiornamenti"), 460)
        self.u = app.updater
        self.msg = label("", "lead", True)
        self.msg.setMinimumHeight(84)
        self.msg.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.v.addWidget(self.msg)
        self.v.addWidget(label(f"{T('Versione installata')}: {core.VERSION}", "dim"))
        h = QHBoxLayout()
        h.addWidget(label(T("Aggiornamenti automatici a ogni accensione del PC"), "", True), 1)
        h.addWidget(Switch(app.cfg.data["auto_update"], app.set_auto_update, T("Aggiornamenti automatici")))
        self.v.addLayout(h)
        self.buttons(T("Installa"), self.go)
        self.no = self.ok.parentWidget().findChildren(QPushButton)[0]
        self.u.changed.connect(self.show_state)
        if self.u.state != "loading":  # si ricontrolla sempre: nel frattempo puo' essere uscita una versione ancora piu' nuova
            self.u.check()
        self.show_state()

    def show_state(self):
        s = self.u.state
        self.msg.setText({"new": f"{T('È disponibile la versione')} {self.u.version}. {T('Premi Installa: Window Widget si riavvia da solo e i widget restano al loro posto.')}",
                          "latest": T("Hai già l'ultima versione."), "loading": T("Scarico la nuova versione…"),
                          "error": T("Connessione assente. Controlla internet e riprova."),
                          "failed": T("Aggiornamento non riuscito. Puoi scaricarlo dal sito.")}.get(s, T("Controllo…")))
        self.ok.setVisible(s in ("new", "failed", "error"))
        self.ok.setText(T({"failed": "Apri il sito", "error": "Riprova"}.get(s, "Installa")))
        self.no.setText(T("Chiudi"))

    def go(self):
        if self.u.state == "new":
            self.u.install()
        elif self.u.state == "failed":
            QDesktopServices.openUrl(QUrl("https://smartwebtools.dev/software/"))
        else:
            self.u.check()


class NoticeDialog(Dialog):
    """Un avviso da leggere prima di aggiungere un widget, la prima volta."""

    def __init__(self, title, words):
        super().__init__(title, 460)
        self.v.addWidget(label(words, "lead", True))
        self.buttons(T("Ho capito"), self.accept)


class UninstallDialog(Dialog):
    def __init__(self):
        super().__init__(T("Disinstallare Window Widget?"), 460)
        self.v.addWidget(label(T("Verranno tolti i widget dal desktop, le note, le impostazioni e il programma. Le tue foto non vengono toccate."), "lead", True))
        self.buttons(T("Disinstalla"), self.accept)
        self.ok.setObjectName("red")


class RemoveAllDialog(Dialog):
    """Tre scelte: solo dal desktop, anche quelli scaricati dallo store, o niente. choice dice quale."""

    def __init__(self):
        super().__init__(T("Eliminare tutti i widget?"), 480)
        self.choice = ""
        self.v.addWidget(label(T("I widget spariscono dal desktop, con le loro note, i promemoria e le impostazioni."), "lead", True))
        self.v.addWidget(label(T("«Rimuovi widget scaricati» elimina dal PC anche quelli presi dal Widget Store: per riaverli dovrai scaricarli di nuovo."), "dim", True))
        box = QVBoxLayout()
        box.setSpacing(8)
        for name, kind, choice in (("Rimuovi solo dal desktop", "red", "desktop"), ("Rimuovi widget scaricati", "red", "store"), ("Annulla", "", "")):
            b = button(T(name), kind, lambda c=choice: self.pick(c))
            b.setAutoDefault(False)
            box.addWidget(b)
        self.v.addLayout(box)
        QTimer.singleShot(0, b, b.setFocus)  # Invio premuto per sbaglio non elimina niente

    def pick(self, choice):
        self.choice = choice
        self.accept() if choice else self.reject()


class PriorityDialog(Dialog):
    """Spiega cosa fa la priorita' di un promemoria. Con «Non mostrare più» la prossima volta si attiva subito."""

    def __init__(self, listen):
        super().__init__(T("Metti in priorità"), 500)
        self.v.addWidget(label(T("Al giorno e all'ora esatti, oltre alla notifica, una voce legge ad alta voce il testo del promemoria. I promemoria in priorità stanno sempre in cima."), "lead", True))
        row = QHBoxLayout()
        words = QVBoxLayout()
        words.setSpacing(2)
        words.addWidget(label(T("Rimanda a voce"), "h3"))
        words.addWidget(label(T("Dopo la lettura puoi dire «rimanda» o «rimanda di 15 minuti». Il microfono ascolta solo per 8 secondi e la tua voce non esce dal PC."), "dim", True))
        row.addLayout(words, 1)
        self.listen = Switch(listen, lambda _: None, T("Rimanda a voce"))
        row.addWidget(self.listen)
        self.v.addLayout(row)
        self.never = QCheckBox(T("Non mostrare più"))
        self.never.setStyleSheet("QCheckBox { spacing: 10px; } QCheckBox::indicator { width: 18px; height: 18px; border-radius: 4px; border: 2px solid #6B7280; background: transparent; } "
                                 "QCheckBox::indicator:checked { background: #2F7DF6; border: 2px solid #9CC4FF; }")
        self.v.addWidget(self.never)
        self.buttons(T("Attiva"), self.accept)


class Popup(Dialog):
    """Un avviso sopra tutte le finestre: non ruba la tastiera a chi sta scrivendo."""

    def __init__(self, title, words, yes, no, slot, pic=None):
        super().__init__(title, 460)
        self.head.setWordWrap(True)
        self.setWindowFlag(Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_DeleteOnClose)
        body = label(words, "lead", True)
        if pic:
            row = QHBoxLayout()
            row.setSpacing(20)
            q = QLabel()
            q.setPixmap(pic)
            row.addWidget(q, 0, Qt.AlignTop)
            row.addWidget(body, 1)
            self.v.addLayout(row)
        else:
            self.v.addWidget(body)
        self.accepted.connect(slot)
        self.buttons(yes or no, self.accept if yes else self.reject)
        self.no = self.ok.parentWidget().findChildren(QPushButton)[0]
        self.no.setText(no)
        self.no.setVisible(bool(yes))
        dark_title(self)  # cambiare le proprieta' della finestra la ricrea


class InstallDialog(Dialog):
    """Compare aprendo il file scaricato: copia il programma al suo posto, lo apre e lo fa partire con Windows."""
    done = Signal(str)

    def __init__(self, old=""):
        super().__init__(T("Installa Window Widget"), 500)
        self.head.hide()
        top = QHBoxLayout()
        top.setSpacing(16)
        pic = QLabel()
        pic.setPixmap(logo(56))
        top.addWidget(pic)
        names = QVBoxLayout()
        names.setSpacing(2)
        names.addWidget(label(T("Aggiorna Window Widget") if old else T("Installa Window Widget"), "h2"))
        names.addWidget(label(f"{T('Versione')} {core.VERSION}", "dim"))
        top.addLayout(names, 1)
        self.v.addLayout(top)
        self.msg = label(T("Window Widget verrà messo nella cartella dei programmi e si aprirà da solo, anche ogni volta che accendi il PC."), "lead", True)
        self.msg.setMinimumHeight(72)
        self.msg.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.v.addWidget(self.msg)
        self.note = label(T("Finita l'installazione puoi cancellare il file che hai scaricato."), "dim", True)
        self.v.addWidget(self.note)
        self.bar = QProgressBar()
        self.bar.setRange(0, 0)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(6)
        self.bar.hide()
        self.v.addWidget(self.bar)
        self.buttons(T("Aggiorna") if old else T("Installa"), self.go)
        self.ok.setDefault(True)
        self.busy = False
        self.done.connect(self.finish, Qt.QueuedConnection)

    def go(self):
        if self.busy:
            return
        self.busy = True
        self.ok.setEnabled(False)
        self.msg.setText(T("Installazione in corso…"))
        self.bar.show()

        def run():
            try:
                core.install()
                self.done.emit("")
            except Exception as e:
                self.done.emit(str(e) or "errore")
        threading.Thread(target=run, daemon=True).start()

    def finish(self, error):
        self.busy = False
        self.bar.hide()
        if not error:
            return self.accept()
        self.msg.setText(T("Installazione non riuscita. Chiudi Window Widget, se è aperto, e riprova."))
        self.note.setText(error)
        self.ok.setText(T("Riprova"))
        self.ok.setEnabled(True)

    def reject(self):
        if not self.busy:
            super().reject()


def installer():
    """Il file aperto non e' nella cartella dei programmi. Restituisce False se deve funzionare da dov'e'."""
    quiet = "--updated" in sys.argv or "--background" in sys.argv or "--yes" in sys.argv
    old = core.installed_version()
    if old and not core.newer(core.VERSION, old) and "--yes" not in sys.argv:  # c'e' gia': si apre quello
        core.start_exe(core.home_exe(), *(["--background"] if "--background" in sys.argv else []))
        return True
    if quiet:
        moved = ["--moved", sys.executable] if "--updated" in sys.argv else []
        try:
            core.start_exe(core.install(), *(["--background"] if "--background" in sys.argv else []), *moved)
            return True
        except Exception:
            return "--yes" in sys.argv
    i18n.set_lang(Config().data.get("lang"))
    d = InstallDialog(old)
    d.show()
    d.raise_()
    d.activateWindow()
    if d.exec() == QDialog.Accepted:
        core.start_exe(core.home_exe())
    return True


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
        self.setMinimumSize(840, 560)
        a = QApplication.primaryScreen().availableGeometry()
        self.resize(min(1040, a.width() - 40), min(780, a.height() - 60))
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(0, 0, 0, 0)
        self.page, self.query, self.area, self.shown_page = "gallery", "", None, ""
        dark_title(self)
        self.build()

    def build(self):
        """Ridisegna la finestra. Se la pagina e' la stessa, resta scorsa dov'era."""
        try:
            top = self.area.verticalScrollBar().value() if self.area and self.shown_page == self.page else 0
        except RuntimeError:
            top = 0
        self.area, self.shown_page = None, self.page
        clear(self.lay)
        self.previews = []
        self.welcome() if not self.app.cfg.data["welcomed"] else self.home()
        if top and self.area:
            self.area.widget().adjustSize()
            QTimer.singleShot(0, self.area, lambda a=self.area: a.verticalScrollBar().setValue(top))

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
                ("Aggiungi", "Nei widget salvati premi «Aggiungi al desktop». Altri li scarichi dal Widget Store."),
                ("Sposta", "Trascinalo con il mouse: resta dove lo lasci, anche dopo un riavvio."),
                ("Personalizza", "Clic destro sul widget e scegli «Impostazioni widget»: colori, dimensione e contenuti."),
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
        QTimer.singleShot(0, go, go.setFocus)
        outer.addLayout(foot)
        self.lay.addWidget(w)

    # galleria, i miei widget, impostazioni
    def home(self):
        w = QWidget(objectName="page")
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        top = self.bar()
        top.addStretch()
        g = QButtonGroup(w)
        for p, s in (("gallery", "Libreria"), ("store", "Widget Store"), ("mine", "Sul desktop"), ("settings", "Impostazioni")):
            b = button(T(s), "nav")
            b.setCheckable(True)
            b.setChecked(p == self.page)
            b.clicked.connect(lambda _=False, p=p: self.go(p))
            g.addButton(b)
            top.addWidget(b)
        top.addSpacing(8)
        top.addWidget(LangButton(self.app))
        v.addLayout(top)
        u = self.app.updater
        if u.state in ("new", "loading", "failed"):
            f = QFrame(objectName="news")
            h = QHBoxLayout(f)
            h.setContentsMargins(18, 10, 12, 10)
            h.addWidget(label({"new": f"{T('È disponibile la versione')} {u.version}", "loading": T("Scarico la nuova versione…"),
                               "failed": T("Aggiornamento non riuscito. Puoi scaricarlo dal sito.")}[u.state], "h3"), 1)
            if u.state == "new":
                h.addWidget(button(T("Aggiorna"), "blue", u.install))
            elif u.state == "failed":
                h.addWidget(button(T("Apri il sito"), "blue", lambda: QDesktopServices.openUrl(QUrl("https://smartwebtools.dev/software/"))))
            box = QHBoxLayout()
            box.setContentsMargins(28, 0, 28, 8)
            box.addWidget(f)
            v.addLayout(box)
        v.addWidget({"gallery": self.gallery, "store": self.shop, "mine": self.mine, "settings": self.settings}[self.page](), 1)
        self.lay.addWidget(w)

    def go(self, page):
        if page != self.page:
            self.query = ""
        self.page = page
        if page == "store":
            self.app.store.refresh()
        self.build()

    def gallery(self): return self.shelf([(k, self.card(k), f"{T(k.name)} {T(k.desc)} {T(k.words)}") for k in KINDS.values()])

    def shop(self):
        s = self.app.store
        if not s.items:
            box = QWidget()
            v = QVBoxLayout(box)
            v.setContentsMargins(28, 60, 28, 24)
            v.setSpacing(16)
            v.setAlignment(Qt.AlignTop)
            bad = s.state == "error"
            v.addWidget(label(T("Connessione assente. Controlla internet e riprova." if bad else "Carico i widget…" if s.state != "ok" else "Nessun widget trovato"), "lead"), 0, Qt.AlignHCenter)
            if bad:
                v.addWidget(button(T("Riprova"), "blue", s.refresh), 0, Qt.AlignHCenter)
            return box
        return self.shelf([(a, self.shop_card(a), f"{store.local(a['name'])} {store.local(a['desc'])} {store.local(a['words']) if 'words' in a else ''}") for a in s.items])

    def shop_card(self, a):
        s, i = self.app.store, a["id"]
        f = QFrame(objectName="card")
        v = QVBoxLayout(f)
        v.setContentsMargins(16, 16, 16, 16)
        v.setSpacing(4)
        pic = QLabel()
        pic.setFixedHeight(190)
        pic.setAlignment(Qt.AlignCenter)
        pm = QPixmap()
        if pm.loadFromData(s.picture(a) or b""):
            r = self.devicePixelRatioF()
            pm = pm.scaled(QSize(round(250 * r), round(184 * r)), Qt.KeepAspectRatio, Qt.SmoothTransformation)
            pm.setDevicePixelRatio(r)
            pic.setPixmap(pm)
        v.addWidget(pic)
        v.addSpacing(8)
        v.addWidget(label(store.local(a["name"]), "h3"))
        d = label(store.local(a["desc"]), "dim", True)
        d.setMinimumHeight(58)
        d.setAlignment(Qt.AlignTop)
        v.addWidget(d)
        v.addSpacing(8)
        if i in s.busy:
            b = button(T("Scarico…"), "blue")
            b.setEnabled(False)
        elif s.too_new(a):
            b = button(T("Aggiorna Window Widget per usarlo"), "", self.app.check_updates)
        elif i not in s.have or i not in KINDS or s.newer(a):
            b = button(T("Riprova" if i in s.bad else "Scarica" if i not in KINDS else "Aggiorna"), "blue", lambda: s.get(a))
        else:
            b = button(T("Aggiungi al desktop"), "blue", lambda: self.app.add(i))
        v.addWidget(b)
        if i in s.bad:
            v.addWidget(label(T("Non sono riuscito a scaricarlo."), "dim", True))
        elif i in KINDS and i in s.have:
            v.addWidget(button(T("Elimina dal PC"), "flat", lambda: self.app.drop_kind(i)))
        else:
            v.addSpacing(42)
        return f

    def shelf(self, cards):
        """La barra di ricerca e le schede sotto: la stessa per i widget salvati e per lo store."""
        w = QWidget(objectName="page")
        v = QVBoxLayout(w)
        v.setContentsMargins(28, 8, 18, 0)
        v.setSpacing(12)
        q = QLineEdit(self.query, objectName="big")
        q.setPlaceholderText(T("Cerca un widget"))
        q.setClearButtonEnabled(True)
        q.setStyleSheet("padding-left: 52px;")
        eye = QLabel(q)
        pm = lens()
        pm.setDevicePixelRatio(64 / 26)
        eye.setPixmap(pm)
        eye.setAttribute(Qt.WA_TransparentForMouseEvents)
        eye.setStyleSheet("padding: 0; border: none;")
        eye.setGeometry(16, 16, 26, 26)
        q.textChanged.connect(self.filter)
        q.setMinimumHeight(58)
        box = QHBoxLayout()
        box.setContentsMargins(0, 4, 10, 4)
        box.addWidget(q)
        v.addLayout(box)
        QTimer.singleShot(0, q, q.setFocus)
        inner = QWidget()
        self.grid = QGridLayout(inner)
        self.grid.setContentsMargins(0, 4, 10, 24)
        self.grid.setSpacing(16)
        self.grid.setAlignment(Qt.AlignTop)
        self.area = scroll(inner)
        v.addWidget(self.area, 1)
        self.cards = cards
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
        self.shown = [c for _, c, text in self.cards if all(x in text.lower() for x in words)]
        self.arrange()

    def arrange(self):
        while self.grid.count():
            self.grid.takeAt(0)
        n = self.cols = 3 if self.width() >= 960 else 2
        for i in range(3):
            self.grid.setColumnStretch(i, 1 if i < n else 0)
        for _, c, _ in self.cards:
            c.setVisible(c in self.shown)
        for i, c in enumerate(self.shown):
            self.grid.addWidget(c, i // n, i % n)
        self.none.setVisible(not self.shown)
        if not self.shown:
            self.grid.addWidget(self.none, 0, 0)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self.app.cfg.data["welcomed"] and (self.page == "gallery" or self.page == "store" and self.app.store.items) and self.cols != (3 if self.width() >= 960 else 2):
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
            pv = Preview(k, c["opts"], Ctx(self.app))
            pv.setFixedSize(124, 84)
            self.previews.append(pv)
            h.addWidget(pv)
            h.addWidget(label(k.title(c["opts"]), "h3"), 1)
            h.addWidget(button(T("Impostazioni"), "", lambda i=c["id"]: self.app.edit(i)))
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
                ("Aggiornamenti", {"latest": "Hai già l'ultima versione.", "checking": "Controllo…", "error": "Connessione assente. Controlla internet e riprova."}.get(
                    self.app.updater.state, "Controlla se c'è una versione nuova."), button(T("Controlla"), "", self.app.updater.check)),
                ("Aggiornamenti automatici", "A ogni accensione del PC Window Widget e i widget dello Store si aggiornano da soli.",
                 Switch(d["auto_update"], self.app.set_auto_update, T("Aggiornamenti automatici"))),
                ("Schermata di benvenuto", "Rivedi la spiegazione iniziale.", button(T("Apri"), "", self.app.show_welcome)),
                ("Elimina tutti i widget", "Scegli se toglierli solo dal desktop o eliminare anche quelli scaricati.", button(T("Elimina"), "", self.app.remove_all)),
                ("Disinstalla Window Widget", "Toglie il programma e tutto quello che ha salvato.", button(T("Disinstalla"), "", self.app.uninstall))):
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
        v.addWidget(label(T("Dati meteo di Open-Meteo.com") + " · Wikipedia (CC BY-SA 4.0)", "dim"))
        return scroll(inner)

    def closeEvent(self, e):
        e.ignore()
        self.hide()
        self.app.hint()


# ---------- programma ----------
class Later(QObject):
    """Un lavoro lento in un altro filo; la risposta torna nel filo della finestra."""
    done = Signal(object, object)

    def __init__(self):
        super().__init__()
        self.done.connect(lambda back, res: back(res), Qt.QueuedConnection)

    def go(self, work, back):
        def run():
            try:
                res = work()
            except Exception:
                res = None
            try:
                self.done.emit(back, res)
            except RuntimeError:  # programma in chiusura
                pass
        threading.Thread(target=run, daemon=True).start()


class App:
    def __init__(self, qt, cfg, show=True):
        self.qt, self.cfg = qt, cfg
        i18n.set_lang(cfg.data.get("lang"))
        self.system, self.weather, self.live, self.dialog = System(), Weather(), {}, None
        self.updater, self.icons = Updater(), {}
        self.sources = {"media": Media(), "mixer": Mixer(), "disks": Disks(), "devices": Devices(), "clips": Clips(), "today": Today()}
        self.apps, self.app_icons = None, {}
        self.later, self.voice = Later(), core.Voice()
        self.ear = core.Ear(self.post)
        self.toasts = core.Toasts(os.path.join(os.path.dirname(cfg.path), "icona.png"))
        self.anim = QTimer(interval=33)  # solo per i widget che si muovono, e solo finche' ce n'e' uno
        self.anim.timeout.connect(self.frame)
        self.store = store.Store(os.path.join(os.path.dirname(cfg.path), "store"))
        for i in self.store.downloaded():
            self.load_kind(i)
        good, waiting = [], []
        for c in cfg.data["widgets"] + [c for c in cfg.data.get("waiting") or [] if isinstance(c, dict)]:
            if c["kind"] in KINDS:  # aggiunge le opzioni nate con versioni nuove
                c["opts"] = KINDS[c["kind"]].upgrade(c.get("opts") if isinstance(c.get("opts"), dict) else {})
                c.setdefault("id", core.new_id())
                c["x"], c["y"] = int(c.get("x") or 0), int(c.get("y") or 0)
                good.append(c)
            else:  # widget dello store che adesso non si carica: non si perde, si aspetta
                waiting.append(c)
        cfg.data["widgets"], cfg.data["waiting"] = good, waiting
        for c in good:
            self.spawn(c)
        self.use_sources()
        self.system.tick.connect(self.tick)
        for name, s in self.sources.items():
            self.link(name, s)
        self.shop_soon = QTimer(singleShot=True, interval=150)  # le anteprime arrivano a raffica: si ridisegna una volta sola
        self.shop_soon.timeout.connect(lambda: self.main.build() if self.main.page == "store" else None)
        self.store.changed.connect(lambda: self.shop_soon.start() if not self.shop_soon.isActive() else None)
        self.store.installed.connect(self.got_kind)
        self.updater.changed.connect(self.news)
        self.updater.ready.connect(self.restart)
        self.weather.changed.connect(self.refresh)
        qt.screenAdded.connect(lambda _: QTimer.singleShot(800, self.replace))
        qt.screenRemoved.connect(lambda _: QTimer.singleShot(800, self.replace))
        self.watch = QTimer(interval=250)
        self.watch.timeout.connect(self.keep_on_desktop)
        self.watch.start()
        self.rebuilt = {}
        self.guard_timer = QTimer(interval=3000)  # monitor scollegato, sospensione, avvio lento: i widget devono tornare da soli
        self.guard_timer.timeout.connect(self.guard)
        self.guard_timer.start()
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
        core.clean_old()
        if "--selftest" not in sys.argv:
            core.register_app()
        self.main = Main(self)
        self.updater.begin()
        if "--background" in sys.argv and cfg.data["auto_update"] and "--updated" not in sys.argv:
            self.updater.auto()
            self.store.changed.connect(self.auto_store)
            QTimer.singleShot(20000, self.store.refresh)
        if cfg.data.get("told") != core.VERSION or not 0 < cfg.data.get("since", 0) <= time.time():
            cfg.data["since"] = time.time()  # da quando c'e' questa versione
            cfg.save()
        self.nudged = False
        self.updater.changed.connect(self.nudge)
        if cfg.data.get("told") != core.VERSION:
            if cfg.data.get("told") or "--updated" in sys.argv:
                QTimer.singleShot(4000, lambda: self.notify(f"{T('Window Widget aggiornato alla versione')} {core.VERSION}"))
            cfg.data["told"] = core.VERSION
            cfg.save()
        if show or not cfg.data["welcomed"]:
            self.show_main()

    # widget dello store
    def link(self, name, s):
        s.changed.connect(lambda: [w.update() for w in self.live.values() if w.kind.source == name])

    def load_kind(self, i):
        """Porta un widget scaricato tra quelli disponibili."""
        try:
            m = self.store.load(i)
            made = {n: make(self) for n, make in getattr(m, "SOURCES", {}).items()}
        except Exception as e:
            self.store.have.pop(i, None)
            self.store_error = f"{i}: {e!r}"
            return False
        for n, s in made.items():
            if n in self.sources:
                self.sources[n].want(False)
            self.sources[n] = s
            if hasattr(self, "main"):
                self.link(n, s)
        KINDS[i] = m.KIND
        return True

    def got_kind(self, i):
        fresh = i not in KINDS
        if self.dialog and self.dialog.conf["kind"] == i:
            self.dialog.close()
        if not self.load_kind(i):
            self.store.bad.add(i)
        else:
            back = [c for c in self.cfg.data["waiting"] if c["kind"] == i]
            self.cfg.data["waiting"] = [c for c in self.cfg.data["waiting"] if c["kind"] != i]
            for c in back + [c for c in self.cfg.data["widgets"] if c["kind"] == i]:
                c["opts"] = KINDS[i].upgrade(c.get("opts") or {})
            self.cfg.data["widgets"] += back
            for c in back:
                self.spawn(c)
            for c in [c for c in self.cfg.data["widgets"] if c["kind"] == i and c not in back]:
                self.respawn(c["id"])
            self.use_sources()
            self.cfg.save()
            if fresh and not back and getattr(KINDS[i], "guide", False):  # chi ha una guida la apre appena scaricato
                QTimer.singleShot(0, lambda: self.add(i))
        self.rebuild()

    def drop_kind(self, i):
        for c in [c for c in self.cfg.data["widgets"] if c["kind"] == i]:
            self.remove(c["id"])
        k = KINDS.pop(i, None)
        if k and k.source in self.sources:
            self.sources.pop(k.source).want(False)
        self.store.drop(i)
        self.rebuild()

    def remove_all(self):
        d = RemoveAllDialog()
        d.setWindowModality(Qt.ApplicationModal)
        QTimer.singleShot(0, d.activateWindow)
        d.exec()
        if not d.choice:
            return
        self.cfg.data["waiting"] = []
        for c in list(self.cfg.data["widgets"]):
            self.remove(c["id"])
        if d.choice == "store":
            for i in self.store.downloaded():
                self.drop_kind(i)
        self.cfg.save()
        self.rebuild()

    def uninstall(self, sure=False):
        if not sure:
            d = UninstallDialog()
            d.setWindowModality(Qt.ApplicationModal)
            QTimer.singleShot(0, d.activateWindow)
            if d.exec() != QDialog.Accepted:
                return
        core.remove_all(self.cfg)
        self.quit()

    # aggiornamenti
    def news(self):
        if self.main.page == "settings" or self.updater.state in ("new", "loading", "failed"):
            self.rebuild()

    def check_updates(self):
        d = self.update_box = UpdateDialog(self)
        d.setAttribute(Qt.WA_DeleteOnClose)
        d.show()
        d.raise_()
        d.activateWindow()

    def restart(self):
        core.start_exe(sys.executable, "--updated", *([] if self.main.isVisible() else ["--background"]))
        self.quit()

    def set_auto_update(self, on):
        self.cfg.data["auto_update"] = on
        self.cfg.save()
        if self.main.page == "settings":
            self.rebuild()

    def auto_store(self):
        """All'accensione, con gli aggiornamenti automatici: anche i widget dello store passano alla versione nuova, una volta sola."""
        if self.store.state == "ok":
            self.store.changed.disconnect(self.auto_store)
            for a in self.store.items:
                if self.store.newer(a) and not self.store.too_new(a):
                    self.store.get(a)

    def notify(self, s, ms=8000): self.tray.showMessage(APP, s, app_icon(), ms)

    def post(self, back, res):
        """Porta un risultato da un altro filo a quello della finestra."""
        try:
            self.later.done.emit(back, res)
        except RuntimeError:  # programma in chiusura
            pass

    def remind(self, key, words, button, later, done):
        """La notifica con il pulsante; se Windows non la mostra, quella semplice vicino all'orologio."""
        if WIN and not os.path.isfile(self.toasts.icon):
            logo(96).save(self.toasts.icon)
        self.toasts.show(key, words, button, lambda: self.post(lambda _: later(), None), lambda: self.post(lambda _: self.notify(words, 15000), None),
                         lambda: self.post(lambda _: done(), None))

    def ask_priority(self, o, yes):
        """Dopo il clic in corso, l'avviso che spiega la priorita'; yes() quando si preme Attiva."""
        if "priorita" in self.cfg.data["seen"]:
            return QTimer.singleShot(0, yes)

        def ask():
            d = PriorityDialog(o["listen"] or not self.cfg.data.get("asked_ear"))
            d.setWindowModality(Qt.ApplicationModal)
            QTimer.singleShot(0, d.activateWindow)
            if d.exec() != QDialog.Accepted:
                return
            o["listen"] = d.listen.isChecked()
            self.cfg.data["asked_ear"] = True
            if d.never.isChecked():
                self.cfg.data["seen"] = self.cfg.data["seen"] + ["priorita"]
            yes()
        QTimer.singleShot(0, ask)

    def all_opacity(self, v):
        for c in self.cfg.data["widgets"]:
            c["opts"]["opacity"] = v
        self.refresh()

    # risparmio energetico
    def save_energy(self):
        """Porta al 100% la soglia sotto cui Windows accende il risparmio; tornata la carica si rimette quella di prima."""
        old = core.saver_level()
        if old is not None and core.saver_level(100) == 100:
            if not isinstance(self.cfg.data.get("saver"), int):
                self.cfg.data["saver"] = old
                self.cfg.save()
            QTimer.singleShot(4000, lambda: None if core.saver_on() else self.energy_page())
        else:
            self.energy_page()

    @staticmethod
    def energy_page(): QDesktopServices.openUrl(QUrl("ms-settings:batterysaver"))

    def popup(self, *a, **k):
        d = self.pop = Popup(*a, **k)
        d.show()
        d.raise_()
        return d

    def battery_popup(self, done=lambda: None):
        pm = QPixmap(144, 144)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        KINDS["batteria"].face(p, 2, 2, 140, .1, QColor("#F5C542"), False, False)
        p.end()
        pm.setDevicePixelRatio(2)

        def go():
            self.save_energy()
            done()
        return self.popup(T("Ciao, sono la tua batteria"), T("Non farmi spegnere, per favore: non voglio andare allo 0%!"),
                          "" if core.saver_on() else T("Attiva risparmio energetico"), T("Ignora"), go, pm)

    def nudge(self):
        """Una volta per accensione, appena si sa se c'e' una versione nuova: chi non aggiorna da tanto riceve un avviso."""
        d, state = self.cfg.data, self.updater.state
        if self.nudged or state not in ("new", "latest", "error"):
            return
        self.nudged = True
        now = time.time()
        days = int((now - d["since"]) // 86400)
        if d["auto_update"]:
            return
        if days >= 90 and state == "new" and now - d.get("nagged", 0) >= 90 * 86400:
            d["nagged"] = now
            self.cfg.save()

            def go():
                self.updater.install()
                self.check_updates()
            self.popup(T("Non aggiorni Window Widget da {} giorni").format(days),
                       T("Ti consiglio di aggiornare, per avere i nuovi widget e correggere errori di sicurezza o di funzionamento."), T("Aggiorna"), T("Ignora"), go)
        elif days >= 7 and not d.get("asked_auto"):
            d["asked_auto"] = True
            self.cfg.save()
            self.popup(T("Aggiornamenti automatici"), T("Vuoi attivare gli aggiornamenti automatici di Window Widget?"), T("Sì"), T("No"), lambda: self.set_auto_update(True))

    def calm_energy(self):
        b, old = self.system.battery, self.cfg.data.get("saver")
        if isinstance(old, int) and (not b or b.power_plugged or b.percent > 25):
            core.saver_level(old)
            self.cfg.data["saver"] = None
            self.cfg.save()

    # dati e suoni
    def use_sources(self):
        need = {w.kind.source for w in self.live.values()}
        for name, s in self.sources.items():
            s.want(name in need)
        if any(w.kind.moves for w in self.live.values()):
            if not self.anim.isActive():
                self.anim.start()
        else:
            self.anim.stop()

    def frame(self):
        for w in list(self.live.values()):
            if w.kind.moves:
                w.state["at"] = (w.x(), w.y(), w.o["scale"] / 100)
                try:
                    if w.kind.frame(w.o, w.state, self):
                        w.update()
                except Exception as e:
                    self.store_error = f"{w.kind.id}: {e!r}"

    def icon(self, exe):
        if exe not in self.icons:
            pm = QFileIconProvider().icon(QFileInfo(exe)).pixmap(32, 32)
            self.icons[exe] = None if pm.isNull() else pm
        return self.icons[exe]

    def all_apps(self):
        if self.apps is None:
            self.apps = shell.list_apps()
            QTimer.singleShot(60000, lambda: setattr(self, "apps", None))  # poi si rilegge: magari ne hai installata una
        return self.apps

    def app_icon(self, a):
        if a["id"] not in self.app_icons:
            im = shell.app_image(a, 96)
            self.app_icons[a["id"]] = None if im.isNull() else QPixmap.fromImage(im)
        return self.app_icons[a["id"]]

    def launch(self, a): return shell.launch(a)

    def relayout(self, o):
        for w in self.live.values():
            if w.o is o:
                w.refit()
        self.cfg.save()

    def stop_sound(self): core.stop_melody()

    def ask_timer(self, o):
        d = TimerDialog()
        d.setWindowModality(Qt.ApplicationModal)
        QTimer.singleShot(0, d.activateWindow)
        if d.exec() == QDialog.Accepted and d.seconds():
            KINDS["timer"].click(("start", d.seconds()), o, {}, self)
            self.refresh()

    def tick(self):
        for w in self.live.values():
            o = w.o
            if w.kind.id == "timer":
                r = o["run"]
                if r and r["left"] is None and not r["rung"] and time.time() >= r["end"]:
                    r["rung"] = True
                    self.cfg.save()
                    if time.time() - r["end"] < 60:  # se il PC era spento, niente musica in ritardo
                        core.play_melody()
                        self.tray.showMessage(APP, T("Tempo scaduto"), app_icon(), 6000)
            elif w.kind.id == "foto" and w.kind.refresh(o):
                self.cfg.save()
            else:
                try:
                    if w.kind.tick(o, w.state, self):
                        self.cfg.save()
                except Exception as e:  # un widget che sbaglia non deve fermare gli altri
                    self.store_error = f"{w.kind.id}: {e!r}"
        self.calm_energy()
        self.refresh()

    # finestre
    def open(self):
        for i in list(self.live):  # chi riapre il programma vuole rivedere i widget: si ricreano, qualunque cosa sia successa
            self.respawn(i)
        self.show_main()

    def show_main(self):
        self.main.show()
        self.main.setWindowState(self.main.windowState() & ~Qt.WindowMinimized)
        self.main.raise_()
        self.main.activateWindow()

    def fill_menu(self):
        m = self.menu
        m.clear()
        m.addAction(T("Apri Window Widget"), self.open)
        sub = m.addMenu(T("Impostazioni dei widget"))
        for c in self.cfg.data["widgets"]:
            sub.addAction(KINDS[c["kind"]].title(c["opts"]), lambda i=c["id"]: self.edit(i))
        if not self.cfg.data["widgets"]:
            sub.addAction(T("Nessun widget")).setEnabled(False)
        m.addAction(T("Verifica aggiornamenti"), self.check_updates)
        a = m.addAction(T("Blocca le posizioni"))
        a.setCheckable(True)
        a.setChecked(self.cfg.data["locked"])
        a.toggled.connect(self.set_locked)
        m.addSeparator()
        m.addAction(T("Esci"), self.quit)

    def quit(self):
        self.stop_sound()
        self.voice.stop()
        self.ear.stop()
        self.anim.stop()
        for s in self.sources.values():
            s.want(False)
        self.tray.hide()
        self.main.hide()
        self.qt.exit(0)  # quit() si annulla da solo se una finestra rifiuta di chiudersi, e quella principale lo fa sempre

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
        for w in self.live.values():
            w.words()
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
        if hasattr(self, "main"):
            self.use_sources()

    def add(self, kind):
        k = KINDS[kind]
        o = k.defaults()
        if k.sizes:
            d = AddDialog(self, k)
            d.setWindowModality(Qt.ApplicationModal)
            if d.exec() != QDialog.Accepted:
                return False
            o = d.o
        words = k.notice()
        if words and kind not in self.cfg.data["seen"]:
            d = NoticeDialog(T(k.name), words)
            d.setWindowModality(Qt.ApplicationModal)
            if d.exec() != QDialog.Accepted:
                return False
            self.cfg.data["seen"] = self.cfg.data["seen"] + [kind]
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
            w = self.live[i]
            w.refit()
            w.place()
            w.keep_inside()
            w.repaint()
        self.cfg.save()

    def remove(self, i):
        self.cfg.data["widgets"] = [c for c in self.cfg.data["widgets"] if c["id"] != i]
        self.cfg.save()
        w = self.live.pop(i, None)
        if w:
            w.hide()
            w.deleteLater()
            self.use_sources()
            if w.kind.id == "timer":
                self.stop_sound()
            w.kind.gone(w.state, self)
        if self.dialog and self.dialog.conf["id"] == i:
            self.dialog.close()
        if self.main.page == "mine":
            self.rebuild()

    def replace(self):
        self.rebuilt.clear()
        self.guard()

    def guard(self):
        """Ricrea i widget che Windows ha fatto sparire e rimette al loro posto quelli spostati."""
        if not core.monitors() or not QApplication.screens():
            return  # nessun monitor: si aspetta che torni
        for i, w in list(self.live.items()):
            if w.drag or w.sliding:
                continue
            if w.isVisible() and core.on_screen(int(w.winId())):
                if (w.pos() - w.spot()).manhattanLength() > 3:
                    w.place()
                continue
            n, last = self.rebuilt.get(i, (0, 0))
            if time.monotonic() - last < min(60, 3 * n):  # se non basta, si riprova sempre piu' di rado
                continue
            self.rebuilt[i] = (n + 1, time.monotonic())
            self.respawn(i)

    def respawn(self, i):
        w, c = self.live.get(i), self.find(i)
        if not w or not c or w.drag or w.sliding:
            return
        text = w.edit.text() if w.edit else ""
        w.hide()
        self.spawn(c)
        n = self.live[i]
        n.state.update(w.state)
        if text:
            n.edit.setText(text)
        w.deleteLater()

    def refresh(self):
        for w in self.live.values():
            w.update()
        if self.main.isVisible():
            for p in self.main.previews:
                p.update()

    def keep_on_desktop(self):
        """Con Mostra desktop (Win+D) Windows alza il desktop sopra a tutto: i widget lo seguono, poi tornano sotto."""
        desk, front = core.desktop_foreground(), core.foreground()
        if front and any(front == int(w.winId()) for w in self.live.values() if w.edit):
            return  # si sta scrivendo una nota
        for w in self.live.values():
            if w.drag or w.sliding:
                continue
            if desk and not w.raised and core.is_below(int(w.winId()), desk):
                core.send_top(int(w.winId()))
                w.raised = True
            elif not desk and w.raised:
                w.sink()


CITY = {"name": "Genova", "where": "Liguria, Italia", "lat": 44.405, "lon": 8.944, "tz": "Europe/Rome"}
HOLIDAYS = "https://calendar.google.com/calendar/ical/it.italian%23holiday%40group.v.calendar.google.com/public/basic.ics"


def test_photos(folder):
    for n, w, h, c in (("a-verticale", 900, 1600, "#2F9E8F"), ("b-orizzontale", 1600, 900, "#D9743A"), ("c-quadrata", 1000, 1000, "#7A5CF0")):
        im = QImage(w, h, QImage.Format_RGB32)
        p = QPainter(im)
        g = QLinearGradient(0, 0, w, h)
        g.setColorAt(0, QColor(c))
        g.setColorAt(1, QColor("#101216"))
        p.fillRect(0, 0, w, h, g)
        p.setBrush(QColor("#FFFFFF"))
        p.drawEllipse(QPointF(w / 2, h / 2), 220, 220)
        p.end()
        im.save(f"{folder}/{n}.png")


def selftest(qt, out):
    """Prova automatica su GitHub: apre tutto, salva le immagini e controlla che i widget siano visibili."""
    os.makedirs(out, exist_ok=True)
    log, photos = [f"versione={core.VERSION}"], tempfile.mkdtemp()
    test_photos(photos)
    cfg = Config(tempfile.mkdtemp())
    cfg.data["autostart"] = False
    extra = "--store" in sys.argv
    if extra:  # i widget dello store presi da una cartella, passando per lo stesso scaricamento
        store.BASE = QUrl.fromLocalFile(os.path.abspath(sys.argv[sys.argv.index("--store") + 1])).toString() + "/"
        s = store.Store(os.path.join(os.path.dirname(cfg.path), "store"))
        s._refresh()
        for a in s.items:
            s.save(a, store.fetch(a["file"]))
        log.append(f"store: {s.state}, {[a['id'] for a in s.items]}")
    app = App(qt, cfg)
    log.append(f"caricati dallo store={sorted(app.store.have)} errore={getattr(app, 'store_error', '')}")

    wrong = lost = None
    spoken, extra_later = [], sys.modules["extra"].later_phrases

    def step1():
        app.main.grab().save(f"{out}/1-benvenuto.png")
        box = InstallDialog()
        box.show()
        box.grab().save(f"{out}/0-installa.png")
        box.close()
        app.welcomed()
        for k in KINDS.values():
            for z in k.sizes or ("",):
                o = k.defaults()
                o.update({"size": z} if z else {})
                o.update({"meteo": {"city": CITY, "uv": True, "feels": True}, "foto": {"folder": photos}, "dischi": {"used": True},
                          "note": {"notes": ["Comprare il latte"]}, "cartella": {"dir": photos}, "sole": {"city": CITY},
                          "fusi": {"zones": [{"name": "New York", "tz": "America/New_York"}, {"name": "Tokyo", "tz": "Asia/Tokyo"}]},
                          "promemoria": {"listen": True, "todo": [{"text": f"Prova alle 18 {z}", "at": time.time() + 3, "rung": False, "top": True}] + [{"text": "Da ignorare", "at": time.time() + 17, "rung": False}] * (z == "l")},
                          "squadra": {"team": {"id": "3263", "name": "Genoa", "league": "ita.1"}}, "agenda": {"secret": store.seal(HOLIDAYS) if WIN else "x"},
                          "app": {"apps": [{"id": a["id"], "name": a["name"]} for a in app.all_apps()[:{"s": 6, "m": 14, "l": 30}.get(z, 0)]]}}.get(k.id, {}))
                x, y = app.free_spot(*k.size(o))
                c = {"id": core.new_id(), "kind": k.id, "x": x, "y": y, "opts": o}
                cfg.data["widgets"].append(c)
                app.spawn(c)
        QTimer.singleShot(6000, lambda: QApplication.clipboard().setText("Primo testo copiato"))
        QTimer.singleShot(8000, lambda: QApplication.clipboard().setImage(logo(200).toImage()))
        QTimer.singleShot(10000, lambda: QApplication.clipboard().setText("https://smartwebtools.dev/software/"))

        def secret():
            d = QMimeData()
            d.setText("password-segreta")
            d.setData('application/x-qt-windows-mime;value="ExcludeClipboardContentFromMonitorProcessing"', b"1")
            QApplication.clipboard().setMimeData(d)
        QTimer.singleShot(12000, secret)
        if extra:  # la finestra dello store, finche' e' aperta
            QTimer.singleShot(500, lambda: app.main.go("store"))

            def shop():
                app.main.grab().save(f"{out}/2-store.png")
                log.append(f"finestra dello store: schede={len(app.main.cards)} anteprime={len(app.store.pics)}")
                app.main.go("gallery")
            QTimer.singleShot(11000, shop)
        QTimer.singleShot(15000, step2)

    def step2():
        app.main.grab().save(f"{out}/2-galleria.png")
        pm = QPixmap(440, 5 * 156)
        pm.fill(QColor("#101216"))
        p = QPainter(pm)
        k = KINDS["orologio"]
        for i in range(5):  # i cinque spessori
            k.paint(p, {**k.defaults(), "size": "l", "date": False, "thick": i + 1}, Ctx(preview=True))
            p.translate(0, 156)
        p.end()
        pm.save(f"{out}/spessori.png")
        for w in app.live.values():
            w.grab().save(f"{out}/widget-{w.kind.id}-{w.o.get('size', '')}.png")
            log.append(f"{w.kind.id} {w.o.get('size', '')} visibile={w.isVisible()}")
        got, _ = app.weather.get(CITY)
        log.append(f"meteo={'ok, ore ' + str(len(got['hours'])) + ', giorni ' + str(len(got['days'])) + ', uv ' + str(got['uv']) if got else 'NESSUN DATO'}")
        try:
            log.append("ricerca citta=" + ", ".join(c["name"] for c in core.search_city("Genova")))
        except Exception as e:
            log.append(f"ricerca citta=ERRORE {e!r}")
        log.append(f"rete giu={max(app.system.down_hist):.0f} su={max(app.system.up_hist):.0f}")
        for n, s in app.sources.items():
            d = s.data
            if n == "clips":
                d = [a.get("text") or f"immagine {a['size']}" for a in d]
            if n == "media" and d:
                d = {**d, "cover": len(d.get("cover") or b"")}
            log.append(f"{n}: dati={str(d)[:700]} errore={s.error}")
        try:  # il risparmio energetico: si cambia la soglia e si rimette com'era
            old = core.saver_level()
            log.append(f"risparmio energetico: soglia={old} a cento={core.saver_level(100)} rimessa={old is not None and core.saver_level(old) == old} acceso={core.saver_on()}")
        except Exception as e:
            log.append(f"risparmio energetico: ERRORE {e!r}")
        d = app.battery_popup()
        qt.processEvents()
        d.grab().save(f"{out}/avviso-batteria.png")
        log.append(f"avviso della batteria: visibile={d.isVisible()} sopra tutto={bool(d.windowFlags() & Qt.WindowStaysOnTopHint)}")
        d.reject()
        log.append(f"fermo da={core.idle_seconds():.1f} s")
        for l in ("it", "en"):
            i18n.set_lang(l)
            app.voice.say(T("Inspira"))
        def english(f):
            i18n.set_lang("en")
            f()
            i18n.set_lang(cfg.data["lang"])
        # finita la musichetta: la voce finta esce dalle casse finte, e il microfono finto la puo' sentire
        QTimer.singleShot(6000, lambda: english(lambda: app.ear.listen(extra_later("en"), lambda v: spoken.append(v), 14)))
        QTimer.singleShot(9500, lambda: english(lambda: app.voice.say("snooze for fifteen minutes")))
        i18n.set_lang(cfg.data["lang"])
        todo = [a for c in cfg.data["widgets"] if c["kind"] == "promemoria" for a in c["opts"]["todo"]]
        log.append(f"promemoria: notifiche mostrate={app.toasts.shown} errore={app.toasts.error!r} suonati={[a['rung'] for a in todo]} rimandati dal pulsante={[a['at'] > time.time() + 400 for a in todo]}")
        apps = app.all_apps()
        log.append(f"app trovate={len(apps)} con icona={sum(bool(app.app_icon(a)) for a in apps[:40])} su {len(apps[:40])}: {[a['name'] for a in apps[:12]]}")
        calc = next((a for a in apps if "calc" in a["id"].lower() or "notepad" in a["id"].lower() or "paint" in a["name"].lower()), None)
        log.append(f"avvio di {calc and calc['name']}={calc and app.launch(calc)}")
        for a in (app.sources["mixer"].data or [])[:1]:  # prova vera del volume
            app.sources["mixer"].send("vol", a["id"], .37)
        app.sources["media"].send("toggle")
        core.play_melody()
        app.main.hide()
        if WIN:  # prova di Mostra desktop
            import ctypes
            u = ctypes.windll.user32
            for key, up in ((0x5B, 0), (0x44, 0), (0x44, 2), (0x5B, 2)):
                u.keybd_event(key, 0, up, 0)
        QTimer.singleShot(22000, step3)

    def resize_all():
        wrong = []
        for i, w in list(app.live.items()):
            kind = w.kind
            for z in kind.sizes or (80, 135, 100):
                app.edit(i)
                d = app.dialog
                d.put("size" if kind.sizes else "scale", z)
                d.ok.click()
                qt.processEvents()
                a, b = kind.size(w.o)
                k, dpr = w.o["scale"] / 100, w.devicePixelRatioF()
                want, real = (round(round(a * k) * dpr), round(round(b * k) * dpr)), (round(w.width() * dpr), round(w.height() * dpr))
                if WIN:
                    import ctypes
                    from ctypes import wintypes
                    q = wintypes.RECT()
                    ctypes.windll.user32.GetWindowRect(wintypes.HWND(int(w.winId())), ctypes.byref(q))
                    real = (q.right - q.left, q.bottom - q.top)
                if w.o["size" if kind.sizes else "scale"] != z or abs(want[0] - real[0]) > 1 or abs(want[1] - real[1]) > 1:
                    wrong.append((kind.id, z, want, real))
        return wrong

    def step3():
        QApplication.primaryScreen().grabWindow(0).save(f"{out}/3-desktop.png")
        log.append(f"mostra desktop: alzati={sum(w.raised for w in app.live.values())} su {len(app.live)}")
        log.append(f"dopo i comandi: volume={[(a['name'], round(a['vol'], 2)) for a in app.sources['mixer'].data or []]} "
                   f"in riproduzione={(app.sources['media'].data or {}).get('playing')}")
        nonlocal wrong
        wrong = resize_all()
        log.append(f"cambio dimensione: errori={wrong}")
        log.append(f"errori dei widget={getattr(app, 'store_error', '')!r}")
        log.append(f"voce: usata={app.voice.used!r} errore={app.voice.error!r}")
        log.append(f"dopo il clic sulla notifica: rimandati={[a['at'] > time.time() + 300 for c in cfg.data['widgets'] if c['kind'] == 'promemoria' for a in c['opts']['todo']]} errore={app.toasts.error!r}")
        log.append(f"ignorato dalla notifica: sparito={not any(a['text'] == 'Da ignorare' for c in cfg.data['widgets'] if c['kind'] == 'promemoria' for a in c['opts']['todo'])} risposte={list(app.toasts.said)}")
        log.append(f"microfono: pronto={app.ear.ready!r} sentito={app.ear.heard!r} minuti={spoken} errore={app.ear.error!r}")
        if WIN:  # si fanno sparire i widget in tre modi, come quando si stacca il monitor
            import ctypes
            from ctypes import wintypes
            u = ctypes.windll.user32
            for n, w in enumerate(app.live.values()):
                h = wintypes.HWND(int(w.winId()))
                if n % 3 == 2:
                    u.SetWindowPos(h, None, -30000, -30000, 0, 0, 0x0001 | 0x0004 | 0x0010)
                else:
                    u.ShowWindow(h, (0, 6)[n % 3])
        gone = sum(not core.on_screen(int(w.winId())) for w in app.live.values())
        log.append(f"fatti sparire: {gone} su {len(app.live)}")
        QTimer.singleShot(9000, lambda: step3b(gone))

    def missing():
        return [w.kind.id for w in app.live.values() if not core.on_screen(int(w.winId())) or (w.pos() - w.spot()).manhattanLength() > 3]

    def step3b(gone):
        nonlocal lost
        lost = missing()
        log.append(f"tornati da soli: mancano={lost}")
        QApplication.primaryScreen().grabWindow(0).save(f"{out}/4-tornati.png")
        old = {i: w for i, w in app.live.items()}
        app.open()
        if missing() or any(app.live[i] is w for i, w in old.items()) or (WIN and gone != len(app.live)):
            lost = lost + ["riapertura"]
        log.append(f"dopo la riapertura: problemi={lost}")
        app.updater.changed.connect(step4)
        app.updater.check()
        QTimer.singleShot(15000, step4)

    def step4():
        if app.updater.state == "checking" or log[-1].startswith(("FINITO", "NON FUNZIONA")):
            return
        log.append(f"aggiornamenti={app.updater.state} {app.updater.version}")
        clips = [a.get("text") for a in app.sources["clips"].data]
        bad = []
        if WIN:
            bad = [n for n, ok in (("app", len(app.all_apps()) > 5), ("icone", sum(v is not None for v in app.app_icons.values()) > 5),
                                   ("appunti", "Primo testo copiato" in clips and "password-segreta" not in clips),
                                   ("dispositivi", not app.sources["devices"].error), ("meteo", app.weather.get(CITY)[0]), ("dimensioni", wrong == []), ("ritorno dei widget", lost == [])) if not ok]
        if getattr(app, "store_error", ""):
            bad.append(app.store_error)
        if extra and (not app.store.have or len(app.store.have) != len(app.store.downloaded())):
            bad.append("store")
        for i in app.store.have:  # i widget che hanno una prova loro
            try:
                getattr(sys.modules.get("ww_" + i) or app.store.load(i), "check", lambda: None)()
            except Exception as e:
                bad.append(f"{i}: {e!r}")
        if WIN and store.unseal(store.seal("prova àè")) != "prova àè":
            bad.append("password")
        log.append(f"NON FUNZIONA: {bad}" if bad else "FINITO")
        with open(f"{out}/esito.txt", "w", encoding="utf-8") as f:
            f.write("\n".join(log) + "\n")
        QApplication.clipboard().clear()  # la password finta della prova non deve sopravvivere al programma
        app.quit()
    QTimer.singleShot(2500, step1)
    return qt.exec()


def main():
    if WIN:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(core.APP_ID)
    if "--swaptest" in sys.argv:  # prova dell'aggiornamento: il programma aperto si sostituisce e si riavvia
        new, out = sys.argv[sys.argv.index("--swaptest") + 1:][:2]
        core.swap_exe(new, sys.executable)
        core.start_exe(sys.executable, "--selftest", out)
        return 0
    qt = QApplication(sys.argv)
    qt.setApplicationName(APP)
    qt.setQuitOnLastWindowClosed(False)
    qt.setStyle("Fusion")
    qt.setFont(font(14))
    if "--selftest" in sys.argv:
        return selftest(qt, sys.argv[sys.argv.index("--selftest") + 1])
    if WIN and getattr(sys, "frozen", False) and "--uninstall" not in sys.argv and not core.is_installed() and installer():
        return 0
    if "--moved" in sys.argv[:-1]:
        core.drop_origin(sys.argv[sys.argv.index("--moved") + 1])
    name = "WindowWidget-" + (os.environ.get("USERNAME") or "utente")
    for _ in range(40 if {"--updated", "--moved"} & set(sys.argv) else 1):  # dopo un aggiornamento si aspetta che il vecchio si chiuda
        s = QLocalSocket()
        s.connectToServer(name)
        busy = s.waitForConnected(300)
        if not busy or not {"--updated", "--moved"} & set(sys.argv):
            break
        s.abort()
        time.sleep(.3)
    remove = "--uninstall" in sys.argv
    if busy:  # gia' aperto: se ne occupa quello
        if "--background" not in sys.argv:
            s.write(b"remove-yes" if remove and "--yes" in sys.argv else b"remove" if remove else b"open")
            s.waitForBytesWritten(500)
            s.waitForDisconnected(1000)
        return 0
    if remove:
        cfg = Config()
        i18n.set_lang(cfg.data.get("lang"))
        if "--yes" in sys.argv or UninstallDialog().exec() == QDialog.Accepted:
            core.remove_all(cfg)
        return 0
    QLocalServer.removeServer(name)
    server = QLocalServer()
    server.listen(name)
    app = App(qt, Config(), "--background" not in sys.argv)

    def incoming():
        c = server.nextPendingConnection()

        def read():
            what = bytes(c.readAll().data())
            c.disconnectFromServer()
            QTimer.singleShot(0, (lambda: app.uninstall(what == b"remove-yes")) if what.startswith(b"remove") else app.open)
        c.readyRead.connect(read)
        c.disconnected.connect(c.deleteLater)
    server.newConnection.connect(incoming)
    return qt.exec()


if __name__ == "__main__":
    sys.exit(main())
