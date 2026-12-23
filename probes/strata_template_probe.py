import os, re

base = r"C:\Users\<user>\AppData\Local\Strata\terminal\0.1.87\serve"
needle = re.compile(r"chat_template|apply_chat_template|render_prompt|build_prompt")

for rel in ["qwen4_kind.py", "qwen4_dialect.py", "frontend.py", "server_parts/openai_api.py", "server_parts/core.py", "server_parts/http_api.py"]:
    p = os.path.join(base, rel.replace("/", os.sep))
    with open(p, "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    hits = [(i + 1, l.rstrip()) for i, l in enumerate(lines) if needle.search(l)]
    print("=" * 10, rel, "hits", len(hits))
    for n, l in hits[:60]:
        print(f"{n}: {l[:200]}")
