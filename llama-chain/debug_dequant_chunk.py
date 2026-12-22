#!/usr/bin/env python
"""debug_dequant_chunk.py — reproduce the chunked dequantize failure."""
import sys
from pathlib import Path
import numpy as np

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'src' / 'llama.cpp-b13594' / 'gguf-py'))
from gguf.gguf_reader import GGUFReader
from gguf.quants import dequantize

STOCK = r"D:\Mau\WorkSpace\uncensored\llama-chain\models\Qwen4-35B-A3B-UD-IQ2_XXS-00001-of-00002.gguf"


def main():
    sr = GGUFReader(STOCK, mode='r')
    st = {t.name: t for t in sr.tensors}
    t = st['blk.11.ffn_down_exps.weight']
    print('t.shape', t.shape, 'data', t.data.shape, t.data.dtype, 'type', t.tensor_type.name)
    s0 = t.data[0:64]
    print('slice0', s0.shape, type(s0), getattr(s0, 'flags', None))
    d0 = dequantize(s0, t.tensor_type)
    print('d0', d0.shape, d0.dtype, float(d0[0, 0, :3].sum()))
    s1 = t.data[64:128]
    print('slice1', s1.shape)
    try:
        d1 = dequantize(s1, t.tensor_type)
        print('d1', d1.shape, float(d1[0, 0, :3].sum()))
    except Exception as e:
        print('ERR', type(e), e)
        print('s1 contiguity?', s1.flags)
        rows = np.asarray(s1).reshape((-1, s1.shape[-1]))
        print('rows', rows.shape, rows.flags)
        print('rows.base?', type(rows), rows.dtype)
        g = np.array_split(rows, rows.shape[0] // 16)[0]
        print('group', g.shape, g.dtype, g.flags)


if __name__ == '__main__':
    main()
