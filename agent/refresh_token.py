"""Weekly: checks a Unified login token, or renews an older Instagram login token (60 days) in GitHub Secrets."""
import os, subprocess
import requests
import datetime as dt
import meta

if meta.unified():
    info = meta.token_info()
    if not info.get("is_valid"): raise SystemExit("The Instagram token no longer works. Generate a new one in the Meta dashboard.")
    end = info.get("expires_at") or 0
    left = (dt.datetime.fromtimestamp(end, dt.timezone.utc) - dt.datetime.now(dt.timezone.utc)).days if end else None
    if left is not None and left < 14: raise SystemExit(f"The Instagram token ends in {left} days. Generate a new one.")
    print("Token is fine.", "It does not expire." if left is None else f"{left} days left."); raise SystemExit(0)

base = meta.base()
r = requests.get(f"{base}/refresh_access_token", timeout=60,
                 params={"grant_type": "ig_refresh_token", "access_token": os.environ["IG_TOKEN"]})
if not r.ok:
    try: msg = r.json()["error"]["message"]
    except Exception: msg = "no details"
    raise SystemExit(f"Token renewal failed ({r.status_code}): {msg}")
data = r.json()
print(f"::add-mask::{data['access_token']}")
subprocess.run(["gh", "secret", "set", "IG_TOKEN", "--repo", os.environ["GITHUB_REPOSITORY"]],
               input=data["access_token"], text=True, check=True)
print(f"Token renewed for {data['expires_in'] // 86400} days.")
