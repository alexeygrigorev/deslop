"""Rewrite eval inputs with an OpenAI-compatible endpoint and score the outputs.

Usage: python rewrite.py --url http://localhost:8001/v1 --model qwen35-9b \
    --inputs ../data/eval/inputs.jsonl --out ../runs/baseline-qwen.jsonl --n 4
"""
import argparse
import json
import statistics
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from common import read_jsonl, slop_score, write_jsonl

SYSTEM = """You rewrite drafts in Alexey Grigorev's voice. Alexey is a software engineer who runs DataTalks.Club and writes about AI engineering for practitioners.

Keep every fact, name, number, link and code block from the draft. Do not add facts.
Write the way he writes: first person where it fits, short plain sentences mixed with longer ones, concrete details, no hype, no marketing words, no em or en dashes, no rhetorical "It's not X, it's Y". Do not summarize at the end. Keep markdown headings and lists only where the draft needs them.
Return only the rewritten text."""


def call(url, model, text, temperature, extra):
    body = {
        "model": model,
        "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}],
        "temperature": temperature,
        "max_tokens": 2048,
        "chat_template_kwargs": {"enable_thinking": False},
        **extra,
    }
    req = urllib.request.Request(
        url + "/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}
    )
    # a shared, overloaded server can time out; one slow request must not kill a long run
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=900) as r:
                return json.load(r)["choices"][0]["message"]["content"].strip()
        except Exception as e:
            print(f"request failed (attempt {attempt + 1}): {e}", flush=True)
            time.sleep(10 * (attempt + 1))
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=4)
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--extra", default="{}", help="extra sampling params as JSON")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--no-score", action="store_true", help="skip CPU scoring; use gpu_score.py --field output")
    args = ap.parse_args()
    extra = json.loads(args.extra)

    rows = read_jsonl(args.inputs)
    jobs = [(r, i) for r in rows for i in range(args.n)]
    # generate in batches and save after each, so a crash keeps the finished part
    outs, part = [], args.out + ".partial"
    with ThreadPoolExecutor(args.workers) as ex:
        for b in range(0, len(jobs), 500):
            batch = jobs[b:b + 500]
            outs += list(ex.map(lambda j: call(args.url, args.model, j[0]["text"], args.temperature, extra), batch))
            write_jsonl(part, [{"id": r["id"], "sample": i, "output": o} for (r, i), o in zip(jobs, outs)])

    results = []
    for (r, i), out in zip(jobs, outs):
        if not out:
            continue
        results.append({"id": r["id"], "source": r.get("source", ""), "sample": i, "input_slop": r.get("input_slop"), "input": r["text"],
                        "output": out, "slop": None if args.no_score else slop_score(out),
                        "len_ratio": round(len(out.split()) / max(1, len(r["text"].split())), 2)})
    write_jsonl(args.out, results)
    if args.no_score:
        return

    first = [x["slop"] for x in results if x["sample"] == 0]
    best = {}
    for x in results:
        best[x["id"]] = min(best.get(x["id"], 9), x["slop"])
    best = list(best.values())
    for name, s in (("single", first), (f"best-of-{args.n}", best)):
        print(f"{args.model} {name}: mean {statistics.mean(s):.3f} median {statistics.median(s):.3f} "
              f"below 0.2: {sum(v < 0.2 for v in s)}/{len(s)}")


if __name__ == "__main__":
    main()
