# /// script
# requires-python = ">=3.10"
# dependencies = ["fastapi>=0.110", "uvicorn>=0.29"]
# ///
"""Local review app for deslop outputs: read versions side by side, leave comments for training.

Run: uv run --project review review   (or: uv run review/app.py)
Options: --port 8765 --no-browser --comments PATH --sets DIR
"""
import argparse
import socket
import sys
import threading
import uuid
import webbrowser
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))

import uvicorn  # noqa: E402
from fastapi import FastAPI, HTTPException  # noqa: E402
from fastapi.responses import FileResponse  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402
from pydantic import BaseModel  # noqa: E402

import comments_store as store  # noqa: E402

STATIC = Path(__file__).resolve().parent / "static"
CFG = {"comments": store.DEFAULT_COMMENTS, "sets": store.DEFAULT_SETS}

app = FastAPI(title="deslop review")


class CommentIn(BaseModel):
    set: str
    doc_id: str
    version: Optional[str] = None
    paragraph: Optional[int] = None
    start: Optional[int] = None
    end: Optional[int] = None
    label: str
    note: str = ""
    fix: str = ""


class CommentEdit(BaseModel):
    label: Optional[str] = None
    note: Optional[str] = None
    fix: Optional[str] = None


def find_doc(set_name, doc_id):
    rows = store.load_sets(CFG["sets"]).get(set_name)
    if rows is None:
        raise HTTPException(404, f"no set {set_name}")
    for r in rows:
        if r["id"] == doc_id:
            return r
    raise HTTPException(404, f"no doc {doc_id} in {set_name}")


def par_offsets(text):
    """[start, end) of each blank-line-separated paragraph, same split as restore.py."""
    out, pos = [], 0
    for p in text.split("\n\n"):
        out.append((pos, pos + len(p)))
        pos += len(p) + 2
    return out


def doc_par_offsets(doc, version, text):
    """Paragraph offsets in one version: from the set's aligned paragraphs when present."""
    if doc.get("paragraphs") and version in ("before", "after"):
        return [(p[f"{version}_start"], p[f"{version}_start"] + len(p[version])) for p in doc["paragraphs"]]
    return par_offsets(text)


def resolve(c: CommentIn):
    """Check the anchor against the document and fill span/target from the text itself."""
    if c.label not in store.LABELS:
        raise HTTPException(400, f"label must be one of {list(store.LABELS)}")
    doc = find_doc(c.set, c.doc_id)
    versions = {v["name"]: v["text"] for v in doc["versions"]}
    rec = c.model_dump()
    if c.version is not None and c.version not in versions:
        raise HTTPException(400, f"version must be one of {list(versions)}")
    if c.start is not None or c.end is not None:
        if c.version is None or c.start is None or c.end is None:
            raise HTTPException(400, "a span needs version, start and end")
        text = versions[c.version]
        if not (0 <= c.start < c.end <= len(text)):
            raise HTTPException(400, "span offsets out of range")
        rec["span"], rec["target"] = text[c.start:c.end], "span"
    elif c.paragraph is not None:
        if c.version is None:
            raise HTTPException(400, "a paragraph comment needs a version")
        offs = doc_par_offsets(doc, c.version, versions[c.version])
        if not 0 <= c.paragraph < len(offs):
            raise HTTPException(400, "paragraph out of range")
        rec["start"], rec["end"] = offs[c.paragraph]
        rec["span"], rec["target"] = versions[c.version][rec["start"]:rec["end"]], "paragraph"
    else:
        if c.version is None:
            raise HTTPException(400, "a verdict needs a version")
        rec["span"], rec["target"] = None, "version"
    if rec["target"] == "span" and c.paragraph is None and doc.get("kind") == "long":
        for i, (s, e) in enumerate(doc_par_offsets(doc, c.version, versions[c.version])):
            if s <= c.start < e + 2:
                rec["paragraph"] = i
                break
    return rec


@app.get("/api/sets")
def list_sets():
    live = store.current(CFG["comments"])
    out = []
    for name, rows in store.load_sets(CFG["sets"]).items():
        kinds = sorted({r.get("kind", "post") for r in rows})
        out.append({"name": name, "docs": len(rows), "kind": "/".join(kinds),
                    "comments": sum(c["set"] == name for c in live)})
    return out


@app.get("/api/sets/{name}")
def get_set(name: str):
    rows = store.load_sets(CFG["sets"]).get(name)
    if rows is None:
        raise HTTPException(404, f"no set {name}")
    return rows


@app.get("/api/labels")
def labels():
    return store.LABELS


@app.get("/api/comments")
def list_comments(set: Optional[str] = None, doc_id: Optional[str] = None):
    return [c for c in store.current(CFG["comments"])
            if (set is None or c["set"] == set) and (doc_id is None or c["doc_id"] == doc_id)]


@app.post("/api/comments")
def create_comment(c: CommentIn):
    rec = resolve(c)
    ts = store.now()
    rec.update(id=uuid.uuid4().hex[:12], created_at=ts, updated_at=ts)
    store.append({"event": "create", **{k: rec.get(k) for k in store.FIELDS}}, CFG["comments"])
    return rec


def get_live(cid):
    for c in store.current(CFG["comments"]):
        if c["id"] == cid:
            return c
    raise HTTPException(404, f"no comment {cid}")


@app.put("/api/comments/{cid}")
def edit_comment(cid: str, e: CommentEdit):
    c = get_live(cid)
    if e.label is not None:
        if e.label not in store.LABELS:
            raise HTTPException(400, f"label must be one of {list(store.LABELS)}")
        c["label"] = e.label
    if e.note is not None:
        c["note"] = e.note
    if e.fix is not None:
        c["fix"] = e.fix
    c["updated_at"] = store.now()
    store.append({"event": "edit", **c}, CFG["comments"])
    return c


@app.delete("/api/comments/{cid}")
def delete_comment(cid: str):
    c = get_live(cid)
    store.append({"event": "delete", "id": cid, "set": c["set"], "doc_id": c["doc_id"],
                  "updated_at": store.now()}, CFG["comments"])
    return {"deleted": cid}


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")


def free_port(host, port):
    """The requested port, or the next free one if something else already listens there."""
    for p in range(port, port + 20):
        with socket.socket() as sock:
            if sock.connect_ex(("127.0.0.1" if host in ("0.0.0.0", "localhost") else host, p)) != 0:
                return p
        print(f"port {p} is taken by another program, trying {p + 1}", flush=True)
    raise SystemExit(f"no free port in {port}-{port + 19}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--comments", default=str(store.DEFAULT_COMMENTS))
    ap.add_argument("--sets", default=str(store.DEFAULT_SETS))
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()
    CFG["comments"], CFG["sets"] = Path(args.comments), Path(args.sets)
    args.port = free_port(args.host, args.port)
    url = f"http://localhost:{args.port}"
    print(f"deslop review on {url}  (comments -> {CFG['comments']})", flush=True)
    if not args.no_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
