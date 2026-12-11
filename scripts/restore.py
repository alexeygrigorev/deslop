"""Rewrite, then put back what the model dropped and take out what it invented, then rescore.

1. Sample N rewrites of the post with the deslop model; take the lowest-slop one.
2. Diff the facts (numbers, names, links) between the post and the rewrite: missing and invented.
3. Ask the model to repair the rewrite with minimal changes (add the missing details plainly,
   remove the invented ones); sample N repairs, keep the lowest-slop one that keeps the facts.
Usage (inside deslop-slopgpu with --network=host):
  python restore.py IN.jsonl OUT.jsonl --url http://localhost:8004/v1 --model deslop-dpo-r1 [--n 4]
"""
import argparse
import json
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from common import TOKEN_FACT_RE, _is_fact, fact_keep, read_jsonl, write_jsonl
from gpu_score import GpuScorer
from rewrite import call

REPAIR = """Here is an original post and a rewrite of it. Edit the rewrite as little as possible:
- Add back these details from the original, in plain words: {missing}
- Remove these details, which are not in the original: {invented}
Keep the rewrite's wording and style everywhere else. Return only the edited rewrite.

ORIGINAL:
{orig}

REWRITE:
{rew}"""


URL_RE = re.compile(r"https?://[^\s)>\]]+")


def mask_urls(text):
    """Replace URLs with [LINK1].. so the model cannot break or invent them."""
    urls = []

    def sub(m):
        urls.append(m.group(0))
        return f"[LINK{len(urls)}]"
    return URL_RE.sub(sub, text), urls


def unmask(text, urls):
    for i, u in enumerate(urls, 1):
        text = text.replace(f"[LINK{i}]", u)
    return text


def facts(text):
    return {m.group(0).rstrip(".,") for m in TOKEN_FACT_RE.finditer(text) if _is_fact(text, m)} - {""}


def chat(url, model, prompt, temperature=0.7):
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": temperature,
            "max_tokens": 2048, "min_p": 0.05, "chat_template_kwargs": {"enable_thinking": False}}
    req = urllib.request.Request(url + "/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.load(r)["choices"][0]["message"]["content"].strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inp")
    ap.add_argument("out")
    ap.add_argument("--url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--n", type=int, default=4)
    args = ap.parse_args()
    scorer = GpuScorer()
    out = []
    for r in read_jsonl(args.inp):
        orig = r["text"]
        masked, urls = mask_urls(orig)
        with ThreadPoolExecutor(args.n) as ex:
            rews = list(ex.map(lambda _: call(args.url, args.model, masked, 0.8, {"min_p": 0.05}), range(args.n)))
        # links come back verbatim; a rewrite that drops a placeholder loses that link
        rews = [unmask(x, urls) for x in rews]
        sc = scorer.score(rews)
        fo = facts(orig)

        def diff(t):
            ft = facts(t)
            return (sorted(f for f in fo if f not in t),
                    sorted(f for f in ft - fo if not any(f in x for x in fo) and f not in orig))

        clean = [(t, s) for t, s in zip(rews, sc) if diff(t) == ([], [])]
        rew, rew_s = min(clean or list(zip(rews, sc)), key=lambda x: x[1])
        missing, invented = diff(rew)
        best, best_s = (rew, rew_s) if not (missing or invented) else (orig, scorer.score([orig])[0])
        if missing or invented:
            prompt = REPAIR.format(missing=", ".join(missing) or "none", invented=", ".join(invented) or "none",
                                   orig=orig, rew=rew)
            with ThreadPoolExecutor(args.n) as ex:
                reps = list(ex.map(lambda _: chat(args.url, args.model, prompt), range(args.n)))
            rs = scorer.score(reps)
            ok = [(t, s) for t, s in zip(reps, rs) if diff(t) == ([], [])]
            if ok:
                best, best_s = min(ok, key=lambda x: x[1])
        row = {"id": r["id"], "title": r.get("title", ""), "orig_score": round(scorer.score([orig])[0], 3),
               "rewrite_score": round(rew_s, 3), "rewrite_facts": round(fact_keep(orig, rew), 2),
               "missing": missing, "invented": invented, "clean_rewrites": len(clean),
               "final_score": round(best_s, 3), "final_facts": round(fact_keep(orig, best), 2),
               "original": orig, "rewrite": rew, "final": best}
        out.append(row)
        print(f"{row['title'][:50]:50s} {row['orig_score']:.2f} -> rewrite {row['rewrite_score']:.2f} "
              f"(facts {row['rewrite_facts']:.2f}) -> repaired {row['final_score']:.2f} (facts {row['final_facts']:.2f})",
              flush=True)
    write_jsonl(args.out, out)


if __name__ == "__main__":
    main()
