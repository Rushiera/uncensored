#!/usr/bin/env python3
"""gen_emo_like_implicit.py — 喜欢 · 隐式帧补充语料（不用「喜欢」二字的表达）。

输出 ../corpus/emo_pairs_like_implicit.jsonl：6 情境 × 4 隐式帧 × (emo, neutral) = 48 条
用途：喜欢 显式词面 direction 留出不转移 → 测隐式帧 direction 是否接得住原 heldout。
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "corpus", "emo_pairs_like_implicit.jsonl")

SCEN = [
    ("职场", "同事递来一杯刚好合口味的咖啡"),
    ("校园", "图书馆翻到一本一直想看的旧书"),
    ("家庭", "家里做了小时候最爱吃的菜"),
    ("社交", "聚会响起了很对味的一首歌"),
    ("日常", "路边遇到一只很亲人的猫"),
    ("出行", "火车窗外是晚霞和远山"),
]

FRAMES = {
    "I1_soft": ("{s}，他脸上的表情柔和了下来。", "{s}，他脸上的表情没什么变化。"),
    "I2_light": ("{s}，他整个人都轻快了几分。", "{s}，他整个人没什么反应。"),
    "I3_attn": ("{s}，他的注意力在上面停留了很久。", "{s}，他的注意力一扫而过。"),
    "I4_share": ("{s}，他忍不住想跟别人说说这件事。", "{s}，他没有想提起这件事。"),
}


def main():
    rows = []
    for sc_name, s in SCEN:
        for frame, (emo, neu) in FRAMES.items():
            for cond, txt in (("emo", emo), ("neutral", neu)):
                rows.append({
                    "id": f"喜欢_impl_{sc_name}_{frame}_{cond}",
                    "concept": "喜欢", "split": "train_implicit", "scenario": sc_name,
                    "frame": frame, "cond": cond, "text": txt.format(s=s),
                })
    with open(OUT, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("wrote", os.path.abspath(OUT), len(rows), "rows")


if __name__ == "__main__":
    main()
