"""Make SFT pairs: turn low-slop human texts into AI-sounding drafts with a local model.

The pair is (sloppy draft -> original human text). Facts match by construction.
Usage: python slopify.py --url http://localhost:8001/v1 --model qwen35-9b \
    --inputs ../data/human/targets.jsonl --out ../data/pairs/sft.jsonl [--limit N]
"""
import argparse
import json
import random
import urllib.request
import os
from concurrent.futures import ThreadPoolExecutor, as_completed

from common import read_jsonl, slop_score, take_words, write_jsonl

STYLES = [
    "Rewrite this as a polished LinkedIn post. Make it engaging and professional.",
    "Rewrite this as a professional blog article with a clear structure, headings and a strong conclusion.",
    "Polish this text so it sounds clear, professional and well-structured.",
    "Rewrite this as an informative article for a newsletter. Make it compelling and insightful.",
    "Improve the writing of this text. Make it more engaging and impactful.",
    "Turn this into a well-organized explainer with an introduction, key points and takeaways.",
    # frontier-model habits: Alexey's real drafts come from Claude/GPT, not only small models
    "You are a world-class ghostwriter. Rewrite this as a confident, punchy post with a strong hook, "
    "short punchy lines, a bolded key insight, and a memorable closing line.",
    "Rewrite this the way a top tech writer would for a newsletter: open with a striking observation, "
    "use a few groups of three, add a 'here is the thing' turn, and end with a takeaway.",
    "Rewrite this as a thoughtful essay. Frame the core tension, contrast what people expect with what "
    "actually happens, and close by zooming out to the bigger picture.",
]
TAIL = " Keep all facts, names and numbers. Return only the rewritten text."
# --faithful: drafts must not summarize the target away, or SFT learns to invent details
FAITHFUL_TAIL = (" Keep every specific detail of the original: every name, number, example, story, opinion and"
                 " claim, in the same order. Do not summarize, shorten or drop anything, and do not add new"
                 " facts. Change only the wording and style. Return only the rewritten text.")


def call(url, model, text, instruction, seed, tail=TAIL):
    body = {
        "model": model,
        "messages": [{"role": "user", "content": instruction + tail + "\n\n" + text}],
        "temperature": 0.8,
        "max_tokens": 1500,
        "seed": seed,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    req = urllib.request.Request(
        url + "/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            return json.load(r)["choices"][0]["message"]["content"].strip()
    except Exception as e:  # one failed request should not kill a long run
        print("request failed:", e)
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=32)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--min-draft-slop", type=float, default=0.5)
    ap.add_argument("--no-score", action="store_true",
                    help="skip CPU scoring; score later with gpu_score.py --field draft")
    ap.add_argument("--faithful", action="store_true", help="demand that drafts keep every detail")
    ap.add_argument("--style-examples", help="jsonl of real AI drafts to imitate (few-shot), field text")
    args = ap.parse_args()

    rows = read_jsonl(args.inputs)
    rng = random.Random(args.seed)
    rng.shuffle(rows)
    if args.limit:
        rows = rows[: args.limit]
    if args.style_examples:
        # imitate real frontier drafts (e.g. Claude-written writing-assistant articles), two per request
        examples = [take_words(e["text"], 300) for e in read_jsonl(args.style_examples)]
        styles = []
        for _ in rows:
            a, b = rng.sample(examples, 2)
            styles.append("Here are two texts written by an AI assistant:\n\n<example>\n" + a
                          + "\n</example>\n\n<example>\n" + b + "\n</example>\n\n"
                          "Rewrite the text below in exactly the same style: the same kind of structure, "
                          "headings, phrasing and rhythm as the examples.")
    else:
        styles = [rng.choice(STYLES) for _ in rows]
    tail = FAITHFUL_TAIL if args.faithful else TAIL
    slop_of = lambda r: r.get("slop", r.get("slop_gpu"))
    pairs, dropped = [], 0
    # --no-score: append each pair as soon as its draft arrives, so a crash late in a long run keeps the work
    done = set()
    if args.no_score and os.path.exists(args.out):
        done = {json.loads(l)["id"] for l in open(args.out, encoding="utf-8")}
    todo = [(i, r, s) for i, (r, s) in enumerate(zip(rows, styles)) if r["id"] not in done]
    out = open(args.out, "a", encoding="utf-8") if args.no_score else None
    with ThreadPoolExecutor(args.workers) as ex:
        futs = {ex.submit(call, args.url, args.model, r["text"], s, i, tail): r for i, r, s in todo}
        for fut in as_completed(futs):
            r, d = futs[fut], fut.result()
            if not d:
                dropped += 1
                continue
            if args.no_score:
                out.write(json.dumps({"id": r["id"], "source": r.get("source", ""), "kind": r.get("kind", ""),
                                      "draft": d, "target": r["text"], "target_slop": slop_of(r)},
                                     ensure_ascii=False) + "\n")
                out.flush()
                pairs.append(r["id"])
                continue
            s = slop_score(d)
            # keep only drafts that really read as AI, otherwise the pair teaches nothing
            if s < args.min_draft_slop:
                dropped += 1
                continue
            pairs.append({"id": r["id"], "source": r.get("source", ""), "draft": d, "draft_slop": s,
                          "target": r["text"], "target_slop": slop_of(r)})
    if args.no_score:
        out.close()
        print(f"{len(pairs)} new pairs ({len(done)} already in {args.out}), {dropped} dropped")
        return
    write_jsonl(args.out, pairs)
    print(f"{len(pairs)} pairs, {dropped} dropped")


if __name__ == "__main__":
    main()
