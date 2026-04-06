# bars.py — панели управления и зона перетаскивания
import math

from PyQt6.QtWidgets import QWidget, QHBoxLayout, QPushButton
from PyQt6.QtCore import Qt, QTimer, QRect, QRectF, pyqtSignal
from PyQt6.QtGui import QPainter, QPen, QColor, QPainterPath

from palette import (
    GREEN, RED_C, ACCENT, ORANGE, TEXT, TEXT2, TEXT3,
    BORD2, SRC_META, TYPE_ICON,
)
from utils import fnt, glow_shadow


# ── Кнопочная панель действий ─────────────────────────────────────────────────

class ActionBar(QWidget):
    skip_sig    = pyqtSignal()
    collab_sig  = pyqtSignal()
    inspire_sig = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(86); self.setStyleSheet("background:transparent;")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 10, 0, 10); lay.setSpacing(22)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        skip    = self._make_btn("✕", RED_C,  "Пропустить", 52)
        collab  = self._make_btn("✦", GREEN,  "Коллаб!",    68)
        inspire = self._make_btn("💡", ACCENT, "Сохранить",  48)
        skip.clicked.connect(self.skip_sig)
        collab.clicked.connect(self.collab_sig)
        inspire.clicked.connect(self.inspire_sig)
        lay.addWidget(skip); lay.addWidget(collab); lay.addWidget(inspire)

    @staticmethod
    def _make_btn(icon: str, color: str, tip: str, size: int) -> QPushButton:
        b = QPushButton(icon); b.setFont(fnt(16)); b.setFixedSize(size, size); b.setToolTip(tip)
        b.setStyleSheet(
            f"QPushButton{{color:{color};background:{color}18;"
            f"border:1.5px solid {color}55;border-radius:{size // 2}px;}}"
            f"QPushButton:hover{{background:{color}30;border-color:{color}AA;}}"
            f"QPushButton:pressed{{background:{color}50;}}"
        )
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.setGraphicsEffect(glow_shadow(b, color, 18, 70, 4))
        return b


# ── Бар выбора источника ──────────────────────────────────────────────────────

class SourceBar(QWidget):
    source_changed = pyqtSignal(str)
    _ICONS = {
        "GitHub": "⌥", "Behance": "✦", "SoundCloud": "♪",
        "Pinterest": "◈", "Native": "★",
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background:transparent;")
        self._current = "GitHub"
        lay = QHBoxLayout(self); lay.setContentsMargins(0, 0, 0, 0); lay.setSpacing(4)
        self._btns: dict[str, QPushButton] = {}
        for src in SRC_META:
            icon = self._ICONS.get(src, "◉")
            b    = QPushButton(f"{icon}  {src}"); b.setFont(fnt(10)); b.setFixedHeight(28)
            b.setStyleSheet(self._sty(src, False))
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _, s=src: self._select(s))
            self._btns[src] = b; lay.addWidget(b)
        lay.addStretch()
        self._select("GitHub")

    def _sty(self, src: str, active: bool) -> str:
        c = SRC_META[src][0]
        if active:
            return (f"QPushButton{{color:{c};background:{c}22;border:0.5px solid {c}70;"
                    f"border-radius:6px;padding:0 10px;}}")
        return (f"QPushButton{{color:{TEXT3};background:transparent;border:0.5px solid #1A1A30;"
                f"border-radius:6px;padding:0 10px;}}"
                f"QPushButton:hover{{color:{TEXT2};border-color:#24243C;}}")

    def _select(self, src: str) -> None:
        self._current = src
        for s, b in self._btns.items():
            b.setStyleSheet(self._sty(s, s == src))
        self.source_changed.emit(src)


# ── Зона перетаскивания ───────────────────────────────────────────────────────

class DropZone(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._hover   = False
        self._phase   = 0.0
        self._current = None
        self._timer   = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(28)
        self.setFixedHeight(110); self.setStyleSheet("background:transparent;")

    def set_hover(self, on: bool) -> None:
        if self._hover != on: self._hover = on; self.update()

    def receive(self, post: dict) -> None:
        self._current = post; self.update()

    def _tick(self): self._phase += 0.040; self.update()

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H  = self.width(), self.height()
        pulse = abs(math.sin(self._phase))
        path  = QPainterPath(); path.addRoundedRect(QRectF(6, 6, W - 12, H - 12), 14, 14)

        if self._hover:
            bg = QColor(GREEN); bg.setAlpha(int(18 + pulse * 14)); p.fillPath(path, bg)
            pen = QPen(QColor(GREEN), 1.5); pen.setStyle(Qt.PenStyle.DashLine)
        else:
            bc = QColor(BORD2); bc.setAlpha(int(50 + pulse * 28))
            pen = QPen(bc, 1.0); pen.setStyle(Qt.PenStyle.DashLine)
        p.setPen(pen); p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(QRectF(8, 8, W - 16, H - 16), 12, 12)

        cx, cy = W // 2, H // 2
        if self._current:
            c = QColor(self._current["color"]); c.setAlpha(110)
            p.setPen(QPen(c)); p.setFont(fnt(22))
            p.drawText(QRect(cx - 22, cy - 32, 44, 32),
                       Qt.AlignmentFlag.AlignCenter,
                       TYPE_ICON.get(self._current["type"], "◉"))
            p.setFont(fnt(10)); p.setPen(QPen(QColor(TEXT2))); p.setOpacity(0.88)
            title = self._current["title"]
            title = title[:24] + "…" if len(title) > 26 else title
            p.drawText(QRect(8, cy + 4, W - 16, 20), Qt.AlignmentFlag.AlignCenter, f"«{title}»")
        else:
            ac = QColor(GREEN if self._hover else TEXT3)
            ac.setAlpha(int(210 + pulse * 40) if self._hover else 70)
            p.setPen(QPen(ac)); p.setFont(fnt(22))
            p.drawText(QRect(cx - 20, cy - 32, 40, 32), Qt.AlignmentFlag.AlignCenter, "→")
            p.setFont(fnt(10, bold=True))
            p.setPen(QPen(QColor(GREEN if self._hover else TEXT3)))
            p.setOpacity(0.65 if self._hover else 0.28)
            p.drawText(QRect(8, cy + 4, W - 16, 20),
                       Qt.AlignmentFlag.AlignCenter, "Перетащи для изучения")
