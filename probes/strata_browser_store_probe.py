import os

roots = [
    r"C:\Users\<user>\AppData\Local\Google\Chrome\User Data",
    r"C:\Users\<user>\AppData\Local\Microsoft\Edge\User Data",
    r"C:\Users\<user>\AppData\Roaming\Mozilla\Firefox\Profiles",
]
for r in roots:
    print("ROOT", r, os.path.isdir(r))
    if not os.path.isdir(r):
        continue
    for prof in os.listdir(r):
        p = os.path.join(r, prof)
        if not os.path.isdir(p):
            continue
        for sub in ["IndexedDB", "Local Storage"]:
            q = os.path.join(p, sub)
            if not os.path.isdir(q):
                continue
            for d in os.listdir(q)[:20]:
                if "18080" in d or "strata" in d.lower():
                    print("  FOUND", os.path.join(q, d))
                    for root, dirs, files in os.walk(os.path.join(q, d)):
                        print("    ", root, files[:15])
