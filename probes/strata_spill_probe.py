import os, re

base = r"C:\Users\<user>\AppData\Local\Strata\terminal\0.1.87\serve"
names = ["server.py", "cache_drop.py", "appendlog.py"]
for nm in names:
    p = os.path.join(base, nm)
    lines = open(p, "r", encoding="utf-8", errors="replace").readlines()
    hits = [i + 1 for i, l in enumerate(lines) if "spill" in l.lower() or "conversation" in l.lower()]
    print("=" * 15, nm, "hits", len(hits))
    for n in hits[:40]:
        print(f"{n}: {lines[n-1].rstrip()[:220]}")
