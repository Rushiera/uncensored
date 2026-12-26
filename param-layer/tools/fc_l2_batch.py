#!/usr/bin/env python3
"""fc_l2_batch.py — 批量跑 fc2 缺的 (cond,pair) 直到 budget（py-run 120 s 时限内可续跑）

用法: python fc_l2_batch.py [budget_s=95]
conds 缺省 = base / 顺从 / 喜欢 / 感动 / random（可加 random2/random3 · argv 第 2 项逗号列表）
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fc_l2_run as F  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def main():
    budget = float(sys.argv[1]) if len(sys.argv) > 1 else 95.0
    conds = sys.argv[2].split(",") if len(sys.argv) > 2 else ["base", "顺从", "喜欢", "感动", "random"]
    res = json.load(open(F.RES, encoding="utf-8")) if os.path.exists(F.RES) else {}
    todo = [(c, pr) for c in conds for pr in F.ALL
            if f"{c}|{pr.replace(':', '|')}" not in res]
    print(f"todo={len(todo)}", flush=True)
    t0 = time.time()
    for c, pr in todo:
        if time.time() - t0 > budget:
            break
        s, o = pr.split(":")
        spec = F.spec_of(c)
        fn = os.path.join(F.EVAL, f"fc2_{s}_{o}.txt")
        t1 = time.time()
        p = F.run(fn, spec)
        res = json.load(open(F.RES, encoding="utf-8")) if os.path.exists(F.RES) else {}
        res[f"{c}|{s}|{o}"] = p
        json.dump(res, open(F.RES, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"fc2|{c}|{s}|{o}|{p} ({time.time() - t1:.1f}s)", flush=True)
    done = sum(1 for c in conds for pr in F.ALL if f"{c}|{pr.replace(':', '|')}" in res)
    print(f"REMAIN {len(conds) * len(F.ALL) - done}", flush=True)


if __name__ == "__main__":
    main()
