import re
p = r"C:\Users\<user>\AppData\Local\Strata\terminal\0.1.87\serve\server.py"
lines = open(p, "r", encoding="utf-8", errors="replace").readlines()
for n, l in enumerate(lines):
    if "tpath" in l or ("/props" in l):
        print(f"{n+1}: {l.rstrip()[:220]}")
