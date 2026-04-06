# dialogs.py — диалог настроек API-ключей
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTabWidget, QWidget, QLineEdit,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtCore import QUrl

from palette import BG, BG2, BG3, BORDER, BORD2, TEXT, TEXT2, TEXT3, ACCENT, GREEN
from utils import fnt, lbl, hline
from config import load_config, save_config


class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Настройки")
        self.setFixedSize(520, 500)
        self.setStyleSheet(
            f"QDialog{{background:{BG2};}}"
            f"QLabel{{color:{TEXT};background:transparent;}}"
        )
        self._cfg    = load_config()
        self._fields: dict[str, QLineEdit] = {}
        self._build()

    def _build(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 20, 22, 20); lay.setSpacing(12)
        lay.addWidget(lbl("Подключение источников", 14, bold=True))
        lay.addWidget(hline())

        tabs = QTabWidget()
        tabs.setStyleSheet(f"""
            QTabWidget::pane{{background:{BG3};border:0.5px solid {BORD2};border-radius:10px;}}
            QTabBar::tab{{color:{TEXT2};background:{BG2};padding:7px 14px;
                border:0.5px solid {BORDER};border-radius:6px 6px 0 0;}}
            QTabBar::tab:selected{{color:{TEXT};background:{BG3};}}
        """)

        sources = [
            ("GitHub", "⌥", "https://github.com/settings/tokens/new", [
                ("github_token",  "Token (5000 req/h vs 60 anon)",       True),
                ("github_query",  "Search (stars:>200, language:Python…)", False),
                ("github_lang",   "Language (Python, TypeScript…)",        False),
                ("github_topic",  "Topic (generative-art, music…)",        False),
            ]),
            ("Behance", "✦", "https://www.behance.net/dev/register", [
                ("behance_key",   "API key",             True),
                ("behance_query", "Query (illustration…)", False),
            ]),
            ("SoundCloud", "♪", "https://developers.soundcloud.com", [
                ("soundcloud_id",    "Client ID",       True),
                ("soundcloud_query", "Genre (ambient…)", False),
            ]),
        ]

        for src, icon, link, fields in sources:
            tab_w = QWidget(); tab_w.setStyleSheet("background:transparent;")
            tl    = QVBoxLayout(tab_w); tl.setContentsMargins(16, 14, 16, 14); tl.setSpacing(8)

            btn = QPushButton("Получить ключ →"); btn.setFont(fnt(10))
            btn.setStyleSheet(f"color:{ACCENT};background:transparent;border:none;text-align:left;")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _, u=link: QDesktopServices.openUrl(QUrl(u)))
            tl.addWidget(btn)

            for key, placeholder, is_password in fields:
                f = QLineEdit(self._cfg.get(key, ""))
                f.setPlaceholderText(placeholder); f.setFixedHeight(32)
                if is_password:
                    f.setEchoMode(QLineEdit.EchoMode.Password)
                f.setStyleSheet(
                    f"QLineEdit{{background:{BG};color:{TEXT};"
                    f"border:0.5px solid {BORD2};border-radius:7px;"
                    f"padding:0 10px;font-size:11px;}}"
                    f"QLineEdit:focus{{border-color:{ACCENT};}}"
                )
                tl.addWidget(f); self._fields[key] = f

            tl.addStretch()
            tabs.addTab(tab_w, f"{icon} {src}")

        lay.addWidget(tabs, 1); lay.addWidget(hline())

        # кнопки
        btns   = QHBoxLayout()
        cancel = QPushButton("Отмена")
        save   = QPushButton("Сохранить")
        for b, c in [(cancel, TEXT3), (save, GREEN)]:
            b.setFont(fnt(11)); b.setFixedHeight(34)
            b.setStyleSheet(
                f"QPushButton{{color:{c};background:{c}18;border:0.5px solid {c}44;"
                f"border-radius:8px;padding:0 14px;}}"
                f"QPushButton:hover{{background:{c}30;}}"
            )
            b.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel.clicked.connect(self.reject)
        save.clicked.connect(self._save)
        btns.addWidget(cancel); btns.addWidget(save); lay.addLayout(btns)

    def _save(self):
        save_config({k: v.text().strip() for k, v in self._fields.items()})
        self.accept()
