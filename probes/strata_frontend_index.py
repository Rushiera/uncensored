import re

base = r"C:\Users\<user>\AppData\Local\Strata\terminal\0.1.87\serve"
p = base + "\\frontend.py"
with open(p, "r", encoding="utf-8", errors="replace") as f:
    lines = f.readlines()
print("total lines", len(lines))
for i, l in enumerate(lines):
    if re.match(r"^(def |class |    def )", l):
        print(i + 1, l.rstrip()[:160])
