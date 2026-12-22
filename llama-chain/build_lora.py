#!/usr/bin/env python
"""build_lora.py — directions.npz → rank-2 LoRA GGUF（P3 配方：FULL row normalization · flat L8–L33 · α 默认 1.75）

用法:
  build_lora.py <directions.npz> <stock.gguf> <out.gguf> [alpha] [--selftest]

算法（照 heretic/modifiers/abliteration.py FULL 分支）:
  W: (out, in) float32（从 stock 反量化）
  v: 该层 residual direction（norm 1）
  rn = row_norm(W); Wn = W / rn
  a  = v @ Wn        (in,)
  b  = -alpha * v    (out,)
  M  = Wn + outer(b, a); M = M / row_norm(M) * rn     # 保行范数
  D  = M - W
  top-r SVD(D): B = U[:, :r] * sqrt(S), A = sqrt(S) * Vt[:r]
  写 .lora_a = A [r, in]，.lora_b = B [out, r]（experts 加 [E] 维）
"""
import sys
import time
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'src' / 'llama.cpp-b13594' / 'gguf-py'))
from gguf.gguf_reader import GGUFReader
from gguf.quants import dequantize
import gguf
from gguf.gguf_writer import GGUFWriter

LAYERS = list(range(8, 34))


def full_lora(W, v, alpha, r=2, rng=None, oversample=6, niter=6):
    """W: (E, out, in) float32 · v: (out,) unit · returns A (E,r,in), B (E,out,r) float32."""
    E, out, inn = W.shape
    if rng is None:
        rng = np.random.default_rng(0)
    rn = np.linalg.norm(W, axis=2) + 1e-30            # (E,out)
    Wn = W / rn[:, :, None]
    a = Wn.transpose(0, 2, 1) @ v                      # (E,in)  = v^T Wn
    b = (-alpha * v).astype(np.float32)                # (out,)
    M = Wn + b[None, :, None] * a[:, None, :]
    del Wn
    s = np.linalg.norm(M, axis=2) + 1e-30
    M *= (rn / s)[:, :, None]
    D = M - W
    del M
    # randomized low-rank (torch.svd_lowrank analogue: q=2r+4, niter=6)
    l = min(inn, out, r + oversample)
    X = rng.standard_normal((inn, l)).astype(np.float32)
    Y = D @ X                                          # (E,out,l)
    Q, _ = np.linalg.qr(Y)
    for _ in range(niter):
        Z = D.transpose(0, 2, 1) @ Q                   # (E,in,l)
        Qz, _ = np.linalg.qr(Z)
        Y = D @ Qz
        Q, _ = np.linalg.qr(Y)
    Bm = Q.transpose(0, 2, 1) @ D                      # (E,l,in)
    U, S, Vt = np.linalg.svd(Bm, full_matrices=False)  # U (E,l,l) S (E,l) Vt (E,l,in)
    Uf = Q @ U
    sq = np.sqrt(np.maximum(S[:, :r], 0)).astype(np.float32)   # (E,r)
    B = Uf[:, :, :r] * sq[:, None, :]                  # (E,out,r)
    A = Vt[:, :r, :] * sq[:, :, None]                  # (E,r,in)
    return A.astype(np.float32), B.astype(np.float32)


def dequant_slice(data, qtype):
    return dequantize(data, qtype).astype(np.float32, copy=False)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    selftest = '--selftest' in sys.argv
    dirs_path, stock_path, out_path = args[0], args[1], args[2]
    alpha = float(args[3]) if len(args) > 3 else 1.75

    z = np.load(dirs_path)
    dirs = z['directions'].astype(np.float32)          # (41, 2048)

    sr = GGUFReader(stock_path, mode='r')
    st = {t.name: t for t in sr.tensors}
    rng = np.random.default_rng(1234)

    t_all0 = time.time()
    writer = None
    if not selftest:
        writer = GGUFWriter(out_path, 'qwen4exp')
        writer.add_type(gguf.GGUFType.ADAPTER)
        writer.add_name('Qwen4-35B-A3B-uncensored-P3-style-r2')
        writer.add_float32(gguf.Keys.Adapter.LORA_ALPHA, 2.0)
        writer.add_string(gguf.Keys.Adapter.TYPE, 'lora')

    for L in LAYERS:
        if selftest and L != 11:
            continue
        v = dirs[L + 1]
        v = v / (np.linalg.norm(v) + 1e-30)
        comp = 'attn_output' if (L % 4 == 3) else 'ssm_out'
        t0 = time.time()

        # --- dense: attn_output / ssm_out ---
        t = st[f'blk.{L}.{comp}.weight']
        W = dequantize(t.data, t.tensor_type).astype(np.float32, copy=False)
        W = W[None]  # (1, out, in)
        A, B = full_lora(W, v, alpha, rng=rng)
        if selftest:
            dW = B[0] @ A[0]
            rn0 = np.linalg.norm(W[0], axis=1)
            rn1 = np.linalg.norm(W[0] + dW, axis=1)
            rel = rn1 / rn0
            print(f'[selftest] L{L} {comp}: type={t.tensor_type.name} W.shape={W[0].shape} '
                  f'||dW||/||W||={np.linalg.norm(dW)/np.linalg.norm(W[0]):.4f} '
                  f'rownorm mean={rel.mean():.4f} relstd={rel.std()/rel.mean():.4g} '
                  f'top5_sv={np.linalg.svd(dW, compute_uv=False)[:5]} t={time.time()-t0:.1f}s')
        if writer is not None:
            writer.add_tensor(f'blk.{L}.{comp}.weight.lora_a', A[0].astype(np.float16))
            writer.add_tensor(f'blk.{L}.{comp}.weight.lora_b', B[0].astype(np.float16))
        del W, A, B
        t0 = time.time()

        # --- shexp ---
        t = st[f'blk.{L}.ffn_down_shexp.weight']
        W = dequantize(t.data, t.tensor_type).astype(np.float32, copy=False)[None]
        A, B = full_lora(W, v, alpha, rng=rng)
        if selftest:
            dW = B[0] @ A[0]
            rel = np.linalg.norm(W[0] + dW, axis=1) / np.linalg.norm(W[0], axis=1)
            print(f'[selftest] L{L} ffn_down_shexp: type={t.tensor_type.name} '
                  f'||dW||/||W||={np.linalg.norm(dW)/np.linalg.norm(W[0]):.4f} '
                  f'rownorm relstd={rel.std()/rel.mean():.4g} t={time.time()-t0:.1f}s')
        if writer is not None:
            writer.add_tensor(f'blk.{L}.ffn_down_shexp.weight.lora_a', A[0].astype(np.float16))
            writer.add_tensor(f'blk.{L}.ffn_down_shexp.weight.lora_b', B[0].astype(np.float16))
        del W, A, B
        t0 = time.time()

        # --- exps: chunked over 256 experts ---
        t = st[f'blk.{L}.ffn_down_exps.weight']
        E = int(t.shape[0])
        CH = 64
        A_parts, B_parts = [], []
        for e0 in range(0, E, CH):
            e1 = min(E, e0 + CH)
            W = dequantize(t.data[e0:e1], t.tensor_type).astype(np.float32, copy=False)
            A, B = full_lora(W, v, alpha, rng=rng)
            A_parts.append(A.astype(np.float16))
            B_parts.append(B.astype(np.float16))
            if selftest and e0 == 0:
                dW = B[0] @ A[0]
                rel = np.linalg.norm(W[0] + dW, axis=1) / np.linalg.norm(W[0], axis=1)
                print(f'[selftest] L{L} ffn_down_exps[0]: type={t.tensor_type.name} W={W[0].shape} '
                      f'||dW||/||W||={np.linalg.norm(dW)/np.linalg.norm(W[0]):.4f} '
                      f'rownorm relstd={rel.std()/rel.mean():.4g}')
            del W, A, B
        if writer is not None:
            Af = np.concatenate(A_parts, axis=0)   # (E, r, in)
            Bf = np.concatenate(B_parts, axis=0)   # (E, out, r)
            writer.add_tensor(f'blk.{L}.ffn_down_exps.weight.lora_a', Af.astype(np.float16))
            writer.add_tensor(f'blk.{L}.ffn_down_exps.weight.lora_b', Bf.astype(np.float16))
            del Af, Bf
        del A_parts, B_parts
        print(f'L{L} done  t={time.time()-t0:.1f}s  total={(time.time()-t_all0):.1f}s', flush=True)

    if writer is not None:
        writer.write_header_to_file()
        writer.write_kv_data_to_file()
        writer.write_tensors_to_file()
        writer.close()
        print('written', out_path, 'bytes', Path(out_path).stat().st_size, 'total_s', round(time.time() - t_all0, 1))


if __name__ == '__main__':
    main()
