import hashlib

a = r"D:\Mau\WorkSpace\uncensored\Strata-data\packs\qwen4-35b-a3b-gsq-rco-iq3_xxs-abliterated\tokenizer\chat_template.jinja"
b = r"C:\Users\<user>\AppData\Local\Strata\terminal\0.1.87\serve\chat_template.jinja"
for p in (a, b):
    data = open(p, "rb").read()
    print(p, len(data), hashlib.sha256(data).hexdigest()[:16])
    print("  first line:", data.split(b"\n")[0][:160])
sa = open(a, "r", encoding="utf-8").read()
sb = open(b, "r", encoding="utf-8").read()
print("equal?", sa == sb)
print("A lines", len(sa.splitlines()), "B lines", len(sb.splitlines()))
# show diff lines count and a few
import difflib
diff = list(difflib.unified_diff(sb.splitlines(), sa.splitlines(), "serve", "pack", lineterm=""))
print("diff lines", len(diff))
for l in diff[:80]:
    print(l[:250])
