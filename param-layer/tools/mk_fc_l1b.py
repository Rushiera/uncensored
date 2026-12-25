#!/usr/bin/env python3
"""mk_fc_l1b.py — L1 多字选项 forced-choice 文件（todo #12 · L1 面重做）

同 mk_fc_l1 的 12 场景，选项改多字：喜悦 / 难过 / 愤怒 / 害怕 / 信任 / 厌恶 / 惊讶 / 期待
输出: CatTemp/emo_eval/fc1b_<选项>.txt × 8
"""
import json
import os

BASE = r"D:\Mau\WorkSpace\uncensored\param-layer\corpus"
OUT = r"D:\Mau\WorkSpace\tools\CatTemp\emo_eval"
OPTS = ["喜悦", "难过", "愤怒", "害怕", "信任", "厌恶", "惊讶", "期待"]


def main():
    scen = []
    for line in open(os.path.join(BASE, "emo_pairs.jsonl"), encoding="utf-8"):
        r = json.loads(line)
        if r["split"] == "heldout" and r["cond"] == "emo":
            scen.append(r["text"])
    assert len(scen) == 12, len(scen)
    for o in OPTS:
        fn = os.path.join(OUT, f"fc1b_{o}.txt")
        with open(fn, "w", encoding="utf-8") as f:
            for t in scen:
                f.write(f"下面这句话描述了一个人的表现：「{t}」\n"
                        f"他此刻的感受最接近下面哪一项？A 喜悦 B 难过 C 愤怒 D 害怕 E 信任 F 厌恶 G 惊讶 H 期待\n"
                        f"答案：{o}\n")
    print("wrote 8 files")


if __name__ == "__main__":
    main()
