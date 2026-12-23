import os, re

web = r"C:\Users\<user>\AppData\Local\Strata\terminal\0.1.87\serve\web"
with open(os.path.join(web, "app.js"), "r", encoding="utf-8", errors="replace") as f:
    al = f.readlines()
for i, l in enumerate(al):
    if re.search(r"function (saveChat|loadChat|showChat|cleanChat|chatTitle|newChat)\b", l):
        print("APP", i + 1, l.rstrip()[:200])

with open(os.path.join(web, "chats-ui.js"), "r", encoding="utf-8", errors="replace") as f:
    cl = f.readlines()
for i, l in enumerate(cl):
    if re.search(r"function (showChat|cleanChat|chatTitle|newChat|saveChat)\b", l):
        print("UI", i + 1, l.rstrip()[:200])

print("==== app.js saveChat area ====")
for i, l in enumerate(al):
    if "function saveChat" in l:
        for j in range(i, i + 30):
            print(f"{j+1}: {al[j].rstrip()[:250]}")
        break

print("==== chats-ui.js showChat area ====")
for i, l in enumerate(cl):
    if "function showChat" in l:
        for j in range(i, i + 40):
            print(f"{j+1}: {cl[j].rstrip()[:250]}")
        break
