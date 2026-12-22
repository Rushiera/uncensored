#!/usr/bin/env python
"""requant_verify.py — after the requant apply: measure the realized projection (post-quant) for all 78 writers.

For each writer: a = v^T W (W dequantized from the CURRENT file), v = normalize(directions[L+1]).
ratio_realized = |a| / sqrt(a_norm_before)   (manifest.a_norm_before = |a|^2 before the edit)
ratio_float    = 0.75 (= |1 - alpha|, alpha=1.75)
Resumable: writes requant-verify.json incrementally; a killed run continues where it stopped.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = Path(__file__).resolve().parent
TRUNK = HERE.parent / "Strata-data" / "models" / "qwen4-35b-a3b" / "trunk40-GSQ-RCO-IQ3_XXS-abliterated.gguf"
BACKUP = HERE / "requant-backup"
OUT = HERE / "requant-verify.json"
sys.path.insert(0, str(HERE / "src" / "llama.cpp-b13594" / "gguf-py"))
from gguf.gguf_reader import GGUFReader  # noqa: E402
from gguf.quants import dequantize  # noqa: E402


def main():
    manifest = json.loads((BACKUP / "manifest.json").read_text(encoding="utf-8"))
    dirs = np.load(HERE / "directions.npz")["directions"].astype(np.float32)
    r = GGUFReader(str(TRUNK), mode="r")

    writer_kinds = ("attn_output", "ssm_out", "ffn_down_shexp", "ffn_down_exps")
    ws = []
    for t in r.tensors:
        if not t.name.startswith("blk."):
            continue
        parts = t.name.split(".")
        if len(parts) >= 4 and 8 <= int(parts[1]) <= 33 and parts[2] in writer_kinds:
            ws.append(t)

    out = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    done = out.get("tensors", {})
    print("resume: done", len(done), "of", len(ws))

    for t in ws:
        if t.name in done:
            continue
        if t.name not in manifest["tensors"]:
            print("no manifest rec:", t.name)
            continue
        rec = manifest["tensors"][t.name]
        L = int(t.name.split(".")[1])
        v = dirs[L + 1].astype(np.float32)
        v = v / np.linalg.norm(v)
        if t.name.endswith("_exps.weight"):
            E = t.data.shape[0]
            CH = 32
            tot = 0.0
            for e0 in range(0, E, CH):
                W = dequantize(t.data[e0:min(E, e0 + CH)], t.tensor_type).astype(np.float32)
                a = np.tensordot(W, v, axes=([1], [0]))
                tot += float(np.sum(a.astype(np.float64) ** 2))
            n2 = tot
        else:
            W = dequantize(t.data, t.tensor_type).astype(np.float32)
            a = v @ W
            n2 = float(np.sum(a.astype(np.float64) ** 2))
        before = float(np.sqrt(rec["a_norm_before"]))
        after = float(np.sqrt(n2))
        ratio = after / (before + 1e-30)
        done[t.name] = dict(type=t.tensor_type.name, kind=t.name.split(".")[2],
                            before=before, after=after, ratio=ratio)
        out["tensors"] = done
        OUT.write_text(json.dumps(out, indent=1), encoding="utf-8")
        print(f"{t.name:34s} {t.tensor_type.name:8s} |a| {before:8.4f} -> {after:8.4f}  ratio={ratio:.4f}", flush=True)

    print()
    stats = {}
    for name, d in done.items():
        stats.setdefault((d["kind"], d["type"]), []).append(d["ratio"])
    print("per (kind,type) realized ratio = |a|_after / |a|_before  (float-level target 0.7500):")
    for k in sorted(stats):
        a = np.array(stats[k])
        print(f"  {k[0]:15s} {k[1]:8s} n={len(a):2d}  mean={a.mean():.4f}  min={a.min():.4f}  max={a.max():.4f}")
    print("verified:", len(done), "of", len(ws))


if __name__ == "__main__":
    main()
