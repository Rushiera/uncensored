import os

root = r"D:\Mau\WorkSpace\uncensored\Strata-data"
for d in ["models", "packs"]:
    base = os.path.join(root, d)
    for dirpath, dirnames, filenames in os.walk(base):
        depth = dirpath[len(base):].count(os.sep)
        if depth > 3:
            dirnames[:] = []
            continue
        print(dirpath, len(filenames))
        for f in filenames[:30]:
            try:
                print("   ", f, os.path.getsize(os.path.join(dirpath, f)))
            except OSError as e:
                print("   ", f, e)
