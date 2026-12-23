import os

base = r"C:\Users\<user>\AppData\Local\Strata\terminal\0.1.87\serve\web"
with open(os.path.join(base, "chatstore.js"), "r", encoding="utf-8", errors="replace") as f:
    print("==== chatstore.js ====")
    print(f.read())

with open(os.path.join(base, "chats-ui.js"), "r", encoding="utf-8", errors="replace") as f:
    lines = f.readlines()
print("==== chats-ui.js hits ====")
for i, l in enumerate(lines):
    if any(k in l for k in ("delete", "trash", "remove", "Delete", "Trash")):
        print(i + 1, l.rstrip()[:220])
