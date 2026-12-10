"""Fetch Alexey's published Substack posts (aishippingblog.com) as plain markdown-ish text and score them.

Usage: python fetch_substack.py OUT_JSONL
"""
import html
import json
import re
import statistics
import sys
import time
import urllib.request

from common import slop_score, write_jsonl

BASE = "https://aishippingblog.com/api/v1/posts"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def html_to_text(body):
    body = re.sub(r"<(script|style|figure|div class=\"captioned).*?</\1>", "", body, flags=re.S)
    body = re.sub(r"<h[1-6][^>]*>(.*?)</h[1-6]>", r"\n\n## \1\n\n", body, flags=re.S)
    body = re.sub(r"<li[^>]*>(.*?)</li>", r"\n- \1", body, flags=re.S)
    body = re.sub(r"<pre[^>]*>(.*?)</pre>", r"\n\n```\n\1\n```\n\n", body, flags=re.S)
    body = re.sub(r"</p>|<br\s*/?>", "\n\n", body)
    body = re.sub(r"<[^>]+>", "", body)
    body = html.unescape(body)
    return re.sub(r"\n{3,}", "\n\n", body).strip()


def main(out):
    # the API pages by cursor (offset is rejected) and includes body_html in the list
    posts, cursor = [], None
    while True:
        page = get(f"{BASE}?limit=50" + (f"&cursor={cursor}" if cursor else ""))
        posts += page["posts"]
        cursor = page.get("nextCursor")
        if not cursor or not page["posts"]:
            break
        time.sleep(1)
    rows = []
    for p in posts:
        body = p.get("body_html") or ""
        if not body or p.get("audience") != "everyone":
            continue
        text = html_to_text(body)
        rows.append({"id": f"substack/{p['slug']}", "title": p["title"], "date": p["post_date"][:10],
                     "text": text, "words": len(text.split()), "slop": slop_score(text)})
    write_jsonl(out, rows)
    s = [r["slop"] for r in rows]
    print(f"{len(rows)} posts, median slop {statistics.median(s):.3f}, below 0.2: {sum(v < 0.2 for v in s)}")
    for r in sorted(rows, key=lambda r: r["slop"]):
        print(f'{r["slop"]:.3f} {r["date"]} {r["words"]:5d}w {r["title"][:70]}')


if __name__ == "__main__":
    main(*sys.argv[1:])
