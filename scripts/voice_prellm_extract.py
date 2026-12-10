"""Extract Alexey's pre-LLM (before Dec 2022) public writing from git history.

Run locally (needs the clones in ../prellm_src). Writes ../prellm_candidates.jsonl
(unscored); voice_prellm_score.py scores it on pgx2.

A markdown file counts as his only if every commit touching it up to the
snapshot commit is authored by Alexey Grigorev. DTC blog posts must list
alexeygrigorev as the only author. Code blocks, images, tables and HTML are
dropped; remaining prose is chunked like the substack chunks.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from voice_substack_chunks import chunk_post  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent / "prellm_src"
OUT = Path(__file__).resolve().parent.parent / "prellm_candidates.jsonl"
CUTOFF = "2022-12-01"
REPOS = {
    "machine-learning-zoomcamp": "github.com/DataTalksClub/machine-learning-zoomcamp",
    "data-engineering-zoomcamp": "github.com/DataTalksClub/data-engineering-zoomcamp",
    "mlops-zoomcamp": "github.com/DataTalksClub/mlops-zoomcamp",
    "mlbookcamp-page": "github.com/alexeygrigorev/mlbookcamp-page",
    "data-analytics-interviews": "github.com/DataTalksClub/data-analytics-interviews",
    "datatalksclub.github.io": "github.com/DataTalksClub/datatalksclub.github.io",
}


def git(repo, *args):
    return subprocess.run(["git", "-C", str(ROOT / repo), *args], capture_output=True,
                          text=True, encoding="utf-8", errors="replace", check=True).stdout


def clean(text):
    text = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S)
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\{%.*?%\}|\{\{.*?\}\}", "", text, flags=re.S)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    lines = [l for l in text.split("\n") if not l.lstrip().startswith("|")]
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def prose_words(text):
    """Words in paragraphs that are sentences, not link lists or headings."""
    n = 0
    for p in text.split("\n\n"):
        p = p.strip()
        if p.startswith("#"):
            continue
        lines = [l for l in p.split("\n") if l.strip()]
        if lines and all(re.match(r"\s*([-*+]|\d+\.)\s", l) for l in lines):
            if sum(len(l.split()) for l in lines) / len(lines) < 8:
                continue
        n += len(p.split())
    return n


def is_alexey(name):
    return "grigorev" in name.lower() or "grigoriev" in name.lower()


def main():
    rows = []
    for repo, url in REPOS.items():
        snap = git(repo, "rev-list", "-1", f"--before={CUTOFF}", "HEAD").strip()
        files = [f for f in git(repo, "ls-tree", "-r", "--name-only", snap).splitlines()
                 if f.endswith(".md")]
        if repo == "datatalksclub.github.io":
            files = [f for f in files if f.startswith("_posts/")]
        for f in files:
            log = git(repo, "log", "--format=%an|%ad", "--date=short", snap, "--", f).splitlines()
            dtc = repo == "datatalksclub.github.io"  # post authorship is in front matter
            if not log or (not dtc and not all(is_alexey(l.split("|")[0]) for l in log)):
                continue
            raw = git(repo, "show", f"{snap}:{f}")
            if repo == "datatalksclub.github.io":
                m = re.search(r"^authors:\s*\[([^\]]*)\]", raw, re.M)
                if m:
                    authors = [a.strip() for a in m.group(1).split(",")]
                else:
                    m = re.search(r"^authors:\s*\n((?:\s*-\s*\S+\n)+)", raw, re.M)
                    authors = re.findall(r"-\s*(\S+)", m.group(1)) if m else []
                if authors != ["alexeygrigorev"] or "interview-with" in f:
                    continue
            text = clean(raw)
            if prose_words(text) < 120:
                continue
            date = f[7:17] if dtc else log[-1].split("|")[1]
            for i, c in enumerate(chunk_post(text)):
                if prose_words(c) < 120:
                    continue
                rows.append({"id": f"{repo}/{f}#{i}", "source": repo, "url": f"{url}/blob/{snap[:10]}/{f}",
                             "date": date, "words": len(c.split()), "text": c})
        print(repo, len(rows), file=sys.stderr)
    with open(OUT, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(len(rows), sum(r["words"] for r in rows))


if __name__ == "__main__":
    main()
