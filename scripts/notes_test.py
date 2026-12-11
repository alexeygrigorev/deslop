"""Test the two-step route: extract plain notes from the draft, then write fresh text from the notes.

The writer never sees the draft's wording, so it cannot copy its sentence patterns.
Usage: python notes_test.py --notes-url URL --notes-model M --writer-url URL --writer-model M \
    --inputs IN.jsonl --out OUT.jsonl [--limit 10] [--n 4]
"""
import argparse
import json
import statistics
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from common import fact_keep, read_jsonl, slop_score, write_jsonl
from rewrite import call

NOTES_PROMPT = ("Extract every fact from this text as short plain notes, one per line, starting with '- '. "
                "Keep every name, number, link, example, opinion and step, in order. No adjectives, no style, "
                "no headings, no commentary. Write the notes in first person where the text does.\n\n")


def notes(url, model, text):
    body = {"model": model, "messages": [{"role": "user", "content": NOTES_PROMPT + text}],
            "temperature": 0.2, "max_tokens": 1500, "chat_template_kwargs": {"enable_thinking": False}}
    req = urllib.request.Request(url + "/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.load(r)["choices"][0]["message"]["content"].strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--notes-url", required=True)
    ap.add_argument("--notes-model", required=True)
    ap.add_argument("--writer-url", required=True)
    ap.add_argument("--writer-model", required=True)
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--n", type=int, default=4)
    args = ap.parse_args()
    extra = {"min_p": 0.05}
    rows = read_jsonl(args.inputs)[: args.limit]

    def run(r):
        nt = notes(args.notes_url, args.notes_model, r["text"])
        outs = [call(args.writer_url, args.writer_model, nt, 0.8, extra) for _ in range(args.n)]
        scored = [(slop_score(o), fact_keep(r["text"], o), o) for o in outs]
        best = min(scored, key=lambda c: c[0])
        return {"id": r["id"], "input_slop": r.get("input_slop"), "notes": nt, "notes_facts": fact_keep(r["text"], nt),
                "best_slop": best[0], "best_facts": best[1], "single_slop": scored[0][0], "output": best[2]}

    with ThreadPoolExecutor(10) as ex:
        res = list(ex.map(run, rows))
    write_jsonl(args.out, res)
    for r in res:
        print(f"{r['id']}: {r['input_slop']:.3f} -> single {r['single_slop']:.3f}, best {r['best_slop']:.3f}, "
              f"notes facts {r['notes_facts']:.2f}, output facts {r['best_facts']:.2f}")
    b = [r["best_slop"] for r in res]
    print(f"best-of-{args.n} median {statistics.median(b):.3f}, below 0.2: {sum(v < 0.2 for v in b)}/{len(b)}, "
          f"facts median {statistics.median(r['best_facts'] for r in res):.2f}")


if __name__ == "__main__":
    main()
