"""Grep inside the Strata terminal install (out of controlled roots) for a needle.

Usage: python probe_strata_install.py grep <root> <needle> [max_hits]
"""
import os
import sys


def main() -> None:
    root, needle = sys.argv[2], sys.argv[3]
    max_hits = int(sys.argv[4]) if len(sys.argv) > 4 else 60
    hits = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__", "node_modules")]
        for fn in filenames:
            if not fn.endswith((".py", ".js", ".json", ".txt", ".md", ".html", ".cmd", ".ps1", ".bat")):
                continue
            p = os.path.join(dirpath, fn)
            try:
                if os.path.getsize(p) > 8 * 1024 * 1024:
                    continue
                with open(p, "r", encoding="utf-8", errors="replace") as f:
                    for i, line in enumerate(f, 1):
                        if needle in line:
                            print(f"{os.path.relpath(p, root)}:{i}: {line.strip()[:400]}")
                            hits += 1
                            if hits >= max_hits:
                                print("[hit limit]")
                                return
            except OSError:
                continue
    print("hits:", hits)


if __name__ == "__main__":
    main()
