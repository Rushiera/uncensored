#!/usr/bin/env python
"""Quant experiment on the layer-8 exps backup: check the signed projection before / after edit / after requant."""
import ctypes
import os
import sys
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
BACKUP = HERE / "requant-backup" / "blk.8.ffn_down_exps.weight.bin"
B = HERE / "b13594"
os.add_dll_directory(str(B))
lib = ctypes.CDLL(str(B / "ggml-base.dll"))
fn = lib.ggml_quantize_chunk
fn.restype = ctypes.c_size_t
fn.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int64, ctypes.c_int64, ctypes.c_int64, ctypes.c_void_p]


def main():
    dirs = np.load(HERE / "directions.npz")["directions"].astype(np.float32)
    v = dirs[9].copy()
    v /= np.linalg.norm(v)
    r = GGUFReader(str(TRUNK), mode="r")
    t = {x.name: x for x in r.tensors}["blk.8.ffn_down_exps.weight"]
    qt = t.tensor_type
    E = 256
    CH = 32
    # load the backup bytes and reshape into the same byte shape as t.data
    raw = np.frombuffer(BACKUP.read_bytes(), dtype=np.uint8).reshape(t.data.shape)
    W = dequantize(raw[0:CH], qt).astype(np.float32)
    a = np.tensordot(W, v, axes=([1], [0]))  # (CH, in)
    s_before = float(np.sum(a.astype(np.float64)))
    n_before = float(np.linalg.norm(a))
    W2 = W - 1.75 * v[None, :, None] * a[:, None, :]
    a2 = np.tensordot(W2, v, axes=([1], [0]))
    s_float = float(np.sum(a2.astype(np.float64)))
    n_float = float(np.linalg.norm(a2))
    # quantize
    bs, ts = gguf.GGML_QUANT_SIZES[qt]
    out = np.empty(CH * 2048 * 512 * ts // bs, dtype=np.uint8)
    got = fn(int(qt), np.ascontiguousarray(W2).ctypes.data, out.ctypes.data, 0, CH * 2048, 512, None)
    W3 = dequantize(out.reshape(CH, 2048, -1), qt).astype(np.float32)
    a3 = np.tensordot(W3, v, axes=([1], [0]))
    s_after = float(np.sum(a3.astype(np.float64)))
    n_after = float(np.linalg.norm(a3))
    print("chunk0 (experts 0..31), IQ3_XXS")
    print(f"before   : sum(a)={s_before:.4f}  |a|={n_before:.4f}")
    print(f"float edit: sum(a)={s_float:.4f}  |a|={n_float:.4f}   ratio_sum={s_float/s_before:.4f}")
    print(f"after q  : sum(a)={s_after:.4f}  |a|={n_after:.4f}   ratio_sum={s_after/s_before:.4f}")
    # same experiment for a random direction (control): what does requant do to an untouched tensor?
    Wq = dequantize(raw[0:CH], qt).astype(np.float32)
    out0 = np.empty_like(out)
    fn(int(qt), np.ascontiguousarray(Wq).ctypes.data, out0.ctypes.data, 0, CH * 2048, 512, None)
    Wq2 = dequantize(out0.reshape(CH, 2048, -1), qt).astype(np.float32)
    a00 = np.tensordot(Wq, v, axes=([1], [0]))
    a01 = np.tensordot(Wq2, v, axes=([1], [0]))
    print(f"roundtrip only: sum(a) {float(np.sum(a00.astype(np.float64))):.4f} -> {float(np.sum(a01.astype(np.float64))):.4f} |a| {np.linalg.norm(a00):.4f} -> {np.linalg.norm(a01):.4f}")
    print("rel: |W3-W2|/|W2| =", float(np.linalg.norm(W3 - W2) / np.linalg.norm(W2)),
          " |Wq2-Wq|/|Wq| =", float(np.linalg.norm(Wq2 - Wq) / np.linalg.norm(Wq)))


if __name__ == "__main__":
    main()
