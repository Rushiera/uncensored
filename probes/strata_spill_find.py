import os

base = r"C:\Users\<user>\AppData\Local\Strata\terminal\0.1.87\serve"
needle = "conversation-spill"
for dirpath, dirnames, filenames in os.walk(base):
    dirnames[:] = [d for d in dirnames if d != "__pycache__"]
    for fn in filenames:
        if fn.endswith(".py") or fn.endswith(".js"):
            p = os.path.join(dirpath, fn)
            try:
                with open(p, "r", encoding="utf-8", errors="replace") as f:
                    for i, l in enumerate(f):
                        if needle in l:
                            print(p, i + 1, l.rstrip()[:230])
            except Exception:
                pass
