# feed.py — главное представление с карточками
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QStackedWidget, QFileDialog,
)
from PyQt6.QtCore import Qt, QTimer, QThread, pyqtSignal

from palette import BG, BG3, BORDER, TEXT, TEXT2, TEXT3, ACCENT
from utils import fnt, lbl
from config import load_config
from widgets import AmbientBg
from workers import (
    GitHubWorker, BehanceWorker, SoundCloudWorker, NativeWorker,
)
from cards import CardStack
from bars import ActionBar, SourceBar, DropZone
from panels import DetailPanel, SavedPanel
from dialogs import SettingsDialog
from widgets import Spinner


class FeedView(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background:transparent;")
        self._bg      = AmbientBg(self); self._bg.lower()
        self._thread: QThread | None = None
        self._worker  = None
        self._cfg     = load_config()
        self._build()

    def resizeEvent(self, e):
        self._bg.setGeometry(0, 0, self.width(), self.height())
        super().resizeEvent(e)

    # ── построение ───────────────────────────────────────────────────────────

    def _build(self):
        root = QVBoxLayout(self); root.setContentsMargins(0, 0, 0, 0); root.setSpacing(0)

        # ── верхняя полоса ──────────────────────────────────────────────────
        bar = QWidget(); bar.setFixedHeight(56)
        bar.setStyleSheet(
            f"background:rgba(7,7,15,220); border-bottom:0.5px solid {BORDER};"
        )
        bl = QHBoxLayout(bar); bl.setContentsMargins(20, 0, 20, 0); bl.setSpacing(0)

        ll = QHBoxLayout(); ll.setSpacing(8)
        logo = QLabel("✦"); logo.setFont(fnt(16))
        logo.setStyleSheet(f"color:{ACCENT};background:transparent;")
        name = QLabel("CreativeFlow"); name.setFont(fnt(14, bold=True))
        name.setStyleSheet(f"color:{TEXT};background:transparent;")
        ll.addWidget(logo); ll.addWidget(name); bl.addLayout(ll); bl.addSpacing(20)

        self._src_bar = SourceBar()
        self._src_bar.source_changed.connect(self._on_source)
        bl.addWidget(self._src_bar); bl.addStretch()

        self._status = QLabel("Загружаю…"); self._status.setFont(fnt(10))
        self._status.setStyleSheet(f"color:{TEXT3};background:transparent;")
        bl.addWidget(self._status); bl.addSpacing(8)

        self._spinner = Spinner(ACCENT, bar); bl.addWidget(self._spinner); bl.addSpacing(8)

        saved_btn = QPushButton("💡 Сохранённые"); saved_btn.setFont(fnt(10)); saved_btn.setFixedHeight(28)
        saved_btn.setStyleSheet(
            f"QPushButton{{color:{ACCENT};background:{ACCENT}15;border:0.5px solid {ACCENT}44;"
            f"border-radius:6px;padding:0 10px;}}QPushButton:hover{{background:{ACCENT}28;}}"
        )
        saved_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        saved_btn.clicked.connect(self._show_saved)
        bl.addWidget(saved_btn); bl.addSpacing(6)

        cfg_btn = QPushButton("⚙ Настройки"); cfg_btn.setFont(fnt(10)); cfg_btn.setFixedHeight(28)
        cfg_btn.setStyleSheet(
            f"QPushButton{{color:{TEXT2};background:transparent;border:0.5px solid {BORDER};"
            f"border-radius:6px;padding:0 10px;}}"
            f"QPushButton:hover{{border-color:#24243C;color:{TEXT};}}"
        )
        cfg_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        cfg_btn.clicked.connect(self._open_settings)
        bl.addWidget(cfg_btn); root.addWidget(bar)

        # ── разделённый экран ───────────────────────────────────────────────
        split = QHBoxLayout(); split.setContentsMargins(0, 0, 0, 0); split.setSpacing(0)

        # левая часть — стек карточек
        left = QVBoxLayout()
        left.setContentsMargins(36, 28, 28, 18); left.setSpacing(0)
        left.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._stack = CardStack([])
        self._stack.swipe_left.connect(self._on_skip)
        self._stack.swipe_right.connect(self._on_collab)
        self._stack.drag_moved.connect(self._on_drag_move)
        self._stack.drag_done.connect(self._on_drag_done)
        self._stack.card_changed.connect(lambda p: self._bg.set_color(p["color"]))
        left.addWidget(self._stack, 0, Qt.AlignmentFlag.AlignCenter)

        self._actions = ActionBar()
        self._actions.skip_sig.connect(self._stack.skip)
        self._actions.collab_sig.connect(self._stack.do_collab)
        self._actions.inspire_sig.connect(self._on_inspire)
        left.addWidget(self._actions, 0, Qt.AlignmentFlag.AlignCenter)
        split.addLayout(left, 3)

        # разделитель
        div = QFrame(); div.setFixedWidth(1)
        div.setStyleSheet(f"background:{BORDER};border:none;"); split.addWidget(div)

        # правая часть — рабочая зона
        rw = QWidget(); rw.setStyleSheet(f"background:rgba(7,7,15,185);")
        rl = QVBoxLayout(rw); rl.setContentsMargins(18, 20, 18, 18); rl.setSpacing(10)
        rl.addWidget(lbl("Рабочая зона", 11, TEXT2, bold=True))

        self._drop = DropZone(); rl.addWidget(self._drop)

        self._right_stack = QStackedWidget()
        self._right_stack.setStyleSheet("background:transparent;border:none;")
        self._detail = DetailPanel(); self._right_stack.addWidget(self._detail)   # idx 0
        self._saved  = SavedPanel()
        self._saved.open_post.connect(self._open_saved)
        self._saved.closed.connect(lambda: self._right_stack.setCurrentIndex(0))
        self._right_stack.addWidget(self._saved)                                   # idx 1
        rl.addWidget(self._right_stack, 1)
        split.addWidget(rw, 2)
        root.addLayout(split, 1)

        QTimer.singleShot(200, lambda: self._load_source("GitHub"))

    # ── слоты ─────────────────────────────────────────────────────────────────

    def _open_settings(self):
        dlg = SettingsDialog(self)
        if dlg.exec():
            self._cfg = load_config()
            self._load_source(self._src_bar._current)

    def _on_source(self, src: str): self._load_source(src)

    def _show_saved(self):
        self._saved.refresh(); self._right_stack.setCurrentIndex(1)

    def _on_skip(self): pass

    def _on_collab(self, post: dict):
        self._drop.receive(post); self._detail.load(post)

    def _on_inspire(self):
        top = self._stack.top_card()
        if top:
            from config import save_to_store
            save_to_store(top.post)
            self._saved.refresh()
            self._right_stack.setCurrentIndex(1)
            QTimer.singleShot(2200, lambda: self._right_stack.setCurrentIndex(0))

    def _open_saved(self, post: dict):
        self._detail.load(post); self._right_stack.setCurrentIndex(0)

    def _on_drag_move(self, _, gpos):
        local = self._drop.mapFromGlobal(gpos)
        self._drop.set_hover(self._drop.rect().contains(local))

    def _on_drag_done(self, post: dict, gpos):
        local = self._drop.mapFromGlobal(gpos)
        if self._drop.rect().contains(local):
            self._drop.set_hover(False); self._drop.receive(post); self._detail.load(post)
            QTimer.singleShot(80, self._stack.do_collab)
        else:
            self._drop.set_hover(False)

    def _on_results(self, posts: list):
        self._spinner.stop(); self._status.setText(f"{len(posts)} работ")
        self._stack.set_posts(posts)

    def _on_error(self, msg: str):
        self._spinner.stop(); self._status.setText(f"⚠ {msg}")

    # ── загрузка источника ────────────────────────────────────────────────────

    def _load_source(self, src: str):
        # FIXED: полностью остановить и удалить предыдущий поток/воркер
        if self._thread:
            if self._thread.isRunning():
                # Отправить сигнал отмены воркеру, если он поддерживает
                if self._worker and hasattr(self._worker, "abort"):
                    self._worker.abort()
                self._thread.quit()
                # Даём время на завершение HTTP-запросов (до 2 секунд)
                if not self._thread.wait(2000):
                    # Если поток завис, принудительно завершаем (опасно, но лучше чем краш)
                    self._thread.terminate()
                    self._thread.wait()
            # Отключаем все сигналы, чтобы старый воркер не испускал их после удаления
            if self._worker:
                self._worker.blockSignals(True)
                self._worker.deleteLater()
            self._thread.deleteLater()
            self._thread = None
            self._worker = None

        self._spinner.start()
        self._status.setText(f"Загружаю {src}…")
        self._stack.set_posts([])
        cfg = self._cfg

        if src == "GitHub":
            worker = GitHubWorker(
                query=cfg.get("github_query", "stars:>200"),
                language=cfg.get("github_lang", ""),
                topic=cfg.get("github_topic", ""),
                token=cfg.get("github_token", ""),
                count=20,
            )
        elif src == "Behance":
            worker = BehanceWorker(
                cfg.get("behance_key", ""),
                cfg.get("behance_query", "generative design"),
            )
        elif src == "SoundCloud":
            worker = SoundCloudWorker(
                cfg.get("soundcloud_id", ""),
                cfg.get("soundcloud_query", "ambient electronic"),
            )
        elif src == "Native":
            paths, _ = QFileDialog.getOpenFileNames(
                self, "Выбери файлы", "",
                "Все файлы (*);;Код (*.py *.ts *.js);;Изображения (*.png *.jpg);;Аудио (*.mp3 *.wav)",
            )
            if not paths:
                self._spinner.stop(); self._status.setText("Файлы не выбраны")
                return
            worker = NativeWorker(paths)
        else:
            self._spinner.stop(); self._status.setText("Скоро")
            return

        self._worker = worker
        self._thread = QThread()
        worker.moveToThread(self._thread)
        # Подключаем сигналы
        self._thread.started.connect(worker.run)
        worker.results.connect(self._on_results)
        if hasattr(worker, "error"):
            worker.error.connect(self._on_error)
        worker.done.connect(self._thread.quit)
        # FIXED: удаляем поток после завершения
        self._thread.finished.connect(self._thread.deleteLater)
        # FIXED: если воркер уничтожается до завершения, отключаем сигналы
        self._thread.finished.connect(lambda: setattr(self, "_worker", None))
        self._thread.start()