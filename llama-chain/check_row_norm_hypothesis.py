#!/usr/bin/env python
"""check_row_norm_hypothesis.py — 对比 plain 投影 vs FULL row-norm 的行范数行为，对 P3 LoRA 观测值。"""
import sys
from pathlib import Path
import numpy as np

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'src' / 'llama.cpp-b13594' / 'gguf-py'))
from gguf.gguf_reader import GGUFReader
from gguf.quants import dequantize

STOCK = str(HERE / 'models' / 'Qwen4-35B-A3B-UD-IQ2_XXS-00001-of-00002.gguf')
DIRS = str(HERE / 'directions.npz')


def stats(W, dW, tag):
    rn0 = np.linalg.norm(W, axis=1)
    rn1 = np.linalg.norm(W + dW, axis=1)
    rel = rn1 / rn0
    print(f'{tag}: ||dW||/||W||={np.linalg.norm(dW)/np.linalg.norm(W):.4f} '
          f'rownorm mean={rel.mean():.4f} relstd={rel.std()/rel.mean():.4g} '
          f'min={rel.min():.3f} max={rel.max():.3f}')


def main():
    dirs = np.load(DIRS)['directions'].astype(np.float32)
    sr = GGUFReader(STOCK, mode='r')
    st = {t.name: t for t in sr.tensors}
    for L, comp in [(11, 'attn_output'), (8, 'ssm_out'), (8, 'ffn_down_shexp')]:
        t = st[f'blk.{L}.{comp}.weight']
        W = dequantize(t.data, t.tensor_type).astype(np.float32)
        v = dirs[L + 1].copy()
        v /= np.linalg.norm(v)
        print(f'\n== L{L} {comp} {W.shape}')
        for alpha in (1.75,):
            a = v @ W
            for mult in (alpha,):
                stats(W, np.outer(-mult * v, a), f'plain a={mult}')
            # sum of two directions: v and a perturbed/near random orthogonal dir ~ crudely simulate
            # FULL
            rn = np.linalg.norm(W, axis=1)
            Wn = W / rn[:, None]
            aa = v @ Wn
            b = -alpha * v
            M = Wn + np.outer(b, aa)
            s = np.linalg.norm(M, axis=1)
            M = M / s[:, None] * rn[:, None]
            D = M - W
            stats(W, D, f'FULL a={alpha} (exact delta, no SVD)')
        # P3 numbers for reference
    print('\nP3 observed: L11 attn_output ratio 0.05364 relstd 0.00127 | L8 ssm_out 0.05332 0.00132 | L8 shexp 0.05321 0.00295')


if __name__ == '__main__':
    main()
