import hashlib, json, urllib.request

with urllib.request.urlopen("http://127.0.0.1:18080/props", timeout=10) as r:
    data = json.load(r)
ct = data.get("chat_template") or ""
print("props keys:", sorted(data.keys()))
print("chat_template len:", len(ct), "sha:", hashlib.sha256(ct.encode("utf-8")).hexdigest()[:16])

pack = r"D:\Mau\WorkSpace\uncensored\Strata-data\packs\qwen4-35b-a3b-gsq-rco-iq3_xxs-abliterated\tokenizer\chat_template.jinja"
serve = r"C:\Users\<user>\AppData\Local\Strata\terminal\0.1.87\serve\chat_template.jinja"
for name, p in [("pack", pack), ("serve", serve)]:
    raw = open(p, "r", encoding="utf-8").read()
    print(name, len(raw), hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16], "eq:", ct == raw)

print("caps:", json.dumps(data.get("chat_template_caps", {}), ensure_ascii=False)[:500])
print("sampling defaults:", json.dumps(data.get("default_generation_settings", {}), ensure_ascii=False)[:400])
