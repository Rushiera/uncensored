import os

for r in [r"C:\Users\<user>\AppData\Local\Google\Chrome\User Data",
          r"C:\Users\<user>\AppData\Local\Microsoft\Edge\User Data"]:
    print("=" * 10, r)
    for prof in os.listdir(r):
        p = os.path.join(r, prof)
        if os.path.isdir(p):
            idx = os.path.join(p, "IndexedDB")
            ls = os.path.join(p, "Local Storage", "leveldb")
            print(" ", prof, "IndexedDB:", os.listdir(idx)[:15] if os.path.isdir(idx) else None)
            print("      LocalStorage leveldb:", os.listdir(ls)[:8] if os.path.isdir(ls) else None)
