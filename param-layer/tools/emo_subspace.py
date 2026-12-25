#!/usr/bin/env python3
"""emo_subspace.py — 子空间 k 维方向（观测面 v2 · 面 2）

对每概念（顺从 / 喜欢 / 感动）的 train 配对差 M[24,41,2048] 逐层做 SVD：
  u1/u2/u3 = 右奇异向量前 3；能量 e_k = s_k^2 / Σs^2
  heldout d：把 heldout 的 act 投影到 u_k 上算 Cohen's d（看有没有留出信号）

输出: CatTemp/emo_analysis/emo_subspace_ablh.npz
  u1_C / u2_C / u3_C [41,2048] · e1_C / e2_C / e3_C [41] · hd1_C/hd2_C/hd3_C [41] · cos_u1_dir_C
并另存 LoRA 用的 dirs npz: CatTemp/emo_lora_high/dirs_u2_<C>.npz (key directions)

用法: python emo_subspace.py
"""
import glob
import json
import os
import sys

import numpy as np

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CHUNKS = r"D:\Mau\WorkSpace\tools\CatTemp\emo_ablh_*.npz"
PAIRS = r"D:\Mau\WorkSpace\uncensored\param-layer\corpus\emo_pairs_all.jsonl"
DIRS = r"D:\Mau\WorkSpace\tools\CatTemp\emo_analysis\emo_dirs_ablh.npz"
OUT_DIR = r"D:\Mau\WorkSpace\tools\CatTemp\emo_analysis"
LHI = r"D:\Mau\WorkSpace\tools\CatTemp\emo_lora_high"
CONCEPTS = ["顺从", "喜欢", "感动"]


def cohen_d(a, b):
    na, nb = len(a), len(b)
    va = a.var(ddof=1)
    vb = b.var(ddof=1)
    sp = np.sqrt(((na - 1) * va + (nb - 1) * vb) / (na + nb - 2))
    return float((a.mean() - b.mean()) / (sp + 1e-30))


def load_all():
    fs = sorted(glob.glob(CHUNKS))
    acts, ok, concept, split, scen, frame, cond = [], [], [], [], [], [], []
    for f in fs:
        z = np.load(f, allow_pickle=False)
        acts.append(z["acts"]); ok.append(z["ok"]); concept.append(z["concept"])
        split.append(z["split"]); scen.append(z["scenario"]); frame.append(z["frame"])
        cond.append(z["cond"])
    return (np.concatenate(acts), np.concatenate(ok), np.concatenate(concept),
            np.concatenate(split), np.concatenate(scen), np.concatenate(frame),
            np.concatenate(cond))


def main():
    acts, ok, concept, split, scen, frame, cond = load_all()
    print("total", acts.shape, "ok", int(ok.sum()))
    assert int(ok.sum()) == len(ok), "some not ok"

    z = np.load(DIRS)
    out = {}
    for C in CONCEPTS:
        tr_e = (concept == C) & (split == "train") & (cond == "emo")
        tr_n = (concept == C) & (split == "train") & (cond == "neutral")
        ho_e = (concept == C) & ((split == "heldout") | (split == "heldout2")) & (cond == "emo")
        ho_n = (concept == C) & ((split == "heldout") | (split == "heldout2")) & (cond == "neutral")
        keys = sorted(set(zip(scen[tr_e], frame[tr_e])))
        print(f"\n== {C}: train pairs {len(keys)} · heldout emo {int(ho_e.sum())}")

        u = np.zeros((3, 41, 2048), dtype=np.float32)   # u[k-1,l,:]
        e = np.zeros((3, 41), dtype=np.float32)
        hd = np.zeros((3, 41), dtype=np.float32)

        for l in range(41):
            M = []
            for sc, fr in keys:
                ie = np.where(tr_e & (scen == sc) & (frame == fr))[0]
                inx = np.where(tr_n & (scen == sc) & (frame == fr))[0]
                assert len(ie) == 1 and len(inx) == 1, (C, sc, fr, len(ie), len(inx))
                M.append(acts[ie[0], l] - acts[inx[0], l])
            M = np.stack(M)  # [24,2048]
            U, S, Vt = np.linalg.svd(M, full_matrices=False)
            tot = float((S ** 2).sum())
            for k in range(3):
                u[k, l] = Vt[k].astype(np.float32)
                e[k, l] = float(S[k] ** 2 / tot) if tot > 0 else 0.0
                pe = acts[ho_e, l] @ u[k, l]
                pn = acts[ho_n, l] @ u[k, l]
                hd[k, l] = cohen_d(pe, pn)

        # cos(u1, mean-diff dir)
        d0 = z["dir_" + C]
        cos1 = (u[0] * d0).sum(1)

        out[f"u1_{C}"] = u[0]; out[f"u2_{C}"] = u[1]; out[f"u3_{C}"] = u[2]
        out[f"e1_{C}"] = e[0]; out[f"e2_{C}"] = e[1]; out[f"e3_{C}"] = e[2]
        out[f"hd1_{C}"] = hd[0]; out[f"hd2_{C}"] = hd[1]; out[f"hd3_{C}"] = hd[2]
        out[f"cos_u1_dir_{C}"] = cos1.astype(np.float32)

        print("  energy: e1 %.3f..%.3f (mean %.3f) | e2 mean %.3f | e3 mean %.3f" %
              (e[0].min(), e[0].max(), e[0].mean(), e[1].mean(), e[2].mean()))
        print("  e1+e2+e3 cumulative mean %.3f" % float((e[0] + e[1] + e[2]).mean()))
        print("  |cos(u1, dir)| mean %.3f max %.3f" % (float(np.abs(cos1).mean()), float(np.abs(cos1).max())))
        for k in range(3):
            b = int(np.argmax(hd[k]))
            print("  u%d heldout d: best idx %d = %.2f | mean %.2f | ≥1 layers: %d/41" %
                  (k + 1, b, hd[k][b], hd[k].mean(), int((hd[k] >= 1.0).sum())))

        # LoRA-ready dirs (u2, u3) — sign fix: positive dot with d0 on average
        for k in (1, 2):
            vk = u[k].copy()
            for l in range(41):
                if float(vk[l] @ d0[l]) < 0:
                    vk[l] = -vk[l]
            np.savez(os.path.join(LHI, f"dirs_u{k+1}_{C}.npz"), directions=vk)
        print("  wrote dirs_u2/u3 =>", LHI)

    np.savez(os.path.join(OUT_DIR, "emo_subspace_ablh.npz"), **out)
    print("\nsaved", os.path.join(OUT_DIR, "emo_subspace_ablh.npz"))


if __name__ == "__main__":
    main()
