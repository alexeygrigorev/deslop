"""Sample Simple English Wikipedia (2022-03-01 dump, pre-ChatGPT) as a human-prose baseline.

Writes two JSONL files: article leads (first ~300 words, >= 150 words) and single paragraphs (60-200 words).
"""
import json, random, re, sys
import pandas as pd

src, out_docs, out_paras = sys.argv[1:4]
n = int(sys.argv[4]) if len(sys.argv) > 4 else 2000
df = pd.read_parquet(src)
rnd = random.Random(0)
idx = list(range(len(df))); rnd.shuffle(idx)
docs, paras = [], []
for i in idx:
    title, text = df.title.iloc[i], df.text.iloc[i]
    # drop list-like and section-heading lines; keep prose paragraphs
    ps = [p.strip() for p in text.split("\n") if len(p.split()) >= 25 and p.strip()[-1:] in ".!?\"'"]
    if not ps: continue
    words = " ".join(ps).split()
    if len(docs) < n and len(words) >= 150:
        lead, k = [], 0
        for p in ps:
            if k >= 300: break
            lead.append(p); k += len(p.split())
        docs.append({"id": f"sw-{df.id.iloc[i]}", "title": title, "text": "\n\n".join(lead), "words": k})
    if len(paras) < n:
        cand = [p for p in ps if 60 <= len(p.split()) <= 200]
        if cand:
            p = rnd.choice(cand)
            paras.append({"id": f"swp-{df.id.iloc[i]}", "title": title, "text": p, "words": len(p.split())})
    if len(docs) >= n and len(paras) >= n: break
for path, rows in ((out_docs, docs), (out_paras, paras)):
    with open(path, "w", encoding="utf-8") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(len(df), "articles;", len(docs), "leads;", len(paras), "paragraphs")
