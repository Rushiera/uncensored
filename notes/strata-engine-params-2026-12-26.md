# Strata 引擎参数：来源与实现（学习档 v1）

> 2026-12-26 · 源码 `Niko1221/Strata` @ `464a7bd`（2026-12-25 · MIT）· 本地浅克隆 `workspace:tools/CatTemp/strata-src/`（行号即该 commit）
> 本机：`components\shapes\q4_lite\engine\0.1.94…\strata.exe`（程序名 `strata` · shape q4_lite）· App 0.2.44 / Control 0.1.96
> 用途：**调参前先读**——每个旋钮读在哪、算什么、拿什么换什么。数字出自本机 engine.log（2026-12-26 轮次 19）。

## 一、显存账：`--expert-cache auto` 怎么算出来的

源码：`engine/src/program/generate.cpp:12157–12350`（sizing）· `12781–12900`（写完 slot 后的 shrink 循环）· `engine/include/strata/core/auto_cache.hpp` · `low_vram_rules.hpp`

### 1.1 常量（auto_cache.hpp / low_vram_rules.hpp）

| 名 | 值 | 位置 | 说明 |
|:--|:--:|:--|:--|
| `kLateAllocMib` | 256 | auto_cache.hpp:23 | 载入后「未定价」的分配（cuBLAS 等） |
| `kWddmLateAllocMib` | **192** | low_vram_rules.hpp:51 | Windows WDDM 离散（我们）= 192（0.2.21 起 384→192） |
| `kWddmFloor6To8GMib` | 640 | low_vram_rules.hpp:43 | WDDM 安全地板（只在本猫**没**显式 `--vram-reserve-mib` 时生效） |
| `kSmallReserveMib` | 300 | generate.cpp:12333 | 槽位不够时 reserve 自动下调的**下限** |

### 1.2 第一步：算初值

```
free_b   = cudaMemGetInfo fre（权重 / session / drafter 都载完之后）
reserve  = (vram_reserve_mib + prefill_mib)<<20 + mtp_bind + pipe_first     generate.cpp:12170
late_mib = 192（WDDM 离散）                                                12225
slots0   = auto_cache_slots(free_b, reserve, blob, min_slots, late_mib)     12245
late_priced = true（若 (free-reserve-late)/blob >= min_slots）
```

- `prefill_mib`：`--expert-cache auto` 下**默认借位**（pf_borrow）→ 0（prompt path 借 cache 的槽，不再自己占）；不借时 = `160 + chunk*680/1024` MiB（11729）
- `mtp_bind`：draft head / logits 等（有 `--mtp` 时）· `pipe_first`：pipeline windows 的价（我们 0）
- `blob`：异质 pack（GSQ-RCO / UD）走 **average blob**（12178–12211；有 profile 时 use_avg）
- `auto_cache_slots()`（auto_cache.hpp:33）：`(free - reserve - late)/blob`

### 1.3 第二步：写完 slot 后再读一次，不够就缩

- `cudaMemset` 写完 slot → 再读 `device_free_bytes()`（12865–12868）
- `want = vram_reserve_mib + pipe_first + post_cache_extra_b`（12871）
  - `post_cache_extra_b = prefill_mib + mtp_bind + late` ←（12250）
- 若 `free < want - slack`（slack 32 MiB WDDM / 64 其他）→ `give = want - free + 64MiB` → `shrink_to(bytes - give)`（12881–12889）
- 日志原文：`only %lld MiB free once the slots are written (need %lld MiB: reserve %d MiB + %lld MiB post-cache); shrinking the expert cache`（12885）

### 1.4 本机代入（2026-12-26 · 0.1.96 · reserve 300）

| 量 | 值 |
|:--|:--|
| free（载完后） | 3.13 GiB |
| vram_reserve | 300 MiB（显式给出 → 640 地板不压它） |
| mtp_bind（draft head / buffers） | 178 MiB |
| late（WDDM） | 192 MiB |
| 初值 slots | **2248** |
| 写后 free | ~0–9 MiB → 不足 `need 670`（= 300 + 370） → shrink |
| 终值 | **1329 slots / 1.47 GiB**（≈1.13 MiB/槽 = 异质 avg blob） |
| 载完空余 | 545–682 MiB（<1024 警告常驻） |

**一句话**：`槽位 = (free − vram_reserve − mtp_bind − 192 − shrink余量) / blob`。能动的四件：`--vram-reserve-mib`、`mtp_bind`（→ q4_0 drafter）、`blob`、以及「哪些东西占着 free」（KV / draft / 别的）。

## 二、参数表（按面）

### 2.1 显存 / expert cache

| 参数 · env | 读在哪 | 语义 | 本机值 | 备注 |
|:--|:--|:--|:--|:--|
| `--vram-reserve-mib` | generate.cpp:12157–12350 | 载完全部后要留的 VRAM | 300 | 显式给 → WDDM floor 640 不压（low_vram_rules.hpp:71–80）· 300 正好 = `kSmallReserveMib` |
| `--expert-cache N\|auto` | generate.cpp:12268 | 手动 slot 数；auto 才走 §1 的计算 | auto | |
| `--expert-profile FILE` | 12205 起 | 10240 对的排名 → 谁先进槽 | `expert-profile-40x256.bin`（uniform 40×256） | 非 uniform 可改命中 |
| `--expert-cache-per-layer` | 12269 | 按层 blob 大小开槽（异质 pack） | off | |
| `--kv fp16\|int8\|fp8\|q4_0\|k8v4` | layer.cpp:1091–1113 · kv_pool_bytes:1104 | KV 每 cell 字节：fp16 20,480 · int8/fp8 10,560 · k8v4 8,160 · q4_0 5,760（docs §5） | int8 | ⚠ **`--kv-resident > 0` 时 KV 住 RAM，只有 N 个 cell 的 KV 占 VRAM**（≈16384×10,560 B = 0.17 GiB）→ 换 KV 格式主要省 RAM，不直接换槽位 |
| `--kv-resident N` | layer.cpp:1099–1132（`resolve_qsa_kv_plan` mtp_slim.hpp:55） | 每层留 N cell 的 K/V 在 VRAM，其余流式（pinned RAM） | 16384 | min = 4096（`qsa_kv_resident_min()`；曾 20480，`STRATA_KV_RESIDENT_MIN` 可改）· 观测：16384→8192 只 +74 槽（0.08 GiB）✓ 自洽 |
| `--kv-grow` | 同 | KV 只按已到达长度占 VRAM，其余给 cache | off | 单 GPU + profile 可开 |
| `--prefill N` · `--no-prefill-borrow` | generate.cpp:12157（`owned_prefill_mib`）· pf_borrow | prompt path 借 cache 槽（本机 1179 槽 / 1.31 GiB）还是自有缓冲 | 4096 / borrow on | 关借位 → 自有缓冲计入 reserve |

### 2.2 草稿 / speculative

| 参数 | 语义 | 本机 | 出处 |
|:--|:--|:--|:--|
| `--mtp DIR` | MTP draft 层 | `mtp-rt-blk40`（`mtp_bind` 178 MiB 进 sizing） | generate.cpp:12160 |
| `--spec N` · `--spec-min-p` | verify window 深 / 门限 | 3 / 0.5 | docs §14：12–24 GB 卡 `--spec 4` 会退步（默认 3） |
| `--lookup-max-t 12` | prompt-lookup 窗口（每组一个 CUDA graph） | 12 on | DETAILS.md：单 GPU 8-row 默认 12；文件改写 +11–14% |
| `STRATA_SPEC_COST=1` | cost-aware 选窗口 | 未设 | IQ3_XXS 上混合（R9700 5 pairs 混合） |
| `--drafting dflash2` · `--draft-conf` | DFlash2 pack（0.22 GB selq4） | 已测同档 → 不换 | docs §13 |

### 2.3 CPU / RAM 面

| 参数 | 语义 | 本机 | 出处 |
|:--|:--|:--|:--|
| `--ram-keep-gib G` | expert arena 用完后至少留 G GiB RAM | 8.00 | generate.cpp:11786–11793 |
| expert arena（RAM pin） | 常驻 RAM 的 hot experts | **11.28 GiB**（12111052800 B） | 11795 `arena_src.open` |
| `--cpu-experts` / `STRATA_CPU_EXPERTS=auto\|0\|N` | CPU-miss pool 模式（auto / off / 固定 N 线程） | auto | cpu_moe_pool.hpp:13, 21–37 |
| `--pcie-frac F` | PCIe DMA 份额（0..1） | auto（自校准到 1.00） | cpu_moe_pool.hpp:47–51 |
| `pool_frac` | live_gpu_slots / 10240 | **13.0%** = 1329/10240 ✓ 与 log 行一致 | cpu_moe_pool.hpp:56 |
| `STRATA_PREFILL_CPU_SHARE*` | prefill 时把 miss 交给 CPU（chunk ≤6144 默认开） | on（9 pool workers · ≤3072 tokens） | log 行 |

### 2.4 docs/DETAILS.md 的 opt-in（跟我们 8 GB 卡相关的）

- `STRATA_MTP_ROOM_MIN=TOKENS` —— 8 GB 卡 prompt **+17–23%**（读 prompt 时借 draft 的 512 个 decode-only expert 当环槽；`--serve` + `--mtp`，无 `--batch`）
- `--prefill-head-alias` —— 「For 8 GB cards」（output head 的 VRAM 在读 prompt 时给 prompt buffer）
- `STRATA_ROUTE_PRIOR=1.5` —— ≤13 GiB 卡 decode +15–37%，但**有质量/复读风险**（长 agent 任务退化，owner 已撤默认）
- `STRATA_ROUTE_TAIL_SKIP=7` —— 省 miss，改输出（KL 0.0126）
- `STRATA_ADAPT_FETCH=2` —— ≤16 GB 卡默认已开（=1 可试）
- `STRATA_PF_GROUP_SCRATCH` / `STRATA_PF_HC_REGION` —— 省 0.3–0.5 GiB 借位槽（emulated 8 GB 上 +7–11%）
- `STRATA_ATTN_DAILY` / `STRATA_QSA_ROWS` / `STRATA_EXP_MODE` / `STRATA_SIDE_MIXER` —— sm_89 已默认开 28 个「ADA 开关」（见 log 行 9590）

## 三、文档地图

| 要查什么 | 去哪 |
|:--|:--|
| opt-in 开关总表（逐条带测量/判定） | `docs/DETAILS.md` §「Opt-in switches」 |
| 全量 `STRATA_*` 设置（799 条 opt-in + 更多） | `docs/SETTINGS.md` · `terminal/data/settings-register.json` |
| 引擎总览 / qwen4 配方 | `docs/HOW_IT_WORKS.md` · `docs/QWEN4_35B.md`（已存 `workspace:uncensored/raw/strata/`） |
| 显存账源码 | `engine/src/program/generate.cpp:12157–12350 / 12781–12900` · `include/strata/core/{auto_cache.hpp, low_vram_rules.hpp}` |
| CPU miss pool | `include/strata/core/cpu_moe_pool.hpp` |
| KV layout | `src/core/layer.cpp:1091–1132` · `include/strata/core/mtp_slim.hpp:44–99` |

## 四、本机候选（微调前先学清 → 后选）

1. **MTP q4_0 pack**（`mtp_bind` 178 → 更小 → 槽位 +）
2. **`STRATA_MTP_ROOM_MIN`** / **`--prefill-head-alias`**（8 GB 专用）
3. `STRATA_PF_GROUP_SCRATCH` / `STRATA_PF_HC_REGION`（省借位槽）
4. `STRATA_ROUTE_PRIOR`（要质量对照）
5. `STRATA_ADAPT_FETCH=1`

> v1 范围：显存账 + 参数总表。`--spec` / `--kv` / CPU pool 的内部公式细读 → v2。
