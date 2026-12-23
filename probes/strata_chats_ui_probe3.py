import os

web = r"C:\Users\<user>\AppData\Local\Strata\terminal\0.1.87\serve\web"
with open(os.path.join(web, "chats-ui.js"), "r", encoding="utf-8", errors="replace") as f:
    cl = f.readlines()
for i in range(0, 120):
    print(f"{i+1}: {cl[i].rstrip()[:260]}")
