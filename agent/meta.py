"""Works with both kinds of Meta token: Unified login (starts with EAA) and the older Instagram login (starts with IG)."""
import os
import requests


def unified():
    return not os.environ.get("IG_TOKEN", "").strip().startswith("IG")


def base():
    return (os.getenv("IG_BASE") or ("https://graph.facebook.com" if unified() else "https://graph.instagram.com")).rstrip("/")


def token_info():
    """What a Unified login token can do and when it ends."""
    t = os.environ["IG_TOKEN"].strip()
    r = requests.get(f"{base()}/debug_token", timeout=60, params={"input_token": t, "access_token": t})
    if not r.ok:
        try: msg = r.json()["error"]["message"]
        except Exception: msg = "no details"
        raise SystemExit(f"Meta did not accept the token ({r.status_code}): {msg}")
    return r.json()["data"]


def account_id():
    """The Instagram account the token was given. Only needed for Unified login."""
    if os.getenv("IG_USER_ID"): return os.environ["IG_USER_ID"].strip()
    ids = {i for s in token_info().get("granular_scopes", []) if s["scope"] == "instagram_content_publish" for i in s.get("target_ids") or []}
    if len(ids) == 1: return ids.pop()
    raise SystemExit("The token does not point to exactly one Instagram account. Add the account's ID as the variable IG_USER_ID.")
