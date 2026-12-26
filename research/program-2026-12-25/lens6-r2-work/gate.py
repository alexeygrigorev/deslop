#!/usr/bin/env python3
"""Deterministic gates for lens6-r2 samples of t1-rewrite.md.

Checks, per sample:
- numbered list intact: exactly 6 items, numbered 1..6 in order
- all 6 markdown links verbatim
- all math spans of the input verbatim (input carries 5 spans; brief says 4,
  gate on all 5 present in the input - stricter)
- concrete facts: required substrings (case-insensitive)
Usage: gate.py SAMPLE_FILE  -> prints JSON verdict
"""
import json
import re
import sys

LINKS = [
    "[Matrix Multiplication](Matrix_Multiplication)",
    "[Matrix-Matrix Multiplication](Matrix-Matrix_Multiplication)",
    "[Singular Value Decomposition](Singular_Value_Decomposition)",
    "[Outer Product](Outer_Product)",
    "[Gram Matrices](Gram_Matrices)",
    "[Linear Independence](Linear_Independence)",
]

MATH = [
    r"$c_{ij} = \sum_k a_{ik} b_{kj}$",
    r"$A = U \Sigma V^T$",
    r"$A = \mathbf u \mathbf v^T$",
    r"$a_{ij} = u_i v_j$",
    r"$G = A^T A$",
]

FACTS = {
    "entry formula": ["c_{ij}"],
    "five ways: row by column": ["row by column"],
    "five ways: column at a time": ["column at a time"],
    "five ways: row at a time": ["row at a time"],
    "five ways: outer products": ["outer product"],
    "five ways: in blocks": ["block"],
    "property: associative": ["associative"],
    "property: distributive": ["distributive"],
    "property: not commutative": ["not commutative", "non-commutative", "noncommutative"],
    "stepper": ["stepper"],
    "rank-1 (SVD approximations/terms)": ["rank-1", "rank 1"],
    "reconstruction check": ["reconstruction"],
    "pairwise products": ["pairwise"],
    "Gram: symmetric": ["symmetric"],
    "Gram: positive definite": ["positive definite"],
    "square roots of eigenvalues": ["square root", "eigenvalue"],
    "independence: trivial combination": ["trivial combination"],
    "rank condition: rank equals number of vectors": ["rank equals the number of vectors",
                                                       "rank is equal to the number of vectors",
                                                       "rank equals the number of columns",
                                                       "full column rank"],
}


def gate(text: str) -> dict:
    fails = []
    # list structure
    items = re.findall(r"(?m)^\s*(\d+)\.\s", text)
    if items != ["1", "2", "3", "4", "5", "6"]:
        fails.append(f"list: expected items 1..6 in order, found {items}")
    # links
    for lnk in LINKS:
        if lnk not in text:
            fails.append(f"link missing: {lnk}")
    # math spans
    for m in MATH:
        if m not in text:
            fails.append(f"math missing: {m}")
    # facts
    low = text.lower()
    for name, variants in FACTS.items():
        if not any(v in low for v in variants):
            fails.append(f"fact missing: {name}")
    return {"pass": not fails, "fails": fails}


if __name__ == "__main__":
    text = open(sys.argv[1], encoding="utf-8").read()
    print(json.dumps(gate(text), indent=1))
