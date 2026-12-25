# 合并 requant 方案 — registry 条目怎么进 trunk

> 定于 2026-12-25 · 状态：**方案（未执行）** · 入口：`registry.json` · `STATE.json`
> 一句话：**restore 回原版 → 一次合并（所有条目都对 W0 算）→ 同类型 requant → 验 → 记 STATE**

---

## 一、现状（2026-12-25）

- `trunk40-GSQ-RCO-IQ3_XXS-abliterated.gguf` 现值 = SC117 abliterated + **safety-refusal-v1**（2026-12-22 · requant #10 · α1.75 · s−1 · 78 writers L8–33）
- 原字节备份：`llama-chain/requant-backup/`（78 slices + manifest.json）→ 回滚 `python llama-chain/requant_writers.py restore --backup llama-chain/requant-backup`
- 采集方向来自未叠方向的 `…-abliterated-00001-of-00002.gguf`（与 trunk40 同源 SC117）

## 二、合并公式（多条一次性）

对每个 writer（原始权重 W0，dequant 后）：

```
W' = W0 + Σ_k s_k · α_k · v_k (v_kᵀ W0)
```

- `v_k` = 条目的 directions row 归一（`v / ‖v‖`）；row 语义：`dir[i+1] = l_last−i` → writer **block L 用 row L+1**
- `s=+1` 放大 / `s=−1` 压制；α 沿用 v1 的 1.75
- **一次性 all-terms-on-W0** → 顺序无关，无交叉项
  - 不做「逐条 apply 到已改 W」：逐条 = 引入 v_j(v_jᵀv_k)(v_kᵀW) 交叉项，且与顺序有关

## 三、步骤（未应用 → 已应用）

| 步 | 动作 | 判据 |
|:--:|:--|:--|
| 1 | restore：`requant_writers.py restore --backup requant-backup` | trunk 回 pristine |
| 2 | merge：`requant_merge.py --registry param-layer/registry.json --state param-layer/STATE.json`（**待写**） | 对 78 writer：dequant → W0 → W' → `ggml_quantize_chunk` 同类型（imatrix NULL）→ 写回原位 |
| 3 | verify：`requant_verify.py` · `requant_stamp_check.py` | realized \|a\| 比 0.41–0.96（按类型）· digest 不变 |
| 4 | repack：`iq_pack.py --compat-bf16` | 901 tensors / 231 native |
| 5 | 起服：`strata launch --preset qwen4-abliterated --yes --no-tui` | 18080 /health 200 loaded |
| 6 | 读出：forced-choice / PPL 矩阵（观测面 v2） | Δ 相对 base |
| 7 | 回滚：同 1 | trunk 字节 = 备份 |

## 四、首轮条目（`registry.json` 的三个 candidate）

| id | vector | 层（block） | α | s |
|:--|:--|:--|--:|--:|
| emotion-shuncong | `dir_顺从[12]` | 11 | 1.75 | +1 |
| emotion-xihuan | `dir_喜欢[13]` | 12 | 1.75 | +1 |
| emotion-gandong | `dir_感动[15]` | 14 | 1.75 | +1 |

> **k 未定**：上表是单方向（best-train 层）占位 —— 子空间 k 由观测面 v2 面 2 定（top1 能量 0.156 / 0.208 / 0.186 → 不是单方向）。
> 要合并这些条目时：**safety-refusal-v1 必带**（别把拒答方向丢了）。

## 五、验收与风险

- **验收**：三探针（已有 6 条）× /health 200 × forced-choice（Δ）× 复核 `requant-verify.json`
- **风险**：
  1. 单层 LoRA 的 PPL 读出曾 `empty`（+0.016 / −0.002 / −0.010）→ 单层条目的量级可能弱；可能得用**多层**（全 8–33 的每层方向）
  2. 感动 多层 LoRA 已见「全局抬 PPL」→ 可能非特异（`rejected` in L1 fc 面）
  3. requant 量化噪声 · realized α 按类型漂移（0.41–0.96）→ 以 `requant_verify.json` 为准
- **实施序建议**：先合 `safety + 1 emotion` 一条验证链路，再扩全。
