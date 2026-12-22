#!/usr/bin/env python
"""Probe ggml.dll's ggml_quantize_chunk (ctypes) for the writer quant types.

Roundtrip: random float rows -> ggml_quantize_chunk(type) -> gguf.quants.dequantize -> compare.
"""
import ctypes
import os
import sys

import numpy as np

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

B = r"D:\Mau\WorkSpace\uncensored\llama-chain\b13594"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src", "llama.cpp-b13594", "gguf-py"))

import gguf  # noqa: E402
from gguf import GGMLQuantizationType as QT  # noqa: E402
from gguf.quants import dequantize  # noqa: E402


def load():
    os.add_dll_directory(B)
    ggml = ctypes.CDLL(os.path.join(B, "ggml-base.dll"))
    fn = ggml.ggml_quantize_chunk
    fn.restype = ctypes.c_size_t
    fn.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p,
                   ctypes.c_int64, ctypes.c_int64, ctypes.c_int64, ctypes.c_void_p]
    return ggml, fn


def main():
    ggml, fn = load()
    print("ggml.dll loaded, ggml_quantize_chunk =", fn)
    for attr in ("ggml_quantize_init", "ggml_quantize_requires_imatrix"):
        print("  has", attr, hasattr(ggml, attr))

    rng = np.random.default_rng(0)
    tests = [
        (QT.IQ3_S, 512, 4),
        (QT.IQ3_XXS, 512, 4),
        (QT.IQ2_S, 512, 4),
        (QT.Q8_0, 512, 4),
        (QT.Q5_K, 4096, 2),
        (QT.Q6_K, 4096, 2),
        (QT.Q4_K, 4096, 2),
        (QT.IQ4_XS, 4096, 2),
    ]
    for qt, rowlen, nrows in tests:
        x = rng.standard_normal((nrows, rowlen)).astype(np.float32)
        bs, ts = gguf.GGML_QUANT_SIZES[qt]
        want = nrows * rowlen * ts // bs
        dst = np.zeros(want, dtype=np.uint8)
        got = fn(int(qt), x.ctypes.data, dst.ctypes.data, 0, nrows, rowlen, None)
        ok = (got == want)
        # dequantize back with gguf-py
        y = dequantize(dst, qt).astype(np.float32).reshape(nrows, rowlen)
        err = np.max(np.abs(y - x))
        rel = err / (np.sqrt(np.mean(x * x)) + 1e-30)
        print(f"{qt.name:8s} rows={nrows} rowlen={rowlen} nbytes got={got} want={want} ok={ok} max_err={err:.4g} rel={rel:.4g}")


if __name__ == "__main__":
    main()
