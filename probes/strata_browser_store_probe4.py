import os, re

base = r"C:\Users\<user>\AppData\Local\Google\Chrome\User Data\Default"
idb = os.path.join(base, "IndexedDB", "http_127.0.0.1_18080.indexeddb.leveldb")
print("IDB dir:", idb)
for f in sorted(os.listdir(idb)):
    p = os.path.join(idb, f)
    print("  ", f, os.path.getsize(p), os.path.getmtime(p))

ls = os.path.join(base, "Local Storage", "leveldb", "129611.ldb")
data = open(ls, "rb").read()
for m in re.finditer(b"strata.chat", data):
    s = m.start()
    print("hit at", s, "context:", repr(data[max(0, s - 60): s + 120])[:400])
