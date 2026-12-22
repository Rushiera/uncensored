#!/usr/bin/env python
"""dirs_cos.py — directions.npz 逐层方向的自相关结构（验证对齐是否可区分）。"""
import sys
import numpy as np

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
D = np.load(r"D:\Mau\WorkSpace\uncensored\llama-chain\directions.npz")
dirs = D['directions']
print('dirs shape', dirs.shape, 'norm rows', np.linalg.norm(dirs[1:], axis=1)[:5])
G = dirs @ dirs.T
for L in (8, 11, 15, 20, 25, 30, 33):
    print('L', L, 'cos(d[L+1], d[k]) for k =', L - 2, '..', L + 4, ':', [round(float(G[L + 1, k]), 3) for k in range(L - 2, min(L + 5, 41))])
print('diag abs of G[1:]:', np.round(np.abs(np.diag(G[1:])), 3)[:5])
print('mean |cos| adjacent:', float(np.mean(np.abs([G[i, i + 1] for i in range(1, 40)]))))
print('mean |cos| 5 apart:', float(np.mean(np.abs([G[i, i + 5] for i in range(1, 36)]))))
print('mean |cos| 10 apart:', float(np.mean(np.abs([G[i, i + 10] for i in range(1, 31)]))))
# raw (non-orth) versions too
dirs_raw = D['directions_raw']
G2 = dirs_raw @ dirs_raw.T
print('raw mean |cos| adjacent:', float(np.mean(np.abs([G2[i, i + 1] for i in range(1, 40)]))))
