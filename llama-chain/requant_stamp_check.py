#!/usr/bin/env python
"""Check that the Strata prepared-stamp source digest still matches trunk40 (first+last MiB identity)."""
import hashlib
import json
import sys
from pathlib import Path

TRUNK = Path(r"D:\Mau\WorkSpace\uncensored\Strata-data\models\qwen4-35b-a3b\trunk40-GSQ-RCO-IQ3_XXS-abliterated.gguf")
STAMP = Path(r"D:\Mau\WorkSpace\uncensored\Strata-data\packs\qwen4-35b-a3b-gsq-rco-iq3_xxs-abliterated\.strata-prepared.json")


def main():
    st = json.loads(STAMP.read_text(encoding="utf-8"))
    size = TRUNK.stat().st_size
    digest = hashlib.sha256(str(size).encode("ascii"))
    with open(TRUNK, "rb") as f:
        digest.update(f.read(1 << 20))
        f.seek(size - (1 << 20))
        digest.update(f.read(1 << 20))
    now = digest.hexdigest()
    print("stamp size", st["source"]["size"], "now", size, "match", st["source"]["size"] == size)
    print("stamp digest", st["source"]["digest"])
    print("now   digest", now)
    print("digest match:", now == st["source"]["digest"])


if __name__ == "__main__":
    main()
