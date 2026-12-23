import os

web = r"C:\Users\<user>\AppData\Local\Strata\terminal\0.1.87\serve\web"
with open(os.path.join(web, "chats-ui.js"), "r", encoding="utf-8", errors="replace") as f:
    lines = f.readlines()
print("==== chats-ui.js 140-210 ====")
for i in range(139, min(210, len(lines))):
    print(f"{i+1}: {lines[i].rstrip()[:250]}")

with open(os.path.join(web, "app.js"), "r", encoding="utf-8", errors="replace") as f:
    al = f.readlines()
print("==== app.js: localStorage / saveChat / store keys ====")
for i, l in enumerate(al):
    if any(k in l for k in ("localStorage", "saveChat", "store.set", "store.get", "chats-ui")):
        print(f"{i+1}: {l.rstrip()[:220]}")

print("==== conversation-spill ====")
root = r"D:\Mau\WorkSpace\uncensored\Strata-data\conversation-spill"
if os.path.isdir(root):
    for dirpath, dirnames, filenames in os.walk(root):
        depth = dirpath[len(root):].count(os.sep)
        if depth > 3:
            dirnames[:] = []
            continue
        print(dirpath, len(filenames))
        for fn in filenames[:20]:
            p = os.path.join(dirpath, fn)
            try:
                print("   ", fn, os.path.getsize(p))
            except OSError as e:
                print("   ", fn, e)
else:
    print("absent:", root)
