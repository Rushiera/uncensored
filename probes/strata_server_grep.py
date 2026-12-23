import re, os

base = r"C:\Users\<user>\AppData\Local\Strata\terminal\0.1.87\serve"
needles = ["openai_to_messages", "use_family", "reasoning_effort", "chat_template", "/v1/chat/completions", "add_generation_prompt"]
for fn in ["server.py", "server_parts/http_api.py", "server_parts/openai_api.py", "server_parts/core.py"]:
    p = os.path.join(base, fn)
    with open(p, "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    print("=" * 20, fn, len(lines), "lines")
    for n, l in enumerate(lines):
        if any(s in l for s in needles):
            print(f"{n+1}: {l.rstrip()[:220]}")

rd = r"D:\Mau\WorkSpace\uncensored\Strata-data"
print("=" * 20, "Strata-data top")
for name in os.listdir(rd):
    print(" ", name)
