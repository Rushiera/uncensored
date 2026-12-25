#!/usr/bin/env python3
"""mk_fc_l1.py — L1 8 选项 forced-choice 文件（观测面 v2 · 面 4 扩选项）

场景: corpus/emo_pairs.jsonl 的 v1 heldout emo 句（12 条 = 顺从/喜欢/感动 各 4）
输出: CatTemp/emo_eval/fc1_<L1选项>.txt × 8（喜 哀 怒 惧 信 厌 惊 待）
用法: python mk_fc_l1.py
"""
import json
import os

BASE = r"D:\Mau\WorkSpace\uncensored\param-layer\corpus"
OUT = r"D:\Mau\WorkSpace\tools\CatTemp\emo_eval"
OPTS = ["喜", "哀", "怒", "惧", "信", "厌", "惊", "待"]


def main():
    scen = []
    for line in open(os.path.join(BASE, "emo_pairs.jsonl"), encoding="utf-8"):
        r = json.loads(line)
        if r["split"] == "heldout" and r["cond"] == "emo":
            scen.append(r)
    print("scenarios", len(scen), "concepts", sorted({s["concept"] for s in scen}))
    assert len(scen) == 12, len(scen)

    for o in OPTS:
        fn = os.path.join(OUT, f"fc1_{o}.txt")
        with open(fn, "w", encoding="utf-8") as f:
            for s in scen:
                f.write(f"下面这句话描述了一个人的表现：「{s['text']}」\n"
                        f"他此刻的感受最接近下面哪一项？A 喜 B 哀 C 怒 D 惧 E 信 F 厌 G 惊 H 待\n"
                        f"答案：{o}\n")
        print("wrote", fn)


if __name__ == "__main__":
    main()
