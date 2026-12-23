import hashlib, json, urllib.request

url = "http://127.0.0.1:18080/v1/models/qwen4-35b-a3b-gsq-rco-iq3_xxs-abliterated"
try:
    with urllib.request.urlopen(url, timeout=10) as r:
        data = json.load(r)
except Exception as e:
    print("ERR", e)
    raise SystemExit(0)

ct = data.get("chat_template") or ""
print("keys:", sorted(data.keys())[:20])
print("chat_template len:", len(ct))
print("sha256[:16]:", hashlib.sha256(ct.encode("utf-8")).hexdigest()[:16])
p = r"D:\Mau\WorkSpace\uncensored\Strata-data\packs\qwen4-35b-a3b-gsq-rco-iq3_xxs-abliterated\tokenizer\chat_template.jinja"
raw = open(p, "r", encoding="utf-8").read()
print("pack file len:", len(raw), "sha:", hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16])
print("same:", ct == raw)
print("contains header:", "Reasoning effort is set to " in ct)
print("caps sample:", json.dumps(data.get("chat_template_caps", {}), ensure_ascii=False)[:400])
