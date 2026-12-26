#!/usr/bin/env python3
"""Compare link targets and $...$ math spans between an input and a rewrite output."""
import re, sys
from collections import Counter

def extract(path):
    t = open(path, encoding="utf-8").read()
    links = re.findall(r"\]\(([^)]+)\)", t)
    spans = re.findall(r"\$\$.+?\$\$", t, flags=re.S)
    t2 = re.sub(r"\$\$.+?\$\$", "", t, flags=re.S)
    spans += re.findall(r"\$[^$\n]+?\$", t2)
    return Counter(links), Counter(spans)

for pair in sys.argv[1:]:
    inp, outp = pair.split(":")
    li, si = extract(inp)
    lo, so = extract(outp)
    print(f"== {inp} -> {outp}")
    print(f"   links: in={sum(li.values())} out={sum(lo.values())} lost={list((li-lo).elements())} added={list((lo-li).elements())}")
    print(f"   math : in={sum(si.values())} out={sum(so.values())} lost={list((si-so).elements())} added={list((so-si).elements())}")
