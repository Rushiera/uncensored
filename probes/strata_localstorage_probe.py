import re

ls = r"C:\Users\<user>\AppData\Local\Google\Chrome\User Data\Default\Local Storage\leveldb\129611.ldb"
data = open(ls, "rb").read()
idx = data.find(b"strata.chat")
print("idx", idx)
seg = data[idx: idx + 800]
print(repr(seg))
print("has role?", b'"role"' in data[idx:idx+20000], "has messages?", b'"messages"' in data[idx:idx+20000])
print("occurrences of strata.chat:", len(re.findall(b"strata\\.chat", data)))
