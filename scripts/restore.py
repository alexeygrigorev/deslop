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
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from common import TOKEN_FACT_RE, _is_fact, fact_keep, read_jsonl, same_fact_present, write_jsonl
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


# markdown that posts must not gain: headings, bold, * bullets, md links, backticks, quotes
MARKDOWN_RE = re.compile(r"^\s*#{1,6}\s|\*\*|__|^\s*\*\s|\[[^\]]+\]\(|`|^\s*>", re.M)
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
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=900) as r:
                return json.load(r)["choices"][0]["message"]["content"].strip()
        except Exception as e:
            print(f"repair request failed (attempt {attempt + 1}): {e}", flush=True)
            time.sleep(10 * (attempt + 1))
    return ""


def is_prose(par):
    """Paragraphs worth rewriting: enough words, not a list, heading, link or label line."""
    lines = [l.strip() for l in par.splitlines() if l.strip()]
    if not lines or len(par.split()) < 20:
        return False
    if all(l.startswith(("-", "*", "#", ">", "|")) or l[:3].rstrip(".)").isdigit() for l in lines):
        return False
    return not re.match(r"^[A-Z][\w ]{0,20}:\s", lines[0])  # "Date: ...", "Register here: ..."


def paragraph_mode(orig, scorer, args):
    """Rewrite prose paragraphs one at a time, worst first; accept a rewrite only if it keeps the
    paragraph's facts, adds none, and lowers the whole post's score."""
    pars = orig.split("\n\n")
    base = scorer.score([orig])[0]
    idx = [i for i, p in enumerate(pars) if is_prose(p)]
    # worst first: the paragraph whose removal drops the score most
    drops = scorer.score(["\n\n".join(p for j, p in enumerate(pars) if j != i) for i in idx]) if idx else []
    steps = []
    for i, _ in sorted(zip(idx, drops), key=lambda x: x[1]):
        par = pars[i]
        masked, urls = mask_urls(par)
        with ThreadPoolExecutor(args.n) as ex:
            cands = [x for x in ex.map(lambda _: call(args.url, args.model, masked, 0.8, {"min_p": 0.05}), range(args.n)) if x]
        fp = facts(par)
        good = []
        for c in cands:
            c = unmask(c, urls).strip()
            fc = facts(c)
            if c and all(same_fact_present(f, c) for f in fp) and not [
                    f for f in fc - fp if not same_fact_present(f, orig)] and not MARKDOWN_RE.search(c):
                good.append(c)
        if not good:
            steps.append({"paragraph": i, "kept": True, "reason": "no rewrite kept the facts"})
            continue
        # judge by the local window (paragraph with its neighbours): in a long text several
        # chunks score near 1.0, so one paragraph never moves the document's max-chunk score
        def window(text):
            return "\n\n".join(text if j == i else pars[j] for j in range(max(0, i - 1), min(len(pars), i + 2)))
        local_before = scorer.score([window(par)])[0]
        sc = scorer.score([window(c) for c in good])
        c, s = min(zip(good, sc), key=lambda x: x[1])
        if s < local_before - 0.03:
            steps.append({"paragraph": i, "before": round(local_before, 3), "after": round(s, 3),
                          "original": par, "rewrite": c})
            pars[i] = c
        else:
            steps.append({"paragraph": i, "kept": True, "reason": "no rewrite lowered the local score",
                          "before": round(local_before, 3)})
    final = "\n\n".join(pars)
    return final, scorer.score([final])[0], steps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inp")
    ap.add_argument("out")
    ap.add_argument("--url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--n", type=int, default=4)
    ap.add_argument("--unit", choices=["post", "paragraph"], default="post")
    args = ap.parse_args()
    scorer = GpuScorer()
    out = []
    for r in read_jsonl(args.inp):
        orig = r["text"]
        if args.unit == "paragraph":
            final, s, steps = paragraph_mode(orig, scorer, args)
            o = scorer.score([orig])[0]
            out.append({"id": r["id"], "title": r.get("title", ""), "orig_score": round(o, 3),
                        "final_score": round(s, 3), "final_facts": round(fact_keep(orig, final), 2),
                        "steps": steps, "original": orig, "final": final})
            write_jsonl(args.out, out)
            print(f"{r.get('title', '')[:50]:50s} {o:.2f} -> {s:.2f} "
                  f"({sum('rewrite' in x for x in steps)} paragraphs rewritten of {len(steps)})", flush=True)
            continue
        masked, urls = mask_urls(orig)
        with ThreadPoolExecutor(args.n) as ex:
            rews = list(ex.map(lambda _: call(args.url, args.model, masked, 0.8, {"min_p": 0.05}), range(args.n)))
        # links come back verbatim; a rewrite that drops a placeholder loses that link
        rews = [unmask(x, urls) for x in rews if x] or [orig]  # failed requests come back empty
        sc = scorer.score(rews)
        fo = facts(orig)

        def diff(t):
            ft = facts(t)
            # same fact in another form ("two" vs "2", "memory" vs "Memory") is not missing or invented
            return (sorted(f for f in fo if not same_fact_present(f, t)),
                    sorted(f for f in ft - fo if not same_fact_present(f, orig)))

        clean = [(t, s) for t, s in zip(rews, sc) if diff(t) == ([], [])]
        rew, rew_s = min(clean or list(zip(rews, sc)), key=lambda x: x[1])
        missing, invented = diff(rew)
        best, best_s = (rew, rew_s) if not (missing or invented) else (orig, scorer.score([orig])[0])
        if missing or invented:
            prompt = REPAIR.format(missing=", ".join(missing) or "none", invented=", ".join(invented) or "none",
                                   orig=orig, rew=rew)
            with ThreadPoolExecutor(args.n) as ex:
                reps = [x for x in ex.map(lambda _: chat(args.url, args.model, prompt), range(args.n)) if x] or [orig]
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
        write_jsonl(args.out, out)  # save after each post
        print(f"{row['title'][:50]:50s} {row['orig_score']:.2f} -> rewrite {row['rewrite_score']:.2f} "
              f"(facts {row['rewrite_facts']:.2f}) -> repaired {row['final_score']:.2f} (facts {row['final_facts']:.2f})",
              flush=True)
    write_jsonl(args.out, out)


if __name__ == "__main__":
    main()
