base = r"C:\Users\<user>\AppData\Local\Strata\terminal\0.1.87\serve"
p = base + "\\frontend.py"
with open(p, "r", encoding="utf-8", errors="replace") as f:
    lines = f.readlines()
for i in range(790, 1000):
    print(f"{i+1}: {lines[i].rstrip()}")
