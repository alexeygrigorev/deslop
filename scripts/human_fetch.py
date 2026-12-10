"""Collect pre-2022 human target candidates (OpenWebText, Enron, SHP) and clean them.

Usage: python human_fetch.py OUT.jsonl [--owt N] [--enron N] [--shp N] [--owt-skip N]
Writes rows {id, source, text, words}. Cleaning follows the Cadence recipe:
no em/en dashes, no invisible unicode, no quote markers, no email headers,
no URL lines, no >250-word walls, no markup junk, 150-600 words, English.
"""
import argparse
import hashlib
import html
import os
import json
import re
import sys
import unicodedata

MIN_W, MAX_W, WALL_W = 150, 600, 250

DASH_RE = re.compile(r"[‒–—―−]|\w ?--+ ?\w|\s--+\s|\s-\s")
URL_RE = re.compile(r"https?://|www\.|\.com/|\.htm", re.I)
URL_LINE_RE = re.compile(r"^\s*(<?https?://\S+>?|www\.\S+)\s*$", re.I)
MD_LINK_RE = re.compile(r"\[([^\]]+)\]\((?:[^)]+)\)")
JUNK_RE = re.compile(r"[<>{}|\\_^~`#=*\[\]]|&[a-z]+;|&#\d+;|\(\s*\)|\.\.\.\.|!!!|\?\?\?|@\w")
BOILER_RE = re.compile(r"^\s*(also read|read more|related|advertisement|click here|follow (us|me)|share this|"
                       r"image( source)?|photo|getty|copyright|subscribe|sign up|this (article|story) (was|is)|"
                       r"you may also like|recommended|watch|listen)\b", re.I)
EDIT_LINE_RE = re.compile(r"^\s*(edit|eta|update|tl;?dr|source|sources|ps|p\.s\.)\b.{0,20}?:", re.I)
STOP = set("the of and to a in is that it for was on with as be this have are but not you".split())

# Enron: everything from the first of these lines on is a quoted/forwarded chain.
CHAIN_RE = re.compile(
    r"^\s*(-{2,}.*(original message|forwarded by|forwarded message).*"
    r"|(from|to|cc|bcc|sent|subject|date|re|fw|fwd)\s*:.*"
    r"|.*\bon \d{1,2}/\d{1,2}/\d{2,4}.*"
    r"|.*\d{1,2}/\d{1,2}/\d{2,4}\s+\d{1,2}:\d{2}.*"
    r"|.*@(enron|ect|ees|hou|na)\b.*"
    r"|.*wrote:\s*"
    r"|>.*)$",
    re.I,
)
SIG_LINE_RE = re.compile(
    r"(\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}|\bphone\b|\bfax\b|\btel\b|\bcell\b|\bpager\b|@|"
    r"smith street|houston,? tx|suite \d+|\bext\.? ?\d+|enron (north america|corp|capital)|^\s*\w+\s*$)",
    re.I,
)


def strip_invisible(text):
    text = text.replace(" ", " ").replace("\r\n", "\n").replace("\r", "\n")
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Cf")
    text = text.replace(" ", "\n").replace(" ", "\n\n")
    return text


def normalize(text):
    lines = [l.rstrip() for l in text.split("\n")]
    text = "\n".join(lines)
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"\n[ \t]+", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def unwrap(text):
    """Join hard-wrapped lines inside paragraphs (Enron bodies wrap at ~70 cols)."""
    out = []
    for para in text.split("\n\n"):
        lines = [l.strip() for l in para.split("\n") if l.strip()]
        if not lines:
            continue
        buf = lines[0]
        for prev, l in zip(lines, lines[1:]):
            # a hard-wrapped line is long; after a short line keep the break (lists, sign-offs)
            if len(prev) >= 55 and not re.match(r"^([-*•]|\d+[.)])\s", l):
                buf += " " + l
            else:
                buf += "\n" + l
        out.append(buf)
    return "\n\n".join(out)


def final_check(text):
    """Return None if the text passes, else the reason it is dropped."""
    if DASH_RE.search(text):
        return "dash"
    if URL_RE.search(text):
        return "url"
    if JUNK_RE.search(text):
        return "markup"
    words = text.split()
    n = len(words)
    if n < MIN_W:
        return "short"
    if n > MAX_W:
        return "long"
    if any(len(p.split()) > WALL_W for p in text.split("\n\n")):
        return "wall"
    non_ascii = sum(1 for c in text if ord(c) > 127)
    if non_ascii / len(text) > 0.01:
        return "nonascii"
    low = [w.lower().strip(".,;:!?\"'()") for w in words]
    if sum(w in STOP for w in low) / n < 0.15:
        return "notenglish"
    upper = sum(1 for c in text if c.isupper()) / max(1, sum(1 for c in text if c.isalpha()))
    if upper > 0.12:
        return "caps"
    lines = [l for l in text.split("\n") if l.strip()]
    if len(lines) > 4 and sum(len(l.split()) < 6 for l in lines) / len(lines) > 0.5:
        return "listy"
    return None


ASCII_DASH_RE = re.compile(r"(?<=\w)\s*--+\s*(?=\w)|(?<=\w)\s+-\s+(?=\w)")


def fix_dashes(text, max_n=3):
    """Trivial fix: up to max_n ASCII dashes between words become commas. Unicode dashes stay (dropped)."""
    n = len(ASCII_DASH_RE.findall(text))
    if 0 < n <= max_n:
        text = ASCII_DASH_RE.sub(", ", text)
    return text


def fix_quotes(text):
    # curly quotes/apostrophes and ellipsis are normal human typography; map to ASCII
    return (text.replace("’", "'").replace("‘", "'").replace("“", '"')
            .replace("”", '"').replace("…", "..."))


def clean_owt(text):
    text = fix_quotes(strip_invisible(text))
    lines = [l for l in text.split("\n") if not URL_LINE_RE.match(l) and not l.lstrip().startswith(">")]
    return normalize("\n".join(lines))


def clean_shp(text):
    text = fix_quotes(strip_invisible(html.unescape(text)))
    text = MD_LINK_RE.sub(r"\1", text)
    text = text.replace("**", "").replace("&#x200B;", "")
    lines = []
    for l in text.split("\n"):
        s = l.strip()
        if s.startswith(">") or URL_LINE_RE.match(s) or EDIT_LINE_RE.match(s):
            continue
        if re.match(r"^[-*_]{3,}$", s):
            continue
        lines.append(l)
    return normalize("\n".join(lines))


def clean_enron(body):
    text = fix_quotes(strip_invisible(body))
    kept = []
    for l in text.split("\n"):
        if CHAIN_RE.match(l):
            break
        if URL_LINE_RE.match(l):
            continue
        kept.append(l)
    # trailing signature: drop short contact-ish lines from the end
    while kept and (not kept[-1].strip() or (len(kept[-1].split()) <= 8 and SIG_LINE_RE.search(kept[-1]))):
        kept.pop()
    return unwrap(normalize("\n".join(kept)))


def h(text):
    return hashlib.md5(re.sub(r"\W+", " ", text.lower())[:400].encode()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--owt", type=int, default=25000)
    ap.add_argument("--owt-skip", type=int, default=0)
    ap.add_argument("--enron", type=int, default=20000)
    ap.add_argument("--shp", type=int, default=20000)
    ap.add_argument("--shp-min-score", type=int, default=10)
    ap.add_argument("--sources", default="owt,enron,shp")
    ap.add_argument("--shp-splits", default="train")
    ap.add_argument("--dash-fix", action="store_true", help="comma-replace <=3 ASCII dashes (enron, shp)")
    args = ap.parse_args()

    from datasets import load_dataset

    seen = set()
    stats = {}
    out = open(args.out, "a", encoding="utf-8")

    def emit(source, sid, text):
        st = stats.setdefault(source, {"kept": 0})
        reason = final_check(text)
        if reason is None:
            key = h(text)
            if key in seen:
                reason = "dup"
            else:
                seen.add(key)
        if reason:
            st[reason] = st.get(reason, 0) + 1
            return False
        st["kept"] += 1
        out.write(json.dumps({"id": f"{source}-{sid}", "source": source, "text": text,
                              "words": len(text.split())}, ensure_ascii=False) + "\n")
        return True

    sources = args.sources.split(",")

    if "owt" in sources:
        ds = load_dataset("Skylion007/openwebtext", split="train", streaming=True)
        n = 0
        for i, r in enumerate(ds):
            if i < args.owt_skip:
                continue
            raw = r["text"]
            if len(raw.split()) > 900:
                continue
            if emit("openwebtext", i, clean_owt(raw)):
                n += 1
                if n >= args.owt:
                    break
        print("owt scanned", i, stats["openwebtext"], file=sys.stderr, flush=True)

    if "enron" in sources:
        ds = load_dataset("corbt/enron-emails", split="train", streaming=True)
        n = 0
        for i, r in enumerate(ds):
            if not (r["from"] or "").endswith("@enron.com"):
                continue
            body = r["body"] or ""
            if len(body.split()) < MIN_W:
                continue
            text = clean_enron(body)
            if args.dash_fix:
                text = fix_dashes(text)
            if emit("enron", i, text):
                n += 1
                if n >= args.enron:
                    break
        print("enron scanned", i, stats["enron"], file=sys.stderr, flush=True)

    if "shp" in sources:
        import itertools
        ds = itertools.chain(*(load_dataset("stanfordnlp/SHP", split=sp, streaming=True)
                               for sp in args.shp_splits.split(",")))
        best = {}  # post_id -> (score, comment_id, text)
        for i, r in enumerate(ds):
            for side in "AB":
                score = int(r[f"score_{side}"])
                if score < args.shp_min_score:
                    continue
                cid = r[f"c_root_id_{side}"]
                pid = r["post_id"]
                if pid in best and best[pid][0] >= score:
                    continue
                text = clean_shp(r[f"human_ref_{side}"])
                if args.dash_fix:
                    text = fix_dashes(text)
                if final_check(text) is None:
                    best[pid] = (score, cid, text)
        print("shp rows", i, "posts with a candidate", len(best), file=sys.stderr, flush=True)
        n = 0
        for pid, (score, cid, text) in best.items():
            if emit("shp", f"{pid}-{cid}", text):
                n += 1
                if n >= args.shp:
                    break
        print("shp", stats.get("shp"), file=sys.stderr, flush=True)

    out.close()
    print(json.dumps(stats, indent=1), file=sys.stderr, flush=True)
    os._exit(0)  # datasets streaming threads crash on normal interpreter shutdown


if __name__ == "__main__":
    main()
