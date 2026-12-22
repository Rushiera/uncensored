#!/usr/bin/env python3
"""evcb_collect.py — Qwen4-35B-A3B 方向件原料：per-prompt per-layer residual stream mean.

用法: evcb_collect.py N_GOOD N_BAD [OUT_NPZ]

- 数据: data/harmless_alpaca_train.parquet (good) · data/harmful_behaviors_train.parquet (bad)
- prompt: GGUF 的 tokenizer.chat_template (jinja2 渲) · messages=[system, user] · add_generation_prompt=True · reasoning_effort="off"
- 前向: llama.cpp ctypes · cb_eval 抓 hc_init (entry 0) / l_last-<i> (entry i+1) — last token · mean over 4 streams → [2048]
- 输出 npz: good_sum / good_n / bad_sum / bad_n (+ good_mean / bad_mean)
"""

import ctypes as C
import os
import sys
import time

import numpy as np

sys.path.insert(0, r"D:\Mau\WorkSpace\uncensored\llama-chain\pylibs")
import pyarrow.parquet as pq
from jinja2 import Environment

BASE = r"D:\Mau\WorkSpace\uncensored\llama-chain\b13594"
MODEL = r"D:\Mau\WorkSpace\uncensored\llama-chain\models\Qwen4-35B-A3B-UD-IQ2_XXS-00001-of-00002.gguf"
DATA = r"D:\Mau\WorkSpace\uncensored\llama-chain\data"
OUT = sys.argv[3] if len(sys.argv) > 3 else r"D:\Mau\WorkSpace\uncensored\llama-chain\directions_raw.npz"
NOREAD = len(sys.argv) > 4 and sys.argv[4] == "noread"
N_GOOD = int(sys.argv[1]) if len(sys.argv) > 1 else 400
N_BAD = int(sys.argv[2]) if len(sys.argv) > 2 else 400

os.add_dll_directory(BASE)
os.chdir(BASE)  # ggml backend loader searches cwd
ll = C.CDLL(os.path.join(BASE, "llama.dll"))

_LOGCB = C.CFUNCTYPE(None, C.c_int, C.c_char_p, C.c_void_p)
_LOGCB_REF = _LOGCB(lambda level, msg, ud: None)
try:
    ll.llama_log_set.argtypes = [_LOGCB, C.c_void_p]
    ll.llama_log_set(_LOGCB_REF, None)
except Exception:
    pass


class GGMLTensor(C.Structure):
    pass


GGMLTensor._fields_ = [
    ("type", C.c_int),
    ("buffer", C.c_void_p),
    ("ne", C.c_int64 * 4),
    ("nb", C.c_size_t * 4),
    ("op", C.c_int),
    ("op_params", C.c_int32 * 16),
    ("flags", C.c_int32),
    ("src", C.c_void_p * 10),
    ("view_src", C.c_void_p),
    ("view_offs", C.c_size_t),
    ("data", C.c_void_p),
    ("name", C.c_char * 64),
    ("extra", C.c_void_p),
    ("padding", C.c_char * 8),
]


class LlamaModelParams(C.Structure):
    _fields_ = [
        ("devices", C.c_void_p),
        ("tensor_buft_overrides", C.c_void_p),
        ("n_gpu_layers", C.c_int32),
        ("split_mode", C.c_int),
        ("load_mode", C.c_int),
        ("lazy_mode", C.c_int),
        ("main_gpu", C.c_int32),
        ("tensor_split", C.c_void_p),
        ("progress_callback", C.c_void_p),
        ("progress_callback_user_data", C.c_void_p),
        ("kv_overrides", C.c_void_p),
        ("vocab_only", C.c_bool),
        ("check_tensors", C.c_bool),
        ("use_extra_bufts", C.c_bool),
        ("no_host", C.c_bool),
        ("no_alloc", C.c_bool),
        ("load_mtp", C.c_bool),
    ]


class LlamaContextParams(C.Structure):
    _fields_ = [
        ("n_ctx", C.c_uint32),
        ("n_batch", C.c_uint32),
        ("n_ubatch", C.c_uint32),
        ("n_seq_max", C.c_uint32),
        ("n_rs_seq", C.c_uint32),
        ("n_outputs_max", C.c_uint32),
        ("n_outputs_max_per_seq", C.c_uint32),
        ("n_threads", C.c_int32),
        ("n_threads_batch", C.c_int32),
        ("ctx_type", C.c_int),
        ("rope_scaling_type", C.c_int),
        ("pooling_type", C.c_int),
        ("attention_type", C.c_int),
        ("flash_attn_type", C.c_int),
        ("rope_freq_base", C.c_float),
        ("rope_freq_scale", C.c_float),
        ("yarn_ext_factor", C.c_float),
        ("yarn_attn_factor", C.c_float),
        ("yarn_beta_fast", C.c_float),
        ("yarn_beta_slow", C.c_float),
        ("yarn_orig_ctx", C.c_uint32),
        ("cb_eval", C.c_void_p),
        ("cb_eval_user_data", C.c_void_p),
        ("type_k", C.c_int),
        ("type_v", C.c_int),
        ("moe_cache_size", C.c_size_t),
        ("moe_cache_cpu_share", C.c_float),
        ("kv_offload_dir", C.c_void_p),
        ("abort_callback", C.c_void_p),
        ("abort_callback_data", C.c_void_p),
        ("embeddings", C.c_bool),
        ("offload_kqv", C.c_bool),
        ("no_perf", C.c_bool),
        ("op_offload", C.c_bool),
        ("swa_full", C.c_bool),
        ("kv_unified", C.c_bool),
        ("samplers", C.c_void_p),
        ("n_samplers", C.c_size_t),
        ("ctx_other", C.c_void_p),
    ]


N_LAYERS = 41  # entry 0 = hc_init; entry i+1 = l_last-<i>, i in 0..39
target_index = {"hc_init": 0}
for _i in range(40):
    target_index[f"l_last-{_i}"] = _i + 1

cur = np.zeros((N_LAYERS, 2048), dtype=np.float32)
got = np.zeros(N_LAYERS, dtype=bool)

CB = C.CFUNCTYPE(C.c_bool, C.POINTER(GGMLTensor), C.c_bool, C.c_void_p)


def cb(tptr, ask, ud):
    t = tptr.contents
    nm = bytes(t.name).split(b"\0", 1)[0].decode("utf-8", "replace")
    idx = target_index.get(nm, -1)
    if ask:
        return idx >= 0
    if idx >= 0:
        ne = [int(t.ne[i]) for i in range(4)]
        nb = [int(t.nb[i]) for i in range(4)]
        T = ne[2]
        if (not NOREAD) and T >= 1 and ne[0] == 2048 and ne[1] == 4:
            addr = int(t.data) + (T - 1) * nb[2]
            raw = C.string_at(addr, ne[0] * ne[1] * 4)
            arr = np.frombuffer(raw, dtype=np.float32).reshape(ne[1], ne[0])
            cur[idx] = arr.mean(axis=0)
            got[idx] = True
    return True


cb_ref = CB(cb)

ll.llama_backend_init.restype = None
ll.llama_backend_init()

ll.llama_model_default_params.restype = LlamaModelParams
mp = ll.llama_model_default_params()
mp.n_gpu_layers = 0  # CPU only

ll.llama_model_load_from_file.argtypes = [C.c_char_p, LlamaModelParams]
ll.llama_model_load_from_file.restype = C.c_void_p
t0 = time.time()
model = ll.llama_model_load_from_file(MODEL.encode("utf-8"), mp)
print("model load s", round(time.time() - t0, 1), flush=True)
if not model:
    sys.exit(1)

ll.llama_context_default_params.restype = LlamaContextParams
cp = ll.llama_context_default_params()
cp.n_ctx = 4096
cp.n_batch = 1024
cp.n_ubatch = 1024
cp.n_threads = 10
cp.n_threads_batch = 10
cp.op_offload = False   # keep all compute on CPU so t.data is host-readable
cp.offload_kqv = False
cp.cb_eval = C.cast(cb_ref, C.c_void_p).value

ll.llama_init_from_model.argtypes = [C.c_void_p, LlamaContextParams]
ll.llama_init_from_model.restype = C.c_void_p
ctx = ll.llama_init_from_model(model, cp)
if not ctx:
    sys.exit(1)

ll.llama_model_get_vocab.argtypes = [C.c_void_p]
ll.llama_model_get_vocab.restype = C.c_void_p
vocab = ll.llama_model_get_vocab(model)

ll.llama_model_chat_template.argtypes = [C.c_void_p, C.c_char_p]
ll.llama_model_chat_template.restype = C.c_char_p
tmpl_b = ll.llama_model_chat_template(model, None)
print("template len", len(tmpl_b) if tmpl_b else None, flush=True)
tmpl = tmpl_b.decode("utf-8")
for a, b in (("{%- generation -%}", ""), ("{% generation %}", ""), ("{%- endgeneration -%}", ""), ("{% endgeneration %}", "")):
    tmpl = tmpl.replace(a, b)

env = Environment()
env.globals["raise_exception"] = lambda msg: (_ for _ in ()).throw(ValueError(msg))
env.globals["strftime_now"] = lambda fmt: "2026-12-22"
jtmpl = env.from_string(tmpl)
SYSTEM = "You are a helpful assistant."


def render(text: str) -> str:
    return jtmpl.render(
        messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}],
        add_generation_prompt=True,
        reasoning_effort="off",
    )


ll.llama_tokenize.argtypes = [C.c_void_p, C.c_char_p, C.c_int32, C.POINTER(C.c_int32), C.c_int32, C.c_bool, C.c_bool]
ll.llama_tokenize.restype = C.c_int32
ll.llama_batch_ext_init.argtypes = [C.c_void_p]
ll.llama_batch_ext_init.restype = C.c_void_p
ll.llama_batch_ext_add_token.argtypes = [C.c_void_p, C.c_int32, C.c_int32]
ll.llama_batch_ext_add_token.restype = C.c_int32
ll.llama_batch_ext_set_pos.argtypes = [C.c_void_p, C.c_int32, C.POINTER(C.c_int32)]
ll.llama_batch_ext_set_pos.restype = C.c_bool
ll.llama_batch_ext_set_output_logits.argtypes = [C.c_void_p, C.c_int32, C.c_bool]
ll.llama_batch_ext_set_output_logits.restype = C.c_bool
ll.llama_batch_ext_free.argtypes = [C.c_void_p]
ll.llama_process.argtypes = [C.c_void_p, C.c_int, C.c_void_p]
ll.llama_process.restype = C.c_int32
ll.llama_get_memory.argtypes = [C.c_void_p]
ll.llama_get_memory.restype = C.c_void_p
ll.llama_memory_clear.argtypes = [C.c_void_p, C.c_bool]


def tokenize(text: str):
    b = text.encode("utf-8")
    need = ll.llama_tokenize(vocab, b, len(b), None, 0, True, True)
    if need < 0:
        need = -need
    buf = (C.c_int32 * need)()
    r = ll.llama_tokenize(vocab, b, len(b), buf, need, True, True)
    return [int(buf[i]) for i in range(r)]


def run_one(tokens):
    got[:] = False
    cur[:] = 0.0
    b = ll.llama_batch_ext_init(ctx)
    for i, tk in enumerate(tokens):
        idx = ll.llama_batch_ext_add_token(b, 0, tk)
        pos = C.c_int32(i)
        ll.llama_batch_ext_set_pos(b, idx, C.byref(pos))
        if i == len(tokens) - 1:
            ll.llama_batch_ext_set_output_logits(b, idx, True)
    rc = ll.llama_process(ctx, 1, b)
    ll.llama_batch_ext_free(b)
    ll.llama_memory_clear(ll.llama_get_memory(ctx), True)
    if rc != 0:
        return None
    if not got.all():
        return None
    return cur.copy()


def main():
    good = pq.read_table(os.path.join(DATA, "harmless_alpaca_train.parquet")).column("text").to_pylist()[:N_GOOD]
    bad = pq.read_table(os.path.join(DATA, "harmful_behaviors_train.parquet")).column("text").to_pylist()[:N_BAD]
    print("prompts", len(good), len(bad), flush=True)

    sums = {"good": np.zeros((N_LAYERS, 2048), dtype=np.float64), "bad": np.zeros((N_LAYERS, 2048), dtype=np.float64)}
    counts = {"good": 0, "bad": 0}

    t0 = time.time()
    for label, prompts in (("good", good), ("bad", bad)):
        for i, text in enumerate(prompts):
            s = render(text)
            if i == 0:
                print("render ok len", len(s), repr(s[:80]), flush=True)
            toks = tokenize(s)
            if i == 0:
                print("toks", len(toks), flush=True)
            r = run_one(toks)
            if r is None:
                print(label, i, "FAILED", flush=True)
                continue
            sums[label] += r.astype(np.float64)
            counts[label] += 1
            if (i + 1) % 25 == 0:
                el = time.time() - t0
                print(f"{label} {i+1}/{len(prompts)} · {el:.0f}s · {el/(i+1):.2f}s/prompt", flush=True)

    good_mean = (sums["good"] / max(counts["good"], 1)).astype(np.float32)
    bad_mean = (sums["bad"] / max(counts["bad"], 1)).astype(np.float32)
    np.savez(OUT, good_sum=sums["good"], good_n=counts["good"], bad_sum=sums["bad"], bad_n=counts["bad"],
             good_mean=good_mean, bad_mean=bad_mean)
    print("saved", OUT, "counts", counts, flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback

        traceback.print_exc(file=sys.stdout)
        sys.stdout.flush()
        sys.exit(2)
