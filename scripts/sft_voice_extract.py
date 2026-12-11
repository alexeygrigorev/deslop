"""Extract Alexey's genuine pre-2023 written prose as SFT voice targets (sft-voice-v1).

Sources (git snapshot = last commit before 2023-01-01):
- prellm_src/* and ~/tmp/prellm_extra/* repos: markdown files; only lines that `git blame`
  attributes to Alexey count (a paragraph is kept only if all its lines are his).
- datatalksclub.github.io _posts: front matter authors == [alexeygrigorev] (no interviews).
- Stack Exchange answers (stats, datascience, stackoverflow) before 2023.
Code, front matter, HTML, tables, lists, headings, quotes and list lead-ins are dropped;
consecutive paragraphs are packed into passages of 60-250 words.
Homework files are skipped (question lists, not prose).

Usage: python sft_voice_extract.py OUT.jsonl
"""
import gzip
import html
import json
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
ROOTS = [BASE / "prellm_src", Path.home() / "tmp" / "prellm_extra"]
CUTOFF = "2023-01-01"
SKIP_PATH = re.compile(r"homework|leaderboard|cohorts/\d{4}/projects|/projects?\.md$|CHANGELOG|LICENSE|faq", re.I)
SE_USERS = {"stats": 49130, "datascience": 816, "stackoverflow": 861423}
SE_TODATE = 1672531200  # 2023-01-01
MIN_W, MAX_W = 60, 250


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout


def is_alexey(name):
    n = name.lower()
    return "grigorev" in n or "grigoriev" in n


def blame_lines(repo, snap, f):
    """Return [(is_alexey, line)] for a file at snap."""
    out = git(repo, "blame", "--line-porcelain", snap, "--", f)
    res, author = [], None
    for line in out.split("\n"):
        if line.startswith("author "):
            author = line[7:]
        elif line.startswith("\t"):
            res.append((is_alexey(author or ""), line[1:]))
    return res


LIST_RE = re.compile(r"^\s*(([-*+]|\d+[.)])\s|[^\w\s\"'(\[`*_#<!{|>-])")  # also emoji bullets


def blocks(lines):
    """Split (owner, line) pairs into paragraphs; yields (owned, text) or None for a hard break."""
    text = "\n".join(l for _, l in lines)
    owner = [o for o, _ in lines]
    # mark code fences, front matter and html comments line by line
    out, cur, cur_own = [], [], True
    in_fence = False
    in_front = len(lines) > 0 and lines[0][1].strip() == "---"
    for i, (o, l) in enumerate(lines):
        s = l.strip()
        if in_front:
            if i > 0 and s == "---":
                in_front = False
            continue
        if s.startswith("```") or s.startswith("~~~"):
            in_fence = not in_fence
            if cur:
                out.append((cur_own, cur))
            out.append(None)
            cur, cur_own = [], True
            continue
        if in_fence:
            continue
        # headings, images, html and liquid lines are dropped silently; lists, tables, quotes and
        # indented code are content we remove, so passages must not join across them
        soft = not s or s.startswith(("#", "!", "<", "{%", "{{", "---", "***", "==="))
        hard = s.startswith(("|", ">")) or LIST_RE.match(l) or (l.startswith(("    ", "\t")) and s)
        if soft or hard:
            if cur:
                out.append((cur_own, cur))
            if hard and (not out or out[-1] is not None):
                out.append(None)
            cur, cur_own = [], True
            continue
        cur.append(l)
        cur_own = cur_own and o
    if cur:
        out.append((cur_own, cur))
    return out


def clean_par(p):
    p = " ".join(x.strip() for x in p)
    p = re.sub(r"<!--.*?-->", "", p)
    p = re.sub(r"<[^>]+>", "", p)
    p = re.sub(r"\{%.*?%\}|\{\{.*?\}\}", "", p)
    p = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", p)
    p = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", p)
    p = re.sub(r"\[([^\]]+)\]\[[^\]]*\]", r"\1", p)
    p = re.sub(r"\*\*([^*]+)\*\*|__([^_]+)__", lambda m: m.group(1) or m.group(2), p)
    return re.sub(r"\s+", " ", p).strip()


def good_par(p):
    w = p.split()
    if len(w) < 3 or p.endswith(":") or "�" in p:
        return False
    if not re.search(r"[.!?)\"']$", p):
        return False
    if p.count("`") > 6 or len(re.findall(r"https?://", p)) > 2:
        return False
    if sum(1 for x in w if x == "X") > 2:  # SE math placeholders
        return False
    return True


def split_sentences(p):
    return re.split(r"(?<=[.!?])\s+(?=[A-Z])", p)


def pack(pars):
    """pars: list of cleaned paragraphs or None (break). Returns passages of MIN_W..MAX_W words."""
    res, cur = [], []

    def flush():
        if cur and MIN_W <= sum(len(x.split()) for x in cur) <= MAX_W:
            res.append("\n\n".join(cur))
        cur.clear()

    for p in pars:
        if p is None:
            flush()
            continue
        n = len(p.split())
        if n > MAX_W:
            flush()
            chunk = []
            for s in split_sentences(p):
                if chunk and len(" ".join(chunk + [s]).split()) > 200:
                    cur.append(" ".join(chunk))
                    flush()
                    chunk = []
                chunk.append(s)
            if chunk:
                cur.append(" ".join(chunk))
                flush()
            continue
        if sum(len(x.split()) for x in cur) + n > MAX_W:
            flush()
        cur.append(p)
    flush()
    return res


def repo_rows(repo):
    name = repo.name
    snap = git(repo, "rev-list", "-1", f"--before={CUTOFF}", "HEAD").strip()
    if not snap:
        return []
    url = git(repo, "remote", "get-url", "origin").strip().replace("https://", "").removesuffix(".git")
    files = [f for f in git(repo, "ls-tree", "-r", "--name-only", snap).splitlines()
             if f.lower().endswith(".md") and not SKIP_PATH.search(f)]
    dtc = name == "datatalksclub.github.io"
    if dtc:
        files = [f for f in files if f.startswith("_posts/") and "interview" not in f]
    rows = []
    for f in files:
        if dtc:
            raw = git(repo, "show", f"{snap}:{f}")
            m = re.search(r"^authors:\s*\[([^\]]*)\]", raw, re.M)
            if m:
                authors = [a.strip().strip("'\"") for a in m.group(1).split(",")]
            else:
                m = re.search(r"^authors:\s*\n((?:\s*-\s*\S+\n)+)", raw, re.M)
                authors = re.findall(r"-\s*(\S+)", m.group(1)) if m else []
            if authors != ["alexeygrigorev"]:
                continue
            lines = [(True, l) for l in raw.split("\n")]
            date = f[7:17]
        else:
            lines = blame_lines(repo, snap, f)
            if not any(o for o, _ in lines):
                continue
            date = git(repo, "log", "-1", "--format=%ad", "--date=short", snap, "--", f).strip()
        pars = []
        for b in blocks(lines):
            if b is None:
                pars.append(None)
                continue
            own, ls = b
            p = clean_par(ls)
            if own and good_par(p):
                pars.append(p)
            elif p and (not own or len(p.split()) >= 8 or p.endswith(":")):
                pars.append(None)
        for i, t in enumerate(pack(pars)):
            rows.append({"id": f"{name}/{f}#{i}", "doc": f"{name}/{f}", "source": name,
                         "url": f"{url}/blob/{snap[:10]}/{f}", "date": date,
                         "words": len(t.split()), "text": t})
    print(name, len(files), "files", len(rows), "passages", file=sys.stderr, flush=True)
    return rows


def se_get(url):
    with urllib.request.urlopen(url) as r:
        data = r.read()
    return json.loads(gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data)


def se_to_pars(body):
    body = re.sub(r"<pre.*?</pre>", "\n\n<BREAK>\n\n", body, flags=re.S)
    body = re.sub(r"<blockquote>.*?</blockquote>", "\n\n<BREAK>\n\n", body, flags=re.S)
    body = re.sub(r"<(ul|ol)>.*?</\1>", "\n\n<BREAK>\n\n", body, flags=re.S)
    body = re.sub(r"<h\d>.*?</h\d>", "\n\n<BREAK>\n\n", body, flags=re.S)
    body = re.sub(r"\$\$.*?\$\$", "\n\n<BREAK>\n\n", body, flags=re.S)
    body = re.sub(r"\$[^$\n]+\$", "X", body)
    body = re.sub(r"</p>|<br\s*/?>", "\n\n", body)
    body = re.sub(r"<(?!BREAK)[^>]+>", "", body)
    body = html.unescape(body)
    pars = []
    for p in re.split(r"\n\s*\n", body):
        p = re.sub(r"\s+", " ", p).strip()
        if not p:
            continue
        pars.append(None if p == "<BREAK>" or not good_par(p) else p)
    return pars


def se_rows():
    rows = []
    for site, uid in SE_USERS.items():
        page = 1
        while True:
            d = se_get(f"https://api.stackexchange.com/2.3/users/{uid}/answers?site={site}"
                       f"&todate={SE_TODATE}&pagesize=100&page={page}&filter=withbody")
            for a in d["items"]:
                aurl = f"https://{site}.stackexchange.com/a/{a['answer_id']}".replace(
                    "stackoverflow.stackexchange.com", "stackoverflow.com")
                for i, t in enumerate(pack(se_to_pars(a["body"]))):
                    rows.append({"id": f"se/{site}/{a['answer_id']}#{i}", "doc": f"se/{site}/{a['answer_id']}",
                                 "source": f"stackexchange-{site}", "url": aurl,
                                 "date": time.strftime("%Y-%m-%d", time.gmtime(a["creation_date"])),
                                 "words": len(t.split()), "text": t})
            if not d.get("has_more"):
                break
            page += 1
            time.sleep(d.get("backoff", 0) + 0.5)
        print(site, len(rows), file=sys.stderr, flush=True)
    return rows


LI_SHARES = Path.home() / "tmp" / "li_export" / "Shares.csv"


def li_rows():
    """Alexey's own LinkedIn posts before 2023 (data export, ShareCommentary)."""
    import csv
    if not LI_SHARES.exists():
        return []
    csv.field_size_limit(10 ** 8)
    rows = []
    for r in csv.DictReader(open(LI_SHARES, encoding="utf-8")):
        if r["Date"] >= CUTOFF or not r["ShareCommentary"].strip():
            continue
        t = r["ShareCommentary"].replace('"\n"', "\n")
        lines = []
        for l in t.split("\n"):
            l = l.strip().strip('"').strip()
            if re.fullmatch(r"(#\w+\s*)+", l):  # hashtag lines
                continue
            lines.append((True, l))
            lines.append((True, ""))  # every export line is its own paragraph
        doc = "linkedin/" + r["ShareLink"].rstrip("/").split("/")[-1]
        body = [l for _, l in lines if l]
        list_w = sum(len(l.split()) for l in body if LIST_RE.match(l))
        all_w = sum(len(l.split()) for l in body)
        if "We talked about" in t or "Agenda:" in t:
            continue  # templated podcast/event announcements
        if MIN_W <= all_w <= MAX_W and list_w <= 0.3 * all_w:
            # a whole short post is kept as written, short list lines included
            passages = ["\n\n".join(body)]
        else:
            pars = []
            for b in blocks(lines):
                if b is None:
                    pars.append(None)
                    continue
                p = clean_par(b[1])
                if good_par(p):
                    pars.append(p)
                elif p and (len(p.split()) >= 8 or p.endswith(":")):
                    pars.append(None)
            passages = pack(pars)
        for i, txt in enumerate(passages):
            rows.append({"id": f"{doc}#{i}", "doc": doc, "source": "linkedin", "url": r["ShareLink"],
                         "date": r["Date"][:10], "words": len(txt.split()), "text": txt})
    print("linkedin", len(rows), file=sys.stderr, flush=True)
    return rows


def main(out):
    rows = li_rows() if "--li-only" in sys.argv else []
    if "--li-only" in sys.argv:
        ROOTS.clear()
        globals()["se_rows"] = lambda: []
    for root in ROOTS:
        for repo in sorted(root.iterdir()):
            if (repo / ".git").exists():
                rows += repo_rows(repo)
    rows += se_rows()
    seen, uniq = set(), []
    for r in rows:
        k = r["text"][:200]
        if k not in seen:
            seen.add(k)
            uniq.append(r)
    with open(out, "w", encoding="utf-8") as fh:
        for r in uniq:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(len(uniq), "passages", sum(r["words"] for r in uniq), "words", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1])
