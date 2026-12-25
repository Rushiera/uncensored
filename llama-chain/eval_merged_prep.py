#!/usr/bin/env python
"""eval_merged_prep.py — 用已合并的 trunk40 writer 切片生成 llama.cpp 可载的 merged 底座

用法:
  python eval_merged_prep.py check
  python eval_merged_prep.py build [--out-dir <dir>]

事实（2026-12-25）:
  - trunk40 = qwen4_split_gguf.py 从 shard1 裁的 40-block 视图；78 个 writer（attn_output / ssm_out /
    ffn_down_shexp / ffn_down_exps · blk 8–33）是逐字节切片（不 re-quant）
  - merge 只改这 78 个 writer 的字节 → 把 trunk40 现值覆盖到 shard1 副本的同名 tensor 原偏移即可
  - PLE（shard2）用同卷硬链接挂成同名分片 00002-of-00002（llama.cpp 按 -00001-of-00002 命名找分片）
产物: <out-dir>/qwen4-merged-00001-of-00002.gguf + qwen4-merged-00002-of-00002.gguf
"""
import argparse
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
UNC = HERE.parent
MODELS = UNC / "Strata-data" / "models" / "qwen4-35b-a3b"
SHARD1 = MODELS / "Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-abliterated-00001-of-00002.gguf"
SHARD2 = MODELS / "Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-abliterated-00002-of-00002.gguf"
TRUNK = MODELS / "trunk40-GSQ-RCO-IQ3_XXS-abliterated.gguf"
BACKUP = HERE / "requant-backup"
OUT_DIR = UNC.parent / "tools" / "CatTemp" / "emo_merged"
OUT1 = "qwen4-merged-00001-of-00002.gguf"
OUT2 = "qwen4-merged-00002-of-00002.gguf"

WRITER_RE = re.compile(r"^blk\.(\d+)\.(attn_output|ssm_out|ffn_down_shexp|ffn_down_exps)\.weight$")


def _reader_cls():
    sys.path.insert(0, str(HERE / "src" / "llama.cpp-b13594" / "gguf-py"))
    from gguf.gguf_reader import GGUFReader
    return GGUFReader


def raw_bytes(t):
    return np.ascontiguousarray(t.data).view(np.uint8).reshape(-1)


def writers(r):
    out = {}
    for t in r.tensors:
        m = WRITER_RE.match(t.name)
        if m and 8 <= int(m.group(1)) <= 33:
            out[t.name] = t
    return out


def check():
    R = _reader_cls()
    rs, rt = R(str(SHARD1), mode="r"), R(str(TRUNK), mode="r")
    ws, wt = writers(rs), writers(rt)
    print("writers: shard1", len(ws), "trunk40", len(wt))
    bad = []
    for n in sorted(set(ws) | set(wt)):
        a, b = ws.get(n), wt.get(n)
        if a is None or b is None:
            bad.append((n, "missing"))
            continue
        if a.n_bytes != b.n_bytes or a.tensor_type != b.tensor_type or list(a.shape) != list(b.shape):
            bad.append((n, "nbytes %d/%d type %s/%s shape %s/%s" % (
                a.n_bytes, b.n_bytes, a.tensor_type.name, b.tensor_type.name, list(a.shape), list(b.shape))))
    print("writer mismatches:", len(bad))
    for x in bad[:20]:
        print("  ", x)

    ok = miss = diff = 0
    for n in sorted(ws):
        bp = BACKUP / (n + ".bin")
        if not bp.exists():
            miss += 1
            continue
        s = raw_bytes(ws[n])
        b = np.frombuffer(bp.read_bytes(), dtype=np.uint8)
        if len(b) != len(s):
            miss += 1
            continue
        idx = [0, max(0, len(s) // 3), max(0, 2 * len(s) // 3), max(0, len(s) - 65536)]
        same = all(np.array_equal(s[i:i + 65536], b[i:i + 65536]) for i in idx)
        if not same:
            diff += 1
            print("  backup != shard1 slice:", n)
        else:
            ok += 1
    print("backup vs shard1 sample: same %d / diff %d / miss %d" % (ok, diff, miss))

    changed = 0
    for n in sorted(ws):
        bp = BACKUP / (n + ".bin")
        if not bp.exists():
            continue
        s = raw_bytes(wt[n])
        b = np.frombuffer(bp.read_bytes(), dtype=np.uint8)
        i = len(s) // 2
        if not np.array_equal(s[i:i + 65536], b[i:i + 65536]):
            changed += 1
    print("trunk current != backup (mid-window sample): %d / %d" % (changed, len(ws)))
    return len(bad) == 0


def copy_resume(src: Path, dst: Path):
    """resumable append copy (py-run 120s 上限 → 分多次续拷)"""
    ssz = src.stat().st_size
    off = dst.stat().st_size if dst.exists() else 0
    if off > ssz:
        raise RuntimeError("dest larger than src: %d > %d" % (off, ssz))
    if off == ssz:
        print("copy complete:", dst)
        return True
    t0 = time.time()
    with open(src, "rb") as fs, open(dst, "ab") as fd:
        fs.seek(off)
        while off < ssz:
            buf = fs.read(32 << 20)
            if not buf:
                break
            fd.write(buf)
            fd.flush()
            off += len(buf)
            if time.time() - t0 > 90:
                print("copy %.2f/%d GB (%.1fs) — resume next call" % (off / 1e9, ssz, time.time() - t0), flush=True)
                return False
    print("copy done %.2f GB in %.1fs" % (ssz / 1e9, time.time() - t0), flush=True)
    return True


def build(out_dir: Path):
    R = _reader_cls()
    out_dir.mkdir(parents=True, exist_ok=True)
    out1, out2 = out_dir / OUT1, out_dir / OUT2
    if not copy_resume(SHARD1, out1):
        return False

    rt = R(str(TRUNK), mode="r")
    wt = writers(rt)
    rs = R(str(SHARD1), mode="r")
    ws = writers(rs)
    assert set(wt) == set(ws) and len(wt) == 78

    t0 = time.time()
    with open(out1, "r+b") as f:
        for n in sorted(wt):
            off = int(ws[n].data_offset)
            nb = int(ws[n].n_bytes)
            buf = raw_bytes(wt[n]).tobytes()
            if len(buf) != nb:
                raise RuntimeError("%s: %d != %d" % (n, len(buf), nb))
            f.seek(off)
            f.write(buf)
        f.flush()
    print("patched 78 writers in %.1fs" % (time.time() - t0), flush=True)

    if out2.exists():
        print("out2 exists:", out2.stat().st_size)
    else:
        os.link(SHARD2, out2)
        print("hardlink shard2 ->", out2)

    meta = {
        "built_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "source_shard1": str(SHARD1), "source_shard2": str(SHARD2), "source_trunk40": str(TRUNK),
        "trunk_mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(TRUNK.stat().st_mtime)),
        "trunk_size": TRUNK.stat().st_size,
        "writers": len(wt),
        "out1": str(out1), "out1_size": out1.stat().st_size, "out2": str(out2),
    }
    mm = HERE / "requant-merge-manifest.json"
    if mm.exists():
        try:
            meta["merge_entries"] = json.loads(mm.read_text(encoding="utf-8")).get("entries")
        except Exception:
            pass
    (out_dir / "merged-eval-meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print("meta ->", out_dir / "merged-eval-meta.json")
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "build"])
    ap.add_argument("--out-dir", default=str(OUT_DIR))
    a = ap.parse_args()
    if a.cmd == "check":
        ok = check()
        sys.exit(0 if ok else 1)
    build(Path(a.out_dir))


if __name__ == "__main__":
    main()
