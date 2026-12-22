#!/usr/bin/env python
"""check_p3_lora_rows.py — 用 P3 LoRA 验证『FULL row-normalization』假设：
delta = B@A 加回后行范数应≈原始行范数（rank-2 SVD 近似）。
"""
import sys
from pathlib import Path
import numpy as np

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
GG = Path(__file__).resolve().parent / 'src' / 'llama.cpp-b13594' / 'gguf-py'
sys.path.insert(0, str(GG))
from gguf.gguf_reader import GGUFReader
from gguf.quants import dequantize

LORA = r"D:\Mau\WorkSpace\uncensored\llama-chain\models\Qwen4-35B-A3B-abliterated-P3-LoRA-r2-F16.gguf"
STOCK = r"D:\Mau\WorkSpace\uncensored\llama-chain\models\Qwen4-35B-A3B-UD-IQ2_XXS-00001-of-00002.gguf"


def main():
    names = sys.argv[1:] or ["blk.11.attn_output.weight", "blk.8.ssm_out.weight",
                             "blk.8.ffn_down_shexp.weight"]
    lr = GGUFReader(LORA, mode='r')
    sr = GGUFReader(STOCK, mode='r')
    lt = {t.name: t for t in lr.tensors}
    st = {t.name: t for t in sr.tensors}
    for nm in names:
        a = lt[nm + '.lora_a']
        b = lt[nm + '.lora_b']
        A = np.array(a.data).astype(np.float32)
        B = np.array(b.data).astype(np.float32)
        print('\n==', nm)
        print('  A shape', A.shape, 'B shape', B.shape, 'A norm', np.linalg.norm(A), 'B norm', np.linalg.norm(B))
        base = st[nm]
        print('  base type', base.tensor_type.name, 'shape', base.shape)
        Wq = dequantize(base.data, base.tensor_type)
        # Wq shape: (out, in) for 2D  (numpy reversed dims from ne)
        W = np.asarray(Wq, dtype=np.float32)
        if W.ndim == 2:
            # ne = [in, out] -> numpy shape (out, in)  ✓
            dW = B @ A  # (out, in)
            rn0 = np.linalg.norm(W, axis=1)
            rn1 = np.linalg.norm(W + dW, axis=1)
            rel = rn1 / rn0
            print('  ||dW||_F %.4g  ||W||_F %.4g  ratio %.4g' % (np.linalg.norm(dW), np.linalg.norm(W), np.linalg.norm(dW) / np.linalg.norm(W)))
            print('  row-norm ratio (||W+dW||/||W||): mean %.4f  min %.4f  max %.4f  relstd %.4g'
                  % (rel.mean(), rel.min(), rel.max(), rel.std() / rel.mean()))
            # cos of delta row 0 with v? print delta singular values quickly
            sv = np.linalg.svd(dW, compute_uv=False)
            print('  top-5 singular values of dW:', sv[:5])
        else:
            print('  3D skipped in this quick check; shape', W.shape)


if __name__ == '__main__':
    main()
