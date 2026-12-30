"""Weekly: reads how past posts did, so the next ones can be better. Works without the numbers too."""
import datetime as dt, os
import requests
from common import LOG, load, save, today
from styles import STYLES

BASE = (os.getenv("IG_BASE") or "https://graph.instagram.com").rstrip("/")
WANTED = ("reach", "shares", "saved", "comments", "likes")


def collect():
    log = load(LOG, []); n = 0
    for e in log:
        age = (today() - dt.date.fromisoformat(e["date"])).days
        if not e.get("media_id") or not 3 <= age <= 35: continue       # Meta's numbers can be two days late
        r = requests.get(f"{BASE}/{e['media_id']}/insights", timeout=60, params={"metric": ",".join(WANTED), "access_token": os.environ["IG_TOKEN"]})
        if not r.ok:
            try: msg = r.json()["error"]["message"]
            except Exception: msg = "no details"
            print(f"Could not read the numbers ({r.status_code}): {msg}"); break
        got = {}
        for m in r.json().get("data", []):
            v = (m.get("values") or [{}])[0].get("value", m.get("total_value", {}).get("value"))
            if isinstance(v, (int, float)): got[m["name"]] = v
        if got: e["stats"] = got; n += 1
    save(LOG, log); print(f"Numbers updated for {n} posts.")


def score(e):
    s = e["stats"]; return (3 * s.get("shares", 0) + 2 * s.get("saved", 0) + s.get("comments", 0)) / s["reach"]


def lessons(log):
    """Returns a weight per look (0.5 to 2) and short notes for the writer. Needs 10 posts with at least 50 reach."""
    done = [e for e in log if e.get("stats", {}).get("reach", 0) >= 50]
    if len(done) < 10: return {}, "Not enough numbers yet. Try a wide range of ideas."
    mean = sum(map(score, done)) / len(done) or 1e-9; weights = {}
    for s in STYLES:
        mine = [score(e) for e in done if e.get("style") == s]
        if mine: weights[s] = round(min(2, max(.5, (sum(mine) + 2 * mean) / (len(mine) + 2) / mean)), 2)   # pulled to average when there is little data
    best = sorted(done, key=score, reverse=True); show = lambda es: [{"hook": e["hook"], "topic": e["topic"], "pillar": e["pillar"]} for e in es]
    return weights, {"most sent and saved": show(best[:4]), "least": show(best[-3:]), "use": "Learn why the best ones worked. Do not repeat them, and never become more graphic to get reach."}


if __name__ == "__main__":
    try: collect()
    except Exception as e: print(f"Numbers skipped ({type(e).__name__})")
