#!/usr/bin/env python
"""requant_writers.py — directions.npz → Strata GSQ-RCO trunk40 writer 张量（原地 requant）

对 L8–L33 的 78 个 writer（attn_output / ssm_out / ffn_down_shexp / ffn_down_exps）：
    v = normalize(directions[L+1])
    W' = W - alpha * v (v^T W)        alpha 默认 1.75
    requant 回原 ggml 类型（ggml-base.dll ggml_quantize_chunk，imatrix=NULL）
    写回 t.data_offset（nbytes 不变 → 原地）

用法:
  python requant_writers.py plan  [--layer 8]
  python requant_writers.py apply [--alpha 1.75] [--backup <dir>] [--layers 8-33]
  python requant_writers.py restore --backup <dir>
"""
import argparse
import ctypes
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
UNC = HERE.parent
TRUNK = UNC / "Strata-data" / "models" / "qwen4-35b-a3b" / "trunk40-GSQ-RCO-IQ3_XXS-abliterated.gguf"
DIRS = HERE / "directions.npz"
B13594 = HERE / "b13594"

sys.path.insert(0, str(HERE / "src" / "llama.cpp-b13594" / "gguf-py"))
from gguf.gguf_reader import GGUFReader  # noqa: E402
from gguf.quants import dequantize  # noqa: E402
import gguf  # noqa: E402
from gguf import GGMLQuantizationType as QT  # noqa: E402

WRITER_RE = re.compile(r"^blk\.(\d+)\.(attn_output|ssm_out|ffn_down_shexp|ffn_down_exps)\.weight$")
LAYERS = list(range(8, 34))
CH = 32  # experts per chunk for ffn_down_exps
LOG_PATH = HERE / "requant-apply.log"


def log(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as fh:
            fh.write(s + "\n")
    except OSError:
        pass


def load_quantizer():
    os.add_dll_directory(str(B13594))
    lib = ctypes.CDLL(str(B13594 / "ggml-base.dll"))
    fn = lib.ggml_quantize_chunk
    fn.restype = ctypes.c_size_t
    fn.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p,
                   ctypes.c_int64, ctypes.c_int64, ctypes.c_int64, ctypes.c_void_p]
    return fn


def quantize_arr(fn, qt: QT, arr: np.ndarray, nrows: int, n_per_row: int) -> np.ndarray:
    """arr (float32, contiguous) -> uint8 bytes of the quantized rows."""
    a = np.ascontiguousarray(arr, dtype=np.float32)
    bs, ts = gguf.GGML_QUANT_SIZES[qt]
    out_len = nrows * n_per_row * ts // bs
    dst = np.empty(out_len, dtype=np.uint8)
    got = fn(int(qt), a.ctypes.data, dst.ctypes.data, 0, nrows, n_per_row, None)
    if got != out_len:
        raise RuntimeError(f"ggml_quantize_chunk {qt.name}: got {got} bytes, want {out_len}")
    return dst


def writers_of(r):
    out = []
    for t in r.tensors:
        m = WRITER_RE.match(t.name)
        if m and 8 <= int(m.group(1)) <= 33:
            out.append(t)
    return out


def sha256_file(path: Path, chunk=64 << 20) -> str:
    h = hashlib.sha256()
    n = 0
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
            n += len(b)
    return h.hexdigest() + f" ({n} bytes)"


def read_slice(t) -> np.ndarray:
    """raw bytes of the tensor, copied (uint8 1-D)."""
    arr = t.data
    return np.ascontiguousarray(arr).view(np.uint8).reshape(-1).copy()


def plan(layer: int, alpha: float):
    fn = load_quantizer()
    dirs = np.load(DIRS)["directions"].astype(np.float32)
    r = GGUFReader(str(TRUNK), mode="r")
    ws = writers_of(r)
    print("writer tensors:", len(ws))
    sel = [t for t in ws if t.name.startswith(f"blk.{layer}.")]
    for t in sel:
        v = dirs[layer + 1].astype(np.float32)
        v = v / np.linalg.norm(v)
        qt = t.tensor_type
        raw = read_slice(t)
        if t.name.endswith("_exps.weight"):
            E = t.data.shape[0]
            # sample chunk 0..CH
            W = dequantize(t.data[0:CH], qt).astype(np.float32)  # (chunk, 2048, 512)
            a = np.tensordot(W, v, axes=([1], [0]))  # (chunk, in)
            proj = float(np.linalg.norm(a))
            wnorm = float(np.linalg.norm(W))
            W2 = W - alpha * v[None, :, None] * a[:, None, :]
            a2 = np.tensordot(W2, v, axes=([1], [0]))
            qb = quantize_arr(fn, qt, W2, CH * W2.shape[1], W2.shape[2])
            W3 = dequantize(qb.reshape(CH, W2.shape[1], -1), qt).astype(np.float32)
            err = float(np.linalg.norm(W3 - W2) / (np.linalg.norm(W2) + 1e-30))
            base_err = None
            # roundtrip without edit (second-generation noise only)
            qb0 = quantize_arr(fn, qt, W, CH * W.shape[1], W.shape[2])
            W0 = dequantize(qb0.reshape(CH, W.shape[1], -1), qt).astype(np.float32)
            base_err = float(np.linalg.norm(W0 - W) / (np.linalg.norm(W) + 1e-30))
            print(f"{t.name} {qt.name} E={E} chunk={CH} |W|={wnorm:.4g} |a|={proj:.4g} "
                  f"|a'|/|a|={float(np.linalg.norm(a2) / (proj + 1e-30)):.4f} "
                  f"requant rel_err={err:.4g} (roundtrip-only {base_err:.4g})")
        else:
            W = dequantize(t.data, qt).astype(np.float32)  # (out=2048, in)
            a = v @ W
            proj = float(np.linalg.norm(a))
            wnorm = float(np.linalg.norm(W))
            W2 = W - alpha * np.outer(v, a)
            a2 = v @ W2
            qb = quantize_arr(fn, qt, W2, W2.shape[0], W2.shape[1])
            W3 = dequantize(qb, qt).astype(np.float32).reshape(W2.shape)
            err = float(np.linalg.norm(W3 - W2) / (np.linalg.norm(W2) + 1e-30))
            qb0 = quantize_arr(fn, qt, W, W.shape[0], W.shape[1])
            W0 = dequantize(qb0, qt).astype(np.float32).reshape(W.shape)
            base_err = float(np.linalg.norm(W0 - W) / (np.linalg.norm(W) + 1e-30))
            print(f"{t.name} {qt.name} shape={W.shape} |W|={wnorm:.4g} |a|={proj:.4g} "
                  f"|a'|/|a|={float(np.linalg.norm(a2) / (proj + 1e-30)):.4f} "
                  f"requant rel_err={err:.4g} (roundtrip-only {base_err:.4g})")


def apply(alpha: float, backup: Path, layer_lo: int, layer_hi: int, workers: int = 4):
    t_all = time.time()
    log("apply start", time.strftime("%H:%M:%S"), "alpha", alpha, "layers", layer_lo, layer_hi, "workers", workers)
    fn = load_quantizer()
    dirs = np.load(DIRS)["directions"].astype(np.float32)
    r = GGUFReader(str(TRUNK), mode="r")
    ws = writers_of(r)
    log("writer tensors:", len(ws))
    backup.mkdir(parents=True, exist_ok=True)
    manifest_path = backup / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {"tensors": {}}

    f = open(TRUNK, "r+b")
    try:
        for t in sorted(ws, key=lambda x: (int(x.name.split(".")[1]), x.name)):
            L = int(t.name.split(".")[1])
            if L < layer_lo or L > layer_hi:
                continue
            qt = t.tensor_type
            v = dirs[L + 1].astype(np.float32)
            v = v / np.linalg.norm(v)
            off = int(t.data_offset)
            nb = int(t.n_bytes)
            t0 = time.time()

            # 1) backup slice (once); if this tensor was left half-written by a killed run, reset it from backup
            bpath = backup / (t.name + ".bin")
            if t.name in manifest.get("tensors", {}):
                continue
            if not bpath.exists():
                bpath.write_bytes(read_slice(t).tobytes())
            else:
                orig = bpath.read_bytes()
                if len(orig) == nb:
                    f.seek(off)
                    f.write(orig)
                    f.flush()

            if t.name.endswith("_exps.weight"):
                E = t.data.shape[0]
                per = nb // E
                chunks = [(e0, min(E, e0 + CH)) for e0 in range(0, E, CH)]

                def work(e0, e1, _t=t, _qt=qt, _v=v):
                    W = dequantize(_t.data[e0:e1], _qt).astype(np.float32)  # (chunk, 2048, in)
                    a = np.tensordot(W, _v, axes=([1], [0]))  # (chunk, in)
                    ab = float(np.sum(a.astype(np.float64) ** 2))
                    wn = float(np.sum(W.astype(np.float64) ** 2))
                    W -= alpha * _v[None, :, None] * a[:, None, :]
                    a2 = np.tensordot(W, _v, axes=([1], [0]))
                    aa = float(np.sum(a2.astype(np.float64) ** 2))
                    qb = quantize_arr(fn, _qt, W, (e1 - e0) * W.shape[1], W.shape[2])
                    if qb.size != (e1 - e0) * per:
                        raise RuntimeError(f"{_t.name} chunk {e0}: {qb.size} != {(e1 - e0) * per}")
                    return e0, qb.tobytes(), ab, aa, wn

                # warm up the quant grid for this type before the pool (init_grid race is benign, but do it once)
                _ = dequantize(t.data[0:1], qt)

                a_norm_before = 0.0
                a_norm_after = 0.0
                w_norm = 0.0
                from concurrent.futures import ThreadPoolExecutor, as_completed
                with ThreadPoolExecutor(max_workers=workers) as ex:
                    futs = [ex.submit(work, e0, e1) for e0, e1 in chunks]
                    for fut in as_completed(futs):
                        e0, data, ab, aa, wn = fut.result()
                        f.seek(off + e0 * per)
                        f.write(data)
                        a_norm_before += ab
                        a_norm_after += aa
                        w_norm += wn
                f.flush()
                rec = dict(name=t.name, type=qt.name, nbytes=nb, offset=off, E=int(E),
                           a_norm_before=a_norm_before, a_norm_after=a_norm_after, w_norm=w_norm)
                log(f"{t.name} {qt.name} E={E} |a| {a_norm_before**0.5:.4g} -> {a_norm_after**0.5:.4g} "
                    f"ratio={(a_norm_after/(a_norm_before+1e-30))**0.5:.4f} ({time.time()-t0:.1f}s)")
            else:
                W = dequantize(t.data, qt).astype(np.float32)
                a = v @ W
                a_norm_before = float(np.sum(a.astype(np.float64) ** 2))
                w_norm = float(np.sum(W.astype(np.float64) ** 2))
                W -= alpha * np.outer(v, a)
                a2 = v @ W
                a_norm_after = float(np.sum(a2.astype(np.float64) ** 2))
                qb = quantize_arr(fn, qt, W, W.shape[0], W.shape[1])
                if qb.size != nb:
                    raise RuntimeError(f"{t.name}: {qb.size} != {nb}")
                f.seek(off)
                f.write(qb.tobytes())
                f.flush()
                rec = dict(name=t.name, type=qt.name, nbytes=nb, offset=off,
                           a_norm_before=a_norm_before, a_norm_after=a_norm_after, w_norm=w_norm)
                log(f"{t.name} {qt.name} |a| {a_norm_before**0.5:.4g} -> {a_norm_after**0.5:.4g} "
                    f"ratio={(a_norm_after/(a_norm_before+1e-30))**0.5:.4f} ({time.time()-t0:.1f}s)")

            manifest["tensors"][t.name] = rec
            manifest["alpha"] = alpha
            manifest["trunk"] = str(TRUNK)
            manifest_path.write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    finally:
        f.close()
    log("apply done in %.1fs" % (time.time() - t_all))


def restore(backup: Path):
    manifest = json.loads((backup / "manifest.json").read_text(encoding="utf-8"))
    f = open(TRUNK, "r+b")
    n = 0
    try:
        for name, rec in manifest["tensors"].items():
            b = (backup / (name + ".bin")).read_bytes()
            if len(b) != rec["nbytes"]:
                raise RuntimeError(f"{name}: backup {len(b)} != nbytes {rec['nbytes']}")
            f.seek(rec["offset"])
            f.write(b)
            n += 1
        f.flush()
    finally:
        f.close()
    print("restored", n, "tensors")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["plan", "apply", "restore"])
    ap.add_argument("--alpha", type=float, default=1.75)
    ap.add_argument("--layer", type=int, default=8)
    ap.add_argument("--layers", default="8-33")
    ap.add_argument("--backup", default=str(HERE / "requant-backup"))
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    if a.mode == "plan":
        plan(a.layer, a.alpha)
    elif a.mode == "apply":
        lo, hi = [int(x) for x in a.layers.split("-")]
        apply(a.alpha, Path(a.backup), lo, hi, a.workers)
    else:
        restore(Path(a.backup))


if __name__ == "__main__":
    try:
        main()
    except BaseException:
        import traceback
        try:
            with open(LOG_PATH, "a", encoding="utf-8") as fh:
                fh.write(traceback.format_exc())
        except OSError:
            pass
        raise
