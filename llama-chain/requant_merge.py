#!/usr/bin/env python
"""requant_merge.py — registry 多条目合并 → trunk40 的 78 writer 原地 requant

W' = W0 + Σ_k s_k·α_k·v_k(v_kᵀW0)     （全部对 W0 算 · 一次合并 · 顺序无关）

前提：先 `requant_writers.py restore --backup requant-backup` → trunk = W0（pristine SC117）
条目：--entries 逗号 id；缺省 = registry.json 里 status ∈ {applied, selected} 的条目
断点：requant-merge-manifest.json 记已完成 tensor（重跑跳过）
统计：每 tensor 记 a0（|a|² before）· a1（after，dense 全量 / exps 首 chunk 采样 s）
用法:
  python requant_merge.py plan   [--entries ...]
  python requant_merge.py apply  [--entries ...] [--workers 4]
  python requant_merge.py status
"""
import argparse
import ctypes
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
REG = UNC / "param-layer" / "registry.json"
B13594 = HERE / "b13594"
BACKUP = HERE / "requant-backup"
MANIFEST = HERE / "requant-merge-manifest.json"
LOG_PATH = HERE / "requant-merge.log"

sys.path.insert(0, str(HERE / "src" / "llama.cpp-b13594" / "gguf-py"))
from gguf.gguf_reader import GGUFReader  # noqa: E402
from gguf.quants import dequantize  # noqa: E402
import gguf  # noqa: E402
from gguf import GGMLQuantizationType as QT  # noqa: E402

WRITER_RE = re.compile(r"^blk\.(\d+)\.(attn_output|ssm_out|ffn_down_shexp|ffn_down_exps)\.weight$")
CH = 32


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


def quantize_arr(fn, qt, arr, nrows, n_per_row):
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


def block_range(e):
    ls = e.get("layer_sel", {})
    k = ls.get("kind")
    if k == "range":
        return int(ls["blocks"][0]), int(ls["blocks"][1])
    if k == "single":
        return int(ls["block"]), int(ls["block"])
    raise ValueError("layer_sel?")


def default_ids(reg_path=None):
    reg = json.loads((Path(reg_path) if reg_path else REG).read_text(encoding="utf-8"))
    return [e["id"] for e in reg["entries"] if e.get("status") in ("applied", "selected")]


def load_terms(ids, reg_path=None):
    reg_path = Path(reg_path) if reg_path else REG
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    by = {e["id"]: e for e in reg["entries"]}
    terms = {}
    info = []
    for eid in ids:
        e = by[eid]
        vf = (reg_path.parent / e["vector"]["file"]).resolve()
        z = np.load(vf)
        d = z[e["vector"]["key"]].astype(np.float32)
        lo, hi = block_range(e)
        w = float(e["alpha"]) * float(e["sign"])
        for L in range(lo, hi + 1):
            v = d[L + 1].astype(np.float32).copy()
            v /= (np.linalg.norm(v) + 1e-30)
            terms.setdefault(L, []).append({"id": eid, "w": w, "v": v})
        info.append((eid, w, lo, hi))
    return terms, info


def apply(ids, workers=4, reg_path=None):
    t_all = time.time()
    log("merge apply start", time.strftime("%H:%M:%S"), "entries", ids)
    fn = load_quantizer()
    terms, info = load_terms(ids, reg_path)
    for eid, w, lo, hi in info:
        log(f"  entry {eid}: w={w:+.2f} blocks {lo}-{hi}")
    r = GGUFReader(str(TRUNK), mode="r")
    ws = writers_of(r)
    log("writer tensors:", len(ws))

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}
    if manifest and manifest.get("entries") != ids:
        raise RuntimeError(f"manifest entries mismatch: {manifest.get('entries')} != {ids}")
    manifest = manifest or {"entries": ids, "tensors": {}}

    f = open(TRUNK, "r+b")
    try:
        for t in sorted(ws, key=lambda x: (int(x.name.split(".")[1]), x.name)):
            if t.name in manifest["tensors"]:
                continue
            L = int(t.name.split(".")[1])
            tl = terms.get(L)
            if not tl:
                continue
            qt = t.tensor_type
            off = int(t.data_offset)
            nb = int(t.n_bytes)
            t0 = time.time()

            # 半写保护：不在 manifest 的 tensor → 若当前字节 ≠ backup → 从 backup 复位并重读 reader
            bpath = BACKUP / (t.name + ".bin")
            if bpath.exists():
                orig = bpath.read_bytes()
                if len(orig) == nb:
                    f.seek(off); cur = f.read(nb)
                    if cur != orig:
                        f.seek(off); f.write(orig); f.flush()
                        r = GGUFReader(str(TRUNK), mode="r")
                        t = [x for x in r.tensors if x.name == t.name][0]

            if t.name.endswith("_exps.weight"):
                E = t.data.shape[0]
                per = nb // E
                chunks = [(e0, min(E, e0 + CH)) for e0 in range(0, E, CH)]

                def work(e0, e1, _t=t, _qt=qt, _tl=tl):
                    W = dequantize(_t.data[e0:e1], _qt).astype(np.float32)   # (chunk, 2048, in)
                    st = {}
                    for tm in _tl:
                        a = np.tensordot(W, tm["v"], axes=([1], [0]))
                        st[tm["id"] + "|a0"] = float(np.sum(a.astype(np.float64) ** 2))
                        W += np.float32(tm["w"]) * tm["v"][None, :, None] * a[:, None, :]
                    qb = quantize_arr(fn, _qt, W, (e1 - e0) * W.shape[1], W.shape[2])
                    if qb.size != (e1 - e0) * per:
                        raise RuntimeError(f"{_t.name} chunk {e0}: {qb.size} != {(e1 - e0) * per}")
                    if e0 == 0:   # sampled realized: first chunk only
                        Wq = dequantize(qb.reshape(e1 - e0, W.shape[1], -1), _qt).astype(np.float32)
                        for tm in _tl:
                            aq = np.tensordot(Wq, tm["v"], axes=([1], [0]))
                            st[tm["id"] + "|a1s"] = float(np.sum(aq.astype(np.float64) ** 2))
                    return e0, qb.tobytes(), st

                _ = dequantize(t.data[0:1], qt)   # warm up quant grid
                acc = {}
                from concurrent.futures import ThreadPoolExecutor, as_completed
                with ThreadPoolExecutor(max_workers=workers) as ex:
                    futs = [ex.submit(work, e0, e1) for e0, e1 in chunks]
                    for fut in as_completed(futs):
                        e0, data, st = fut.result()
                        f.seek(off + e0 * per)
                        f.write(data)
                        for k, v in st.items():
                            if k.endswith("|a1s"):
                                acc[k] = acc.get(k, 0.0) + v
                            else:
                                acc[k] = acc.get(k, 0.0) + v
                f.flush()
                rec = dict(name=t.name, type=qt.name, nbytes=nb, offset=off, E=int(E), stats=acc)
                log(f"{t.name} {qt.name} E={E} " + " ".join(
                    f"{k.split('|')[0]}:{v:.4g}" for k, v in acc.items() if k.endswith("|a0")) +
                    f" ({time.time() - t0:.1f}s)")
            else:
                W = dequantize(t.data, qt).astype(np.float32)
                st = {}
                for tm in tl:
                    a = tm["v"] @ W
                    st[tm["id"] + "|a0"] = float(np.sum(a.astype(np.float64) ** 2))
                    W += np.float32(tm["w"]) * np.outer(tm["v"], a)
                qb = quantize_arr(fn, qt, W, W.shape[0], W.shape[1])
                if qb.size != nb:
                    raise RuntimeError(f"{t.name}: {qb.size} != {nb}")
                f.seek(off)
                f.write(qb.tobytes())
                f.flush()
                Wq = dequantize(qb, qt).astype(np.float32).reshape(W.shape)
                for tm in tl:
                    aq = tm["v"] @ Wq
                    st[tm["id"] + "|a1"] = float(np.sum(aq.astype(np.float64) ** 2))
                rec = dict(name=t.name, type=qt.name, nbytes=nb, offset=off, stats=st)
                log(f"{t.name} {qt.name} shape={W.shape} ({time.time() - t0:.1f}s)")

            manifest["tensors"][t.name] = rec
            MANIFEST.write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    finally:
        f.close()
    log("merge apply done in %.1fs" % (time.time() - t_all))


def plan(ids, reg_path=None):
    terms, info = load_terms(ids, reg_path)
    for eid, w, lo, hi in info:
        print(f"entry {eid}: w={w:+.2f} blocks {lo}-{hi}")
    print("blocks with terms:", len(terms), "per-block terms:", {L: len(v) for L, v in sorted(terms.items())})


def status():
    if not MANIFEST.exists():
        print("no manifest"); return
    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    print("entries:", m.get("entries"))
    print("done tensors:", len(m.get("tensors", {})), "/ 78")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["plan", "apply", "status"])
    ap.add_argument("--entries", default="")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--registry", default=str(REG))
    a = ap.parse_args()
    ids = [x for x in a.entries.split(",") if x] or default_ids(a.registry)
    if a.mode == "plan":
        plan(ids, a.registry)
    elif a.mode == "apply":
        apply(ids, a.workers, a.registry)
    else:
        status()


if __name__ == "__main__":
    main()
