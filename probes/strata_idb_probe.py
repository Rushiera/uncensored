import re

p = r"C:\Users\<user>\AppData\Local\Google\Chrome\User Data\Default\IndexedDB\http_127.0.0.1_18080.indexeddb.leveldb\000003.log"
data = open(p, "rb").read()
print("size", len(data))
strs = re.findall(rb"[\x20-\x7e]{4,}", data)
print("strings", len(strs))
for s in strs[:120]:
    print("  ", s[:120])
