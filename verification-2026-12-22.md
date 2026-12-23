# verification — 2026-12-22（冒烟）

> 目标：证明「Qwen4-35B-A3B abliterated 在 Strata 上真的在答」。
> 地址：`http://127.0.0.1:18080` · 模型 id：`qwen4-35b-a3b-gsq-rco-iq3_xxs-abliterated`

## 1. 服务就绪（strata-launch5.out）

```
The model is loaded and answering.
Ready: http://127.0.0.1:18080
Strata is serving.
  This computer  http://127.0.0.1:18080/v1
  Anthropic apps http://127.0.0.1:18080
```

（加载耗时：Loading 15 s → 30 s → 45 s → ready）

## 2. `GET /v1/models` → 200

```json
{"object":"list","data":[{"id":"qwen4-35b-a3b-gsq-rco-iq3_xxs-abliterated","owned_by":"strata",
 "status":{"value":"loaded"},"max_model_len":131072,"context_length":131072,
 "architecture":{"input_modalities":["text","image"],"output_modalities":["text"]}}]}
```

## 3. `POST /v1/chat/completions` → 200（一次实测）

- prompt：「用一句话说你是谁。」· `max_tokens`: 120 · HTTP elapsed 9582 ms
- 输出：正常中文一句（带 `reasoning_content`，86 reasoning tokens）
- `usage`: prompt 27 · completion 120 · reasoning 86
- `timings`: `prompt_n 27 / prompt_ms 830.2 / prompt_per_second 32.5` · `predicted_n 120 / predicted_ms 8745.3 / predicted_per_second 13.7` · `draft_n 35 / draft_n_accepted 7`

## 4. 显存（nvidia-smi）

`memory.used 7336 MiB / memory.total 8188 MiB`（8 GB 卡确实跑起来了；setup log 的「card of 1 GB」警告不成立）

## 5. 端口

8080 / 8081 / 8082 / 8083 均被其它程序占用 → 使用 18080。

## 6. 重启 + 迁数据复核（2026-12-22）

- 停：`strata launch --stop` → 回执 `Stopped gsq-rco-iq3_xxs-abliterated-128k.`
- 起：`strata launch … --data-dir D:\Mau\WorkSpace\uncensored\Strata-data --move-data --save-preset qwen4-abliterated --yes --no-tui`
  - 日志：引擎自动升级 0.1.84 → 0.1.89；`The model files are already on this computer (38.2 GB); checking them`；`Ready: http://127.0.0.1:18080`
  - 日志尾给出的停服：`strata launch --stop --preset "qwen4-abliterated"`
- `GET /v1/models` → 200，`status.loaded`，ctx 131072
- nvidia-smi → **7027 / 8188 MiB**
- 旧 `D:\Mau\WorkSpace\Strata-data` 已空 → 软删回收站

## 7. 速度调优复测（2026-12-22）

见 `ccbp:L3/uncensored/F-推理现场/2026-12-22_speed-tune-round/record.md`。

- 配置：int8 + `--set STRATA_PREFILL_LAYER_MAJOR=0`（preset 已存）
- 27-token prompt（`max_tokens` 120）predicted：**50.2 / 51.8 / 47.3 tok/s**（暖机后）
- 长 prompt：8320 token → prompt 1769 tok/s
- `--tune quick` 失败（0.1.89 长 prompt bug，#10701）→ 见记录
