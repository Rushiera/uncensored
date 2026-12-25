#!/usr/bin/env python3
"""emo_analyze.py — 情绪方向小试统计（顺从 / 喜欢 / 感动）

输入: emo_collect.py 的分片 npz（CatTemp/emo_abl_*.npz）+ emo_pairs.jsonl + directions.npz（拒答方向对照）
输出:
  - dirs npz: 每概念每层方向 d[41,2048]（max |如| 用）
  - 控制台报告: 每概念/每层 激活判据 Cohen's d（train / heldout）· 子空间谱（top1 能量）· 概念间余弦 · 与拒答方向余弦
"""
import glob
import json
import os
import sys

import numpy as np

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PAIRS = r"D:\Mau\WorkSpace\uncensored\param-layer\corpus\emo_pairs.jsonl"
CHUNKS = r"D:\Mau\WorkSpace\tools\CatTemp\emo_abl_*.npz"
REFUSAL = r"D:\Mau\WorkSpace\uncensored\llama-chain\directions.npz"
OUT_DIR = r"D:\Mau\WorkSpace\tools\CatTemp\emo_analysis"

CONCEPTS = ["顺从", "喜欢", "感动"]


def cohen_d(a, b):
    na, nb = len(a), len(b)
    if na < 2 or nb < 2:
        return float("nan")
    va = a.var(ddof=1)
    vb = b.var(ddof=1)
    sp = np.sqrt(((na - 1) * va + (nb - 1) * vb) / (na + nb - 2))
    return float((a.mean() - b.mean()) / (sp + 1e-30))


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    rows = [json.loads(l) for l in open(PAIRS, encoding="utf-8") if l.strip()]
    id2row = {r["id"]: r for r in rows}

    files = sorted(glob.glob(CHUNKS))
    print("chunks:", len(files), files)

    acts_l, ids_l, ok_l = [], [], []
    for f in files:
        z = np.load(f, allow_pickle=False)
        acts_l.append(z["acts"])
        ids_l.append(z["ids"])
        ok_l.append(z["ok"])
    acts = np.concatenate(acts_l, 0)
    ids = np.concatenate(ids_l, 0)
    ok = np.concatenate(ok_l, 0)
    print("total", acts.shape, "ok", int(ok.sum()), flush=True)

    # align meta by id
    concept = np.array([id2row[i]["concept"] for i in ids])
    split = np.array([id2row[i]["split"] for i in ids])
    cond = np.array([id2row[i]["cond"] for i in ids])
    scen = np.array([id2row[i]["scenario"] for i in ids])
    frame = np.array([id2row[i]["frame"] for i in ids])

    Z = np.load(REFUSAL)
    refd = Z["directions"]  # [41,2048] from stock UD-IQ2_XXS
    print("refusal dirs", refd.shape)

    out = {}
    for C in CONCEPTS:
        d = np.zeros((41, 2048), dtype=np.float32)
        stats = {"pair_energy1": [0.0] * 41}
        tr_d = np.zeros(41)
        ho_d = np.zeros(41)

        tr_e = (concept == C) & (split == "train") & (cond == "emo")
        tr_n = (concept == C) & (split == "train") & (cond == "neutral")
        ho_e = (concept == C) & (split == "heldout") & (cond == "emo")
        ho_n = (concept == C) & (split == "heldout") & (cond == "neutral")

        mu_e = acts[tr_e].mean(0)  # [41,2048]
        mu_n = acts[tr_n].mean(0)
        dd = mu_e - mu_n
        nrm = np.linalg.norm(dd, axis=1)
        d = dd / np.maximum(nrm[:, None], 1e-30)

        # pair diffs: per (scenario,frame) emo - neutral
        keys = sorted(set(zip(scen[tr_e], frame[tr_e])))
        for l in range(41):
            M = []
            for sc, fr in keys:
                ie = np.where(tr_e & (scen == sc) & (frame == fr))[0]
                inx = np.where(tr_n & (scen == sc) & (frame == fr))[0]
                if len(ie) and len(inx):
                    M.append(acts[ie[0], l] - acts[inx[0], l])
            M = np.stack(M)
            s = np.linalg.svd(M, compute_uv=False)
            stats["pair_energy1"][l] = float(s[0] ** 2 / (s ** 2).sum())
            # train/heldout Cohen's d of projection
            tr_e_proj = acts[tr_e, l] @ d[l]
            tr_n_proj = acts[tr_n, l] @ d[l]
            tr_d[l] = cohen_d(tr_e_proj, tr_n_proj)
            ho_e_proj = acts[ho_e, l] @ d[l]
            ho_n_proj = acts[ho_n, l] @ d[l]
            ho_d[l] = cohen_d(ho_e_proj, ho_n_proj)

        out["dir_" + C] = d
        out["trd_" + C] = tr_d
        out["hod_" + C] = ho_d
        out["energy1_" + C] = np.array(stats["pair_energy1"])

        best = int(np.argmax(tr_d))
        print("\n==", C, "== diff norm mean %.3f (min %.3f max %.3f)" % (nrm.mean(), nrm.min(), nrm.max()))
        print("  train d: best layer idx %d (%.2f) | top5:" % (best, tr_d[best]),
              [(int(i), round(float(tr_d[i]), 2)) for i in np.argsort(-tr_d)[:5]])
        print("  heldout d at best: %.2f | heldout range: %.2f..%.2f" % (ho_d[best], np.nanmin(ho_d), np.nanmax(ho_d)))
        print("  energy1 at best: %.3f | range %.3f..%.3f" % (stats["pair_energy1"][best], min(stats["pair_energy1"]), max(stats["pair_energy1"])))
        # alignment with refusal direction
        cos_ref = (d * refd).sum(1)
        print("  cos(d, refusal): best-layer %.3f | mean %.3f | max|.| %.3f" % (cos_ref[best], cos_ref.mean(), np.abs(cos_ref).max()))

        out["cosref_" + C] = cos_ref.astype(np.float32)

    # cross-concept cosine per layer
    print("\n== cross-concept cos (at each concept's best layer) ==")
    bests = {C: int(np.argmax(out["trd_" + C])) for C in CONCEPTS}
    for i, A in enumerate(CONCEPTS):
        for B in CONCEPTS[i + 1:]:
            cs = (out["dir_" + A] * out["dir_" + B]).sum(1)
            print(f"  {A} vs {B}: mean {cs.mean():.3f} | at bestA {cs[bests[A]]:.3f} | at bestB {cs[bests[B]]:.3f} | max|.| {np.abs(cs).max():.3f}")

    npz = os.path.join(OUT_DIR, "emo_dirs.npz")
    np.savez(npz, **out)
    print("\nsaved", npz)


if __name__ == "__main__":
    main()
