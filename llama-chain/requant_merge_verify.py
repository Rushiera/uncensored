#!/usr/bin/env python
"""requant_merge_verify.py — merge 后 realized dose 复验（全 78 writer · resumable）

读 requant-merge-manifest.json 的 a0（|a|² before·W0）→ 从当前 trunk dequant 读 W' →
  after_k = |v_kᵀ W'|²；ratio_k = sqrt(after_k / a0_k)
输出 requant-merge-verify.json（逐 tensor ·逐 entry）+ 汇总（按 entry · 按 type）
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import requant_merge as rm  # noqa: E402
from gguf.gguf_reader import GGUFReader  # noqa: E402
from gguf.quants import dequantize  # noqa: E402

TRUNK = rm.TRUNK
MANIFEST = rm.MANIFEST
OUT = HERE / "requant-merge-verify.json"
CH = 32


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--registry", default=str(rm.REG))
    a = ap.parse_args()
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    tensors = man["tensors"]
    ids = man["entries"]
    terms, _ = rm.load_terms(ids, a.registry)

    r = GGUFReader(str(TRUNK), mode="r")
    ws = rm.writers_of(r)

    out = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"tensors": {}}
    done = out["tensors"]
    print("resume: done", len(done), "of", len(ws), flush=True)

    for t in ws:
        if t.name in done:
            continue
        rec = tensors.get(t.name)
        if not rec:
            print("no manifest rec:", t.name)
            continue
        L = int(t.name.split(".")[1])
        tl = terms.get(L, [])
        qt = t.tensor_type
        if t.name.endswith("_exps.weight"):
            E = t.data.shape[0]
            acc = {tm["id"]: 0.0 for tm in tl}
            for e0 in range(0, E, CH):
                W = dequantize(t.data[e0:min(E, e0 + CH)], qt).astype(np.float32)
                for tm in tl:
                    a = np.tensordot(W, tm["v"], axes=([1], [0]))
                    acc[tm["id"]] += float(np.sum(a.astype(np.float64) ** 2))
        else:
            W = dequantize(t.data, qt).astype(np.float32)
            acc = {}
            for tm in tl:
                a = tm["v"] @ W
                acc[tm["id"]] = float(np.sum(a.astype(np.float64) ** 2))

        ratios = {}
        for eid in ids:
            a0 = rec["stats"].get(eid + "|a0")
            if a0 and acc.get(eid) is not None:
                ratios[eid] = round(float(np.sqrt(acc[eid] / a0)), 4)
        done[t.name] = {"type": qt.name, "ratios": ratios}
        OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
        print(t.name, qt.name, {k: round(v, 3) for k, v in ratios.items()}, flush=True)

    # summary
    print("\n== summary (mean/min/max by entry) ==")
    for eid in ids:
        vs = [d["ratios"][eid] for d in done.values() if eid in d.get("ratios", {})]
        if vs:
            print(f"{eid}: n={len(vs)} mean={np.mean(vs):.4f} min={min(vs):.4f} max={max(vs):.4f}")
    bytype = {}
    for name, d in done.items():
        if "exps" in name:
            k = "exps"
        elif "shexp" in name:
            k = "shexp"
        elif "ssm_out" in name:
            k = "ssm"
        else:
            k = "attn"
        bytype.setdefault(k, []).append(d["ratios"])
    for k, rows in bytype.items():
        print(k, "n=", len(rows))


if __name__ == "__main__":
    main()
