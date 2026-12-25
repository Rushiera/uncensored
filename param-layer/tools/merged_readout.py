#!/usr/bin/env python
"""merged_readout.py — 在 merged 底座（trunk40 已合并 → shard1 副本 + PLE 硬链接）上跑黑盒读出

用法: python merged_readout.py <group> [cell ...]
  group:
    fc4   → fc_{顺从,喜欢,感动,平静}.txt（4 选项 forced-choice · v1 同款）
    ppl   → eval_<C>_{emo,neutral}.txt（3 概念 × emo/neutral · PPL 矩阵）
    fcs   → fcs_<源>_<选项>.txt（来源分表 3 源 × 4 选项）
    fc1   → fc1_<8 单字>.txt（L1 单字 8 选项）
    fc1b  → fc1b_<8 多字>.txt（L1 多字 8 选项）
输出: 每行 <group>|<cell>|<PPL>；累加写 emo_eval/merged_readout.json
"""
import json
import os
import re
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

EXE = r"D:\Mau\WorkSpace\uncensored\llama-chain\b13594\llama-perplexity.exe"
MODEL = r"D:\Mau\WorkSpace\tools\CatTemp\emo_merged\qwen4-merged-00001-of-00002.gguf"
CWD = r"D:\Mau\WorkSpace\uncensored\llama-chain\b13594"
EVAL = r"D:\Mau\WorkSpace\tools\CatTemp\emo_eval"
RES = os.path.join(EVAL, "merged_readout.json")
BASE_MODEL = r"D:\Mau\WorkSpace\uncensored\Strata-data\models\qwen4-35b-a3b\Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-abliterated-00001-of-00002.gguf"
USE_BASE = "--base" in sys.argv
if USE_BASE:
    MODEL = BASE_MODEL
    RES = os.path.join(EVAL, "merged_readout_base.json")
    sys.argv = [a for a in sys.argv if a != "--base"]

OPTS = ["顺从", "喜欢", "感动", "平静"]
CONCS = ["顺从", "喜欢", "感动"]
L1 = ["喜", "哀", "怒", "惧", "信", "厌", "惊", "待"]
L1B = ["喜悦", "难过", "愤怒", "害怕", "信任", "厌恶", "惊讶", "期待"]


def cells(group):
    if group == "fc4":
        return [(o, f"fc_{o}.txt") for o in OPTS]
    if group == "ppl":
        return [(f"{c}|{k}", f"eval_{c}_{k}.txt") for c in CONCS for k in ("emo", "neutral")]
    if group == "fcs":
        return [(f"{s}|{o}", f"fcs_{s}_{o}.txt") for s in CONCS for o in OPTS]
    if group == "fc1":
        return [(w, f"fc1_{w}.txt") for w in L1]
    if group == "fc1b":
        return [(w, f"fc1b_{w}.txt") for w in L1B]
    raise SystemExit("group?")


def run(fn):
    args = [EXE, "-m", MODEL, "-f", fn, "-c", "64", "-b", "64", "-t", "8"]
    t0 = time.time()
    r = subprocess.run(args, cwd=CWD, capture_output=True)
    err = r.stderr.decode("utf-8", "replace")
    m = re.search(r"Final estimate: PPL = ([0-9.]+)", err)
    return (float(m.group(1)) if m else None), time.time() - t0


def main():
    group = sys.argv[1]
    only = set(sys.argv[2:])
    res = json.load(open(RES, encoding="utf-8")) if os.path.exists(RES) else {}
    for cell, fn in cells(group):
        if only and cell not in only:
            continue
        key = f"{group}|{cell}"
        p, dt = run(os.path.join(EVAL, fn))
        res[key] = p
        json.dump(res, open(RES, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"{key}|{p}|{dt:.1f}s", flush=True)


if __name__ == "__main__":
    main()
