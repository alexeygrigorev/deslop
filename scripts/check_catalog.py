"""Validate catalog/tells.yaml and catalog/tells_for_training.jsonl.

Usage (from the deslop root): python scripts/check_catalog.py
Exits 1 and lists every problem when a check fails.
"""
import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
TELLS = ROOT / "catalog" / "tells.yaml"
TRAIN = ROOT / "catalog" / "tells_for_training.jsonl"

REQUIRED = ["id", "name", "category", "kind", "scope", "description", "detect", "source", "merged_from"]
KINDS = {"word", "phrase", "sentence-pattern", "paragraph-pattern", "structure", "formatting", "register", "content", "detector"}
SCOPES = {"posts", "emails", "pages", "articles", "all"}
DETECT = re.compile(r"^(regex|stylint:[\w-]+|llm-prompt|detector|manual)$")
ID = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def as_list(x):
    return x if isinstance(x, list) else [x]


def main():
    errors = []
    data = yaml.safe_load(TELLS.read_text(encoding="utf-8"))
    categories = set(data.get("categories") or {})
    if not categories:
        errors.append("tells.yaml: missing 'categories' map")
    tells = data.get("tells") or []
    seen = {}
    for n, t in enumerate(tells):
        where = f"tells[{n}] {t.get('id', '?')}"
        for f in REQUIRED:
            if t.get(f) in (None, "", []):
                errors.append(f"{where}: missing {f}")
        tid = t.get("id", "")
        if not ID.match(str(tid)):
            errors.append(f"{where}: id is not kebab-case")
        if tid in seen:
            errors.append(f"{where}: duplicate id (also tells[{seen[tid]}])")
        seen[tid] = n
        if t.get("category") not in categories:
            errors.append(f"{where}: unknown category {t.get('category')!r}")
        if t.get("kind") not in KINDS:
            errors.append(f"{where}: unknown kind {t.get('kind')!r}")
        sc = as_list(t.get("scope") or [])
        if not set(sc) <= SCOPES or ("all" in sc and len(sc) > 1):
            errors.append(f"{where}: bad scope {sc}")
        for d in as_list(t.get("detect") or []):
            if not DETECT.match(str(d)):
                errors.append(f"{where}: bad detect {d!r}")
        if not t.get("bad") and not t.get("pattern") and not t.get("description"):
            errors.append(f"{where}: no bad example, pattern or description")
        for f in ("bad", "good", "source", "conflicts", "merged_from", "related"):
            if f in t and not isinstance(t[f], list):
                errors.append(f"{where}: {f} must be a list")
        for r in t.get("related") or []:
            pass  # checked after all ids are known
    for t in tells:
        for r in t.get("related") or []:
            if r not in seen:
                errors.append(f"{t['id']}: related id {r!r} does not exist")

    rows = 0
    for ln, line in enumerate(TRAIN.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        rows += 1
        where = f"tells_for_training.jsonl:{ln}"
        try:
            r = json.loads(line)
        except json.JSONDecodeError as e:
            errors.append(f"{where}: invalid JSON ({e})")
            continue
        for f in ("tell_id", "category", "text", "span"):
            if not r.get(f):
                errors.append(f"{where}: missing {f}")
        if r.get("tell_id") not in seen:
            errors.append(f"{where}: unknown tell_id {r.get('tell_id')!r}")
        elif tells[seen[r["tell_id"]]]["category"] != r.get("category"):
            errors.append(f"{where}: category differs from tells.yaml")
        if r.get("span") and r.get("text") and r["span"] not in r["text"]:
            errors.append(f"{where}: span {r['span'][:60]!r} not found in text")

    if errors:
        print("\n".join(errors))
        print(f"FAIL: {len(errors)} problem(s)")
        return 1
    print(f"OK: {len(tells)} tells, {len(categories)} categories, {rows} training rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
