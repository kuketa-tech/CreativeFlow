# cards.py — карточки свайпа
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QGraphicsOpacityEffect,
)
from PyQt6.QtCore import (
    Qt, QTimer, QPoint, QRectF, QRect,
    QPropertyAnimation, QEasingCurve, QParallelAnimationGroup,
    pyqtSignal, QAbstractAnimation,
)
from PyQt6.QtGui import (
    QPainter, QPen, QColor, QLinearGradient, QRadialGradient,
    QPainterPath,
)

from palette import (
    CARD, CARD2, BORD2, TEXT, TEXT2, TEXT3,
    GREEN, RED_C, ACCENT, ORANGE,
    AV_GRAD, SRC_META, TYPE_ICON,
)
from utils import fnt, lbl, chip
from widgets import WaveWidget, PaletteStrip, MatchRing, CardReadmeBlock


class SwipeCard(QWidget):
    W, H  = 390, 520
    _PAD  = 12   # отступ для ручной тени

    drag_started  = pyqtSignal(object, QPoint)
    drag_moved    = pyqtSignal(object, QPoint)
    drag_released = pyqtSignal(object, QPoint)

    def __init__(self, post: dict, parent=None):
        super().__init__(parent)
        self.post      = post
        self._press    = None
        self._dragging = False
        self._dx = self._dy = self._vx = self._last_x = 0.0
        self._wave: WaveWidget | None    = None
        self._wave_on  = False
        self._play_btn: QPushButton | None = None
        self._lang_bar: CardReadmeBlock | None = None

        self.setFixedSize(self.W + 24, self.H + 24)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._build()

    # ── построение ───────────────────────────────────────────────────────────

    def _build(self):
        pad = self._PAD
        lay = QVBoxLayout(self)
        lay.setContentsMargins(26 + pad, 24 + pad, 26 + pad, 20 + pad)
        lay.setSpacing(0)

        # источник + WIP + кольцо совпадения
        top = QHBoxLayout(); top.setSpacing(8)
        sc, sn = SRC_META.get(self.post["source"], (TEXT2, self.post["source"]))
        sl = QLabel(f"  {sn}  "); sl.setFont(fnt(8, bold=True))
        sl.setStyleSheet(
            f"color:{sc};background:{sc}20;border:0.5px solid {sc}50;"
            f"border-radius:10px;padding:2px 0;"
        )
        top.addWidget(sl)
        if self.post.get("wip"):
            wl = QLabel("  WIP  "); wl.setFont(fnt(8, bold=True))
            wl.setStyleSheet(
                f"color:{ORANGE};background:{ORANGE}20;border:0.5px solid {ORANGE}50;"
                f"border-radius:10px;padding:2px 0;"
            )
            top.addWidget(wl)
        top.addStretch()
        top.addWidget(MatchRing(self.post.get("match", 70), self.post["color"]))
        lay.addLayout(top); lay.addSpacing(18)

        # аватар + автор
        g1, g2 = AV_GRAD[self.post["id"] % len(AV_GRAD)]
        av_row = QHBoxLayout(); av_row.setSpacing(12)
        av = QLabel(self.post["avatar"]); av.setFixedSize(46, 46)
        av.setAlignment(Qt.AlignmentFlag.AlignCenter); av.setFont(fnt(14, bold=True))
        av.setStyleSheet(
            f"color:white;border-radius:23px;"
            f"background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {g1},stop:1 {g2});"
        )
        av_row.addWidget(av)
        cl = QVBoxLayout(); cl.setSpacing(2)
        cl.addWidget(lbl(f"@{self.post['author']}", 13, bold=True))
        stars = f"★ {self.post['stars']:,}" if self.post.get("stars", 0) else ""
        cl.addWidget(lbl(
            f"{stars}  ·  {TYPE_ICON.get(self.post['type'], '◉')} {self.post['type']}".strip(" ·"),
            10, TEXT3,
        ))
        av_row.addLayout(cl); lay.addLayout(av_row); lay.addSpacing(18)

        # акцентная полоска
        bar = QWidget(); bar.setFixedHeight(1); c = self.post["color"]
        bar.setStyleSheet(
            f"background:qlineargradient(x1:0,y1:0,x2:1,y2:0,"
            f"stop:0 {c},stop:0.6 {c}55,stop:1 transparent);border:none;"
        )
        lay.addWidget(bar); lay.addSpacing(18)

        # заголовок + описание
        t = QLabel(self.post["title"]); t.setFont(fnt(20, bold=True)); t.setWordWrap(True)
        t.setStyleSheet(f"color:{TEXT};background:transparent;"); lay.addWidget(t); lay.addSpacing(8)
        d = QLabel(self.post["desc"]); d.setFont(fnt(12)); d.setWordWrap(True)
        d.setStyleSheet(f"color:{TEXT2};background:transparent;"); lay.addWidget(d); lay.addSpacing(18)

        # превью по типу
        tp = self.post["type"]
        if self.post["source"] == "GitHub":
            self._lang_bar = CardReadmeBlock(self.post.get("lang", "Code"), c, self)
            lay.addWidget(self._lang_bar)
        elif tp == "music":
            self._wave = WaveWidget(c, self)
            wr = QHBoxLayout(); wr.setSpacing(10)
            self._play_btn = QPushButton("▶"); self._play_btn.setFont(fnt(13))
            self._play_btn.setFixedSize(36, 36)
            self._play_btn.setStyleSheet(
                f"QPushButton{{color:{c};background:{c}22;border:1px solid {c}60;border-radius:18px;}}"
                f"QPushButton:hover{{background:{c}44;}}"
            )
            self._play_btn.clicked.connect(self._toggle_wave)
            meta = QLabel(f"♩ {self.post.get('bpm','?')} BPM  ·  {self.post.get('key','?')}  ·  {self.post.get('dur','?')}")
            meta.setFont(fnt(9)); meta.setStyleSheet(f"color:{TEXT3};background:transparent;")
            wr.addWidget(self._play_btn); wr.addWidget(self._wave)
            lay.addLayout(wr); lay.addSpacing(4); lay.addWidget(meta)
        elif "palette" in self.post:
            lay.addWidget(PaletteStrip(self.post["palette"], self))
        else:
            blob = QWidget(); blob.setFixedHeight(68)
            blob.setStyleSheet(f"background:{c}0A;border:0.5px solid {c}22;border-radius:12px;")
            bl = QHBoxLayout(blob)
            il = QLabel(TYPE_ICON.get(tp, "◉")); il.setFont(fnt(30))
            il.setAlignment(Qt.AlignmentFlag.AlignCenter)
            il.setStyleSheet(f"color:{c}55;background:transparent;"); bl.addWidget(il)
            lay.addWidget(blob)

        lay.addStretch()

        # теги
        tr = QHBoxLayout(); tr.setSpacing(5)
        for tag in self.post["tags"][:3]:
            tr.addWidget(chip(f"#{tag}", self.post["color"]))
        tr.addStretch(); lay.addLayout(tr); lay.addSpacing(10)

        hint = QLabel("← пропустить  ·  тяни вправо для коллаба →")
        hint.setFont(fnt(9)); hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setStyleSheet(f"color:{TEXT3};background:transparent;"); lay.addWidget(hint)

    # ── публичный API ─────────────────────────────────────────────────────────

    def update_lang_bar(self, lang_data: dict, readme_lines: list) -> None:
        if self._lang_bar:
            self._lang_bar.set_languages(lang_data)
            self._lang_bar.set_readme(readme_lines)

    # ── приватные ─────────────────────────────────────────────────────────────

    def _toggle_wave(self):
        if not self._wave: return
        self._wave_on = not self._wave_on
        if self._wave_on:
            self._wave.start(); self._play_btn.setText("⏸")
        else:
            self._wave.stop();  self._play_btn.setText("▶")

    # ── события мыши ──────────────────────────────────────────────────────────

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._press = e.pos(); self._last_x = 0.0; self._vx = 0.0
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        if self._press is None: return
        delta = e.pos() - self._press
        if not self._dragging and delta.manhattanLength() > 8:
            self._dragging = True
            self.drag_started.emit(self, e.globalPosition().toPoint())
        if self._dragging:
            nx = float(delta.x())
            self._vx     = (nx - self._last_x) * 0.35 + self._vx * 0.65
            self._last_x = nx
            self._dx     = nx
            self._dy     = float(delta.y())
            self.update()
            self.drag_moved.emit(self, e.globalPosition().toPoint())
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        if self._dragging:
            self._dragging = False
            self.drag_released.emit(self, e.globalPosition().toPoint())
        self._press = None
        super().mouseReleaseEvent(e)

    # ── отрисовка ─────────────────────────────────────────────────────────────

    def paintEvent(self, e):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H = self.W, self.H; pad = self._PAD
        TW, TH = W + pad * 2, H + pad * 2
        cx, cy = TW / 2.0, TH / 2.0

        p.translate(cx + self._dx * 0.46, cy + self._dy * 0.24)
        p.rotate(self._dx * 0.024)
        p.translate(-cx, -cy)

        card_rect = QRectF(pad, pad, W, H)

        # ручная тень (QGraphicsDropShadowEffect + WA_TranslucentBackground = крэш на Win)
        for i in range(14, 0, -1):
            sp = QPainterPath()
            sp.addRoundedRect(card_rect.adjusted(-i * 0.2, i * 0.6, i * 0.2, i * 0.6), 22, 22)
            p.fillPath(sp, QColor(0, 0, 0, max(0, 10 - i)))

        path = QPainterPath(); path.addRoundedRect(card_rect, 22, 22)

        # градиент фона
        g = QLinearGradient(pad, pad, pad, pad + H)
        g.setColorAt(0.0, QColor(CARD2))
        g.setColorAt(0.45, QColor(CARD))
        g.setColorAt(1.0, QColor("#080815"))
        p.fillPath(path, g)

        # блик сверху
        sh = QLinearGradient(pad, pad, pad, pad + 65)
        sh.setColorAt(0, QColor(255, 255, 255, 16)); sh.setColorAt(1, QColor(0, 0, 0, 0))
        p.fillPath(path, sh)

        # акцентное свечение угла
        rb = QRadialGradient(pad + W * 0.08, pad + H * 0.06, H * 0.68)
        cb = QColor(self.post["color"]); cb.setAlpha(24)
        rb.setColorAt(0, cb); rb.setColorAt(1, QColor(0, 0, 0, 0))
        p.fillPath(path, rb)

        # тинт свайпа
        if abs(self._dx) > 14:
            t  = min(1.0, (abs(self._dx) - 14) / 120.0)
            oc = QColor(GREEN if self._dx > 0 else RED_C); oc.setAlpha(int(t * 55))
            p.fillPath(path, oc)

        # рамка
        bc = QColor(self.post["color"]) if self._dragging else QColor(BORD2)
        bc.setAlpha(160 if self._dragging else 255)
        p.setPen(QPen(bc, 0.8)); p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(card_rect.adjusted(0.5, 0.5, -0.5, -0.5), 22, 22)

        # пилюли-подсказки
        if self._dx > 42:
            t = min(1.0, (self._dx - 42) / 80.0); p.setOpacity(t)
            pill = QPainterPath()
            pill.addRoundedRect(QRectF(pad + 16, pad + 16, 146, 42), 21, 21)
            gc = QColor(GREEN); gc.setAlpha(int(t * 210)); p.fillPath(pill, gc)
            p.setPen(QPen(QColor(255, 255, 255, int(t * 255)), 1))
            p.setFont(fnt(13, bold=True))
            p.drawText(QRect(pad + 16, pad + 16, 146, 42), Qt.AlignmentFlag.AlignCenter, "КОЛЛАБ →")
        elif self._dx < -42:
            t = min(1.0, (-self._dx - 42) / 80.0); p.setOpacity(t)
            pill = QPainterPath()
            pill.addRoundedRect(QRectF(pad + W - 162, pad + 16, 146, 42), 21, 21)
            rc = QColor(RED_C); rc.setAlpha(int(t * 210)); p.fillPath(pill, rc)
            p.setPen(QPen(QColor(255, 255, 255, int(t * 255)), 1))
            p.setFont(fnt(13, bold=True))
            p.drawText(QRect(pad + W - 162, pad + 16, 146, 42), Qt.AlignmentFlag.AlignCenter, "← ПРОПУСТИТЬ")

        super().paintEvent(e)


# ── Стек карточек ─────────────────────────────────────────────────────────────

class CardStack(QWidget):
    swipe_left   = pyqtSignal()
    swipe_right  = pyqtSignal(dict)
    drag_moved   = pyqtSignal(dict, QPoint)
    drag_done    = pyqtSignal(dict, QPoint)
    card_changed = pyqtSignal(dict)
    GAP = 9

    def __init__(self, posts: list, parent=None):
        super().__init__(parent)
        self.posts   = posts
        self.index   = 0
        self._cards: list[SwipeCard] = []
        self._flying = False
        self.setFixedSize(SwipeCard.W + 24 + 56, SwipeCard.H + 24 + self.GAP * 3 + 16)
        self.setStyleSheet("background:transparent;")
        self._rebuild()

    def set_posts(self, posts: list) -> None:
        self.posts = posts; self.index = 0; self._rebuild()

    def top_card(self) -> SwipeCard | None:
        return self._cards[0] if self._cards else None

    def skip(self):
        top = self.top_card()
        if top and not self._flying: self._fly(top, right=False)

    def do_collab(self):
        top = self.top_card()
        if top and not self._flying: self._fly(top, right=True)

    # ── внутренние ───────────────────────────────────────────────────────────

    def _rebuild(self):
        # FIXED: не перестраивать, если анимация полёта активна
        if self._flying:
            return
        for c in self._cards:
            if c._wave: c._wave.stop()
            # Отключаем все сигналы, чтобы предотвратить вызовы после удаления
            c.blockSignals(True)
            c.hide()
            c.setParent(None)
            c.deleteLater()
        self._cards = []
        count = min(3, len(self.posts) - self.index)
        if count <= 0: return
        W, H = self.width(), self.height()
        for depth in range(count - 1, -1, -1):
            post  = self.posts[self.index + depth]
            card  = SwipeCard(post, self)
            scale = 1.0 - depth * 0.032
            cw    = int(SwipeCard.W * scale); ch = int(SwipeCard.H * scale)
            x     = (W - cw) // 2; y = depth * self.GAP + (H - ch) // 2
            card.setGeometry(x, y, cw, ch)
            if depth == 0:
                card.drag_started.connect(lambda _c, _g: _c.raise_())
                card.drag_moved.connect(self._on_move)
                card.drag_released.connect(self._on_release)
            else:
                card.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            card.show(); self._cards.append(card)
        if self._cards:
            self.card_changed.emit(self.posts[self.index])

    def _on_move(self, card: SwipeCard, gpos: QPoint):
        local = self.mapFromGlobal(gpos)
        card.move(local.x() - card.width() // 2, local.y() - card.height() // 2)
        self.drag_moved.emit(card.post, gpos)

    def _on_release(self, card: SwipeCard, gpos: QPoint):
        if self._flying: return
        self.drag_done.emit(card.post, gpos)
        threshold = 95 + abs(card._vx) * 7
        if   card._dx >  threshold: self._fly(card, True)
        elif card._dx < -threshold: self._fly(card, False)
        else: self._snap(card)

    def _fly(self, card: SwipeCard, right: bool):
        if self._flying:
            return
        self._flying = True
        if card._wave:
            card._wave.stop()
        vx = max(580, abs(card._vx) * 55)
        tx = card.x() + (int(vx) if right else -int(vx))
        ty = card.y() - int(abs(card._vx) * 16 + 58)
        pa = QPropertyAnimation(card, b"pos", self)
        pa.setDuration(360); pa.setEndValue(QPoint(tx, ty))
        pa.setEasingCurve(QEasingCurve.Type.OutCubic)
        eff = QGraphicsOpacityEffect(card); card.setGraphicsEffect(eff)
        oa  = QPropertyAnimation(eff, b"opacity", self)
        oa.setDuration(360); oa.setStartValue(1.0); oa.setEndValue(0.0)
        oa.setEasingCurve(QEasingCurve.Type.OutQuad)
        grp = QParallelAnimationGroup(self)
        grp.addAnimation(pa); grp.addAnimation(oa)
        post_ref = card.post

        # FIXED: анимируем, после завершения удаляем карточку и перестраиваем стек
        def _done():
            # Удаляем карточку, чтобы она не висела в памяти
            card.deleteLater()
            self._flying = False
            self.index   = (self.index + 1) % max(1, len(self.posts))
            self._rebuild()
            if right:
                self.swipe_right.emit(post_ref)
            else:
                self.swipe_left.emit()

        grp.finished.connect(_done)
        grp.start(QAbstractAnimation.DeletionPolicy.DeleteWhenStopped)

    def _snap(self, card: SwipeCard):
        # FIXED: не возвращать карточку, если уже летит
        if self._flying:
            return
        card._dx = card._dy = card._vx = 0.0; card.update()
        W, H = self.width(), self.height(); cw, ch = card.width(), card.height()
        a = QPropertyAnimation(card, b"pos", self)
        a.setDuration(380); a.setEndValue(QPoint((W - cw) // 2, (H - ch) // 2))
        a.setEasingCurve(QEasingCurve.Type.OutBack)
        a.start(QAbstractAnimation.DeletionPolicy.DeleteWhenStopped)
        card.update()