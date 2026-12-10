"""Fetch Alexey's Stack Exchange answers posted before Dec 2022 (unscored).

Appends to ../prellm_candidates.jsonl. Code blocks and math are dropped.
"""
import html
import json
import re
import time
import urllib.request
import gzip
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "prellm_candidates.jsonl"
USERS = {"stats": 49130, "datascience": 816, "stackoverflow": 861423}
TODATE = 1669852800  # 2022-12-01


def get(url):
    with urllib.request.urlopen(url) as r:
        data = r.read()
    return json.loads(gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data)


def to_text(body):
    body = re.sub(r"<pre.*?</pre>", "", body, flags=re.S)
    body = re.sub(r"\$\$.*?\$\$", "", body, flags=re.S)
    body = re.sub(r"\$[^$\n]+\$", "X", body)
    body = re.sub(r"<li>", "\n- ", body)
    body = re.sub(r"</p>|<br\s*/?>|</h\d>|</blockquote>", "\n\n", body)
    body = re.sub(r"<[^>]+>", "", body)
    body = html.unescape(body)
    body = re.sub(r"[ \t]+", " ", body)
    return re.sub(r"\n\s*\n+", "\n\n", body).strip()


def main():
    rows = []
    for site, uid in USERS.items():
        page = 1
        while True:
            d = get(f"https://api.stackexchange.com/2.3/users/{uid}/answers?site={site}"
                    f"&todate={TODATE}&pagesize=100&page={page}&filter=withbody")
            for a in d["items"]:
                t = to_text(a["body"])
                rows.append({"id": f"se/{site}/{a['answer_id']}", "source": f"stackexchange-{site}",
                             "url": f"https://{site}.stackexchange.com/a/{a['answer_id']}".replace(
                                 "stackoverflow.stackexchange.com", "stackoverflow.com"),
                             "date": time.strftime("%Y-%m-%d", time.gmtime(a["creation_date"])),
                             "score_votes": a["score"], "words": len(t.split()), "text": t})
            print(site, page, len(rows), d.get("quota_remaining"))
            if not d.get("has_more"):
                break
            page += 1
            time.sleep(d.get("backoff", 0) + 0.5)
    with open(OUT, "a", encoding="utf-8") as fh:
        for r in rows:
            if r["words"] >= 120:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("answers", len(rows), ">=120 words", sum(r["words"] >= 120 for r in rows))


if __name__ == "__main__":
    main()
