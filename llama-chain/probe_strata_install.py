"""List Strata install bits (out of controlled roots) from python.

Usage: python probe_strata_install.py list <dir>
       python probe_strata_install.py cat <file>
"""
import os
import sys


def main() -> None:
    action = sys.argv[1] if len(sys.argv) > 1 else "list"
    if action == "list":
        root = sys.argv[2]
        for dirpath, dirnames, filenames in os.walk(root):
            rel = os.path.relpath(dirpath, root)
            depth = 0 if rel == "." else rel.count(os.sep) + 1
            if depth > 3:
                dirnames[:] = []
                continue
            for fn in filenames:
                p = os.path.join(dirpath, fn)
                try:
                    sz = os.path.getsize(p)
                except OSError:
                    sz = -1
                print(f"{sz:>12}  {os.path.join(rel, fn) if rel != '.' else fn}")
            print("DIR:", rel, "|", len(dirnames), "dirs,", len(filenames), "files")
    elif action == "cat":
        path = sys.argv[2]
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            print(f.read())
    elif action == "find":
        root = sys.argv[2]
        needle = sys.argv[3]
        for dirpath, dirnames, filenames in os.walk(root):
            for fn in filenames:
                if needle.lower() in fn.lower():
                    print(os.path.join(dirpath, fn))
    else:
        print("unknown action", action)


if __name__ == "__main__":
    main()
