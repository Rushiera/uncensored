import os

base = r"C:\Users\<user>\AppData\Local\Strata"
for root, dirs, files in os.walk(base):
    depth = root[len(base):].count(os.sep)
    if depth > 4:
        dirs[:] = []
        continue
    print(root, "|dirs", len(dirs), "|files", len(files))
    for f in files[:12]:
        p = os.path.join(root, f)
        try:
            print("   ", f, os.path.getsize(p))
        except OSError as e:
            print("   ", f, "ERR", e)
    if depth >= 3:
        dirs[:] = []
