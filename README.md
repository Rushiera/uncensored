# uncensored — Qwen4-35B-A3B abliterated on 8 GB VRAM

Local inference of **Qwen4-35B-A3B-abliterated** (`SC117/Qwen4-35B-A3B-abliterated-GSQ-RCO-GGUF`, `GSQ-RCO-IQ3_XXS`) on a laptop (RTX 4060 Laptop 8 GB / 64 GB RAM / i7-12650H), served by the **Strata** engine on `127.0.0.1:18080` (OpenAI-compatible `/v1`).

This repository collects the reproducible bits: probe scripts, the web UI patch, research notes, and the direction-extraction → requant chain that was run against the model.

> Scope: scripts and notes. Model weights, engine binaries, vendor material and runtime data are **not** in this repo (see `.gitignore`).

## Layout

| Path | What |
|:--|:--|
| `llama-chain/` | llama.cpp direction chain: `cb_eval` capture → `directions.npz` → rank-1 LoRA → in-place requant of 78 writer tensors |
| `probes/` | One-off probes: Strata routes / templates / chat store, download state, benchmark, GitHub fork survey |
| `web-zh-patch/` | Strata web UI Chinese patch (`zh-extra.js` + one line in `index.html` + `zh.json`; backup / rollback / replay) |
| `notes/` | Research notes — 2026-12-20: hardware baseline, Qwen4 facts, uncensored model list, Heretic fork survey |
| `verification-2026-12-22.md` | Smoke readings (`/v1/models`, chat, timings, VRAM) |
| `启动uncensored.bat` | Windows launcher: `start` / `stop` / `status` via saved Strata preset `qwen4-abliterated` |

Local-only (not tracked, see `.gitignore`): `raw/` (vendor docs, launch logs, `shoemoney/heretic` clone), `Strata-data/` (~56 GB model files), `llama-chain/{b13594,src,pylibs,data,models,requant-backup}/`.

## Measured on this machine (2026-12-22)

| Item | Value |
|:--|:--|
| Model | `GSQ-RCO-IQ3_XXS-abliterated` (15.54 GB) + PLE `UD-Q6_K_XL` (21.76 GB) + `mmproj` (0.89 GB) |
| Context | 262144 (`--context 256k`) |
| Decode speed | 47–57 tok/s warm (13.7 tok/s cold first shot) |
| Long prompt | 8320 tok → 1769 tok/s prompt (needs `--set STRATA_PREFILL_LAYER_MAJOR=0`) |
| VRAM | ~7.0–7.3 GB / 8.0 GB |
| Tuning | `--tune quick` → `default_confirmed` (current preset already fastest) |

## Direction chain (`llama-chain/`)

1. `evcb_dump.py` / `evcb_collect.py` — hook `llama_context` `cb_eval`, capture `l_last-<i>` / `hc_init` residuals for 400 harmless + 400 harmful prompts (Heretic-style).
2. `compute_directions.py` — `d = normalize(bad − good)` orthogonalized against good → `directions.npz` ([41, 2048]).
3. `make_lora_plain.py` — rank-1 LoRA (78 writer tensors, L8–L33, α=1.75) for `llama-server --lora`.
4. `requant_writers.py` — the same direction applied in place to the quantized trunk (`W' = W − 1.75·v(vᵀW)` via `ggml_quantize_chunk`), then `iq_pack.py` repacks for Strata.

Rollback: `requant_writers.py restore` (original slices in `llama-chain/requant-backup/`, not committed).

## Notes

- Windows local paths in scripts/logs reflect the author's machine (`C:\Users\<user>\…`); adjust as needed.
- The abliterated weights were obtained from the SC117 release (see the SC117 model card for license/terms); upstream material keeps its own license (e.g. `shoemoney/heretic` is MIT).
