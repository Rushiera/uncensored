import json

base = r"C:\Users\<user>\AppData\Local\Strata\launch"
for name in ("qwen4-abliterated.json", "qwen4-abliterated.choices.json"):
    print("=" * 20, name)
    try:
        print(open(base + "\\" + name, "r", encoding="utf-8", errors="replace").read())
    except Exception as e:
        print("ERR", e)

print("=" * 20, "engine.log grep")
try:
    lines = open(base + r"\qwen4-abliterated.engine.log", "r", encoding="utf-8", errors="replace").read().splitlines()
    keys = ("trunk", "pack", "native", "ple", "mmproj", "mtp", "expert", "model")
    n = 0
    for i, l in enumerate(lines):
        low = l.lower()
        if any(k in low for k in keys):
            print(i + 1, l[:600])
            n += 1
            if n > 60:
                break
except Exception as e:
    print("ERR", e)
