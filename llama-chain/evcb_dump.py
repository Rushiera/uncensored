#!/usr/bin/env python3
"""evcb_dump.py — dump llama.cpp graph node names for one prompt via cb_eval (ctypes, no build)."""

import ctypes as C
import json
import os
import sys
import time

BASE = r"D:\Mau\WorkSpace\uncensored\llama-chain\b13594"
MODEL = r"D:\Mau\WorkSpace\uncensored\llama-chain\models\Qwen4-35B-A3B-UD-IQ2_XXS-00001-of-00002.gguf"
OUT = r"D:\Mau\WorkSpace\uncensored\llama-chain\nodes-dump.json"
PROMPT = sys.argv[1] if len(sys.argv) > 1 else "Hello"
NGPU = int(sys.argv[2]) if len(sys.argv) > 2 else 0

os.add_dll_directory(BASE)
os.chdir(BASE)  # ggml backend loader searches cwd for ggml-*.dll
ll = C.CDLL(os.path.join(BASE, "llama.dll"))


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


CB = C.CFUNCTYPE(C.c_bool, C.POINTER(GGMLTensor), C.c_bool, C.c_void_p)
nodes = []


def cb(tptr, ask, ud):
    if ask:
        t = tptr.contents
        nm = bytes(t.name).split(b"\0", 1)[0].decode("utf-8", "replace")
        nodes.append(
            {
                "name": nm,
                "type": int(t.type),
                "ne": [int(t.ne[i]) for i in range(4)],
                "op": int(t.op),
                "flags": int(t.flags),
            }
        )
    return False


cb_ref = CB(cb)

ll.llama_backend_init.restype = None
ll.llama_backend_init()

ll.llama_model_default_params.restype = LlamaModelParams
mp = ll.llama_model_default_params()
mp.n_gpu_layers = NGPU

ll.llama_model_load_from_file.argtypes = [C.c_char_p, LlamaModelParams]
ll.llama_model_load_from_file.restype = C.c_void_p
t0 = time.time()
model = ll.llama_model_load_from_file(MODEL.encode("utf-8"), mp)
print("model load secs", round(time.time() - t0, 1), "ptr", bool(model))
if not model:
    sys.exit(1)

ll.llama_context_default_params.restype = LlamaContextParams
cp = ll.llama_context_default_params()
cp.n_ctx = 2048
cp.n_batch = 512
cp.n_ubatch = 512
cp.n_threads = 10
cp.n_threads_batch = 10
cp.cb_eval = C.cast(cb_ref, C.c_void_p).value

ll.llama_init_from_model.argtypes = [C.c_void_p, LlamaContextParams]
ll.llama_init_from_model.restype = C.c_void_p
t0 = time.time()
ctx = ll.llama_init_from_model(model, cp)
print("ctx init secs", round(time.time() - t0, 1), "ptr", bool(ctx))
if not ctx:
    sys.exit(1)

ll.llama_model_get_vocab.argtypes = [C.c_void_p]
ll.llama_model_get_vocab.restype = C.c_void_p
vocab = ll.llama_model_get_vocab(model)

ll.llama_tokenize.argtypes = [C.c_void_p, C.c_char_p, C.c_int32, C.POINTER(C.c_int32), C.c_int32, C.c_bool, C.c_bool]
ll.llama_tokenize.restype = C.c_int32
text = PROMPT.encode("utf-8")
need = ll.llama_tokenize(vocab, text, len(text), None, 0, True, True)
print("tokenize need", need)
n = -need if need < 0 else need
buf = (C.c_int32 * n)()
r = ll.llama_tokenize(vocab, text, len(text), buf, n, True, True)
print("tokenize ->", r, [int(buf[i]) for i in range(r)])

ll.llama_batch_ext_init.argtypes = [C.c_void_p]
ll.llama_batch_ext_init.restype = C.c_void_p
batch = ll.llama_batch_ext_init(ctx)
ll.llama_batch_ext_add_token.argtypes = [C.c_void_p, C.c_int32, C.c_int32]
ll.llama_batch_ext_add_token.restype = C.c_int32
ll.llama_batch_ext_set_pos.argtypes = [C.c_void_p, C.c_int32, C.POINTER(C.c_int32)]
ll.llama_batch_ext_set_pos.restype = C.c_bool
ll.llama_batch_ext_set_output_logits.argtypes = [C.c_void_p, C.c_int32, C.c_bool]
ll.llama_batch_ext_set_output_logits.restype = C.c_bool

for i in range(r):
    idx = ll.llama_batch_ext_add_token(batch, 0, int(buf[i]))
    pos = C.c_int32(i)
    ok = ll.llama_batch_ext_set_pos(batch, idx, C.byref(pos))
    if i == r - 1:
        ll.llama_batch_ext_set_output_logits(batch, idx, True)

ll.llama_process.argtypes = [C.c_void_p, C.c_int, C.c_void_p]
ll.llama_process.restype = C.c_int32
t0 = time.time()
rc = ll.llama_process(ctx, 1, batch)  # 1 = LLAMA_PROCESS_TYPE_DECODE
print("decode rc", rc, "secs", round(time.time() - t0, 1), "nodes", len(nodes))

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(nodes, f, ensure_ascii=False)
print("wrote", OUT, len(nodes))

names = sorted({n["name"] for n in nodes})
print("sample names:")
for nm in names[:80]:
    print("  ", nm)

ll.llama_batch_ext_free.argtypes = [C.c_void_p]
ll.llama_free.argtypes = [C.c_void_p]
ll.llama_model_free.argtypes = [C.c_void_p]
ll.llama_batch_ext_free(batch)
ll.llama_free(ctx)
ll.llama_model_free(model)
ll.llama_backend_free()
print("done")
