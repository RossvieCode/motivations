import datetime as dt, json, os, pathlib
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
POSTS, BANK, LOG = ROOT / "posts", ROOT / "bank", ROOT / "log.json"
TZ = ZoneInfo(os.getenv("PAGE_TIMEZONE") or "Africa/Kigali")
# Monday = 0
PILLARS = ["self", "love", "women", "men", "young", "tools", "hope"]
DISCLAIMER = {
    "English": "Educational content, not therapy. If you need support now: findahelpline.com",
    "French": "Contenu éducatif, pas une thérapie. Besoin d'aide maintenant : findahelpline.com",
}
LANGUAGE = os.getenv("PAGE_LANGUAGE") or "English"


def today():
    return dt.datetime.now(TZ).date()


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
