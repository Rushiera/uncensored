import json
import re
import urllib.request

H = {"User-Agent": "ccbp-probe", "Accept": "application/vnd.github+json"}


def getj(u):
    req = urllib.request.Request(u, headers=H)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def gettxt(u):
    req = urllib.request.Request(u, headers={"User-Agent": "ccbp-probe"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


rel = getj("https://api.github.com/repos/Niko1221/Strata/releases/latest")
print("TAG", rel["tag_name"], rel["published_at"], "assets", len(rel.get("assets", [])))
for a in rel.get("assets", []):
    print("  ASSET", a["name"], a["size"], a["browser_download_url"])

for name in ["docs/QWEN4_35B.md", "docs/UNSLOTH_Q4.md"]:
    txt = gettxt("https://raw.githubusercontent.com/Niko1221/Strata/main/" + name)
    open(r"D:\Mau\WorkSpace\tools\CatTemp\\" + name.replace("/", "_"), "w", encoding="utf-8").write(txt)
    print("=== ", name, len(txt), "chars; headings:")
    for m in re.finditer(r"^#{1,4} .*$", txt, re.M):
        print("   ", m.group(0)[:110])
