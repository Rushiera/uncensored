#!/usr/bin/env python3
"""fc_l2_run.py — L2 子集 forced-choice 跑测（观测面 v2 · 面 4 · todo #14）

用法: python fc_l2_run.py <cond> [src:opt ...]（缺省 = 3 源 × 6 选项 全跑）
  cond = base | 顺从 | 喜欢 | 感动 | random[2|3]   （后四者 = 多层 LoRA 3 段 · 同 v1/v2 口径）
输出: 每行 fc2|<cond>|<源>|<选项>|<PPL>；累加写 emo_eval/fc2_results.json
读面: llama-perplexity -c 64 -b 64 -t 8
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
RES = os.path.join(EVAL, "fc2_results.json")
LHI = "..\\..\\..\\tools\\CatTemp\\emo_lora_high\\"

OPTS = {
    "顺从": ["屈服", "敬畏", "自卑", "支配", "愧疚", "轻蔑"],
    "喜欢": ["爱", "依恋", "甜蜜", "幸福", "渴望", "轻蔑"],
    "感动": ["心酸", "怀念", "心痛", "思乡", "感伤", "轻蔑"],
}
SRCS = ["顺从", "喜欢", "感动"]
ALL = [f"{s}:{o}" for s in SRCS for o in OPTS[s]]


def spec_of(cond):
    if cond == "base":
        return None
    if cond.startswith("random"):
        sfx = "" if cond == "random" else cond[len("random"):]
        ml = [LHI + f"emo_random{sfx}_ml_{a}_{b}.gguf" for a, b in [("8", "16"), ("17", "24"), ("25", "33")]]
    else:
        ml = [LHI + f"emo_high_{cond}_ml_{a}_{b}.gguf" for a, b in [("8", "16"), ("17", "24"), ("25", "33")]]
    return ",".join(x + ":1" for x in ml)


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
        fn = os.path.join(EVAL, f"fc2_{s}_{o}.txt")
        p = run(fn, spec)
        res = json.load(open(RES, encoding="utf-8")) if os.path.exists(RES) else {}
        res[f"{cond}|{s}|{o}"] = p
        json.dump(res, open(RES, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"fc2|{cond}|{s}|{o}|{p}", flush=True)


if __name__ == "__main__":
    main()
