import json
import urllib.request

H = {"User-Agent": "ccbp-probe"}


def gettxt(u):
    req = urllib.request.Request(u, headers=H)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


txt = gettxt("https://github.com/Niko1221/Strata/releases/download/v0.2.36/install.ps1")
open(r"D:\Mau\WorkSpace\tools\CatTemp\strata_install.ps1", "w", encoding="utf-8").write(txt)
print("install.ps1", len(txt), "chars")
print(txt[:2500])
print("---- keyword lines ----")
for i, l in enumerate(txt.splitlines(), 1):
    low = l.lower()
    if any(k in low for k in ["download", "expand", "python", "control", "path", "install-dir", "destination", "home", "hash", "sha256"]):
        print(i, l[:160])

j = json.loads(gettxt("https://hf-mirror.com/api/models/SC117/Qwen4-35B-A3B-abliterated-GSQ-RCO-GGUF/tree/main"))
print("==== GSQ-RCO abliterated files")
for it in j:
    print(it.get("type"), it.get("path"), it.get("size"))
