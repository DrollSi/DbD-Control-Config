"""Visual theme and original artwork for the Qt interface."""

import math
import random

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import (
    QColor, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap,
    QRadialGradient,
)
from PySide6.QtWidgets import QWidget


STYLE = """
QWidget { color: #ece9e7; font-family: 'Segoe UI'; font-size: 13px; }
QMainWindow, QDialog, QWidget#shell { background: #131519; }
QWidget#sidebar { background: #101216; border-right: 1px solid #2a2c32; }
QWidget#footer { background: #191b20; border-top: 1px solid #303239; }
QLabel#brand { font-family: 'Bahnschrift'; font-size: 19px; font-weight: bold; }
QLabel#brandCaption { color: #c9aaaf; font-size: 11px; }
QLabel#aboutAvatar {
    background: #38232b; border: 1px solid #9b5263; border-radius: 38px;
    color: #ffe4e8; font-family: 'Bahnschrift'; font-size: 24px; font-weight: bold;
}
QLabel#eyebrow { color: #e3a0a8; font-size: 11px; font-weight: bold; }
QLabel#pageTitle { font-family: 'Bahnschrift'; font-size: 34px; font-weight: bold; }
QLabel#settingsTitle { font-size: 15px; font-weight: bold; }
QLabel#groupHeader {
    color: #e3a0a8; background: #202127; border-left: 3px solid #9b5263;
    padding: 5px 10px; font-size: 11px; font-weight: bold; letter-spacing: 1px;
}
QLabel#muted, QLabel#count { color: #babcc5; }
QLabel#count { font-size: 12px; }
QLabel#emptyTitle { font-size: 18px; font-weight: bold; }
QLabel#status { color: #ced0d7; font-size: 12px; }
QLabel#status[state="blocked"] { color: #edbd8d; }
QLabel#status[state="ready"] { color: #f1b0b8; }
QLabel#status[state="applied"] { color: #a4d9c3; }
QLabel#forceValue { color: #e1c5c9; font-family: Consolas; }
QLabel#lockedKey { background: #22242b; border: 1px solid #383a43; color: #d8d8e0; padding: 5px 8px; }
QLabel#dash { color: #8e919e; }
QPushButton, QLineEdit, QComboBox, QPlainTextEdit {
    background: #22242b; border: 1px solid #3b3d47; border-radius: 3px;
    padding: 6px 10px; selection-background-color: #7f3546; selection-color: white;
}
QPushButton { min-height: 21px; font-weight: 600; }
QPushButton:hover, QComboBox:hover { background: #2d2e37; border-color: #777581; }
QPushButton:pressed { background: #35323a; }
QPushButton:focus, QLineEdit:focus, QComboBox:focus, QPlainTextEdit:focus { border-color: #f2a7b2; }
QPushButton:disabled { color: #9c9ca6; background: #222329; border-color: #363740; }
QPushButton[role="primary"] { background: #852e41; border-color: #bf5e70; color: #fff5f6; padding: 7px 15px; }
QPushButton[role="primary"]:hover { background: #a04054; }
QPushButton[role="primary"]:focus { border-color: #ffe1e5; }
QPushButton[role="primary"]:disabled { background: #302329; color: #b3a2a8; border-color: #4d343d; }
QPushButton[role="secondary"] { background: #34232b; border-color: #75505c; color: #ffdce1; }
QPushButton[role="secondary"]:hover { background: #4b2c39; }
QPushButton[role="secondary"]:focus { border-color: #ffe1e5; }
QPushButton[role="nav"] {
    text-align: left; padding: 8px 10px; border: 1px solid transparent;
    border-left: 2px solid transparent; background: transparent; color: #c3c4cd;
}
QPushButton[role="nav"]:hover { background: #25252c; color: #f6eeee; }
QPushButton[role="nav"]:checked { background: #38232b; border-left-color: #df7b8b; color: #fff1f2; }
QPushButton[role="nav"]:focus { border-color: #f2a7b2; }
QPushButton[role="key"] { color: #f3dce0; font-weight: 600; }
QPushButton[role="key"][empty="true"] { color: #b8bbc8; }
QPushButton[role="key"][capturing="true"] { background: #502c38; border-color: #ed9aaa; color: #fff1f2; }
QPushButton[role="remove"] { background: transparent; border-color: transparent; padding: 2px; }
QPushButton[role="remove"]:hover { background: #492733; border-color: #8f4d60; }
QPushButton[role="remove"]:focus { border-color: #f2a7b2; }
QLineEdit#filePath { color: #dddae0; background: #14161a; }
QComboBox { padding-right: 22px; }
QComboBox::drop-down { width: 20px; border: none; }
QComboBox QAbstractItemView { background: #24262e; color: #f4eff0; selection-background-color: #733447; }
QTableWidget { background: #191b20; border: none; outline: none; }
QHeaderView { background: #202229; }
QHeaderView::section {
    background: #202229; border: none; border-bottom: 1px solid #343641;
    color: #cdcbd3; padding: 9px 8px; font-size: 12px; font-weight: bold;
}
QWidget#tableCard, QFrame#settingsCard { background: #191b20; border: 1px solid #30323b; border-radius: 4px; }
QWidget#tableCell { background: #191b20; border-bottom: 1px solid #282a31; }
QWidget#tableCell[alternate="true"] { background: #1c1e24; }
QScrollArea { background: transparent; border: none; }
QScrollBar:vertical { width: 10px; background: #191a20; margin: 0; }
QScrollBar:horizontal { height: 10px; background: #191a20; margin: 0; }
QScrollBar::handle { background: #565863; border: 2px solid #191a20; border-radius: 4px; min-height: 24px; min-width: 24px; }
QScrollBar::handle:hover { background: #84818d; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: none; }
QSlider { background: transparent; }
QSlider::groove:horizontal, QSlider::groove { border: none; background: #41434d; height: 4px; border-radius: 2px; }
QSlider::sub-page:horizontal, QSlider::sub-page { border: none; background: #c17282; border-radius: 2px; }
QSlider::add-page:horizontal, QSlider::add-page { border: none; background: #41434d; border-radius: 2px; }
QSlider::handle:horizontal, QSlider::handle { border: none; background: #efcbd2; width: 12px; margin: -4px 0; border-radius: 6px; }
QSlider::handle:horizontal:hover, QSlider::handle:horizontal:focus { background: #ffffff; }
QSlider::groove:horizontal:disabled, QSlider::sub-page:horizontal:disabled, QSlider::add-page:horizontal:disabled { background: #34363e; }
QSlider::handle:horizontal:disabled { background: #6f7280; }
"""


def update_style(widget, name, value):
    widget.setProperty(name, value)
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()


def icon(name):
    pixmap = QPixmap(40, 40)
    pixmap.fill(Qt.transparent)
    pixmap.setDevicePixelRatio(2)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QPen(QColor('#dcb4be'), 1.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))

    def stroke(*points):
        path = QPainterPath(QPointF(*points[0]))
        for point in points[1:]:
            path.lineTo(QPointF(*point))
        painter.drawPath(path)

    if name == 'killer':
        # Чёткий кинжал: острие, обоюдоострый клинок, гарда и рукоять.
        stroke((4, 17), (6, 13), (13, 5), (17, 3), (15, 7), (8, 15), (4, 17))
        stroke((6, 13), (8, 15))
        stroke((5, 12), (9, 16))
        stroke((6, 13), (8, 11))
    elif name == 'survivor':
        painter.drawEllipse(QPointF(12, 4.5), 1.7, 1.7)
        stroke((5, 10), (9, 8), (12, 8), (14, 11), (17, 11))
        stroke((12, 8), (10, 12), (14, 15), (14, 17))
        stroke((10, 12), (7, 16), (4, 16))
    elif name == 'spectator':
        path = QPainterPath(QPointF(2, 10))
        path.quadTo(10, 0, 18, 10)
        path.quadTo(10, 20, 2, 10)
        painter.drawPath(path)
        painter.drawEllipse(QPointF(10, 10), 2.5, 2.5)
    elif name == 'locked':
        painter.drawRoundedRect(QRectF(4, 8, 12, 9), 1, 1)
        painter.drawArc(QRectF(7, 3, 6, 8), 0, 180 * 16)
        stroke((10, 11), (10, 14))
    elif name == 'settings':
        for y, x in ((5, 7), (10, 13), (15, 9)):
            stroke((3, y), (x - 2, y))
            stroke((x + 2, y), (17, y))
            painter.drawEllipse(QPointF(x, y), 2, 2)
    elif name == 'remove':
        stroke((5, 6), (15, 6))
        stroke((8, 6), (8, 4), (12, 4), (12, 6))
        stroke((6, 6), (7, 16), (13, 16), (14, 6))
        stroke((10, 9), (10, 13))
    elif name == 'plus':
        stroke((4, 10), (16, 10))
        stroke((10, 4), (10, 16))
    painter.end()
    return QIcon(pixmap)


class FogArtwork(QWidget):
    """A layered forest silhouette painted locally, with no asset dependencies."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setMinimumHeight(105)
        self._art = QPixmap()

    def paintEvent(self, event):
        ratio = self.devicePixelRatioF()
        size = QSize(round(self.width() * ratio), round(self.height() * ratio))
        if self._art.size() != size or self._art.devicePixelRatio() != ratio:
            self._art = QPixmap(size)
            self._art.setDevicePixelRatio(ratio)
            self._art.fill(Qt.transparent)
            painter = QPainter(self._art)
            self._draw_forest(painter)
            painter.end()
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self._art)

    def _draw_forest(self, painter):
        width, height = self.width(), self.height()
        painter.setRenderHint(QPainter.Antialiasing)
        painter.translate(0, height)
        painter.scale(width / 220, min(height, 270) / 220)
        painter.translate(0, -220)
        bounds = QRectF(0, 0, 220, 220)
        glow = QRadialGradient(QPointF(112, 160), 108)
        glow.setColorAt(0, QColor('#523340'))
        glow.setColorAt(.54, QColor(58, 58, 70, 175))
        glow.setColorAt(1, QColor(16, 18, 22, 0))
        painter.fillRect(bounds, glow)
        rng = random.Random(74)
        for color, count, low, high in (
            ('#34323c', 30, 20, 110), ('#24242d', 20, 40, 135), ('#171a21', 13, 50, 170),
        ):
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(color))
            for index in range(count):
                x = index * 220 / (count - 1) + rng.uniform(-8, 8)
                base = rng.uniform(196, 235)
                tree_height = rng.uniform(low, high)
                lean = rng.uniform(-8, 8)
                tree = QPainterPath(QPointF(x - tree_height * .019, base))
                tree.lineTo(x + lean, base - tree_height)
                tree.lineTo(x + tree_height * .021, base)
                tree.closeSubpath()
                for branch in range(2, 8):
                    fraction = branch / 10
                    y = base - tree_height * fraction
                    root = x + lean * fraction
                    spread = tree_height * (.19 - fraction * .15)
                    for direction in (-1, 1):
                        tip = root + direction * spread * rng.uniform(.6, 1.5)
                        tree.moveTo(root, y + tree_height * .04)
                        tree.lineTo(tip, y + tree_height * .065)
                        tree.lineTo(root, y - tree_height * .025)
                        tree.closeSubpath()
                painter.drawPath(tree)
            for index in range(3):
                mist = QRadialGradient(QPointF(47 + index * 61, 157 + index * 9), 65)
                mist.setColorAt(0, QColor(144, 149, 168, 30))
                mist.setColorAt(1, QColor(144, 149, 168, 0))
                painter.fillRect(bounds, mist)
        veil = QLinearGradient(0, 175, 0, 220)
        veil.setColorAt(0, QColor(16, 18, 22, 0))
        veil.setColorAt(1, QColor('#101216'))
        painter.fillRect(bounds, veil)
        painter.setPen(Qt.NoPen)
        for _ in range(25):
            x = rng.uniform(25, 200)
            y = rng.uniform(72, 183)
            painter.setBrush(QColor(209, 118, 127, round(18 + 70 * math.sin(y / 220 * math.pi))))
            painter.drawEllipse(QPointF(x, y), rng.uniform(.45, 1.1), .65)
