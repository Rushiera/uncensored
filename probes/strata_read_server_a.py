base = r"C:\Users\<user>\AppData\Local\Strata\terminal\0.1.87\serve"
p = base + "\\server.py"
with open(p, "r", encoding="utf-8", errors="replace") as f:
    lines = f.readlines()

for a, b in [(5740, 5785), (9000, 9110), (10525, 10555)]:
    print("=" * 30, f"lines {a}-{b}")
    for i in range(a - 1, min(b, len(lines))):
        print(f"{i+1}: {lines[i].rstrip()[:300]}")
