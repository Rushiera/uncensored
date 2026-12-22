#!/usr/bin/env python
"""verify_own_lora.py <our_lora.gguf> — 校验自建 LoRA 的 delta 数值（行范数行为 / 范数比）。"""
import sys
from pathlib import Path
import numpy as np

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'src' / 'llama.cpp-b13594' / 'gguf-py'))
from gguf.gguf_reader import GGUFReader
from gguf.quants import dequantize

STOCK = str(HERE / 'models' / 'Qwen4-35B-A3B-UD-IQ2_XXS-00001-of-00002.gguf')


def main():
    lr = GGUFReader(sys.argv[1], mode='r')
    sr = GGUFReader(STOCK, mode='r')
    lt = {t.name: t for t in lr.tensors}
    st = {t.name: t for t in sr.tensors}
    for nm in sys.argv[2:] or ['blk.11.attn_output.weight', 'blk.8.ssm_out.weight', 'blk.8.ffn_down_shexp.weight']:
        A = np.array(lt[nm + '.lora_a'].data).astype(np.float32)
        B = np.array(lt[nm + '.lora_b'].data).astype(np.float32)
        t = st[nm]
        W = dequantize(t.data, t.tensor_type).astype(np.float32)
        if A.ndim == 2:
            dW = B @ A
            rel = np.linalg.norm(W + dW, axis=1) / np.linalg.norm(W, axis=1)
            print(f'{nm}: A{A.shape} B{B.shape} ||dW||/||W||={np.linalg.norm(dW)/np.linalg.norm(W):.4f} '
                  f'rownorm mean={rel.mean():.4f} relstd={rel.std()/rel.mean():.4g}')
        else:
            e = 0
            dW = B[e] @ A[e]
            rel = np.linalg.norm(W[e] + dW, axis=1) / np.linalg.norm(W[e], axis=1)
            print(f'{nm}[0]: A{A.shape} B{B.shape} ||dW||/||W||={np.linalg.norm(dW)/np.linalg.norm(W[e]):.4f} '
                  f'rownorm relstd={rel.std()/rel.mean():.4g}')


if __name__ == '__main__':
    main()
