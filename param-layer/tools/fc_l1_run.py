#!/usr/bin/env python3
"""fc_l1_run.py — L1 8 选项 forced-choice 跑测（观测面 v2 · 面 4）

用法: python fc_l1_run.py <cond> [选项...]
  cond = base | 顺从 | 喜欢 | 感动 | random      （后四者 = 多层 LoRA；同 v1 fc_run 的 3 段挂法）
输出: 每行 fc1|<cond>|<选项>|<PPL>；结果累加写 emo_eval/fc1_results.json（跨调用续存）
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
RES = os.path.join(EVAL, "fc1_results.json")
LHI = "..\\..\\..\\tools\\CatTemp\\emo_lora_high\\"

OPTS = ["喜", "哀", "怒", "惧", "信", "厌", "惊", "待"]


def spec_of(cond):
    if cond == "base":
        return None
    if cond == "random":
        ml = [LHI + "emo_random_ml_8_16.gguf", LHI + "emo_random_ml_17_24.gguf", LHI + "emo_random_ml_25_33.gguf"]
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
    opts = sys.argv[2:] or OPTS
    spec = spec_of(cond)
    for o in opts:
        fn = os.path.join(EVAL, f"fc1_{o}.txt")
        p = run(fn, spec)
        res = json.load(open(RES, encoding="utf-8")) if os.path.exists(RES) else {}
        res[f"{cond}|{o}"] = p
        json.dump(res, open(RES, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"fc1|{cond}|{o}|{p}", flush=True)


if __name__ == "__main__":
    main()
