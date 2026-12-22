#!/usr/bin/env python
"""Time one exps chunk: dequantize vs quantize (ggml_quantize_chunk) for each IQ type."""
import ctypes
import os
import sys
import time
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "src" / "llama.cpp-b13594" / "gguf-py"))
from gguf.gguf_reader import GGUFReader  # noqa: E402
from gguf.quants import dequantize  # noqa: E402
import gguf  # noqa: E402
from gguf import GGMLQuantizationType as QT  # noqa: E402

TRUNK = HERE.parent / "Strata-data" / "models" / "qwen4-35b-a3b" / "trunk40-GSQ-RCO-IQ3_XXS-abliterated.gguf"
B = HERE / "b13594"

os.add_dll_directory(str(B))
lib = ctypes.CDLL(str(B / "ggml-base.dll"))
fn = lib.ggml_quantize_chunk
fn.restype = ctypes.c_size_t
fn.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p,
               ctypes.c_int64, ctypes.c_int64, ctypes.c_int64, ctypes.c_void_p]


def main():
    keep = sys.argv[1:] or ["blk.9.ffn_down_exps.weight"]
    r = GGUFReader(str(TRUNK), mode="r")
    st = {t.name: t for t in r.tensors}
    for name in keep:
        t = st[name]
        qt = t.tensor_type
        CH = 32
        t0 = time.time()
        W = dequantize(t.data[0:CH], qt).astype(np.float32)
        t1 = time.time()
        a = np.tensordot(W, np.ones(2048, dtype=np.float32) / np.sqrt(2048), axes=([1], [0]))
        t2 = time.time()
        buf = np.ascontiguousarray(W)
        bs, ts = gguf.GGML_QUANT_SIZES[qt]
        out = np.empty(CH * 2048 * 512 * ts // bs, dtype=np.uint8)
        got = fn(int(qt), buf.ctypes.data, out.ctypes.data, 0, CH * 2048, 512, None)
        t3 = time.time()
        print(f"{name} {qt.name} CH={CH}: dequantize {t1-t0:.1f}s | matmul {t2-t1:.1f}s | quantize {t3-t2:.1f}s (got {got})")


if __name__ == "__main__":
    main()
