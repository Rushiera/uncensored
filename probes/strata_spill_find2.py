import os

roots = [r"C:\Users\<user>\AppData\Local\Strata"]
hits = 0
for base in roots:
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames if d not in ("__pycache__", "node_modules", "vendor", "fonts")]
        for fn in filenames:
            p = os.path.join(dirpath, fn)
            if not (fn.endswith(".py") or fn.endswith(".js") or fn.endswith(".json") or fn.endswith(".out") or fn.endswith(".err") or fn.endswith(".log") or fn.endswith(".cmd")):
                continue
            try:
                if os.path.getsize(p) > 6_000_000:
                    continue
                with open(p, "r", encoding="utf-8", errors="replace") as f:
                    for i, l in enumerate(f):
                        if "spill" in l.lower():
                            print(p, i + 1, l.rstrip()[:200]); hits += 1
                            if hits > 60: raise SystemExit
            except Exception:
                pass
print("done hits", hits)
