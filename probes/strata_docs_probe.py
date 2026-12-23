import json
import urllib.request

H = {"User-Agent": "ccbp-probe", "Accept": "application/vnd.github+json"}


def get(u):
    req = urllib.request.Request(u, headers=H)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


t = get("https://api.github.com/repos/Niko1221/Strata/git/trees/main?recursive=1")
paths = [i["path"] for i in t.get("tree", []) if i["type"] == "blob"]
print("files", len(paths), "truncated", t.get("truncated"))
docs = [p for p in paths if p.startswith("docs/")]
print("docs count", len(docs))
for p in docs[:250]:
    print(p)
