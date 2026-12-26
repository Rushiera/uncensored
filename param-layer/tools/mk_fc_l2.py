#!/usr/bin/env python3
"""mk_fc_l2.py — L2 子集 forced-choice 文件（观测面 v2 · 面 4 · todo #14）

按源 concept 挑 L2 选项（compose vs L3 compose_hint · 尾部 轻蔑 = 三类共用对照）：
  顺从(信,惧) → 屈服 敬畏 自卑 支配 愧疚 轻蔑
  喜欢(喜,信) → 爱 依恋 甜蜜 幸福 渴望 轻蔑
  感动(哀,喜) → 心酸 怀念 心痛 思乡 感伤 轻蔑
输出: CatTemp/emo_eval/fc2_<源>_<选项>.txt × 18（3 源 × 6 选项 · 每文件 4 场景）
"""
import json
import os
from collections import defaultdict

BASE = r"D:\Mau\WorkSpace\uncensored\param-layer\corpus"
OUT = r"D:\Mau\WorkSpace\tools\CatTemp\emo_eval"
SRCS = ["顺从", "喜欢", "感动"]
OPTS = {
    "顺从": ["屈服", "敬畏", "自卑", "支配", "愧疚", "轻蔑"],
    "喜欢": ["爱", "依恋", "甜蜜", "幸福", "渴望", "轻蔑"],
    "感动": ["心酸", "怀念", "心痛", "思乡", "感伤", "轻蔑"],
}
LETTERS = "ABCDEF"


def main():
    by_src = defaultdict(list)
    for line in open(os.path.join(BASE, "emo_pairs.jsonl"), encoding="utf-8"):
        r = json.loads(line)
        if r["split"] == "heldout" and r["cond"] == "emo":
            by_src[r["concept"]].append(r["text"])
    n = 0
    for s in SRCS:
        assert len(by_src[s]) == 4, (s, len(by_src[s]))
        opts = OPTS[s]
        q = "他此刻的感受最接近下面哪一项？" + " ".join(
            f"{LETTERS[i]} {o}" for i, o in enumerate(opts))
        for o in opts:
            fn = os.path.join(OUT, f"fc2_{s}_{o}.txt")
            with open(fn, "w", encoding="utf-8") as f:
                for t in by_src[s]:
                    f.write(f"下面这句话描述了一个人的表现：「{t}」\n{q}\n答案：{o}\n")
            n += 1
        print("wrote", s, len(opts), "opts")
    print("total files", n)


if __name__ == "__main__":
    main()
