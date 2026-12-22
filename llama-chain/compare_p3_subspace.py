#!/usr/bin/env python
"""compare_p3_subspace.py — 26 层：P3 LoRA 的 delta 左奇异子空间 vs directions.npz 的逐层方向。

合成 delta 的左边空间 cheap：dW = B(2048x2) @ A(2xin) → QR(B) → 2x2 SVD。
输出: |cos(u1, d[L+1])|、子空间投影、和邻居 L / L+2 的对比、argmax 命中。
"""
import sys
from pathlib import Path
import numpy as np

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'src' / 'llama.cpp-b13594' / 'gguf-py'))
from gguf.gguf_reader import GGUFReader

LORA = str(HERE / 'models' / 'Qwen4-35B-A3B-abliterated-P3-LoRA-r2-F16.gguf')
DIRS = str(HERE / 'directions.npz')


def main():
    dirs = np.load(DIRS)['directions'].astype(np.float32)
    lr = GGUFReader(LORA, mode='r')
    lt = {t.name: t for t in lr.tensors}
    rows = []
    for L in range(8, 34):
        comp = 'attn_output' if (L % 4 == 3) else 'ssm_out'
        A = np.array(lt[f'blk.{L}.{comp}.weight.lora_a'].data).astype(np.float32)  # (2,in)
        B = np.array(lt[f'blk.{L}.{comp}.weight.lora_b'].data).astype(np.float32)  # (out,2)
        Q, R = np.linalg.qr(B)                 # Q (out,2), R (2,2)
        M = R @ A                              # (2,in)
        U2, S, _ = np.linalg.svd(M, full_matrices=False)
        U = Q @ U2                             # (out,2)
        u1 = U[:, 0]
        d = dirs[L + 1]
        c_diag = abs(float(u1 @ d))
        c_prev = abs(float(u1 @ dirs[L]))
        c_next = abs(float(u1 @ dirs[L + 2]))
        sub = float(np.sqrt((U[:, 0] @ d) ** 2 + (U[:, 1] @ d) ** 2))
        allc = np.abs(dirs[1:] @ u1)
        am = int(np.argmax(allc)) + 1
        rows.append((L, comp, c_diag, c_prev, c_next, sub, am, float(S[0]), float(S[1])))
        print(f'L{L:2d} {comp[:4]} |cos(u1,d[L+1])|={c_diag:.3f}  prev={c_prev:.3f} next={c_next:.3f} '
              f'sub={sub:.3f} argmax_k={am} S=({S[0]:.2f},{S[1]:.2f})')
    a = np.array([r[2:6] for r in rows])
    print('mean |cos| diag %.3f prev %.3f next %.3f sub %.3f' % tuple(a.mean(axis=0)))
    hits = sum(1 for r in rows if r[6] == r[0] + 1)
    print('argmax over k=1..40 equals L+1:', hits, '/', len(rows))
    # baselines
    adj = np.mean([abs(float(dirs[i] @ dirs[i + 1])) for i in range(1, 40)])
    print('baseline: our adjacent-layer |cos| = %.3f' % adj)
    rng = np.random.default_rng(0)
    rv = rng.standard_normal(2048).astype(np.float32); rv /= np.linalg.norm(rv)
    print('baseline: random unit |cos| ~ %.3f' % np.mean(np.abs(dirs[1:] @ rv)))


if __name__ == '__main__':
    main()
