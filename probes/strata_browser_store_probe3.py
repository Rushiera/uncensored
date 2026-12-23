import os

base = r"C:\Users\<user>\AppData\Local\Google\Chrome\User Data\Default"
idx = os.path.join(base, "IndexedDB")
names = os.listdir(idx)
print("total IDB dirs:", len(names))
for n in names:
    if "127" in n or "local" in n.lower() or "18080" in n or "strata" in n.lower():
        print("  ", n)

ls = os.path.join(base, "Local Storage", "leveldb")
for fn in os.listdir(ls):
    p = os.path.join(ls, fn)
    if not os.path.isfile(p):
        continue
    try:
        data = open(p, "rb").read()
    except Exception as e:
        print("ERR read", fn, e); continue
    for needle in (b"strata.chat", b"18080", b"strata.chatId"):
        if needle in data:
            print("HIT", fn, needle, "size", len(data))
