# widgets.py — визуальные примитивы
import math
import random
import re

from PyQt6.QtWidgets import (
    QWidget, QFrame, QLabel, QVBoxLayout, QHBoxLayout,
)
from PyQt6.QtCore import Qt, QTimer, QRect, QRectF, QPointF
from PyQt6.QtGui import (
    QPainter, QPen, QBrush, QColor, QFont,
    QLinearGradient, QRadialGradient, QPainterPath,
)

from palette import (
    BG, ACCENT, PINK, TEAL, BORD2, BORDER,
    TEXT, TEXT2, TEXT3, GREEN, BORD2, LANG_COLOR,
)
from utils import fnt, hline


# ── Анимированный фон ─────────────────────────────────────────────────────────

class AmbientBg(QWidget):
    """Три медленных радиальных пятна, лерпящих к акцентному цвету карточки."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._c1 = QColor(ACCENT); self._t1 = QColor(ACCENT)
        self._c2 = QColor(PINK);   self._t2 = QColor(PINK)
        self._phase = 0.0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(28)

    def set_color(self, hex_color: str) -> None:
        self._t1 = QColor(hex_color)
        c2 = QColor(hex_color)
        c2.setHsv((c2.hsvHue() + 140) % 360, c2.hsvSaturation(), c2.value())
        self._t2 = c2

    @staticmethod
    def _lerp(a: QColor, b: QColor, t: float = 0.018) -> QColor:
        return QColor(
            int(a.red()   + (b.red()   - a.red())   * t),
            int(a.green() + (b.green() - a.green()) * t),
            int(a.blue()  + (b.blue()  - a.blue())  * t),
        )

    def _tick(self):
        self._c1    = self._lerp(self._c1, self._t1)
        self._c2    = self._lerp(self._c2, self._t2)
        self._phase += 0.006
        self.update()

    def paintEvent(self, _):
        p = QPainter(self); W, H = self.width(), self.height(); ph = self._phase
        p.fillRect(0, 0, W, H, QColor(BG))
        blobs = [
            (0.18, 0.25, self._c1, 0.70, 16, 0.0),
            (0.82, 0.68, self._c2, 0.55, 11, 1.8),
            (0.50, 0.88, QColor(TEAL), 0.40, 7,  3.5),
        ]
        for cx_f, cy_f, col, rf, alpha, off in blobs:
            cx = int(W * (cx_f + math.sin(ph * 0.55 + off) * 0.07))
            cy = int(H * (cy_f + math.cos(ph * 0.38 + off) * 0.06))
            rg = QRadialGradient(cx, cy, H * rf)
            c  = QColor(col); c.setAlpha(alpha)
            rg.setColorAt(0, c); rg.setColorAt(1, QColor(0, 0, 0, 0))
            p.fillRect(0, 0, W, H, rg)


# ── Волновой виджет ───────────────────────────────────────────────────────────

class WaveWidget(QWidget):
    def __init__(self, color: str = "#F09A12", parent=None):
        super().__init__(parent)
        self.setFixedHeight(36)
        self._color = QColor(color)
        self._bars  = [random.uniform(0.1, 1.0) for _ in range(36)]
        self._pos   = 0
        self._on    = False
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)

    def start(self): self._on = True;  self._timer.start(60)
    def stop(self):  self._on = False; self._timer.stop(); self.update()

    def _tick(self):
        self._pos = (self._pos + 1) % len(self._bars)
        i = random.randint(0, len(self._bars) - 1)
        self._bars[i] = max(0.1, min(1.0, self._bars[i] + random.uniform(-0.08, 0.08)))
        self.update()

    def paintEvent(self, _):
        p = QPainter(self); W, H = self.width(), self.height()
        n  = len(self._bars); bw = max(2, (W - n) // n); mid = H // 2
        for i, v in enumerate(self._bars):
            bh = max(2, int(v * mid * 0.92)); x = i * (bw + 1)
            c  = QColor(self._color)
            if self._on:
                d = abs(i - self._pos)
                c.setAlpha(255 if d == 0 else 190 if d <= 2 else 120 if i < self._pos else 38)
            else:
                c.setAlpha(45)
            p.fillRect(x, mid - bh, bw, bh * 2, c)
        if self._on:
            gc = QColor(self._color); gc.setAlpha(220)
            p.setBrush(gc); p.setPen(Qt.PenStyle.NoPen)
            p.drawEllipse(QPointF(self._pos * (bw + 1) + bw // 2, mid), 3.5, 3.5)


# ── Полоска палитры ───────────────────────────────────────────────────────────

class PaletteStrip(QWidget):
    def __init__(self, colors: list, parent=None):
        super().__init__(parent)
        self.colors = [QColor(c) for c in colors]
        self.setFixedHeight(62)

    def paintEvent(self, _):
        p = QPainter(self); W, H = self.width(), self.height()
        n = len(self.colors); sw = W / n
        cl = QPainterPath(); cl.addRoundedRect(QRectF(0, 0, W, H), 10, 10)
        p.setClipPath(cl)
        for i, c in enumerate(self.colors):
            p.fillRect(QRectF(i * sw, 0, sw, H), c)
            sh = QLinearGradient(0, 0, 0, H * 0.45)
            sh.setColorAt(0, QColor(255, 255, 255, 22))
            sh.setColorAt(1, QColor(0, 0, 0, 0))
            p.fillRect(QRectF(i * sw, 0, sw, H), sh)
        p.setClipping(False)
        p.setFont(fnt(7, mono=True))
        for i, c in enumerate(self.colors):
            lum = c.red() * 0.299 + c.green() * 0.587 + c.blue() * 0.114
            tc  = QColor(0, 0, 0, 130) if lum > 128 else QColor(255, 255, 255, 130)
            p.setPen(QPen(tc))
            p.drawText(
                QRect(int(i * sw) + 2, H - 14, int(sw) - 4, 11),
                Qt.AlignmentFlag.AlignCenter, c.name().upper(),
            )


# ── Кольцо совпадения ─────────────────────────────────────────────────────────

class MatchRing(QWidget):
    def __init__(self, pct: int, color: str, parent=None):
        super().__init__(parent)
        self.pct = pct; self._color = QColor(color); self._drawn = 0.0
        self.setFixedSize(54, 54)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(14)

    def _tick(self):
        if self._drawn < self.pct:
            self._drawn = min(self.pct, self._drawn + 2.8); self.update()
        else:
            self._timer.stop()

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H = self.width(), self.height(); m = 5
        r    = QRectF(m, m, W - 2*m, H - 2*m)
        # дорожка
        p.setPen(QPen(QColor(BORD2), 2.5)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawEllipse(r)
        # дуга
        c = QColor(self._color); c.setAlpha(230)
        pen = QPen(c, 2.5); pen.setCapStyle(Qt.PenCapStyle.RoundCap); p.setPen(pen)
        p.drawArc(r, 90 * 16, -int(self._drawn / 100 * 360 * 16))
        # текст %
        pct_c = GREEN if self.pct >= 85 else (ACCENT if self.pct >= 70 else TEXT2)
        p.setPen(QPen(QColor(pct_c))); p.setFont(fnt(10, bold=True))
        p.drawText(QRect(0, 0, W, H), Qt.AlignmentFlag.AlignCenter, f"{int(self._drawn)}%")


# ── Спиннер ───────────────────────────────────────────────────────────────────

class Spinner(QWidget):
    """Двойная дуга — внешнее кольцо-призрак + внутренняя вращающаяся дуга."""
    def __init__(self, color: str = "#8B7CF6", parent=None):
        super().__init__(parent)
        self.setFixedSize(28, 28)
        self._color = QColor(color); self._angle = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)

    def start(self): self._timer.start(22); self.show()
    def stop(self):  self._timer.stop();   self.hide()

    def _tick(self): self._angle = (self._angle + 10) % 360; self.update()

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H = self.width(), self.height(); m = 4
        rect = QRectF(m, m, W - 2*m, H - 2*m)
        # призрак
        ghost = QColor(self._color); ghost.setAlpha(28)
        p.setPen(QPen(ghost, 2.5)); p.drawEllipse(rect)
        # основная дуга
        c2 = QColor(self._color); c2.setAlpha(220)
        pen = QPen(c2, 2.5); pen.setCapStyle(Qt.PenCapStyle.RoundCap); p.setPen(pen)
        p.drawArc(rect, self._angle * 16, -110 * 16)
        # вторичная короткая дуга
        c3 = QColor(self._color); c3.setAlpha(90)
        pen2 = QPen(c3, 1.5); pen2.setCapStyle(Qt.PenCapStyle.RoundCap); p.setPen(pen2)
        p.drawArc(rect, (self._angle + 160) * 16, -50 * 16)


# ── Рендерер README ───────────────────────────────────────────────────────────

class ReadmeRenderer(QWidget):
    """Рендерит GitHub README markdown в стилизованные Qt-виджеты."""
    def __init__(self, accent_color: str = "#8B7CF6", parent=None):
        super().__init__(parent)
        self._color = accent_color
        self.setStyleSheet("background:transparent;")
        self._lay = QVBoxLayout(self)
        self._lay.setContentsMargins(0, 0, 0, 0)
        self._lay.setSpacing(4)
        self._lay.addWidget(QLabel("Загружаю README…"))

    def render(self, raw: str) -> None:
        # очищаем старые виджеты
        while self._lay.count():
            item = self._lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for btype, content in self._parse(raw):
            w = self._make_widget(btype, content)
            if w:
                self._lay.addWidget(w)

    # ── парсинг ──────────────────────────────────────────────────────────────

    def _parse(self, text: str) -> list:
        blocks = []; in_code = False; code_buf = []; code_lang = ""
        for line in text.splitlines():
            if line.strip().startswith("```"):
                if in_code:
                    blocks.append(("code", (code_lang, "\n".join(code_buf))))
                    code_buf = []; in_code = False; code_lang = ""
                else:
                    in_code = True; code_lang = line.strip()[3:].strip()
                continue
            if in_code:
                code_buf.append(line); continue
            s = line.strip()
            if not s:
                blocks.append(("blank", "")); continue
            if re.match(r"^\[!\[|^!\[", s) or re.match(r"^<[^>]+>$", s):
                continue
            m = re.match(r"^(#{1,6})\s+(.*)", s)
            if m:
                blocks.append((f"h{min(len(m.group(1)), 3)}", m.group(2).strip())); continue
            if re.match(r"^[-*_]{3,}$", s):
                blocks.append(("hr", "")); continue
            if s.startswith(">"):
                blocks.append(("quote", s.lstrip("> ").strip())); continue
            m = re.match(r"^[-*+]\s+(.*)", s)
            if m:
                blocks.append(("bullet", m.group(1).strip())); continue
            m = re.match(r"^\d+\.\s+(.*)", s)
            if m:
                blocks.append(("numbered", m.group(1).strip())); continue
            blocks.append(("p", s))
        return blocks

    @staticmethod
    def _clean(text: str) -> str:
        """Убирает inline-markdown, возвращая чистый текст."""
        text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
        text = re.sub(r"\*(.+?)\*",     r"\1", text)
        text = re.sub(r"`(.+?)`",        r"\1", text)
        text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
        return text.strip()

    # ── фабрика виджетов ─────────────────────────────────────────────────────

    def _make_widget(self, btype: str, content) -> QWidget | None:
        c = self._color
        if btype == "blank":
            sp = QWidget(); sp.setFixedHeight(4)
            sp.setStyleSheet("background:transparent;"); return sp
        if btype == "hr":
            return hline()
        if btype in ("h1", "h2", "h3"):
            sz  = {"h1": 14, "h2": 12, "h3": 11}[btype]
            col = TEXT if btype != "h3" else TEXT2
            lw  = QLabel(self._clean(content)); lw.setFont(fnt(sz, bold=True)); lw.setWordWrap(True)
            lw.setStyleSheet(f"color:{col}; background:transparent;"); return lw
        if btype == "p":
            lw = QLabel(self._clean(content)); lw.setFont(fnt(11)); lw.setWordWrap(True)
            lw.setStyleSheet(f"color:{TEXT2}; background:transparent;"); return lw
        if btype in ("bullet", "numbered"):
            marker = "•" if btype == "bullet" else "→"
            w   = QWidget(); w.setStyleSheet("background:transparent;")
            row = QHBoxLayout(w); row.setContentsMargins(4, 0, 0, 0); row.setSpacing(8)
            dot = QLabel(marker); dot.setFont(fnt(10 if btype == "numbered" else 11))
            dot.setFixedWidth(14); dot.setStyleSheet(f"color:{c}; background:transparent;")
            txt = QLabel(self._clean(content)); txt.setFont(fnt(11)); txt.setWordWrap(True)
            txt.setStyleSheet(f"color:{TEXT2}; background:transparent;")
            row.addWidget(dot, 0, Qt.AlignmentFlag.AlignTop); row.addWidget(txt, 1)
            return w
        if btype == "quote":
            w = QFrame()
            w.setStyleSheet(
                f"QFrame{{background:{c}0C; border-left:2px solid {c}66; border-radius:0 4px 4px 0;}}"
            )
            wl = QHBoxLayout(w); wl.setContentsMargins(10, 6, 8, 6)
            lw = QLabel(self._clean(content)); lw.setFont(fnt(11)); lw.setWordWrap(True)
            lw.setStyleSheet(f"color:{TEXT2}; background:transparent; font-style:italic;")
            wl.addWidget(lw); return w
        if btype == "code":
            lang_name, code_text = content
            w = QFrame()
            w.setStyleSheet(
                f"QFrame{{background:#060A14; border:0.5px solid {c}28; border-radius:8px;}}"
            )
            wl = QVBoxLayout(w); wl.setContentsMargins(0, 0, 0, 0); wl.setSpacing(0)
            # заголовок с точками macOS
            hdr = QWidget(); hdr.setFixedHeight(26)
            hdr.setStyleSheet(f"background:{c}10; border-radius:8px 8px 0 0;")
            hl  = QHBoxLayout(hdr); hl.setContentsMargins(10, 0, 10, 0)
            for dot_c in ["#FF5F57", "#FEBC2E", "#28C840"]:
                dot = QWidget(); dot.setFixedSize(9, 9)
                dot.setStyleSheet(f"background:{dot_c}; border-radius:4px;"); hl.addWidget(dot)
            hl.addStretch()
            if lang_name:
                ll = QLabel(lang_name); ll.setFont(fnt(8, mono=True))
                ll.setStyleSheet(f"color:{TEXT3}; background:transparent;"); hl.addWidget(ll)
            wl.addWidget(hdr)
            shown = "\n".join(code_text.splitlines()[:12])
            if len(code_text.splitlines()) > 12: shown += "\n…"
            cl = QLabel(shown); cl.setFont(fnt(9, mono=True))
            cl.setStyleSheet("color:#C8D3DA; background:transparent; padding:10px 12px;")
            wl.addWidget(cl); return w
        return None


# ── Блок язык-бар + превью README ────────────────────────────────────────────

class CardReadmeBlock(QWidget):
    """Горизонтальный бар языков + 2 строки превью README."""
    def __init__(self, primary_lang: str = "", primary_color: str = "#8B7CF6", parent=None):
        super().__init__(parent)
        self.setFixedHeight(64)
        self._segments     = [(primary_color, 1.0, primary_lang or "Code")]
        self._readme_lines: list = []
        self._loading      = True

    def set_languages(self, lang_data: dict) -> None:
        total = sum(lang_data.values()) or 1
        self._segments = [
            (LANG_COLOR.get(lang, ACCENT), b / total, lang)
            for lang, b in sorted(lang_data.items(), key=lambda x: -x[1])
        ]
        self._loading = False; self.update()

    def set_readme(self, lines: list) -> None:
        self._readme_lines = lines; self.update()

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H = self.width(), self.height()

        # языковой бар
        bar_h = 7; bp = QPainterPath()
        bp.addRoundedRect(QRectF(0, 0, W, bar_h), 3.5, 3.5)
        p.setClipPath(bp); x = 0.0
        for color, frac, _ in self._segments:
            w = W * frac
            p.fillRect(QRectF(x, 0, max(w - 1, 1), bar_h), QColor(color))
            x += w
        p.setClipping(False)

        # легенда
        p.setFont(fnt(8)); ly = bar_h + 10; lx = 0.0
        for color, frac, lang in self._segments[:4]:
            c = QColor(color); c.setAlpha(230)
            p.setBrush(c); p.setPen(Qt.PenStyle.NoPen)
            p.drawEllipse(QRectF(lx, ly, 6, 6))
            p.setPen(QPen(QColor(TEXT2)))
            text = f"{lang} {frac * 100:.0f}%"
            p.drawText(QRectF(lx + 9, ly - 1, 120, 10), text)
            lx += len(text) * 5.5 + 18
            if lx > W - 50: break

        if self._loading:
            p.setFont(fnt(9)); p.setPen(QPen(QColor(TEXT3)))
            p.drawText(QRectF(0, bar_h + 24, W, 12), "Загружаю README…"); return

        # превью README
        ry = bar_h + 28
        for i, line in enumerate(self._readme_lines[:2]):
            if ry + i * 14 > H: break
            c = QColor(TEXT if i == 0 else TEXT2)
            c.setAlpha(200 if i == 0 else 155)
            p.setPen(QPen(c)); p.setFont(fnt(9 if i == 0 else 8))
            disp = line if len(line) <= 52 else line[:50] + "…"
            p.drawText(QRectF(0, ry + i * 14, W, 13), disp)
