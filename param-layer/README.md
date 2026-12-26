# param-layer — 方向参数层（情绪特征 / 安全机理）

> 立项 2026-12-25 · 状态：**已应用** — registry 4 条目（safety + 3 emotion）合并写进 trunk40 78 writer（path 通）；观测面 v2 六面已跑；`conditional`
> 设计：在 trunk40 的 78 个 writer（L8–33）上做条目化、可组合、可回滚的 rank-1 编辑面（永久权重改动）；hook 仅作等价预调面（LoRA 预览同算子）。

## 条目与应用

```
条目 k = (id, 族 emotion|safety, 向量 v_k[41,2048], 层选, 强度 α_k, 符号 s_k)
W' = W0 + Σ_k s_k·α_k·v_k(v_kᵀW0)        # s=−1 压制；s=+1 放大 · 一次合并（全对 W0）
```

- 应用（**已执行 2026-12-25**）：restore → `llama-chain/requant_merge.py apply`（4 条 · 78 writer · requant 同类型）→ `requant_merge_verify.py` → iq_pack 重打包 → 18080 reload → 3 探针 200 → `STATE.json`
- 预览：`make_lora_plain.py` 生成 LoRA → `--lora` + `/lora-adapters` scale（同算子，不落盘）
- 条目表 → **`registry.json`**（4 applied：safety-refusal-v1 + 顺/喜/感 · layer 8–33 · k=1）· trunk 现状 → **`STATE.json`**
- 回滚：`python llama-chain/requant_writers.py restore --backup llama-chain/requant-backup`（→ pristine W0）

## 目录

| 路径 | 内容 |
|:--|:--|
| `emotion-taxonomy.md` / `.json` | 三层情绪体系（L1 8 基础 · L2 60 复合 · L3 4 用户指定）+ 组合式 + 观测面对齐 |
| `observation-v2.md` | 观测面 v2：四面设计 + 6 个面结果表 |
| `registry.json` | 条目表：向量路径 / 层选 / α / 符号 / 证据 / decisions |
| `STATE.json` | trunk 状态：applied（4 条）/ pending [] / history |
| `merge-plan.md` | 合并 requant 方案（已执行） |
| `vectors/emotion-ablh.npz` | 三概念方向 [41,2048]（+ d 数组）· sha256 `6F36…A5D0` · 1.29 MB |
| `corpus/emo_pairs.jsonl` | 情绪小试语料 168 条（3 概念 × 6 情境 × 4 帧 train 144 + heldout 24） |
| `corpus/emo_pairs_like_implicit.jsonl` | 喜欢 隐式 48 条 |
| `corpus/emo_pairs_heldout_v2.jsonl` | 留出集 v2 48 条（每概念 +8 对） |
| `corpus/emo_pairs_all.jsonl` | 264 条（168+48+48） |
| `tools/gen_emo_*.py` | 语料生成器（3 个） |
| `tools/emo_collect.py` | 采集：llama.cpp ctypes cb_eval → `hc_init` / `l_last-<i>` → last-token 4-stream mean → [41,2048] |
| `tools/emo_analyze.py` | 统计：Cohen's d · 配对差 SVD 能量 · 概念间/拒答方向余弦 |
| `tools/emo_subspace.py` | 子空间 u1/u2/u3（SVD）+ 留出 d → `emo_subspace_ablh.npz` + dirs npz |
| `tools/mk_fc_l1.py` · `fc_l1_run.py` | L1 8 选项（单字）forced-choice（面 4 首轮） |
| `tools/mk_fc_l1b.py` · `fc_l1b_run.py` | L1 8 选项（多字）forced-choice（面 4 重做 · todo #12） |
| `tools/mk_fc_src.py` · `fc_src_run.py` | 来源概念分表 forced-choice（面 1）· random2/3 扩展 · `@scale` 支持（同号 scale −1） |
| `tools/fc_tag_run.py` | 通用 forced-choice 跑测：`<dir>@<scale>` 剂量 / `u2_<C>` / `randomN` / `full_<C>` `full_randomN`（0–39 全层 5 段） |
| `tools/mk_random_dirs.py` | random2 / random3 方向（n=3 分布） |
| `ui/param-layer-panel.js` · `ui/strata_paramlayer_patch.py` | Strata About 页「情绪方向 · 参数层」面板（2026-12-25 界面先行：4 条各一个参数值 · 0 = 不改 · 范围 −1.00~1.00 可超 · 本地草稿）· 安装脚本（写 serve/web 三件）· 详情 `ui/README.md` |

## 采集底座

| 底座 | 位置 | 说明 |
|:--|:--|:--|
| SC117 abliterated（无自产方向） | `Workspace:uncensored/Strata-data/models/qwen4-35b-a3b/Qwen4-35B-A3B-GSQ-RCO-IQ3_XXS-abliterated-00001-of-00002.gguf` + PLE 硬链接 `…-abliterated-00002-of-00002.gguf`（→ `UD-Q6_K_XL-00002-of-00002.gguf`，同卷 0 字节） | 采集用 |
| stock UD-IQ2_XXS（无方向） | `WorkSpace:tools/CatTemp/qwen4-stock/`（2 片 · 22 GB） | **放 CatTemp，被清就提醒用户** |

## 状态（2026-12-25 末 · 2026-12-26 补）

- **符号口径（2026-12-26 落定）**：merged trunk / 面板正数 = **+sign**（+1.75·v(vᵀW0) · registry sign=+1）；`emo_high_*_ml` LoRA 文件 = **−sign**（−1.75·v(vᵀW0) · make_lora_plain `b=−αv`）→ 历史全部 LoRA 证据（PPL 矩阵 / fc4 / fcs / 剂量 / u2 / random）测的是 −sign，不搬用为 +sign 预期 · 同号复核（scale −1）自优先不成立（F `2026-12-26_sign-recheck`）
- 口径：**reasoning_effort=high**；off 作废 · 两底座同向（cos 0.69–0.77 → best 0.82–0.89）
- abliterated/high（264 条）：train d 4.29 / 4.23 / 4.38 · 留出(12) 1.13 / 2.27 / 1.15 · top1 能量 0.156 / 0.208 / 0.186
- 读出：多层 PPL 矩阵 `conditional`（顺特异 · 喜/感 互打）· forced-choice v1 顺 −0.37 自优先
- 三层体系：L1 8 / L2 60 / L3 4 → `emotion-taxonomy.md`（组合覆盖 25/28 无序对）
- 观测面 v2（6 面）：
  - 面 4 L1 单字 8 选项 `rejected` → 多字 8 选项 `conditional`（感动行过 · 喜欢半 · 顺从 ✗）
  - 面 1 来源分表 `conditional`（raw 对角 3/3 · random n=3 z：顺 +0.36 / 喜 −1.59 / 感 −1.93）
  - 面 3 剂量曲线 `conditional`（顺从窗 0.5–1.5，峰 1.0，2.0 反转；喜/感 无）
  - 面 2 子空间 u2 `empty`（三概念无自优先）→ **k=1**
  - 面 4 L2 子集面：未做
- **应用（2026-12-25 13:21）**：4 条合并 → requant → iq_pack → 18080 loaded（engine 0.1.89→0.1.94）→ 3 探针 200
  - realized（78）：safety 0.634 · 顺 2.699 · 喜 2.816 · 感 2.462（离 2.75/0.75 的偏差 = cross term + 低比特 exps）
- **merge 后行为读出（2026-12-25 · todo #13 · `conditional`）**：merged 底座（shard1 copy + trunk40 78 writer）→ fc4 ΔΔ 顺 −0.535 / 喜 −0.207 / 感 −0.062（排序 感<喜<顺<平）· fcs own−次低 顺 −2.85→−4.09 · 感 −1.11→−1.21 · 喜欢无 · PPL 矩阵 ΔRatio 顺 +0.018 / 喜 +0.094 / 感 −0.008（未复现 LoRA 负向）→ F `2026-12-25_merged-behavior-readout`
- 隐藏参数放大（todo #18 · `conditional`）：全层 0–39 5 段 LoRA（120 writer）→ 无自优先（ΔΔ 顺 −0.398 / 喜 +0.198 / 感 −0.099 · z −1.27 / +6.78 / −0.66）· 剂量 3.5 / 4 → 感动 超 random n=3（ΔΔ −0.570 / −1.036 · z −3.72 / −4.70，退化态：平静 Δ +0.55 / +2.20）· 喜欢 判无（z −0.30 / +0.23 / −0.38）· 8–33 random n=3 补测 → 顺从 −0.433 也 z −0.98 → F `2026-12-25_full-layer-dose-n3`
- 未做：KL/能力基准 · 面 4 L2 子集面 · PPL 矩阵差异归因（todo #16）
- UI（2026-12-25 · **apply 链已接**）：Strata About 页「情绪方向 · 参数层」— 4 条各一个参数值（0 = 不改 · 范围 −1.00~1.00 可超）+ 本地草稿 + 「应用」→ POST /param-layer/apply → worker `tools/apply_worker.py`（快照 `llama-chain/requant-prevstate/` → restore → requant_merge `--registry` → verify → iq_pack → /unload + /load → 3 探针 → 落 registry/STATE；失败快照字节级回滚）→ GET /param-layer/status 轮询 · 实测：顺 1.00→0.50 realized 2.699→1.847 → 改回 2.699（trunk sha 回 `978753B0…`）· F `2026-12-25_panel-apply-chain`
- 详细判定 → `ccbp:L3/uncensored/F-推理现场/2026-12-25_*`（pilot / l1fc / source-split / observation-v2-rest / L1b-multichar-fc / emotion-merge-requant）
