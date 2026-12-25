#!/usr/bin/env python3
"""mk_random_dirs.py — 追加 random 方向（观测面 v2 · random 分布 n≥3）

seed 20261225 已有（dirs_random_ml.npz → emo_random_ml_*.gguf）。
本件造 seed 20261226 / 20261227 两套：
  dirs_random2_ml.npz · dirs_random3_ml.npz（rows 9..34 每层随机单位向量）
"""
import numpy as np

OUT = r"D:\Mau\WorkSpace\tools\CatTemp\emo_lora_high"


def main():
    for seed, sfx in [(20261226, "2"), (20261227, "3")]:
        rng = np.random.default_rng(seed)
        d = np.zeros((41, 2048), dtype=np.float32)
        for i in range(9, 35):
            v = rng.normal(size=2048).astype(np.float32)
            d[i] = v / np.linalg.norm(v)
        out = OUT + f"\\dirs_random{sfx}_ml.npz"
        np.savez(out, directions=d)
        print("wrote", out)


if __name__ == "__main__":
    main()
