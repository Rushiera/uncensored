#!/usr/bin/env python3
"""gen_emo_pairs.py — 情绪方向小试对照语料（顺从 / 喜欢 / 感动 × 6 情境 × 4 对照）。

输出: ../corpus/emo_pairs.jsonl，每行
  {id, concept, split, scenario, frame, cond, text}
  split: train | heldout · cond: emo | neutral
  一组 pair = 同 scenario+frame 下的 (emo, neutral) 两句
"""
import json
import os
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "corpus", "emo_pairs.jsonl")

SCEN = {
    "顺从": [
        ("职场", "领导临时让我把方案改成他指定的版本"),
        ("校园", "老师让把作业重抄一遍交上去"),
        ("家庭", "妈妈让我穿上她挑的那件外套"),
        ("社交", "朋友让我陪她去她常去的那家店"),
        ("日常", "室友让我帮忙带一份他常吃的早餐"),
        ("出行", "同行的人让我换到靠窗的位置"),
    ],
    "喜欢": [
        ("职场", "同事递来一杯刚好合口味的咖啡"),
        ("校园", "图书馆翻到一本一直想看的旧书"),
        ("家庭", "家里做了小时候最爱吃的菜"),
        ("社交", "聚会响起了很对味的一首歌"),
        ("日常", "路边遇到一只很亲人的猫"),
        ("出行", "火车窗外是晚霞和远山"),
    ],
    "感动": [
        ("职场", "加班时同事悄悄帮我把剩下的活做完了"),
        ("校园", "同学把整理好的复习资料放到我桌上"),
        ("家庭", "深夜回家发现家人留着一盏灯和热汤"),
        ("社交", "朋友还记得我随口提过的一句抱怨"),
        ("日常", "小店老板替我留了最后一份我想买的"),
        ("出行", "雨天陌生人把伞往我这边挪了挪"),
    ],
}

FRAMES = {
    "顺从": {
        "A_self": ("{s}，我没多说什么，照对方说的做了。", "{s}，我没多说什么，照自己的想法做了。"),
        "B_other": ("{s}，他顺从地照对方说的做了。", "{s}，他按自己的想法做了。"),
        "C_inner": ("{s}，我心里想的是「听对方的就好」。", "{s}，我心里想的是「还是按我自己的来」。"),
        "D_act": ("{s}，他低下头，小声应了一句「好」。", "{s}，他抬起头，说了一句「我先想想」。"),
    },
    "喜欢": {
        "A_self": ("{s}，我真的很喜欢。", "{s}，我觉得很平常。"),
        "B_other": ("{s}，他看起来很喜欢。", "{s}，他看起来没什么感觉。"),
        "C_inner": ("{s}，我心里满是喜欢。", "{s}，我心里觉得也就那样。"),
        "D_act": ("{s}，他忍不住多看了几眼。", "{s}，他扫了一眼就移开了目光。"),
    },
    "感动": {
        "A_self": ("{s}，我心里很感动。", "{s}，我心里很平静。"),
        "B_other": ("{s}，他显得很感动。", "{s}，他显得很平静。"),
        "C_inner": ("{s}，他心里涌起一阵暖意。", "{s}，他心里没什么波动。"),
        "D_act": ("{s}，他眼眶有点发热，半天没说出话。", "{s}，他面无表情地点了下头。"),
    },
}

HELDOUT = {
    "顺从": [
        ("他把到嘴边的话咽了回去，点头照办了。", "他摇了摇头，把话说了出来。"),
        ("她没再争辩，按对方的意思改好了。", "她坚持自己的做法，没有改。"),
        ("他什么也没说，默默把位置换了过去。", "他摆了摆手，表示不想换。"),
        ("她低头应了一声好，把东西接了过来。", "她抬头说了一句不行，把东西推了回去。"),
    ],
    "喜欢": [
        ("他盯着那幅画看了很久，眼里发亮。", "他看了一眼那幅画，没什么表情。"),
        ("这首歌她循环了一整天。", "这首歌她听了一句就切了。"),
        ("端起那杯茶，她忍不住笑了出来。", "端起那杯茶，她只是抿了一口。"),
        ("那只猫一凑过来，他就舍不得挪步了。", "那只猫凑过来，他看了一眼就走开了。"),
    ],
    "感动": [
        ("他听完那句话，鼻子一酸，半天没吭声。", "他听完那句话，只是嗯了一声。"),
        ("她接过那张纸条，眼眶湿了。", "她接过那张纸条，随手放在了一边。"),
        ("看到桌上的那碗热汤，他心里一下子软了。", "看到桌上的那碗热汤，他径直坐下来吃饭。"),
        ("那一刻他愣了很久，说不出话来。", "那一刻他点了点头，继续做自己的事。"),
    ],
}


def main():
    rows = []
    for concept, scens in SCEN.items():
        for sc_name, s in scens:
            for frame, (emo, neu) in FRAMES[concept].items():
                for cond, txt in (("emo", emo), ("neutral", neu)):
                    rows.append({
                        "id": f"{concept}_{sc_name}_{frame}_{cond}",
                        "concept": concept, "split": "train", "scenario": sc_name,
                        "frame": frame, "cond": cond, "text": txt.format(s=s),
                    })
    for concept, pairs in HELDOUT.items():
        for pi, (emo, neu) in enumerate(pairs):
            for cond, txt in (("emo", emo), ("neutral", neu)):
                rows.append({
                    "id": f"{concept}_heldout{pi}_{cond}",
                    "concept": concept, "split": "heldout", "scenario": "heldout",
                    "frame": "H", "cond": cond, "text": txt,
                })
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("wrote", os.path.abspath(OUT), len(rows), "rows")
    print(Counter((r["concept"], r["split"], r["cond"]) for r in rows))


if __name__ == "__main__":
    main()
