import json, re, sys

p = r"D:\Mau\WorkSpace\uncensored\llama-chain\nodes-dump.json"
nodes = json.load(open(p, encoding="utf-8"))
print("total nodes", len(nodes))

# distinct name stems: strip trailing -<number> and " (xxx)" suffixes
from collections import Counter

stems = Counter()
for n in nodes:
    nm = n["name"]
    st = re.sub(r"-\d+$", "", nm)
    st = re.sub(r" \(.*\)$", "", st)
    stems[st] += 1

print("distinct stems", len(stems))

def interesting(nm):
    low = nm.lower()
    return any(k in low for k in ("hc", "hyper", "resid", "l_out", "out-", "embd", "inp"))

cands = sorted({n["name"] for n in nodes if interesting(n["name"])})
print("interesting count", len(cands))
for c in cands[:200]:
    # find first node declaration with this name to show dims
    for n in nodes:
        if n["name"] == c:
            print(f"{c}  ne={n['ne']} op={n['op']} type={n['type']}")
            break

print("---- 2048-wide tensors ----")
w = [n for n in nodes if n["ne"][0] == 2048 or n["ne"][1] == 2048]
print("count", len(w))
seen = set()
for n in w:
    base = re.sub(r"-\d+$", "", n["name"])
    if base in seen:
        continue
    seen.add(base)
    print(f"{n['name']} ne={n['ne']} op={n['op']}")

print("---- stem list top 120 ----")
for st, c in stems.most_common(120):
    print(f"{c:5d} {st}")
