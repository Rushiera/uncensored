import re

base = r"D:\Mau\WorkSpace\tools\CatTemp\\"


def section(path, start_pat, max_chars=4000):
    t = open(base + path, encoding="utf-8").read()
    m = re.search(start_pat, t)
    if not m:
        print("NOT FOUND", start_pat)
        return
    s = t[m.start():]
    m2 = re.search(r"\n#{1,3} ", s[10:])
    if m2:
        s = s[: m2.start() + 10]
    print("=" * 20, path, start_pat)
    print(s[:max_chars])


section("docs_QWEN4_35B.md", r"### Abliterated \(uncensored\)", 5000)
section("docs_UNSLOTH_Q4.md", r"## Quick start", 3000)
section("docs_UNSLOTH_Q4.md", r"## What setup does", 2000)
section("docs_UNSLOTH_Q4.md", r"## The pack \(by hand\)", 2500)
