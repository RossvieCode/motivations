"""Works with both kinds of Meta token: Unified login (starts with EAA) and the older Instagram login (starts with IG)."""
import os
import requests


def unified():
    return not os.environ.get("IG_TOKEN", "").strip().startswith("IG")


def base():
    return (os.getenv("IG_BASE") or ("https://graph.facebook.com" if unified() else "https://graph.instagram.com")).rstrip("/")


def account_id():
    """The Instagram account's ID. Unified login tokens cannot look it up themselves, so it comes from the workflow."""
    uid = os.getenv("IG_USER_ID", "").strip()
    if not uid: raise SystemExit("Add the Instagram account's ID as the variable IG_USER_ID.")
    return uid


def username():
    """Asks Meta for the account's name. This proves that the token works and points to the right account."""
    r = requests.get(f"{base()}/{account_id()}", timeout=60, params={"fields": "username", "access_token": os.environ["IG_TOKEN"].strip()})
    if not r.ok:
        try: msg = r.json()["error"]["message"]
        except Exception: msg = "no details"
        raise SystemExit(f"Meta did not accept the token ({r.status_code}): {msg}")
    return r.json()["username"]
