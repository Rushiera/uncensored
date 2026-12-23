p = r"C:\Users\<user>\AppData\Local\Strata\terminal\0.1.87\serve\appendlog.py"
print(open(p, "r", encoding="utf-8", errors="replace").read()[:4000])

log = r"C:\Users\<user>\AppData\Local\Strata\launch\qwen4-abliterated.engine.log"
import os
print("log size", os.path.getsize(log))
with open(log, "r", encoding="utf-8", errors="replace") as f:
    lines = f.readlines()
print("lines", len(lines))
hits = [l for l in lines if ("req " in l or "msgs=" in l)]
print("debug req hits", len(hits))
for l in hits[:5]:
    print(l[:300])
