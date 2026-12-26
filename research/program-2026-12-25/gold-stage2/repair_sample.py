#!/usr/bin/env python3
"""Length-repair sampling on pgx2: base Qwen with an explicit length instruction.
Usage (on pgx2): repair_sample.py IN.jsonl OUT.jsonl  (IN rows: {id, text, words})"""
import json, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

URL, MODEL = "http://localhost:8006/v1", "qwen35-9b"
SYSTEM = ("You rewrite drafts in Alexey Grigorev's voice. Keep every fact, name, number, "
          "link and code block from the draft. Do not add facts. Short plain sentences mixed "
          "with longer ones, no hype, no marketing words, no em or en dashes. Return only the rewritten text.")

def call(row, i):
    words = row["words"]
    user = (f"Rewrite the draft below. Keep it close to {words} words: do not expand it and "
            f"do not summarize it.\n\n{row['text']}")
    body = {"model": MODEL, "messages": [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": user}], "temperature": 0.7, "max_tokens": 2048,
            "chat_template_kwargs": {"enable_thinking": False}}
    req = urllib.request.Request(URL + "/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    for a in range(3):
        try:
            with urllib.request.urlopen(req, timeout=900) as r:
                out = json.load(r)["choices"][0]["message"]["content"].strip()
            return {"id": row["id"], "sample": 100 + i, "model": "qwen-repair",
                    "input": row["text"], "output": out,
                    "len_ratio": round(len(out.split()) / max(1, words), 2)}
        except Exception:
            time.sleep(10 * (a + 1))
    return None

rows = [json.loads(l) for l in open(sys.argv[1])]
jobs = [(r, i) for r in rows for i in range(6)]
with ThreadPoolExecutor(16) as ex:
    outs = [o for o in ex.map(lambda j: call(*j), jobs) if o]
with open(sys.argv[2], "w") as f:
    for o in outs:
        f.write(json.dumps(o, ensure_ascii=False) + "\n")
print("repair samples:", len(outs))
