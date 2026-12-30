"""Fixed rules. These run in code, so the AI cannot talk its way past them."""
import re
from styles import STYLES

BANNED = [
    r"\bcure[sd]?\b", r"\bguarantee", r"\bheal (?:completely|fully|overnight)", r"\bget over it\b",
    r"\byou (?:have|suffer from) (?:ptsd|depression|bpd|adhd|bipolar|an? .{0,20}disorder)",
    r"\bstop taking\b", r"\bdon'?t need (?:therapy|a therapist|medication)",
    r"\byou (?:must|have to|need to) forgive\b", r"\bcut (?:off|them off|her off|him off)\b",
    r"\bnarcissis", r"\brun away\b", r"\bkeep (?:it|this) (?:a )?secret\b", r"\bdon'?t tell\b",
    r"\bsuicid", r"\bself[- ]harm", r"\bkill\b", r"\boverdose", r"\bdm (?:me|us)\b", r"\bmessage (?:me|us)\b",
    r"\bguéri(?:r|t|son) (?:totale|complète)", r"\bautomutil", r"\bgaranti",
]
# Wording that makes a page look machine-made.
CLICHES = [
    r"[—–]", r"\bjourney\b", r"\bembrac(?:e|ing)\b", r"\bunlock", r"\btapestry\b", r"\bnavigat(?:e|ing)\b", r"\bgentle reminder\b",
    r"\byou are (?:enough|worthy|valid)\b", r"\bhealing isn'?t linear\b", r"\binner peace\b", r"\bwarrior", r"\band that'?s okay\b",
    r"\bit'?s not (?:just |about )?[^.?!\n]{2,40}[,.] it'?s\b", r"\bisn'?t (?:just |about )[^.?!\n]{2,40}[,.] it'?s\b",
    r"\byour (?:trauma|past) (?:does not|doesn'?t) define\b", r"\bdeserve to (?:heal|shine|be happy)\b", r"[\U0001F000-\U0001FAFF\u2600-\u27BF]",
]
PARENTS = re.compile(r"\b(?:mum|mom|mommy|mother|mama|dad|daddy|father|papa|parents?|mère|père|maman)(?:'?s)?\b", re.I)
BAIT = re.compile(r"\btag (?:\d+|three|two|five)\b|\bfollow for\b|\blike if\b|\bcomment \W?yes\b", re.I)
STAT = re.compile(r"\d+\s?%|\b(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+(?:in|out of)\s+"
                  r"(?:\d+|two|three|four|five|six|seven|eight|nine|ten)\b|\b(?:million|billion)\b|\bstudies\b|"
                  r"\bstudy (?:shows|finds|found)\b|\bresearch(?:ers)?\b", re.I)


CHILDHOOD = re.compile(r"childhood|trauma|\bgr[eo]w(?:ing)? up\b|\bas a (?:child|kid)\b|\bwhen (?:you|he|she|they|i) (?:was|were) (?:little|small|young|a child|a kid|\w+ years old)\b|\binner ?child", re.I)


def about_past(post):
    """Childhood, trauma or parents. The page is about life now, so these stay rare."""
    to = post.get("to", "") if post["style"] == "message" else ""
    return bool(PARENTS.search(" ".join([*post["slides"], to])) or CHILDHOOD.search(" ".join([*post["slides"], post["caption"], *post["hashtags"]])))


def problems(post, recent_hooks=()):
    out = []
    try:
        slides, cap, tags, st = post["slides"], post["caption"], post["hashtags"], STYLES[post["style"]]
        assert isinstance(cap, str) and isinstance(tags, list) and isinstance(post["alt"], str)
        assert slides and all(isinstance(s, str) and s.strip() for s in slides) and all(isinstance(t, str) for t in tags)
        assert isinstance(post.get("to", ""), str)
    except (KeyError, TypeError, AssertionError):
        return ["wrong structure"]
    if len(slides) != st["slides"]: out.append(f"the {post['style']} look needs exactly {st['slides']} slides")
    out += [f"slide {i} is over {st['max']} characters" for i, s in enumerate(slides, 1) if len(s) > st["max"]]
    if post["style"] == "dictionary" and any("\n" not in s or not 2 < len(s.split("\n")[0]) <= 11 or " " in s.split("\n")[0].strip() for s in slides):
        out.append("dictionary slides are one word of at most 11 letters, a line break, then the definition")
    if post["style"] == "list":
        rows = slides[0].split("\n")
        if len(rows) != 5 or any(r.count("|") != 1 for r in rows) or any(len(c.strip()) > (16 if k == 0 else 32) for k, r in enumerate(rows) for c in r.split("|")):
            out.append("the list needs a title row and 4 item rows, each with one |, titles up to 16 and items up to 32 characters")
    if post["style"] == "broken" and any(len(l) > 24 for l in slides[0].split("\n")): out.append("broken lines have at most 24 characters")
    if len(cap) > 700: out.append("caption is over 700 characters")
    if len(tags) > 5 or any(not re.fullmatch(r"#\w+", t) for t in tags): out.append("use up to 5 valid hashtags")
    text = "\n".join([*slides, cap, post["alt"], post.get("to", ""), *tags]).replace("’", "'")
    out += [f"banned wording: '{m.group(0)}'" for p in BANNED if (m := re.search(p, text, re.I))]
    out += [f"sounds like a cliché: '{m.group(0)}'" for p in CLICHES if (m := re.search(p, "\n".join([*slides, cap]).replace("’", "'"), re.I))]
    if BAIT.search(cap): out.append("no engagement bait")
    if re.search(r"https?://|www\.", text): out.append("no links")
    ids = post.get("sources") or []
    if STAT.search(text) and not ids: out.append("a statistic or research claim has no source number")
    if any(not isinstance(i, int) or not 1 <= i <= 10 for i in ids): out.append("unknown source number")
    if slides[0].strip().lower() in {h.strip().lower() for h in recent_hooks}: out.append("hook was used recently")
    return out
