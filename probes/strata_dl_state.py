import os

p_log = r"C:\Users\<user>\AppData\Local\Strata\launch\gsq-rco-iq3_xxs-abliterated-128k.setup.log"
try:
    t = open(p_log, encoding="utf-8", errors="replace").read()
    print("=== setup.log tail, chars", len(t))
    print("\n".join(t.splitlines()[-25:]))
except Exception as e:
    print("log ERR", e)

base = r"D:\Mau\WorkSpace\Strata-data\models\qwen4-35b-a3b"
for name in ["Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-abliterated-00001-of-00002.gguf.part.src"]:
    p = os.path.join(base, name)
    try:
        print("===", name, os.path.getsize(p))
        print(open(p, encoding="utf-8", errors="replace").read()[:500])
    except Exception as e:
        print(name, "ERR", e)

ch = os.path.join(base, "Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-abliterated-00001-of-00002.gguf.part.chunks")
print("chunks isdir?", os.path.isdir(ch), "size", os.path.getsize(ch) if os.path.isfile(ch) else None)
if os.path.isdir(ch):
    for f in os.listdir(ch)[:20]:
        print("  ", f, os.path.getsize(os.path.join(ch, f)))
else:
    try:
        print(open(ch, "rb").read(300))
    except Exception as e:
        print(e)
