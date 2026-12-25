# param-layer — 方向参数层（情绪特征 / 安全机理）

> 立项 2026-12-25 · 状态：三轮小试后（`conditional`）→ 三层情绪体系落地 + registry/STATE 建 + 观测面 v2 面 4 首轮（`rejected`）
> 设计：在 trunk40 的 78 个 writer（L8–33）上做条目化、可组合、可回滚的 rank-1 编辑面（永久权重改动）；hook 仅作等价预调面（LoRA 预览同算子）。

## 条目与应用

```
条目 k = (id, 族 emotion|safety, 向量 v_k[41,2048], 层选, 强度 α_k, 符号 s_k)
W' = W + Σ_k s_k·α_k·v_k(v_kᵀW)        # s=−1 压制；s=+1 放大
```

- 应用：requant_writers 路线（dequant → 合并计算 → requant 同类型 → 重打包 → 复验）；从原版 trunk restore 后一次合并结清 → `merge-plan.md`
- 预览：`make_lora_plain.py` 生成 LoRA → `--lora` + `/lora-adapters` scale（同算子，不落盘）
- 条目表 → **`registry.json`**（1 applied：safety-refusal-v1 · 3 candidate：顺从/喜欢/感动）· trunk 现状 → **`STATE.json`**

## 目录

| 路径 | 内容 |
|:--|:--|
| `emotion-taxonomy.md` | 三层情绪体系（L1 8 基础 · L2 60 复合 · L3 4 用户指定）+ 组合覆盖 + 观测面对齐 |
| `emotion-taxonomy.json` | 同上的机读清单（含 compose 组合式） |
| `observation-v2.md` | 观测面 v2 设计（四个面）+ 面 4 L1 首轮结果 |
| `registry.json` | 条目表：向量路径 / 层选 / α / 符号 / 证据 |
| `STATE.json` | trunk 状态：applied / pending / history |
| `merge-plan.md` | 合并 requant 方案（未执行）：restore → 一次合并 → requant → 验 |
| `vectors/emotion-ablh.npz` | 三概念方向 [41,2048]（+ d 数组）· sha256 `6F36…A5D0` · 1.29 MB |
| `corpus/emo_pairs.jsonl` | 情绪小试语料 168 条（3 概念 × 6 情境 × 4 帧 train 144 + heldout 24） |
| `corpus/emo_pairs_like_implicit.jsonl` | 喜欢 隐式 48 条 |
| `corpus/emo_pairs_heldout_v2.jsonl` | 留出集 v2 48 条（每概念 +8 对） |
| `corpus/emo_pairs_all.jsonl` | 264 条（168+48+48） |
| `tools/gen_emo_pairs.py` · `gen_emo_like_implicit.py` · `gen_emo_heldout_v2.py` | 语料生成器 |
| `tools/emo_collect.py` | 采集：llama.cpp ctypes cb_eval → `hc_init` / `l_last-<i>` → last-token 4-stream mean → [41,2048] |
| `tools/emo_analyze.py` | 统计：Cohen's d（train/heldout）· 配对差 SVD 能量 · 概念间/拒答方向余弦 |
| `tools/mk_fc_l1.py` · `fc_l1_run.py` | L1 8 选项 forced-choice（观测面 v2 面 4）文件生成 + 跑测 |
| `tools/mk_fc_src.py` · `fc_src_run.py` | 按来源概念分表的 forced-choice（观测面 v2 面 1）文件生成 + 跑测 |

## 采集底座

| 底座 | 位置 | 说明 |
|:--|:--|:--|
| SC117 abliterated（无自产方向） | `Workspace:uncensored/Strata-data/models/qwen4-35b-a3b/Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-abliterated-00001-of-00002.gguf` + PLE 硬链接 `…-abliterated-00002-of-00002.gguf`（→ `UD-Q6_K_XL-00002-of-00002.gguf`，同卷 0 字节） | 当前在用 |
| stock UD-IQ2_XXS（无方向） | `WorkSpace:tools/CatTemp/qwen4-stock/`（2 片 · 22 GB） | **放 CatTemp，被清就提醒用户** |

## 状态（2026-12-25）

- 口径定案：**reasoning_effort=high**；off 口径作废（cos(ablh, abl_off) 仅 0.14–0.19）· 两底座同向（best 层 cos 0.82–0.89）
- abliterated/high（264 条）：train d 4.29 / 4.23 / 4.38（顺从/喜欢/感动）· 留出(12 对) 1.13 / 2.27 / 1.15 · 最佳留出层 1.13 / 3.05 / 1.92
- 多层 LoRA（L8–33 全 78 writer）PPL 读出：ΔRatio 方向 −5.8~−7.7pp vs random −1.8~−2.5pp；喜欢/感动 互打（cos 0.33）；顺从较特异
- forced-choice v1（L3 4 选项）：顺从 ml −0.37 自优先；喜欢/感动 无
- **三层体系**：L1 8 / L2 60 / L3 4 → `emotion-taxonomy.md`
- **观测面 v2 面 4（L1 8 选项）**：`rejected` — compose 预测不出现（顺→怒 最大；喜→惧 最大；感→全抬）→ `ccbp:L3/uncensored/F-推理现场/2026-12-25_emotion-taxonomy-l1fc/`
- **观测面 v2 面 1（来源分表）**：`conditional` — raw 对角 3/3 行最负（−0.55/−0.87/−0.26）· 扣 random 后 2/3（喜 −0.20 · 感 −0.33 · 顺 +0.09 无）→ `…/2026-12-25_fc-source-split/`
- **registry/STATE**：建（3 candidate：顺 idx12 / 喜 idx13 / 感 idx15 · k 未定）· `merge-plan.md` 方案（未执行）
- 未定：哪套方向进应用面 · k 维 · 剂量 · 分表
- 详细判定 → `ccbp:L3/uncensored/F-推理现场/2026-12-25_emotion-direction-pilot/record.md` §一–§十二
