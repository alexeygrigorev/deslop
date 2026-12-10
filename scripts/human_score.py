"""Score candidate texts with stylint's slop detector (common.slop_score) in parallel.

Usage: python human_score.py IN.jsonl OUT.jsonl [--procs P] [--threads T] [--limit N]
Each worker loads its own ONNX engine with T intra-op threads. OUT gets the input
row plus "slop"; ids already in OUT are skipped, so the run can be resumed.
"""
import argparse
import json
import os
import sys
import time
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

THREADS = 1


def _init(threads):
    import onnxruntime as ort

    base = ort.SessionOptions

    class Opts(base):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            self.intra_op_num_threads = threads
            self.inter_op_num_threads = 1

    ort.SessionOptions = Opts
    import common

    common.slop_score("warm up the engine")


def _score(row):
    import common

    row["slop"] = common.slop_score(row["text"])
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inp")
    ap.add_argument("out")
    ap.add_argument("--procs", type=int, default=10)
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    done = set()
    if os.path.exists(args.out):
        with open(args.out, encoding="utf-8") as f:
            done = {json.loads(l)["id"] for l in f if l.strip()}
    rows = []
    with open(args.inp, encoding="utf-8") as f:
        for l in f:
            r = json.loads(l)
            if r["id"] not in done:
                rows.append(r)
    if args.limit:
        rows = rows[: args.limit]
    print(f"to score {len(rows)} (already {len(done)})", flush=True)

    t0 = time.time()
    with Pool(args.procs, initializer=_init, initargs=(args.threads,)) as pool, \
            open(args.out, "a", encoding="utf-8") as out:
        t1 = time.time()
        words = 0
        for i, r in enumerate(pool.imap_unordered(_score, rows, chunksize=4), 1):
            out.write(json.dumps(r, ensure_ascii=False) + "\n")
            words += r["words"]
            if i % 2000 == 0 or i == len(rows):
                out.flush()
                dt = time.time() - t1
                print(f"{i}/{len(rows)} {i/dt:.1f} texts/s {words/dt:.0f} words/s", flush=True)
    dt = time.time() - t1
    print(f"done: load {t1-t0:.1f}s, score {dt:.1f}s, {len(rows)/max(dt,1e-9):.1f} texts/s, "
          f"procs={args.procs} threads={args.threads}", flush=True)


if __name__ == "__main__":
    main()
