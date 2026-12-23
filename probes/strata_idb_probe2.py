import re

p = r"C:\Users\<user>\AppData\Local\Google\Chrome\User Data\Default\IndexedDB\http_127.0.0.1_18080.indexeddb.leveldb\000003.log"
data = open(p, "rb").read()
print("size", len(data))
for needle in (b"cmxy1rxjvjq9l", b"Hi! What can I help", b"delete", b"\x00\x00"):
    print(needle, data.count(needle))
# count chat-id-looking tokens
ids = re.findall(rb"cmxy1[0-9a-z]{8,}", data)
print("chat-id tokens", len(ids), len(set(ids)))
print(sorted(set(ids))[:20])
