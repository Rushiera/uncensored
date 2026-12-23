import os

root = r"C:\Users\<user>\AppData\Local\Strata\terminal\current"
hits = 0
for dp, dn, fn in os.walk(root):
    for f in fn:
        if not f.endswith((".py", ".md", ".txt", ".json", ".cmd")):
            continue
        p = os.path.join(dp, f)
        try:
            t = open(p, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        if "modelscope" in t.lower():
            for i, l in enumerate(t.splitlines(), 1):
                if "modelscope" in l.lower():
                    print(p[len(root) + 1:], i, l.strip()[:170])
                    hits += 1
                    if hits > 60:
                        raise SystemExit
