"""Append-only comment log shared by the review app and export.py (no third-party deps).

Each line of data_gold/comments.jsonl is one event: {"event": "create"|"edit"|"delete", "id", ...}.
Edits carry the full record; the latest event for an id wins; a delete removes the comment.
"""
import json
import threading
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DEFAULT_COMMENTS = REPO / "data_gold" / "comments.jsonl"
DEFAULT_SETS = Path(__file__).resolve().parent / "sets"

LABELS = {
    "good": "good",
    "bad": "bad",
    "tell": "tell",
    "missed": "missed slop",
    "nonsense": "makes no sense",
    "boring": "too boring / transactional",
    "dropped": "dropped content",
    "invented": "invented",
    "markdown": "markdown",
    "keep_original": "keep original",
    "other": "other",
}
FIELDS = ["id", "set", "doc_id", "version", "paragraph", "target", "start", "end", "span",
          "label", "note", "fix", "created_at", "updated_at"]

_lock = threading.Lock()


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def read_events(path=DEFAULT_COMMENTS):
    path = Path(path)
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def current(path=DEFAULT_COMMENTS):
    """Live comments: latest event per id wins, deletes drop the id. Order of first creation."""
    state = {}
    for ev in read_events(path):
        if ev.get("event") == "delete":
            state.pop(ev["id"], None)
        else:
            state[ev["id"]] = {k: ev.get(k) for k in FIELDS}
    return list(state.values())


def append(event, path=DEFAULT_COMMENTS):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(event, ensure_ascii=False, separators=(", ", ": "))
    with _lock, open(path, "a", encoding="utf-8", newline="\n") as f:
        f.write(line + "\n")


def load_sets(sets_dir=DEFAULT_SETS):
    out = {}
    for p in sorted(Path(sets_dir).glob("*.jsonl")):
        out[p.stem] = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    return out
