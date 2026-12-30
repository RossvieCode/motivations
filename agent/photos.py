"""Photos: new ones from the Higgsfield API when a key is set, otherwise the library made with Higgsfield."""
import base64, io, os, time, uuid
import requests
from PIL import Image
from common import LOG, POSTS, ROOT, load

LIB = ROOT / "library"
BASE = (os.getenv("HF_BASE") or "https://api.higgsfield.ai").rstrip("/")
MODEL = os.getenv("HF_MODEL") or "higgsfield-ai/soul/v2/standard"
LOOK = (" Amateur snapshot, real place, imperfect framing, film grain, natural or harsh flash light. "
        "No people, no faces, no children, no text, no logos, no blood, no weapons. Not glossy, not a stock photo.")


def download(url):
    r = requests.get(url, timeout=120); r.raise_for_status()
    im = Image.open(io.BytesIO(r.content)).convert("RGB"); im.thumbnail((1600, 2200)); return im


def fill_library():
    for e in load(LIB / "library.json", []):
        f = LIB / f"{e['name']}.jpg"
        if f.exists(): continue
        try: download(e["url"]).save(f, quality=90); print("Library photo saved:", e["name"])
        except Exception as err: print(f"Library photo '{e['name']}' is unavailable ({type(err).__name__})")


def names():
    return {e["name"]: e["shows"] for e in load(LIB / "library.json", []) if (LIB / f"{e['name']}.jpg").exists()}


def generate(prompt):
    head = {"Authorization": f"Key {os.environ['HF_KEY']}"}
    r = requests.post(f"{BASE}/{MODEL}", timeout=60, headers={**head, "Idempotency-Key": str(uuid.uuid4())}, json={"prompt": prompt.strip() + LOOK})
    r.raise_for_status(); rid = r.json()["request_id"]
    for _ in range(60):
        s = requests.get(f"{BASE}/requests/{rid}/status", timeout=60, headers=head); s.raise_for_status(); s = s.json()
        if s["status"] == "completed": return download(s["images"][0]["url"])
        if s["status"] in ("failed", "nsfw", "canceled"): raise RuntimeError(f"Higgsfield: {s['status']}")
        time.sleep(float(os.getenv("POLL_SECONDS") or 5))
    raise RuntimeError("Higgsfield took too long")


def get(post, ask):
    """Returns a photo for the post. A new photo is looked at by Claude before it is used."""
    if os.getenv("HF_KEY") and post.get("image_prompt"):
        try:
            im = generate(post["image_prompt"]); small = im.copy(); small.thumbnail((768, 1024)); b = io.BytesIO(); small.save(b, "JPEG", quality=80)
            v = ask("You check photos for a mental health page followed by vulnerable people and teenagers.", [
                {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(b.getvalue()).decode()}},
                {"type": "text", "text": 'Reject if it shows a face, a child, violence, injury, a weapon, pills, a noose or rope, nudity, readable '
                 'text or a logo, or obvious AI mistakes. Reply with JSON only: {"approved": true, "reason": "..."}'}])
            if v.get("approved") is True: print("New Higgsfield photo for", post["date"]); return im
            print("Photo rejected:", v.get("reason"))
        except Exception as e:
            print(f"No new photo for {post['date']} ({type(e).__name__}), using the library")
    have = list(names())
    if not have: return None
    pick = post.get("photo")
    if pick not in have:
        used = [p.get("photo") for f in sorted(POSTS.glob("*/post.json"))[-30:] if (p := load(f))]
        pick = min(have, key=lambda n: (used.count(n), n))
    post["photo"] = pick
    return Image.open(LIB / f"{pick}.jpg")
