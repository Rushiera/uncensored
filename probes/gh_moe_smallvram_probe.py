import json
import time
import urllib.parse
import urllib.request

API = "https://api.github.com/search/repositories"
H = {"User-Agent": "ccbp-probe", "Accept": "application/vnd.github+json"}

qs = [
    "MoE CPU GPU hybrid inference",
    "ktransformers",
    "powerinfer",
    "airllm",
    "ik_llama.cpp",
    "moe offload",
    "small vram llm inference offload",
    "expert streaming moe",
]
for q in qs:
    url = API + "?q=" + urllib.parse.quote(q) + "&sort=stars&order=desc&per_page=6"
    try:
        req = urllib.request.Request(url, headers=H)
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.load(r)
        print("Q:", q, "total", d.get("total_count"))
        for it in d.get("items", [])[:6]:
            print("  ", it["full_name"], it["stargazers_count"], it["pushed_at"][:10], "|",
                  (it.get("description") or "")[:110].replace("\n", " "))
    except Exception as e:
        print("Q:", q, "ERR", e)
    time.sleep(1)
