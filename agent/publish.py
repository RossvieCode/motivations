"""Three times a day: publish the next post, or a backup post from the bank."""
import datetime as dt, os, sys, time
import requests
import checks, meta, music
from styles import STYLES
from common import BANK, LOG, POSTS, ROOT, SLOTS, THEMES, caption, load, now, save, today

BASE = meta.base()
WAIT = float(os.getenv("POLL_SECONDS") or 30)


def ig(method, path, **params):
    params["access_token"] = os.environ["IG_TOKEN"].strip()
    r = requests.request(method, f"{BASE}/{path}", timeout=60, **({"params": params} if method == "GET" else {"data": params}))
    if not r.ok:
        # the message only: never print the URL, it can hold the token
        try: msg = r.json()["error"]["message"]
        except Exception: msg = "no details"
        raise SystemExit(f"Instagram error {r.status_code} on {path.split('/')[-1]}: {msg}")
    return r.json()


def wait(container):
    for _ in range(12):
        s = ig("GET", container, fields="status_code")["status_code"]
        if s == "FINISHED": return
        if s in ("ERROR", "EXPIRED"): raise SystemExit(f"Instagram could not process the images: {s}")
        time.sleep(WAIT)
    raise SystemExit("Instagram took too long to process the images")


def pick(day, log):
    since = (day - dt.timedelta(days=60)).isoformat()
    used = {e["folder"] for e in log if e["date"] >= since}
    ready = [POSTS / f"{day}-{n}" for n in range(1, len(SLOTS) + 1)]
    names = load(BANK / "order.json", [])
    bank = [BANK / n for n in names] + [f.parent for f in sorted(BANK.glob("*/post.json")) if f.parent.name not in names]
    hour = now().hour; fits = THEMES[0 if hour < 12 else 1 if hour < 17 else 2]
    ready += sorted(bank, key=lambda f: f.name.split("-")[0] not in fits)      # morning posts in the morning, and so on
    if os.getenv("POST"): ready = [f for f in ready if f.name == os.environ["POST"]]      # a post chosen by hand
    for f in ready:
        if not (f / "post.json").exists() or not (f / "1.jpg").exists() or f.relative_to(ROOT).as_posix() in used: continue
        if load(f / "post.json").get("on", day.isoformat()) == day.isoformat(): return f      # "on" ties a post to one date
    return None


def too_soon(day, log):
    """Never more than the day's number of posts, never ahead of the clock, and never two close together when GitHub runs late."""
    t, done = now(), sum(e["date"] == day.isoformat() for e in log)
    if done >= len(SLOTS): return f"Already posted {done} times today."
    if os.getenv("MANUAL") == "true": return None
    if done >= sum((t.hour, t.minute) >= s for s in SLOTS): return "This slot's post is already out."
    last = next((e["time"] for e in reversed(log) if e.get("time")), None)
    if last and (t - dt.datetime.fromisoformat(last)).total_seconds() < 7200: return "The last post is less than 2 hours old, so this one is skipped."
    return None


def ai_label(post):
    """Meta asks for the label on realistic AI photos and video. Text designs do not need it."""
    if not STYLES[post["style"]]["photo"]: return {}
    own = {e["name"] for e in load(ROOT / "library" / "library.json", []) if e.get("ai") is False}
    return {} if post.get("photo") in own else {"is_ai_generated": "true"}


def main():
    day, log = today(), load(LOG, [])
    why = too_soon(day, log)
    if why and os.getenv("DRY_RUN") != "true": return print(why)
    folder = pick(day, log)
    if not folder: raise SystemExit("No safe post is available today, so nothing was published.")
    post = load(folder / "post.json")
    bad = checks.problems(post)
    if bad: raise SystemExit(f"Blocked by the safety checks: {bad}")
    text, rel = caption(post), folder.relative_to(ROOT).as_posix()
    urls = [f"{os.environ['IMAGE_BASE'].rstrip('/')}/{rel}/{i+1}.jpg" for i in range(len(post["slides"]))]
    if os.getenv("DRY_RUN") == "true":
        if meta.unified(): name = meta.username()
        else: name = ig("GET", "me", fields="user_id,username").get("username")
        missing = [u for u in urls if requests.head(u, timeout=60).status_code != 200] if os.getenv("CHECK_IMAGES") == "true" else []
        if missing: raise SystemExit(f"These images cannot be loaded: {missing}")
        if meta.unified():
            for f in sorted(BANK.glob("*/post.json")):
                p = load(f)
                if not STYLES[p["style"]].get("reel"): continue
                try: print(f"Music for {f.parent.name} ({p.get('music')}):", [music.name(t) for t in music.search(p.get("music") or "calm piano instrumental")[:8]])
                except Exception as e: print(f"Music for {f.parent.name}: {e}"); break
        return print(f"Connected to @{name}.\nTEST ONLY, nothing published.\n\n" + "\n".join(post["slides"]) + f"\n\n{text}\n\n" + "\n".join(urls)
                     + ("\nWill go out as a reel." if (folder / "reel.mp4").exists() else ""))

    kind, song = "slides", None
    if meta.unified():
        uid = meta.account_id(); me = ig("GET", uid, fields="username")
    else:
        me = ig("GET", "me", fields="user_id,username"); uid = me["user_id"]
    # A crash after publishing must not cause a double post.
    recent = ig("GET", f"{uid}/media", fields="id,caption", limit=10).get("data", [])
    if not any((m.get("caption") or "").strip() == text for m in recent):
        label, main_id = ai_label(post), None
        if (folder / "reel.mp4").exists():
            track = music.pick(post, {e.get("music_id") for e in log[-30:]}) if meta.unified() else None
            for t in ([track, None] if track else [None]):
              sound = {"audio_configuration": music.config(t)} if t else {}
              try:
                main_id = ig("POST", f"{uid}/media", media_type="REELS", video_url=f"{os.environ['IMAGE_BASE'].rstrip('/')}/{rel}/reel.mp4",
                             caption=text, share_to_feed="true", thumb_offset="1500", **sound, **label)["id"]
                wait(main_id); kind = "reel"; song = t; break
              except SystemExit as e: main_id = None; print(f"The reel did not work {'with music' if t else 'at all, posting the slides instead'}. {e}")
        if main_id is None and len(urls) == 1:
            main_id = ig("POST", f"{uid}/media", image_url=urls[0], caption=text, alt_text=post["alt"], **label)["id"]; wait(main_id)
        elif main_id is None:
            kids = [ig("POST", f"{uid}/media", image_url=u, is_carousel_item="true")["id"] for u in urls]
            for k in kids: wait(k)
            main_id = ig("POST", f"{uid}/media", media_type="CAROUSEL", children=",".join(kids), caption=text, **label)["id"]; wait(main_id)
        media_id = ig("POST", f"{uid}/media_publish", creation_id=main_id)["id"]
    else: media_id = next(m.get("id") for m in recent if (m.get("caption") or "").strip() == text)
    log.append({"date": day.isoformat(), "time": now().isoformat(timespec="seconds"), "pillar": post["pillar"], "style": post["style"], "topic": post.get("topic", ""),
                "hook": post["slides"][0], "sources": post.get("sources", []), "folder": rel, "kind": kind, "media_id": media_id,
                **({"music": music.name(song), "music_id": song["audio_id"]} if song else {})})
    save(LOG, log)
    print(f"Published to @{me.get('username')}: {post['slides'][0]}")


if __name__ == "__main__":
    main()
