import sys

base = r"C:\Users\<user>\AppData\Local\Strata\terminal\0.1.87\serve"
for name in ["chat_template.jinja", "qwen4_dialect.py"]:
    p = base + "\\" + name
    print("=" * 20, name, "=" * 20)
    with open(p, "r", encoding="utf-8", errors="replace") as f:
        sys.stdout.write(f.read())
    print()
