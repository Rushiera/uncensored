import json
import urllib.request

H = {"User-Agent": "ccbp-probe"}


def gettxt(u):
    req = urllib.request.Request(u, headers=H)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


print("==== install-manifest.txt")
print(gettxt("https://github.com/Niko1221/Strata/releases/download/v0.2.36/install-manifest.txt"))

feed = json.loads(gettxt("https://github.com/Niko1221/Strata/releases/download/v0.2.36/strata-feed.json"))
print("feed keys", list(feed.keys())[:20])
s = json.dumps(feed)
print("feed chars", len(s))


def walk(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from walk(v, path + "/" + str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk(v, path + "/" + str(i))
    else:
        yield path, o


hits = 0
for p, v in walk(feed):
    sv = str(v)
    if ("windows" in sv.lower() or "qwen4" in sv.lower()) and len(sv) < 200:
        print(p[-120:], "=", sv[:160])
        hits += 1
        if hits > 80:
            print("...more")
            break
