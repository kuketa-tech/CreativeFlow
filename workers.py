# workers.py — воркеры для загрузки данных из источников
import random
import urllib.parse
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtSignal

from palette import ACCENT, PINK, ORANGE, TEAL, LANG_COLOR
from utils import http_get, strip_md


class GitHubWorker(QObject):
    results = pyqtSignal(list)
    error   = pyqtSignal(str)
    done    = pyqtSignal()

    def __init__(self, query="", language="", topic="", token="", count=20):
        super().__init__()
        self.query    = query
        self.language = language
        self.topic    = topic
        self.token    = token
        self.count    = count
        self._h: dict = {}

    def run(self):
        parts = []
        if self.query:    parts.append(self.query)
        if self.language: parts.append(f"language:{self.language}")
        if self.topic:    parts.append(f"topic:{self.topic}")
        if not parts:     parts.append("stars:>100")

        self._h = {"Accept": "application/vnd.github+json"}
        if self.token:
            self._h["Authorization"] = f"Bearer {self.token}"

        url  = (
            f"https://api.github.com/search/repositories"
            f"?q={urllib.parse.quote(' '.join(parts))}"
            f"&sort=stars&order=desc&per_page={self.count}"
        )
        data = http_get(url, self._h)

        if not data:
            self.error.emit("GitHub: нет ответа"); self.done.emit(); return
        if "items" not in data:
            self.error.emit(f"GitHub: {data.get('message', 'error')}"); self.done.emit(); return

        self.results.emit([self._norm(r) for r in data["items"]])
        self.done.emit()

    def _norm(self, r: dict) -> dict:
        lang   = r.get("language") or "Code"
        color  = LANG_COLOR.get(lang, ACCENT)
        stars  = r["stargazers_count"]
        forks  = r["forks_count"]
        lic    = (r.get("license") or {}).get("spdx_id", "—")
        owner  = r["owner"]["login"]
        desc   = (r.get("description") or "").strip()[:160]
        topics = r.get("topics", [])[:6]
        return {
            "id":          abs(hash(r["full_name"])) % 100_000,
            "source":      "GitHub",
            "type":        "code",
            "author":      owner,
            "avatar":      owner[:2].upper(),
            "title":       r["name"],
            "desc":        desc or "Без описания",
            "long":        f"★ {stars:,}  ·  🍴 {forks:,}\n{lang}  ·  {lic}",
            "tags":        ([lang] + topics)[:4] if topics else [lang, "GitHub"],
            "color":       color,
            "stars":       stars,
            "forks":       forks,
            "wip":         False,
            "match":       random.randint(60, 97),
            "url":         r["html_url"],
            "full_name":   r["full_name"],
            "lang":        lang,
            "license":     lic,
            "pushed_at":   r.get("pushed_at", "")[:10],
            "open_issues": r.get("open_issues_count", 0),
            "watchers":    r.get("watchers_count", 0),
            "topics":      topics,
            "_api_base":   f"https://api.github.com/repos/{r['full_name']}",
            "_headers":    self._h,
        }


class GitHubEnrichWorker(QObject):
    """Загружает языки, README, коммиты и контрибьюторов для одного репо."""
    languages_ready    = pyqtSignal(dict)
    readme_ready       = pyqtSignal(list)   # превью-строки
    readme_raw_ready   = pyqtSignal(str)    # полный markdown
    commits_ready      = pyqtSignal(list)
    contributors_ready = pyqtSignal(list)
    done               = pyqtSignal()

    def __init__(self, post: dict):
        super().__init__()
        self.post = post

    def run(self):
        base = self.post.get("_api_base", "")
        h    = self.post.get("_headers", {})

        # языки
        lang_data = http_get(f"{base}/languages", h, timeout=6) or {}
        self.languages_ready.emit(lang_data)

        # README
        import base64
        rd = http_get(f"{base}/readme", h, timeout=6)
        if rd and "content" in rd:
            try:
                raw = base64.b64decode(rd["content"]).decode("utf-8", errors="replace")
                self.readme_ready.emit(strip_md(raw, max_lines=3))
                self.readme_raw_ready.emit(raw)
            except Exception:
                pass

        # последние коммиты
        commits_data = http_get(f"{base}/commits?per_page=5", h, timeout=6) or []
        commits = []
        for c in (commits_data if isinstance(commits_data, list) else []):
            commit = c.get("commit", {})
            author = commit.get("author", {})
            commits.append({
                "sha":     c.get("sha", "")[:7],
                "author":  (c.get("author") or {}).get("login", "") or author.get("name", "?"),
                "message": commit.get("message", "").split("\n")[0][:72],
                "date":    (author.get("date", "") or "")[:10],
            })
        self.commits_ready.emit(commits)

        # контрибьюторы
        contrib_data = http_get(f"{base}/contributors?per_page=5&anon=false", h, timeout=6) or []
        contribs = []
        for c in (contrib_data if isinstance(contrib_data, list) else []):
            login = c.get("login", "?")
            contribs.append({
                "login":         login,
                "contributions": c.get("contributions", 0),
                "avatar":        login[:2].upper(),
                "url":           c.get("html_url", ""),
            })
        self.contributors_ready.emit(contribs)
        self.done.emit()


class BehanceWorker(QObject):
    results = pyqtSignal(list)
    error   = pyqtSignal(str)
    done    = pyqtSignal()

    def __init__(self, api_key: str, query: str = "generative design", count: int = 20):
        super().__init__()
        self.api_key = api_key
        self.query   = query
        self.count   = count

    def run(self):
        if not self.api_key:
            self.error.emit("Behance: добавь API ключ"); self.done.emit(); return

        q    = urllib.parse.quote(self.query)
        data = http_get(
            f"https://api.behance.net/v2/projects"
            f"?q={q}&api_key={self.api_key}&per_page={self.count}"
        )
        if not data or "projects" not in data:
            self.error.emit("Behance: ошибка API"); self.done.emit(); return

        posts = []
        for r in data["projects"]:
            owners = r.get("owners", [{}])
            owner  = owners[0] if owners else {}
            fields = [f["name"] for f in r.get("fields", [])[:4]]
            posts.append({
                "id":      r.get("id", random.randint(1, 99_999)),
                "source":  "Behance",
                "type":    "design",
                "author":  owner.get("username", "?"),
                "avatar":  (owner.get("display_name", "?")[:2]).upper(),
                "title":   r.get("name", "Без названия")[:80],
                "desc":    ", ".join(fields) or "Дизайн проект",
                "long":    f"Просмотров: {r.get('views', 0):,}",
                "tags":    fields[:4] or ["Design", "Behance"],
                "color":   PINK,
                "stars":   r.get("appreciations", 0),
                "wip":     False,
                "match":   random.randint(55, 95),
                "url":     r.get("url", ""),
                "palette": ["#1A0A1E", "#5C1560", "#E83FA0", "#FF85C2", "#FFE0F0"],
            })
        self.results.emit(posts)
        self.done.emit()


class SoundCloudWorker(QObject):
    results = pyqtSignal(list)
    error   = pyqtSignal(str)
    done    = pyqtSignal()

    def __init__(self, client_id: str, query: str = "ambient electronic", count: int = 20):
        super().__init__()
        self.client_id = client_id
        self.query     = query
        self.count     = count

    def run(self):
        if not self.client_id:
            self.error.emit("SoundCloud: добавь Client ID"); self.done.emit(); return

        q    = urllib.parse.quote(self.query)
        data = http_get(
            f"https://api.soundcloud.com/tracks"
            f"?q={q}&client_id={self.client_id}"
            f"&limit={self.count}&filter=streamable&order=hotness"
        )
        if not data or not isinstance(data, list):
            self.error.emit("SoundCloud: нет ответа"); self.done.emit(); return

        posts = []
        for r in data:
            user  = r.get("user", {})
            genre = r.get("genre", "") or ""
            dur   = r.get("duration", 0)
            m, s  = divmod(dur // 1000, 60)
            posts.append({
                "id":     r.get("id", random.randint(1, 99_999)),
                "source": "SoundCloud",
                "type":   "music",
                "author": user.get("username", "?"),
                "avatar": (user.get("username", "?")[:2]).upper(),
                "title":  r.get("title", "Без названия")[:80],
                "desc":   r.get("description", "")[:160] or f"{genre} track",
                "long":   f"Genre: {genre or '—'}",
                "color":  ORANGE,
                "stars":  r.get("likes_count", 0),
                "wip":    not r.get("downloadable", True),
                "match":  random.randint(55, 92),
                "url":    r.get("permalink_url", ""),
                "tags":   ([genre] + [t.strip() for t in (r.get("tag_list", "") or "").split() if t][:3])[:4] or ["Музыка"],
                "bpm":    r.get("bpm") or "?",
                "key":    r.get("key_signature") or "?",
                "dur":    f"{m}:{s:02d}",
            })
        self.results.emit(posts)
        self.done.emit()


class NativeWorker(QObject):
    results = pyqtSignal(list)
    done    = pyqtSignal()

    # расширение → (тип, цвет)
    _EXT_MAP = {
        **{e: ("code",   ACCENT) for e in (".py", ".ts", ".js", ".rs", ".go",
                                             ".cpp", ".c", ".cs", ".rb", ".swift", ".kt")},
        **{e: ("art",    PINK)   for e in (".png", ".jpg", ".jpeg", ".webp", ".gif")},
        **{e: ("music",  ORANGE) for e in (".mp3", ".wav", ".flac", ".ogg", ".m4a")},
        **{e: ("design", TEAL)   for e in (".fig", ".svg", ".ai", ".sketch")},
    }

    def __init__(self, paths: list[str]):
        super().__init__()
        self.paths = paths

    def run(self):
        out = []
        for path in self.paths:
            p   = Path(path)
            ext = p.suffix.lower()
            tp, color = self._EXT_MAP.get(ext, ("other", "#6B6B88"))
            kb  = p.stat().st_size // 1024 if p.exists() else 0
            out.append({
                "id":     abs(hash(path)) % 100_000,
                "source": "Native",
                "type":   tp,
                "author": "ты",
                "avatar": "ВЫ",
                "title":  p.stem,
                "desc":   f"{ext.upper()[1:]}  ·  {kb} КБ",
                "long":   f"Путь: {path}",
                "tags":   [ext.upper()[1:], tp, "local"],
                "color":  color,
                "stars":  0,
                "wip":    True,
                "match":  100,
                "url":    path,
            })
        self.results.emit(out)
        self.done.emit()
