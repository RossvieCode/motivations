import datetime as dt, json, os, pathlib
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
POSTS, BANK, LOG = ROOT / "posts", ROOT / "bank", ROOT / "log.json"
TZ = ZoneInfo(os.getenv("PAGE_TIMEZONE") or "Africa/Kigali")
# Three posts a day: morning, midday, evening (Kigali time). GitHub may start them later, never earlier.
SLOTS = [(7, 7), (12, 37), (19, 7)]
# Which prepared posts suit which slot.
THEMES = [("drive", "tools"), ("women", "men", "young"), ("hope", "self", "love")]
# What each slot is about, Monday first.
PLAN = [("drive", "women", "self"), ("tools", "men", "love"), ("drive", "young", "hope"), ("tools", "women", "self"),
        ("drive", "men", "love"), ("drive", "young", "hope"), ("tools", "women", "hope")]
DISCLAIMER = {
    "English": "Educational content, not therapy. If you need support now: findahelpline.com",
    "French": "Contenu éducatif, pas une thérapie. Besoin d'aide maintenant : findahelpline.com",
}
LANGUAGE = os.getenv("PAGE_LANGUAGE") or "English"


def today():
    return dt.datetime.now(TZ).date()


def now():
    return dt.datetime.now(TZ)


def pillar(key):
    """The theme of a slot such as 2027-01-04-2."""
    day, n = key.rsplit("-", 1)
    return PLAN[dt.date.fromisoformat(day).weekday()][int(n) - 1]


def load(path, default=None):
    path = pathlib.Path(path)
    return json.loads(path.read_text("utf-8")) if path.exists() else default


def save(path, data):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf-8")


def caption(post):
    line = DISCLAIMER.get(LANGUAGE, DISCLAIMER["English"])
    return f"{post['caption'].strip()}\n\n{line}\n\n{' '.join(post['hashtags'])}".strip()
