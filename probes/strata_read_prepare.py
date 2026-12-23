import re, os

base = r"C:\Users\<user>\AppData\Local\Strata\terminal\0.1.87\serve"
p = base + "\\server.py"
with open(p, "r", encoding="utf-8", errors="replace") as f:
    lines = f.readlines()
for n, l in enumerate(lines):
    if re.search(r"\bdef (prepare|_debug_req)\b", l) or "_debug_req" in l:
        print(n + 1, l.rstrip()[:200])
print("---- around prepare")
for n, l in enumerate(lines):
    if re.match(r"\s+def prepare\(", l):
        for i in range(n, n + 120):
            print(f"{i+1}: {lines[i].rstrip()[:300]}")
        break
