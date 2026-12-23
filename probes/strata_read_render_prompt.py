import re

p = r"C:\Users\<user>\AppData\Local\Strata\terminal\0.1.87\serve\server.py"
with open(p, "r", encoding="utf-8", errors="replace") as f:
    lines = f.readlines()

for n, l in enumerate(lines):
    if re.match(r"\s+def render_prompt\(", l):
        for i in range(n, min(n + 60, len(lines))):
            print(f"{i+1}: {lines[i].rstrip()[:300]}")
        print("=" * 30)
    if "def _sampling" in l or re.match(r"\s+def run\(", l):
        print("HIT", n + 1, l.rstrip()[:200])
