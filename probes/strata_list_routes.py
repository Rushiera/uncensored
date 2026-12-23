import re

p = r"C:\Users\<user>\AppData\Local\Strata\terminal\0.1.87\serve\server.py"
with open(p, "r", encoding="utf-8", errors="replace") as f:
    lines = f.readlines()

pat = re.compile(r'"(/[a-zA-Z0-9_\-/\.\{\}]+)"')
seen = {}
for n, l in enumerate(lines):
    for m in pat.finditer(l):
        s = m.group(1)
        if s.startswith(("/v1", "/api", "/metrics", "/health", "/mcp", "/settings", "/config", "/token")):
            seen.setdefault(s, n + 1)
for k, v in sorted(seen.items()):
    print(v, k)
