import json
import urllib.request

API = "https://api.github.com"
H = {"User-Agent": "ccbp-probe", "Accept": "application/vnd.github+json"}


def get(url):
    req = urllib.request.Request(url, headers=H)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


forks = get(API + "/repos/p-e-w/heretic/forks?sort=stargazers&per_page=30")
print("forks_returned", len(forks))
for f in forks:
    print(f["full_name"], "*", f["stargazers_count"], "pushed", f["pushed_at"][:10],
          "|", (f.get("description") or "").replace("\n", " ")[:70])

print("==== compare ====")
for f in forks[:12]:
    owner = f["owner"]["login"]
    br = f["default_branch"]
    try:
        cmp = get(API + "/repos/p-e-w/heretic/compare/master..." + owner + ":" + br)
        print("==", f["full_name"], "ahead", cmp["ahead_by"], "behind", cmp["behind_by"],
              "commits", cmp["total_commits"], "files", len(cmp.get("files", [])))
        for c in cmp["commits"][:6]:
            print("   -", c["commit"]["author"]["date"][:10],
                  c["commit"]["message"].splitlines()[0][:100])
        for fl in cmp.get("files", [])[:25]:
            print("   *", fl["filename"], fl["status"], "+%d -%d" % (fl["additions"], fl["deletions"]))
    except Exception as e:
        print("==", f["full_name"], "CMP_ERR", e)
        try:
            cs = get(API + "/repos/" + f["full_name"] + "/commits?per_page=6")
            for c in cs[:6]:
                print("   -", c["commit"]["author"]["date"][:10],
                      c["commit"]["message"].splitlines()[0][:100])
        except Exception as e2:
            print("   ERR2", e2)
