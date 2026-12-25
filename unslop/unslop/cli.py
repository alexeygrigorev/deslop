"""unslop CLI: `unslop check FILE [--json]`, `unslop fix FILE [--out OUT] [--json]`."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from . import check as chk
from . import REPO
from . import fix as fx
from . import rewrite as rw
from . import write as wr
from .remote import RemoteError


def _read(path: str) -> str:
    raw = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    return chk.normalize(raw)


def _analyze(a, text):
    return chk.analyze(text, scope=a.scope, strict=a.strict, use_stylint=not a.no_stylint, min_gain=a.min_gain,
                       local=getattr(a, "local", False))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="unslop", description="Flag and fix AI-sounding sentences (deslop).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, hlp in (("check", "score the text and list flagged sentences"),
                      ("fix", "Claude rewrites flagged sentences; gated fixes are applied"),
                      ("write", "draft a post from Alexey's own material, then check/fix rounds"),
                      ("rewrite", "rewrite each AI-sounding paragraph as normal prose, keeping all its information")):
        p = sub.add_parser(name, help=hlp)
        p.add_argument("file", help="text or markdown file, '-' for stdin" + (" (the SOURCE material)" if name == "write" else ""))
        p.add_argument("--json", action="store_true", help="machine-readable output")
        p.add_argument("--scope", choices=["posts", "articles", "emails", "pages"],
                       help="catalog scope for rule tells (default: posts, or articles for long texts)")
        p.add_argument("--strict", action="store_true", help="fixable.py --strict gates for the local rewrites (fewer flags)")
        p.add_argument("--min-gain", type=float, help="detector flag threshold (default 0.03)")
        p.add_argument("--local", action="store_true", help="score in ~60-word paragraph windows, for drafts whose whole-post score saturates near 1.0")
        p.add_argument("--no-stylint", action="store_true", help="skip stylint; catalog regex tells cover the rules")
        if name == "check":
            p.add_argument("--no-text", action="store_true", help="list only, without the marked text")
        else:
            p.add_argument("--out", help="write the result here (default: FILE.unslop.md, or FILE.<kind>.md for write)")
            p.add_argument("--model", help="Claude model for `claude -p` (default: the CLI's default)")
        if name == "fix":
            p.add_argument("--rounds", type=int, default=3, help="max highlight/fix rounds (1 = a single pass)")
        if name == "rewrite":
            p.add_argument("--kind", choices=["article", "post"], help="what the text is (default: article if > 400 words or it has headings)")
            p.add_argument("--workers", type=int, default=6, help="paragraphs rewritten in parallel")
            p.add_argument("--version", choices=sorted(rw.VERSIONS), default=rw.DEFAULT_VERSION,
                           help="v3: block by block, bold rewrite + information repair loop (default); v2: conservative rewrite; v4: whole-text rewrite that may merge, reorder and drop blocks, for raw AI drafts")
        if name == "write":
            p.add_argument("--kind", choices=list(wr.KINDS), default="linkedin")
            p.add_argument("--brief", help="what the post should do, in a sentence")
            p.add_argument("--rounds", type=int, default=3, help="max check/fix rounds")
            p.add_argument("-k", "--drafts", type=int, default=4, help="drafts to write; the lowest-scoring one that passes the gates wins")
            p.add_argument("--paragraphs", action="store_true", help="before highlighting, a paragraph best-of-3 pass on the draft (rewrites paragraphs that are not highlighted)")
            p.add_argument("--review-set", help="also append a row to review/sets/NAME.jsonl (source | draft | final)")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    text = _read(a.file)
    try:
        t0 = time.time()
        if a.cmd == "write":
            return _write(a, text, t0)
        if a.cmd == "rewrite":
            return _rewrite(a, text, t0)
        r = _analyze(a, text)
        if a.cmd == "check":
            print(json.dumps(r, ensure_ascii=False, indent=1) if a.json else chk.report(r, show_text=not a.no_text), end="")
            return 0
        opts = {"scope": a.scope, "strict": a.strict, "use_stylint": not a.no_stylint, "min_gain": a.min_gain,
                "local": a.local}
        log = (lambda m: print(m, file=sys.stderr, flush=True))
        if a.rounds <= 1:  # one pass, the old behaviour
            res = fx.fix(r, a.model)
            text_out = res["text"]
        else:
            res = fx.loop(text, a.model, a.rounds, opts, log=log, report=r, prenorm=True)
            text_out = res["text"]
        out = a.out or (("unslop-out.md" if a.file == "-" else str(Path(a.file).with_suffix("")) + ".unslop.md"))
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(text_out, encoding="utf-8", newline="\n")
        total = round(time.time() - t0, 1)
        if a.json:
            if "report" in res:
                res = {**res, "report": {k: v for k, v in res["report"].items() if k != "text"}}
            print(json.dumps({"check": r, "fix": res, "out": out, "total_sec": total}, ensure_ascii=False, indent=1))
        else:
            print(fx.diff_report(r, res) if a.rounds <= 1 else fx.loop_report(text, res), end="")
            print(f"wrote {out} (total {total}s)")
        return 0
    except (RemoteError, RuntimeError) as ex:
        print(f"unslop: {ex}", file=sys.stderr)
        return 2


def _rewrite(a, text, t0):
    log = (lambda m: print(m, file=sys.stderr, flush=True))
    kind = {"article": "article", "post": "social media post"}.get(a.kind)
    r = rw.rewrite(text, a.model, kind, a.workers, log=log, report=_analyze(a, text), version=a.version)
    r["total_sec"] = round(time.time() - t0, 1)
    out = a.out or ("unslop-rewrite.md" if a.file == "-" else str(Path(a.file).with_suffix("")) + ".rewrite.md")
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(r["text"], encoding="utf-8", newline="\n")
    Path(out).with_suffix(".json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
    else:
        print(rw.summary(r), end="")
        print(f"wrote {out} and {Path(out).with_suffix('.json')} (total {r['total_sec']}s)")
    return 0


def _write(a, source, t0):
    opts = {"scope": a.scope, "strict": a.strict, "use_stylint": not a.no_stylint, "min_gain": a.min_gain}
    log = (lambda m: print(m, file=sys.stderr, flush=True))
    r = wr.write(source, a.kind, a.brief, a.model, a.rounds, opts, log=log, k=a.drafts, par_pass=a.paragraphs)
    r["total_sec"] = round(time.time() - t0, 1)
    stem = "unslop-write" if a.file == "-" else str(Path(a.file).with_suffix(""))
    out = a.out or f"{stem}.{a.kind}.md"
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(r["post"], encoding="utf-8", newline="\n")
    Path(out).with_suffix(".json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    if a.review_set:
        sets = REPO / "review" / "sets"
        rid = f"{Path(stem).name}-{a.kind}"
        rows = []
        f = sets / f"{a.review_set}.jsonl"
        if f.exists():
            rows = [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
        rows = [x for x in rows if x["id"] != rid] + [wr.review_row(r, rid, f"{a.kind}: {Path(stem).name}")]
        f.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8", newline="\n")
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
    else:
        print(wr.summary(r), end="")
        print(f"wrote {out} and {Path(out).with_suffix('.json')} (total {r['total_sec']}s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
