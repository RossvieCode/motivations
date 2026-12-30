"""Weekly: renew the Instagram token (it lasts 60 days) and store it back in GitHub Secrets."""
import os, subprocess
import requests

base = (os.getenv("IG_BASE") or "https://graph.instagram.com").rstrip("/")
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
