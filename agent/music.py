"""Picks music for reels from Meta's own catalogue (only tracks Meta allows apps to use)."""
import json, os, re
import requests
import meta

MOODS = {"crt": "dark ambient synth instrumental", "message": "sad piano instrumental", "vhs": "nostalgic melancholy instrumental", "typewriter": "soft piano instrumental"}
# These titles do not belong on a page for vulnerable people.
AVOID = re.compile(r"suicid|kill|dead|death|\bdie\b|dying|blood|murder|drug|cocaine|drunk|sex|naked|hate|bitch|fuck|revenge|christmas|remix|party|good vibes|happy|fun\b|dance", re.I)


def search(query):
    r = requests.get(f"{meta.base()}/ig_audio", timeout=60, params={"audio_type": "music", "user_id": meta.account_id(), "search_query": query,
                     "access_token": os.environ["IG_TOKEN"].strip()})
    if not r.ok:
        try: msg = r.json()["error"]["message"]
        except Exception: msg = "no details"
        raise RuntimeError(f"Music search failed ({r.status_code}): {msg}")
    body = r.json(); rows = body.get("data") or body.get("audio") or []
    return [t for t in rows if t.get("audio_id") and int(t.get("duration_in_ms") or 0) >= 20000 and not AVOID.search(f"{t.get('title')} {t.get('display_artist')}")]


def name(t): return f"{t.get('title')} by {t.get('display_artist') or 'unknown'}"


def pick(post, used=()):
    """The first track that fits the mood and was not used recently. Returns None if Meta offers nothing."""
    try:
        for q in dict.fromkeys([post.get("music") or MOODS.get(post["style"], "calm instrumental"), "calm piano instrumental"]):
            for t in sorted(search(q), key=lambda t: t.get("title") != post.get("track")):      # the chosen track first
                if t["audio_id"] not in used: return t
    except Exception as e: print(f"No music from Meta, keeping the built-in sound. {e if isinstance(e, RuntimeError) else type(e).__name__}")
    return None


def config(t): return json.dumps({"audio_id": t["audio_id"], "audio_volume": 100, "video_volume": 0})
