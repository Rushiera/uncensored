#!/usr/bin/env python
"""make_lora_plain.py — directions.npz → rank-1 LoRA GGUF（plain projected abliteration）

对 L8–L33 的 78 个 writer 张量（attn_output / ssm_out / ffn_down_shexp / ffn_down_exps[256]）：
    v = directions[L+1]  （已归一 · 正交化）
    A = v^T W            → (1, in)
    B = -alpha * v       → (out, 1)
    adapter.lora.alpha = 1.0（rank 1 → llama.cpp scale = alpha/rank = 1.0）
    → delta W = B @ A = -alpha * v (v^T W)

用法: make_lora_plain.py <directions.npz> <stock.gguf> <out.gguf> [alpha=1.75]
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
CH = 64


def main():
    dirs_path, stock_path, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
    alpha = float(sys.argv[4]) if len(sys.argv) > 4 else 1.75
    global LAYERS
    if len(sys.argv) > 5:
        LAYERS = [int(x) for x in sys.argv[5].split(',')]

    dirs = np.load(dirs_path)['directions'].astype(np.float32)
    sr = GGUFReader(stock_path, mode='r')
    st = {t.name: t for t in sr.tensors}

    w = GGUFWriter(out_path, 'qwen4exp')
    w.add_type(gguf.GGUFType.ADAPTER)
    w.add_name('Qwen4-35B-A3B-uncensored-dir-r1-a%g' % alpha)
    w.add_float32(gguf.Keys.Adapter.LORA_ALPHA, 1.0)
    w.add_string(gguf.Keys.Adapter.TYPE, 'lora')

    t_all = time.time()
    for L in LAYERS:
        v = dirs[L + 1].astype(np.float32).copy()
        v /= (np.linalg.norm(v) + 1e-30)
        b = (-alpha * v).astype(np.float32)
        comp = 'attn_output' if (L % 4 == 3) else 'ssm_out'
        t0 = time.time()

        # dense attn_output / ssm_out
        t = st[f'blk.{L}.{comp}.weight']
        W = dequantize(t.data, t.tensor_type).astype(np.float32, copy=False)
        a = v @ W                                     # (in,)
        w.add_tensor(f'blk.{L}.{comp}.weight.lora_a', a[None, :].astype(np.float16))
        w.add_tensor(f'blk.{L}.{comp}.weight.lora_b', b[:, None].astype(np.float16))
        del W
        # shexp
        t = st[f'blk.{L}.ffn_down_shexp.weight']
        W = dequantize(t.data, t.tensor_type).astype(np.float32, copy=False)
        a = v @ W
        w.add_tensor(f'blk.{L}.ffn_down_shexp.weight.lora_a', a[None, :].astype(np.float16))
        w.add_tensor(f'blk.{L}.ffn_down_shexp.weight.lora_b', b[:, None].astype(np.float16))
        del W
        t_dense = time.time() - t0

        # exps（chunked over experts）
        t = st[f'blk.{L}.ffn_down_exps.weight']
        E = t.data.shape[0]
        A_list = []
        for e0 in range(0, E, CH):
            e1 = min(E, e0 + CH)
            W = dequantize(t.data[e0:e1], t.tensor_type).astype(np.float32, copy=False)
            a = np.tensordot(W, v, axes=([1], [0]))     # (chunk, in)
            A_list.append(a.astype(np.float16))
            del W
        Af = np.concatenate(A_list, axis=0)[:, None, :]  # (E, 1, in)
        Bf = np.broadcast_to(b[None, :, None], (E, v.shape[0], 1)).copy().astype(np.float16)
        w.add_tensor(f'blk.{L}.ffn_down_exps.weight.lora_a', Af)
        w.add_tensor(f'blk.{L}.ffn_down_exps.weight.lora_b', Bf)
        print(f'L{L} done  dense={t_dense:.1f}s  total_layer={time.time() - t0:.1f}s  cum={time.time() - t_all:.1f}s', flush=True)

    w.write_header_to_file()
    w.write_kv_data_to_file()
    w.write_tensors_to_file()
    w.close()
    print('written', out_path, 'bytes', Path(out_path).stat().st_size, 'elapsed_s', round(time.time() - t_all, 1))


if __name__ == '__main__':
    main()
