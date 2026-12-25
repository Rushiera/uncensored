#!/usr/bin/env python3
"""fc_tag_run.py — 通用 forced-choice 跑测（观测面 v2）

用法: python fc_tag_run.py <tag> <opt> [opt...]     （opt ∈ 顺从/喜欢/感动/平静，用 fc_<opt>.txt 12 场景）
  tag:
    base                → 无 LoRA
    顺从|喜欢|感动       → emo_high_<C>_ml_{8_16,17_24,25_33} · scale 1.0（v1 同款）
    <C>@<s>             → 同上，scale = s（剂量曲线；s 例 0.25/0.5/1.5/2.0）
    u2_<C>              → emo_u2_<C>_ml_*（子空间第 2 维）· scale 1.0
    random|random2|random3 → emo_random*_ml_* · scale 1.0
输出: 每行 fc|<tag>|<opt>|<PPL>；累加写 emo_eval/fc_tag_results.json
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
RES = os.path.join(EVAL, "fc_tag_results.json")
LHI = "..\\..\\..\\tools\\CatTemp\\emo_lora_high\\"

SEGS = [("8", "16"), ("17", "24"), ("25", "33")]
FULL_SEGS = [("0", "7")] + SEGS + [("34", "39")]


def spec_of(tag):
    """→ (spec string or None)

    前缀 full_ → 全层 5 段 0–39（120 writer）：full_<C> / full_random[2|3]（可带 @scale）
    """
    if tag == "base":
        return None
    scale = "1"
    if "@" in tag:
        tag, scale = tag.split("@")
    segs = SEGS
    if tag.startswith("full_"):
        segs = FULL_SEGS
        tag = tag[len("full_"):]
    if tag.startswith("u2_"):
        C = tag[3:]
        files = [LHI + f"emo_u2_{C}_ml_{a}_{b}.gguf" for a, b in segs]
    elif tag.startswith("random"):
        sfx = "" if tag == "random" else tag[len("random"):]
        files = [LHI + f"emo_random{sfx}_ml_{a}_{b}.gguf" for a, b in segs]
    else:
        C = tag
        files = [LHI + f"emo_high_{C}_ml_{a}_{b}.gguf" for a, b in segs]
    return ",".join(f + ":" + scale for f in files)


def run(fn, spec):
    args = [EXE, "-m", MODEL, "-f", fn, "-c", "64", "-b", "64", "-t", "8"]
    if spec:
        args += ["--lora-scaled", spec]
    r = subprocess.run(args, cwd=CWD, capture_output=True)
    err = r.stderr.decode("utf-8", "replace")
    m = re.search(r"Final estimate: PPL = ([0-9.]+)", err)
    return float(m.group(1)) if m else None


def main():
    tag = sys.argv[1]
    opts = sys.argv[2:]
    spec = spec_of(tag)
    for o in opts:
        fn = os.path.join(EVAL, f"fc_{o}.txt")
        p = run(fn, spec)
        res = json.load(open(RES, encoding="utf-8")) if os.path.exists(RES) else {}
        res[f"{tag}|{o}"] = p
        json.dump(res, open(RES, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"fc|{tag}|{o}|{p}", flush=True)


if __name__ == "__main__":
    main()
