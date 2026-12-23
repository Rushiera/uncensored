import re

p = r"C:\Users\<user>\AppData\Local\Strata\terminal\0.1.87\serve\server.py"
with open(p, "r", encoding="utf-8", errors="replace") as f:
    lines = f.readlines()

for n, l in enumerate(lines):
    if re.match(r"\s+def encode_prompt\(", l) or re.match(r"def _debug_req\(", l):
        for i in range(n, min(n + 70, len(lines))):
            print(f"{i+1}: {lines[i].rstrip()[:300]}")
        print("=" * 30)
