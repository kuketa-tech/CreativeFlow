# utils.py — шрифты, хелперы, HTTP
import sys
import re
import json
import urllib.request

from PyQt6.QtWidgets import QLabel, QFrame, QGraphicsDropShadowEffect
from PyQt6.QtGui import QFont, QColor
from PyQt6.QtCore import Qt

from palette import TEXT, BORDER, BORD2, ACCENT


# ── Шрифты ────────────────────────────────────────────────────────────────────

def fnt(sz: int = 12, bold: bool = False, mono: bool = False) -> QFont:
    if mono:
        family = "Consolas" if sys.platform == "win32" else "Menlo"
    else:
        family = "Segoe UI" if sys.platform == "win32" else "Helvetica Neue"
    f = QFont(family, sz)
    f.setWeight(QFont.Weight.Bold if bold else QFont.Weight.Normal)
    return f


# ── Виджеты-хелперы ───────────────────────────────────────────────────────────

def lbl(text: str, sz: int = 12, color: str = TEXT,
        bold: bool = False, wrap: bool = False) -> QLabel:
    widget = QLabel(text)
    widget.setFont(fnt(sz, bold))
    widget.setStyleSheet(f"color:{color}; background:transparent;")
    if wrap:
        widget.setWordWrap(True)
    return widget


def chip(text: str, color: str, small: bool = False) -> QLabel:
    widget = QLabel(text)
    widget.setFont(fnt(8 if small else 9))
    pad = "1px 5px" if small else "2px 8px"
    widget.setStyleSheet(
        f"color:{color}; background:{color}18;"
        f"border:0.5px solid {color}44;"
        f"border-radius:4px; padding:{pad};"
    )
    return widget


def hline() -> QFrame:
    frame = QFrame()
    frame.setFixedHeight(1)
    frame.setStyleSheet(f"background:{BORDER}; border:none;")
    return frame


# ── Эффекты ───────────────────────────────────────────────────────────────────

def shadow(parent, blur: int = 22, alpha: int = 110, oy: int = 8) -> QGraphicsDropShadowEffect:
    eff = QGraphicsDropShadowEffect(parent)
    c = QColor("#000"); c.setAlpha(alpha)
    eff.setColor(c); eff.setBlurRadius(blur); eff.setOffset(0, oy)
    return eff


def glow_shadow(parent, color: str, blur: int = 28,
                alpha: int = 90, oy: int = 6) -> QGraphicsDropShadowEffect:
    eff = QGraphicsDropShadowEffect(parent)
    c = QColor(color); c.setAlpha(alpha)
    eff.setColor(c); eff.setBlurRadius(blur); eff.setOffset(0, oy)
    return eff


# ── HTTP ──────────────────────────────────────────────────────────────────────

def http_get(url: str, headers: dict = None, timeout: int = 10):
    """GET-запрос → dict/list или None при ошибке."""
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": "CreativeFlow/5.0",
            "Accept": "application/json",
            **(headers or {}),
        })
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except Exception as ex:
        print(f"[HTTP] {url[:60]}\n  → {ex}")
        return None


# ── Текст ─────────────────────────────────────────────────────────────────────

def strip_md(text: str, max_lines: int = 3) -> list[str]:
    """Возвращает до max_lines чистых строк из markdown."""
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if re.match(r"^<[^>]+>$|^[-=]{3,}$", line):
            continue
        if re.match(r"^\[!\[|^!\[", line):
            continue
        line = re.sub(r"^#+\s*", "", line)
        line = re.sub(r"\*\*(.+?)\*\*", r"\1", line)
        line = re.sub(r"\*(.+?)\*",     r"\1", line)
        line = re.sub(r"`(.+?)`",        r"\1", line)
        line = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", line)
        line = re.sub(r"^\s*[-*]\s+", "• ", line).strip()
        if len(line) < 4:
            continue
        out.append(line[:100])
        if len(out) >= max_lines:
            break
    return out
