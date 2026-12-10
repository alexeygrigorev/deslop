"""Write tiny dummy SFT and DPO jsonl files (~1500 tokens per example) for smoke tests."""
import json
import random
import sys

out = sys.argv[1] if len(sys.argv) > 1 else "."
random.seed(0)
SLOP = ("In today's rapidly evolving landscape, it's important to note that leveraging robust "
        "solutions can truly unlock transformative potential. Moreover, this delves into the "
        "intricate tapestry of seamless innovation, fostering a vibrant ecosystem. ")
HUMAN = ("I tried the new setup last week. It worked for the small jobs and broke on the big "
         "one, so I went back to the old script and wrote down what failed. ")


def text(base, words):
    w = base.split()
    out = []
    while len(out) < words:
        s = w[:]
        random.shuffle(s)
        out.extend(s)
    paras = [" ".join(out[i:i + 60]) + "." for i in range(0, words, 60)]
    return "\n\n".join(paras)


with open(f"{out}/sft_dummy.jsonl", "w") as f, open(f"{out}/dpo_dummy.jsonl", "w") as g:
    for i in range(50):
        draft = text(SLOP, 520)
        f.write(json.dumps({"input": draft, "target": text(HUMAN, 520)}) + "\n")
        g.write(json.dumps({"prompt": draft, "chosen": text(HUMAN, 450),
                            "rejected": text(SLOP, 450)}) + "\n")
print("ok")
