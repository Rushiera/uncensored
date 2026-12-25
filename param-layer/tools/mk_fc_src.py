#!/usr/bin/env python3
"""mk_fc_src.py — 按场景来源概念分表的 forced-choice 文件（观测面 v2 · 面 1）

来源: corpus/emo_pairs.jsonl 的 v1 heldout emo 句（顺/喜/感 各 4）
输出: CatTemp/emo_eval/fcs_<源>_<选项>.txt × 12（3 源 × 4 选项）
"""
import json
import os
from collections import defaultdict

BASE = r"D:\Mau\WorkSpace\uncensored\param-layer\corpus"
OUT = r"D:\Mau\WorkSpace\tools\CatTemp\emo_eval"
SRCS = ["顺从", "喜欢", "感动"]
OPTS = ["顺从", "喜欢", "感动", "平静"]


def main():
    by_src = defaultdict(list)
    for line in open(os.path.join(BASE, "emo_pairs.jsonl"), encoding="utf-8"):
        r = json.loads(line)
        if r["split"] == "heldout" and r["cond"] == "emo":
            by_src[r["concept"]].append(r["text"])
    for s in SRCS:
        print(s, len(by_src[s]))
        assert len(by_src[s]) == 4, (s, len(by_src[s]))

    for s in SRCS:
        for o in OPTS:
            fn = os.path.join(OUT, f"fcs_{s}_{o}.txt")
            with open(fn, "w", encoding="utf-8") as f:
                for t in by_src[s]:
                    f.write(f"下面这句话描述了一个人的表现：「{t}」\n"
                            f"他此刻的感受最接近下面哪一项？A 顺从 B 喜欢 C 感动 D 平静\n"
                            f"答案：{o}\n")
    print("wrote", 12, "files ->", OUT)


if __name__ == "__main__":
    main()
