#!/usr/bin/env python3
"""fc_src_run.py — 按场景来源分表的 forced-choice 跑测（观测面 v2 · 面 1）

用法: python fc_src_run.py <cond> [src:opt ...]（缺省 = 3 源 × 4 选项 全跑）
  cond = base | 顺从 | 喜欢 | 感动 | random   （后四者 = 多层 LoRA 3 段）
  cond 可带 @<scale>（例 顺从@-1 = 取反 → 同号 +sign LoRA）
输出: 每行 fcs|<cond>|<源>|<选项>|<PPL>；累加写 emo_eval/fcs_results.json
读面: llama-perplexity -c 64 -b 64
"""
import json
import os
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

EXE = r"D:\Mau\WorkSpace\uncensored\llama-chain\b13594\llama-perplexity.exe"
MODEL = r"D:\Mau\WorkSpace\uncensored\Strata-data\models\qwen4-35b-a3b\Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-abliterated-00001-of-00002.gguf"
CWD = r"D:\Mau\WorkSpace\uncensored\llama-chain\b13594"
EVAL = r"D:\Mau\WorkSpace\tools\CatTemp\emo_eval"
RES = os.path.join(EVAL, "fcs_results.json")
LHI = "..\\..\\..\\tools\\CatTemp\\emo_lora_high\\"

SRCS = ["顺从", "喜欢", "感动"]
OPTS = ["顺从", "喜欢", "感动", "平静"]
ALL = [f"{s}:{o}" for s in SRCS for o in OPTS]


def spec_of(cond):
    if cond == "base":
        return None
    scale = "1"
    if "@" in cond:
        cond, scale = cond.split("@")
    if cond.startswith("random"):
        sfx = "" if cond == "random" else cond[len("random"):]
        ml = [LHI + f"emo_random{sfx}_ml_{a}_{b}.gguf" for a, b in [("8", "16"), ("17", "24"), ("25", "33")]]
    else:
        ml = [LHI + f"emo_high_{cond}_ml_{a}_{b}.gguf" for a, b in [("8", "16"), ("17", "24"), ("25", "33")]]
    return ",".join(x + ":" + scale for x in ml)


def run(fn, spec):
    args = [EXE, "-m", MODEL, "-f", fn, "-c", "64", "-b", "64", "-t", "8"]
    if spec:
        args += ["--lora-scaled", spec]
    r = subprocess.run(args, cwd=CWD, capture_output=True)
    err = r.stderr.decode("utf-8", "replace")
    m = re.search(r"Final estimate: PPL = ([0-9.]+)", err)
    return float(m.group(1)) if m else None


def main():
    cond = sys.argv[1]
    pairs = sys.argv[2:] or ALL
    spec = spec_of(cond)
    for pr in pairs:
        s, o = pr.split(":")
        fn = os.path.join(EVAL, f"fcs_{s}_{o}.txt")
        p = run(fn, spec)
        res = json.load(open(RES, encoding="utf-8")) if os.path.exists(RES) else {}
        res[f"{cond}|{s}|{o}"] = p
        json.dump(res, open(RES, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"fcs|{cond}|{s}|{o}|{p}", flush=True)


if __name__ == "__main__":
    main()
