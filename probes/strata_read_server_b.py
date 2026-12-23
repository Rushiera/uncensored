p = r"C:\Users\<user>\AppData\Local\Strata\terminal\0.1.87\serve\server.py"
lines = open(p, "r", encoding="utf-8", errors="replace").readlines()
for a, b in [(10430, 10470), (8760, 8790)]:
    print("=" * 30, a, b)
    for i in range(a - 1, min(b, len(lines))):
        print(f"{i+1}: {lines[i].rstrip()[:300]}")
