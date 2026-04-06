# config.py — пути и функции конфигурации
import json
from pathlib import Path

CONFIG_PATH = Path.home() / ".creativeflow_config.json"
SAVED_PATH  = Path.home() / ".creativeflow_saved.json"


def load_config() -> dict:
    if CONFIG_PATH.exists():
        try:
            return json.loads(CONFIG_PATH.read_text())
        except Exception:
            pass
    return {}


def save_config(d: dict) -> None:
    CONFIG_PATH.write_text(json.dumps(d, indent=2))


def load_saved() -> list:
    if SAVED_PATH.exists():
        try:
            return json.loads(SAVED_PATH.read_text())
        except Exception:
            pass
    return []


def save_to_store(post: dict) -> None:
    items = load_saved()
    if not any(p["id"] == post["id"] for p in items):
        # не сохраняем внутренние поля API
        slim = {k: v for k, v in post.items() if k not in ("_headers", "_api_base")}
        items.insert(0, slim)
        SAVED_PATH.write_text(json.dumps(items[:200], indent=2, ensure_ascii=False))


def remove_from_store(post_id: int) -> None:
    items = [p for p in load_saved() if p["id"] != post_id]
    SAVED_PATH.write_text(json.dumps(items, indent=2, ensure_ascii=False))
