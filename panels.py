# panels.py — правые панели: детали проекта и сохранённые
from PyQt6.QtWidgets import (
    QFrame, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QScrollArea, QTabWidget, QStackedWidget,
    QGraphicsOpacityEffect,
)
from PyQt6.QtCore import Qt, QTimer, QThread, QAbstractAnimation, QPropertyAnimation, QEasingCurve, pyqtSignal
from PyQt6.QtGui import QDesktopServices, QColor
from PyQt6.QtCore import QUrl

from palette import (
    BG, BG3, CARD, BORDER, BORD2, TEXT, TEXT2, TEXT3,
    ACCENT, GREEN, TEAL, ORANGE, RED_C, GOLD, AV_GRAD, SRC_META,
)
from utils import fnt, lbl, chip, hline, shadow
from widgets import CardReadmeBlock, ReadmeRenderer
from workers import GitHubEnrichWorker
from config import load_saved, save_to_store, remove_from_store


# ── Панель деталей ────────────────────────────────────────────────────────────

class DetailPanel(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(
            f"QFrame{{background:{BG3};border-radius:18px;border:0.5px solid {BORD2};}}"
        )
        self.setGraphicsEffect(shadow(self, 20, 70, 5))
        self._enrich_thread: QThread | None  = None
        self._enrich_worker = None
        self._ov_lang_bar:   CardReadmeBlock | None = None
        self._readme_widget: ReadmeRenderer  | None = None
        self._commits_tab:   QWidget         | None = None
        self._people_tab:    QWidget         | None = None

        root = QVBoxLayout(self); root.setContentsMargins(0, 0, 0, 0)
        self._sw = QStackedWidget(self)
        self._sw.setStyleSheet("background:transparent;border:none;")
        root.addWidget(self._sw)

        # пустое состояние
        emp = QWidget(); emp.setStyleSheet("background:transparent;")
        el  = QVBoxLayout(emp); el.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ic  = QLabel("✦"); ic.setFont(fnt(32)); ic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ic.setStyleSheet(f"color:{TEXT3};background:transparent;"); el.addWidget(ic)
        el.addSpacing(8); el.addWidget(lbl("Перетащи карточку сюда", 12, TEXT3))
        el.addSpacing(3); el.addWidget(lbl("или смахни вправо", 10, TEXT3))
        self._sw.addWidget(emp)

    # ── публичный API ─────────────────────────────────────────────────────────

    def load(self, post: dict) -> None:
        if self._enrich_thread and self._enrich_thread.isRunning():
            self._enrich_thread.quit(); self._enrich_thread.wait(400)

        while self._sw.count() > 1:
            w = self._sw.widget(1); self._sw.removeWidget(w); w.deleteLater()

        page = self._build_page(post)
        self._sw.addWidget(page); self._sw.setCurrentIndex(1)

        # анимация появления
        eff = QGraphicsOpacityEffect(self); self.setGraphicsEffect(eff)
        a   = QPropertyAnimation(eff, b"opacity", self)
        a.setDuration(270); a.setStartValue(0.0); a.setEndValue(1.0)
        a.setEasingCurve(QEasingCurve.Type.OutCubic)
        a.finished.connect(lambda: self.setGraphicsEffect(shadow(self, 20, 70, 5)))
        a.start(QAbstractAnimation.DeletionPolicy.DeleteWhenStopped)

        if post.get("source") == "GitHub" and post.get("_api_base"):
            self._start_enrich(post)

    # ── построение страницы ───────────────────────────────────────────────────

    def _build_page(self, post: dict) -> QWidget:
        page  = QWidget(); page.setStyleSheet("background:transparent;")
        outer = QVBoxLayout(page); outer.setContentsMargins(0, 0, 0, 0); outer.setSpacing(0)

        # заголовок
        hdr_w = QWidget(); hdr_w.setStyleSheet("background:transparent;")
        hl    = QVBoxLayout(hdr_w); hl.setContentsMargins(16, 14, 16, 10); hl.setSpacing(0)
        strip = QWidget(); strip.setFixedHeight(3)
        strip.setStyleSheet(
            f"background:qlineargradient(x1:0,y1:0,x2:1,y2:0,"
            f"stop:0 {post['color']},stop:0.6 {post['color']}66,stop:1 transparent);border:none;"
        )
        hl.addWidget(strip); hl.addSpacing(12)

        g1, g2 = AV_GRAD[post["id"] % len(AV_GRAD)]
        ahdr   = QHBoxLayout(); ahdr.setSpacing(10)
        av     = QLabel(post["avatar"]); av.setFixedSize(40, 40)
        av.setAlignment(Qt.AlignmentFlag.AlignCenter); av.setFont(fnt(12, bold=True))
        av.setStyleSheet(
            f"color:white;border-radius:20px;"
            f"background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {g1},stop:1 {g2});"
        )
        ahdr.addWidget(av)
        cl = QVBoxLayout(); cl.setSpacing(1)
        cl.addWidget(lbl(f"@{post['author']}", 12, bold=True))
        sc, _ = SRC_META.get(post["source"], (TEXT2, ""))
        cl.addWidget(lbl(post["source"], 9, sc))
        ahdr.addLayout(cl); ahdr.addStretch()
        pct  = post.get("match", 70); mc = GREEN if pct >= 85 else (ACCENT if pct >= 70 else TEXT2)
        mb   = QLabel(f"{pct}%"); mb.setFont(fnt(9, bold=True))
        mb.setStyleSheet(
            f"color:{mc};background:{mc}1A;border:0.5px solid {mc}50;"
            f"border-radius:7px;padding:2px 8px;"
        )
        ahdr.addWidget(mb); hl.addLayout(ahdr); hl.addSpacing(10)
        tl = lbl(post["title"], 15, bold=True); tl.setWordWrap(True); hl.addWidget(tl)
        hl.addSpacing(6)
        dl = lbl(post["desc"], 11, TEXT2); dl.setWordWrap(True); hl.addWidget(dl)
        hl.addSpacing(10)
        tr = QHBoxLayout(); tr.setSpacing(5)
        for tag in post["tags"]: tr.addWidget(chip(f"#{tag}", post["color"]))
        if post.get("wip"): tr.addWidget(chip("WIP", ORANGE))
        tr.addStretch(); hl.addLayout(tr)
        outer.addWidget(hdr_w); outer.addWidget(hline())

        # вкладки
        tabs = QTabWidget()
        tabs.setStyleSheet(f"""
            QTabWidget::pane{{background:transparent;border:none;}}
            QTabBar::tab{{color:{TEXT3};background:transparent;padding:6px 12px;
                border:none;border-bottom:2px solid transparent;font-size:10px;}}
            QTabBar::tab:selected{{color:{TEXT};border-bottom:2px solid {post['color']};}}
            QTabBar::tab:hover{{color:{TEXT2};}}
        """)
        tabs.addTab(self._tab_overview(post), "Обзор")
        self._commits_tab = self._tab_placeholder("Загружаю коммиты…")
        tabs.addTab(self._commits_tab, "Коммиты")
        self._people_tab = self._tab_placeholder("Загружаю контрибьюторов…")
        tabs.addTab(self._people_tab, "Люди")
        outer.addWidget(tabs, 1)
        return page

    @staticmethod
    def _tab_placeholder(msg: str) -> QWidget:
        w   = QWidget(); w.setStyleSheet("background:transparent;")
        lay = QVBoxLayout(w); lay.setContentsMargins(14, 12, 14, 14)
        lay.addWidget(lbl(msg, 10, TEXT3)); lay.addStretch()
        return w

    @staticmethod
    def _scrollable() -> tuple[QScrollArea, QVBoxLayout]:
        """Создаёт скролл-зону и возвращает (scroll, inner_layout)."""
        scroll = QScrollArea(); scroll.setWidgetResizable(True)
        scroll.setStyleSheet(
            "QScrollArea{border:none;background:transparent;}"
            "QScrollBar:vertical{background:transparent;width:4px;}"
            "QScrollBar::handle:vertical{background:#ffffff16;border-radius:2px;}"
            "QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0;}"
        )
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        inner = QWidget(); inner.setStyleSheet("background:transparent;")
        lay   = QVBoxLayout(inner); lay.setContentsMargins(14, 10, 14, 14); lay.setSpacing(6)
        scroll.setWidget(inner)
        return scroll, lay

    def _tab_overview(self, post: dict) -> QWidget:
        w      = QWidget(); w.setStyleSheet("background:transparent;")
        scroll = QScrollArea(); scroll.setWidgetResizable(True)
        scroll.setStyleSheet(
            "QScrollArea{border:none;background:transparent;}"
            "QScrollBar:vertical{background:transparent;width:4px;}"
            "QScrollBar::handle:vertical{background:#ffffff16;border-radius:2px;}"
            "QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0;}"
        )
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        wl = QVBoxLayout(w); wl.setContentsMargins(0, 0, 0, 0); wl.addWidget(scroll)
        inner = QWidget(); inner.setStyleSheet("background:transparent;")
        lay   = QVBoxLayout(inner); lay.setContentsMargins(14, 12, 14, 14); lay.setSpacing(8)
        scroll.setWidget(inner)

        # статистика
        sr = QHBoxLayout(); sr.setSpacing(0)
        stats = [
            (f"{post['stars']:,}",              "★",      post["color"]),
            (f"{post.get('forks', 0):,}",        "🍴",    TEAL),
            (str(post.get("open_issues", 0)),    "issues", ORANGE),
        ]
        for i, (val, name, c) in enumerate(stats):
            if i > 0:
                dv = QFrame(); dv.setFixedSize(1, 24)
                dv.setStyleSheet(f"background:{BORDER};"); sr.addWidget(dv)
            row = QHBoxLayout(); row.setSpacing(4)
            vl  = QLabel(val); vl.setFont(fnt(12, bold=True))
            vl.setStyleSheet(f"color:{c};background:transparent;")
            nl  = QLabel(name); nl.setFont(fnt(9))
            nl.setStyleSheet(f"color:{TEXT3};background:transparent;")
            row.addWidget(vl); row.addWidget(nl); sr.addLayout(row)
        sr.addStretch()
        lic = post.get("license", "")
        if lic and lic != "—":
            lb = QLabel(lic); lb.setFont(fnt(8, bold=True))
            lb.setStyleSheet(
                f"color:{GREEN};background:{GREEN}1A;border:0.5px solid {GREEN}50;"
                f"border-radius:4px;padding:2px 6px;"
            )
            sr.addWidget(lb)
        lay.addLayout(sr)

        self._ov_lang_bar = CardReadmeBlock(post.get("lang", ""), post["color"])
        self._ov_lang_bar.setFixedHeight(28); lay.addWidget(self._ov_lang_bar)
        lay.addWidget(hline())
        self._readme_widget = ReadmeRenderer(post["color"]); lay.addWidget(self._readme_widget)
        lay.addWidget(hline())

        # кнопки
        if post.get("url"):
            ob = QPushButton("↗  Открыть на GitHub"); ob.setFont(fnt(10)); ob.setFixedHeight(32)
            ob.setStyleSheet(
                f"QPushButton{{color:{TEAL};background:{TEAL}12;border:0.5px solid {TEAL}3E;"
                f"border-radius:8px;padding:0 12px;}}QPushButton:hover{{background:{TEAL}28;}}"
            )
            ob.setCursor(Qt.CursorShape.PointingHandCursor)
            url = post["url"]; ob.clicked.connect(lambda _, u=url: QDesktopServices.openUrl(QUrl(u)))
            lay.addWidget(ob)

        sb = QPushButton("💡  Сохранить идею"); sb.setFont(fnt(10)); sb.setFixedHeight(32)
        sb.setStyleSheet(
            f"QPushButton{{color:{ACCENT};background:{ACCENT}12;border:0.5px solid {ACCENT}3E;"
            f"border-radius:8px;padding:0 12px;}}QPushButton:hover{{background:{ACCENT}28;}}"
        )
        sb.setCursor(Qt.CursorShape.PointingHandCursor)

        def _do_save(_, p=post, b=sb):
            save_to_store(p); b.setText("✓  Сохранено")
            b.setStyleSheet(
                f"QPushButton{{color:{GREEN};background:{GREEN}12;border:0.5px solid {GREEN}3E;"
                f"border-radius:8px;padding:0 12px;}}"
            )
            QTimer.singleShot(1800, lambda: b.setText("💡  Сохранить идею"))

        sb.clicked.connect(_do_save); lay.addWidget(sb); lay.addStretch()
        return w

    def _fill_commits_tab(self, commits: list) -> None:
        w   = self._commits_tab
        if w is None: return
        # очищаем
        while w.layout().count():
            item = w.layout().takeAt(0)
            if item.widget(): item.widget().deleteLater()

        scroll, lay = self._scrollable()
        w.layout().addWidget(scroll)
        if not commits:
            lay.addWidget(lbl("Нет данных", 11, TEXT3)); lay.addStretch(); return

        for c in commits:
            row = QFrame()
            row.setStyleSheet(
                f"QFrame{{background:{CARD};border:0.5px solid {BORDER};"
                f"border-radius:9px;border-left:2px solid {ACCENT}44;}}"
            )
            rl = QVBoxLayout(row); rl.setContentsMargins(12, 8, 12, 8); rl.setSpacing(3)
            top_r = QHBoxLayout()
            sha_l = QLabel(c["sha"]); sha_l.setFont(fnt(9, mono=True))
            sha_l.setStyleSheet(f"color:{ACCENT};background:transparent;")
            top_r.addWidget(sha_l); top_r.addStretch()
            top_r.addWidget(lbl(c["date"], 9, TEXT3)); rl.addLayout(top_r)
            msg = lbl(c["message"], 11); msg.setWordWrap(True); rl.addWidget(msg)
            rl.addWidget(lbl(f"@{c['author']}", 9, TEXT3))
            lay.addWidget(row)
        lay.addStretch()

    def _fill_people_tab(self, contribs: list) -> None:
        w   = self._people_tab
        if w is None: return
        while w.layout().count():
            item = w.layout().takeAt(0)
            if item.widget(): item.widget().deleteLater()

        scroll, lay = self._scrollable()
        w.layout().addWidget(scroll)
        if not contribs:
            lay.addWidget(lbl("Нет данных", 11, TEXT3)); lay.addStretch(); return

        rank_colors = [GOLD, TEXT2, ORANGE]
        for i, c in enumerate(contribs):
            row = QFrame()
            row.setStyleSheet(f"QFrame{{background:{CARD};border:0.5px solid {BORDER};border-radius:9px;}}")
            rl   = QHBoxLayout(row); rl.setContentsMargins(10, 8, 10, 8); rl.setSpacing(12)
            rc   = rank_colors[i] if i < len(rank_colors) else TEXT3
            rank = QLabel(f"#{i + 1}"); rank.setFont(fnt(10, bold=True))
            rank.setStyleSheet(f"color:{rc};background:transparent;"); rl.addWidget(rank)
            av_c = AV_GRAD[i % len(AV_GRAD)]
            av   = QLabel(c["avatar"]); av.setFixedSize(32, 32)
            av.setAlignment(Qt.AlignmentFlag.AlignCenter); av.setFont(fnt(10, bold=True))
            av.setStyleSheet(
                f"color:white;border-radius:16px;"
                f"background:qlineargradient(x1:0,y1:0,x2:1,y2:1,"
                f"stop:0 {av_c[0]},stop:1 {av_c[1]});"
            )
            rl.addWidget(av)
            col = QVBoxLayout(); col.setSpacing(1)
            col.addWidget(lbl(f"@{c['login']}", 11, bold=True))
            col.addWidget(lbl(f"{c['contributions']:,} commits", 9, TEXT3))
            rl.addLayout(col); rl.addStretch()
            if c.get("url"):
                ob = QPushButton("↗"); ob.setFont(fnt(10)); ob.setFixedSize(26, 26)
                ob.setStyleSheet(
                    f"QPushButton{{color:{TEXT3};background:transparent;border:0.5px solid {BORDER};"
                    f"border-radius:5px;}}QPushButton:hover{{color:{TEXT};border-color:{BORD2};}}"
                )
                ob.setCursor(Qt.CursorShape.PointingHandCursor)
                url = c["url"]; ob.clicked.connect(lambda _, u=url: QDesktopServices.openUrl(QUrl(u)))
                rl.addWidget(ob)
            lay.addWidget(row)
        lay.addStretch()

    # ── enrich ────────────────────────────────────────────────────────────────

    def _start_enrich(self, post: dict) -> None:
        worker = GitHubEnrichWorker(post)
        thread = QThread()
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.languages_ready.connect(self._on_languages)
        worker.readme_ready.connect(self._on_readme_preview)
        worker.readme_raw_ready.connect(self._on_readme_raw)
        worker.commits_ready.connect(self._fill_commits_tab)
        worker.contributors_ready.connect(self._fill_people_tab)
        worker.done.connect(thread.quit)
        self._enrich_thread = thread
        self._enrich_worker = worker  # защита от GC
        thread.start()

    def _on_languages(self, lang_data: dict) -> None:
        if self._ov_lang_bar:
            self._ov_lang_bar.set_languages(lang_data)

    def _on_readme_preview(self, lines: list) -> None:
        if self._ov_lang_bar:
            self._ov_lang_bar.set_readme(lines)

    def _on_readme_raw(self, raw: str) -> None:
        if self._readme_widget:
            self._readme_widget.render(raw)


# ── Панель сохранённых ────────────────────────────────────────────────────────

class SavedPanel(QWidget):
    open_post = pyqtSignal(dict)
    closed    = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"background:{BG3}; border-radius:14px; border:0.5px solid {BORD2};")
        lay = QVBoxLayout(self); lay.setContentsMargins(0, 0, 0, 0); lay.setSpacing(0)

        hdr = QWidget(); hdr.setFixedHeight(44)
        hdr.setStyleSheet(f"background:transparent; border-bottom:0.5px solid {BORDER};")
        hl  = QHBoxLayout(hdr); hl.setContentsMargins(14, 0, 10, 0); hl.setSpacing(8)
        hl.addWidget(lbl("💡  Saved", 12, bold=True)); hl.addStretch()
        close_btn = QPushButton("✕"); close_btn.setFont(fnt(11)); close_btn.setFixedSize(26, 26)
        close_btn.setStyleSheet(
            f"QPushButton{{color:{TEXT3};background:transparent;border:none;}}"
            f"QPushButton:hover{{color:{TEXT};}}"
        )
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.clicked.connect(self.closed); hl.addWidget(close_btn)
        lay.addWidget(hdr)

        self._scroll = QScrollArea(); self._scroll.setWidgetResizable(True)
        self._scroll.setStyleSheet(
            "QScrollArea{border:none;background:transparent;}"
            "QScrollBar:vertical{background:transparent;width:4px;}"
            "QScrollBar::handle:vertical{background:#ffffff14;border-radius:2px;}"
            "QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0;}"
        )
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        lay.addWidget(self._scroll, 1)
        self.refresh()

    def refresh(self) -> None:
        inner = QWidget(); inner.setStyleSheet("background:transparent;")
        vl    = QVBoxLayout(inner); vl.setContentsMargins(10, 8, 10, 10); vl.setSpacing(6)
        items = load_saved()
        if not items:
            vl.setAlignment(Qt.AlignmentFlag.AlignCenter); vl.addStretch()
            ic = QLabel("💡"); ic.setFont(fnt(26)); ic.setAlignment(Qt.AlignmentFlag.AlignCenter)
            ic.setStyleSheet(f"background:transparent; color:{TEXT3};"); vl.addWidget(ic)
            vl.addWidget(lbl("Пусто — нажми 💡 на карточке", 10, TEXT3))
            vl.addStretch()
        else:
            for post in items:
                vl.addWidget(self._make_row(post))
            vl.addStretch()
        self._scroll.setWidget(inner)

    def _make_row(self, post: dict) -> QFrame:
        row = QFrame()
        row.setStyleSheet(
            f"QFrame{{background:{CARD};border:0.5px solid {BORDER};border-radius:9px;}}"
            f"QFrame:hover{{border-color:{BORD2};}}"
        )
        row.setCursor(Qt.CursorShape.PointingHandCursor)
        rl  = QHBoxLayout(row); rl.setContentsMargins(10, 8, 8, 8); rl.setSpacing(10)
        dot = QWidget(); dot.setFixedSize(8, 8)
        dot.setStyleSheet(f"background:{post.get('color', ACCENT)};border-radius:4px;")
        rl.addWidget(dot)
        col = QVBoxLayout(); col.setSpacing(1)
        col.addWidget(lbl(post["title"], 11, bold=True))
        col.addWidget(lbl(f"@{post['author']}  ·  {post.get('source', '')}", 9, TEXT3))
        rl.addLayout(col); rl.addStretch()
        rm  = QPushButton("✕"); rm.setFont(fnt(9)); rm.setFixedSize(20, 20)
        rm.setStyleSheet(
            f"QPushButton{{color:{TEXT3};background:transparent;border:none;padding:0;}}"
            f"QPushButton:hover{{color:{RED_C};}}"
        )
        rm.setCursor(Qt.CursorShape.PointingHandCursor)
        pid = post["id"]; rm.clicked.connect(lambda _, i=pid: self._remove(i))
        rl.addWidget(rm)
        row.mousePressEvent = lambda e, p=post: self.open_post.emit(p)
        return row

    def _remove(self, post_id: int) -> None:
        remove_from_store(post_id); self.refresh()
