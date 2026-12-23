import os

base = r"C:\Users\<user>\AppData\Local\Strata\terminal\0.1.87\serve"
for root, dirs, files in os.walk(base):
    dirs[:] = [d for d in dirs if d not in ("__pycache__", "web")]
    depth = root[len(base):].count(os.sep)
    if depth > 2:
        dirs[:] = []
        continue
    print(root, "|", len(files))
    for f in files[:40]:
        p = os.path.join(root, f)
        try:
            print("   ", f, os.path.getsize(p))
        except OSError as e:
            print("   ", f, "ERR", e)
