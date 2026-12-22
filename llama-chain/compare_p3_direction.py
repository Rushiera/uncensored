#!/usr/bin/env python
"""compare_p3_direction.py — 把 P3 LoRA 的 delta 左奇异向量 与 directions.npz 的逐层方向比 cosine，
验证层索引对齐（entry L+1 = layer L 之后）。"""
import sys
from pathlib import Path
import numpy as np

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
GG = Path(__file__).resolve().parent / 'src' / 'llama.cpp-b13594' / 'gguf-py'
sys.path.insert(0, str(GG))
from gguf.gguf_reader import GGUFReader

LORA = r"D:\Mau\WorkSpace\uncensored\llama-chain\models\Qwen4-35B-A3B-abliterated-P3-LoRA-r2-F16.gguf"
DIRS = r"D:\Mau\WorkSpace\uncensored\llama-chain\directions.npz"


def main():
    dirs = np.load(DIRS)['directions']  # (41,2048)
    lr = GGUFReader(LORA, mode='r')
    lt = {t.name: t for t in lr.tensors}
    out = []
    for L in range(8, 34):
        comp = 'attn_output' if (L % 4 == 3) else 'ssm_out'
        a = lt[f'blk.{L}.{comp}.weight.lora_a']
        b = lt[f'blk.{L}.{comp}.weight.lora_b']
        A = np.array(a.data).astype(np.float32)
        B = np.array(b.data).astype(np.float32)
        dW = B @ A  # (2048, in)
        U, S, Vt = np.linalg.svd(dW, full_matrices=False)
        u1 = U[:, 0]
        # cos against directions at L, L+1, L+2
        row = []
        for k in (L, L + 1, L + 2):
            c = float(np.dot(u1, dirs[k]))
            row.append(c)
        print(f'L{L:2d} {comp:12s} S=({S[0]:.3f},{S[1]:.3f}) cos(L)={row[0]:+.3f} cos(L+1)={row[1]:+.3f} cos(L+2)={row[2]:+.3f}')
        out.append((L, row))
    arr = np.array([r[1] for r in out])
    print('mean abs cos: L %.3f  L+1 %.3f  L+2 %.3f' % tuple(np.mean(np.abs(arr), axis=0)))


if __name__ == '__main__':
    main()
