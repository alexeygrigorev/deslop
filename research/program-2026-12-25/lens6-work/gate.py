import re, sys
src = open('lens5-work/t1-rewrite.md').read()
def links(t): return re.findall(r'\[[^\]]+\]\([^)]+\)', t)
def math(t): return re.findall(r'\$[^$]+\$', t)
sl, sm = links(src), math(src)
for f in sys.argv[1:]:
    t = open(f).read()
    l, m = links(t), math(t)
    items = re.findall(r'^\d\.', t, re.M)
    print(f"{f}: links {len(l)}/6 {'OK' if l==sl else 'MISMATCH '+str(l)} | math {len(m)}/4 {'OK' if m==sm else 'MISMATCH '+str(m)} | list items {len(items)}")
