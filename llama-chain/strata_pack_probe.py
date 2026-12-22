#!/usr/bin/env python
"""Probe the Strata GSQ-RCO pack: what the 78 'writer' tensors look like inside the pack + trunk40 GGUF.

usage: python strata_pack_probe.py
"""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PACK = Path(r"D:\Mau\WorkSpace\uncensored\Strata-data\packs\qwen4-35b-a3b-gsq-rco-iq3_xxs-abliterated")
TRUNK = Path(r"D:\Mau\WorkSpace\uncensored\Strata-data\models\qwen4-35b-a3b\trunk40-GSQ-RCO-IQ3_XXS-abliterated.gguf")

sys.path.insert(0, str(Path(__file__).resolve().parent / "src" / "llama.cpp-b13594" / "gguf-py"))
from gguf.gguf_reader import GGUFReader  # noqa: E402


def parse_index():
    header = []
    rows = {}
    order = []
    for line in (PACK / "index.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            header.append(line)
            continue
        f = line.split()
        rows[f[0]] = f
        order.append(f[0])
    return header, rows, order


def parse_native_experts():
    lines = (PACK / "native_experts.txt").read_text(encoding="utf-8").splitlines()
    out = []
    for ln in lines[1:]:
        f = ln.split()
        out.append(
            dict(layer=int(f[0]), gu=int(f[1]), d=int(f[2]), off=int(f[3]), blob=int(f[4]),
                 gate=int(f[5]), up=int(f[6]), down=int(f[7]))
        )
    return lines[0], out


def is_writer(name):
    if not name.startswith("blk."):
        return False
    layer = int(name.split(".")[1])
    if layer < 8 or layer > 33:
        return False
    for s in ("attn_output", "ssm_out", "ffn_down_shexp", "ffn_down_exps"):
        if s in name:
            return True
    return False


def main():
    header, rows, _ = parse_index()
    print("PACK INDEX:", PACK)
    for h in header[:2]:
        print("  ", h)
    print("total rows:", len(rows))
    kinds = {}
    for name, f in rows.items():
        kinds.setdefault(f[2], 0)
        kinds[f[2]] += 1
    print("kind histogram:", kinds)

    writers = [n for n in rows if is_writer(n)]
    print("writer rows in index:", len(writers))
    for n in writers[:12]:
        print("  ", " ".join(rows[n]))
    print("  ...")
    # kind histogram among writers
    wk = {}
    for n in writers:
        wk.setdefault(rows[n][2], 0)
        wk[rows[n][2]] += 1
    print("writer kinds:", wk)

    # examples by kind
    for kind in wk:
        ex = [n for n in writers if rows[n][2] == kind][:4]
        print("kind", kind, "examples:")
        for n in ex:
            print("   ", " ".join(rows[n]))

    print()
    print("=== trunk40 GGUF ===")
    r = GGUFReader(str(TRUNK), mode="r")
    print("FIELDS", len(r.fields), "TENSORS", len(r.tensors))
    tw = [t for t in r.tensors if is_writer(t.name)]
    print("writer tensors in trunk40:", len(tw))
    from collections import Counter
    cnt = Counter()
    groups = Counter()
    for t in tw:
        cnt[t.tensor_type.name] += 1
    print("writer types:", dict(cnt))
    for t in tw:
        if "attn_output" in t.name or "ssm_out" in t.name or "ffn_down_shexp" in t.name:
            print(" ", t.name, "ne=", [int(x) for x in t.shape], t.tensor_type.name, "nbytes=", t.n_bytes, "off=", t.data_offset)
    # per-layer exps type
    print("--- ffn_down_exps types per layer ---")
    for t in tw:
        if "ffn_down_exps" in t.name:
            print(" ", t.name, "ne=", [int(x) for x in t.shape], t.tensor_type.name, "nbytes=", t.n_bytes, "off=", t.data_offset)
    print("--- attn_qkv (non-writer) type for reference ---")
    for t in r.tensors:
        if t.name in ("blk.8.attn_qkv.weight", "blk.8.attn_gate.weight", "blk.8.ffn_gate_shexp.weight",
                      "blk.8.ffn_up_shexp.weight", "blk.8.ffn_gate_exps.weight", "blk.8.ffn_up_exps.weight"):
            print(" ", t.name, [int(x) for x in t.shape], t.tensor_type.name, t.n_bytes, t.data_offset)

    print()
    print("=== native_experts.txt (first line + a few) ===")
    h, ne = parse_native_experts()
    print(h)
    for row in ne[:3]:
        print(" ", row)
    print("  ...")
    # total bytes check
    tot = sum(x["blob"] for x in ne)
    print("sum blob_bytes:", tot, "n_expert assumed 256 → per-expert blob varies by layer")
    # check: blob = gate+up+down per expert? or whole layer?
    print("layer 8 blob:", ne[8]["blob"], "gate_off-up_off diff:", ne[8]["up"] - ne[8]["gate"])


if __name__ == "__main__":
    main()
