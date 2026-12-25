# param-layer UI — Strata About 页「情绪方向 · 参数层」面板（2026-12-25）

> 状态：**界面已装**（只读展示 + 浏览器草稿）；**应用链未接线**。
> 入口：http://127.0.0.1:18080/#about → About 页底部「情绪方向 · 参数层」卡片。
> 目标：Strata terminal 0.1.87 `C:\Users\e-hen\AppData\Local\Strata\terminal\0.1.87\serve\web\`（`terminal\current` junction）——**补丁**，Strata 换版本会丢，重放跑安装脚本。

## 面板口径（2026-12-25 简化后）

- 每项**一个参数值**：**0 = 不改（默认）** · 正值放大 · 负值压制 · 范围 −1.00 ~ 1.00（可超）
- 面板值 = `s·α / 1.75`（= 旧 LoRA `scale` 口径）→ 当前 applied 4 条 = 拒答方向 −1.00 · 顺从 1.00 · 喜欢 1.00 · 感动 1.00
- **不显示** s / α / 层 / 1.75 等内部量（它们留在 `registry.json`）
- 改动只写 localStorage 草稿（key `strata.paramLayer.draft.v2`）→ **不碰权重、不发请求**
- 按钮：「应用（未接线）」disabled · 「全部设为 0」· 「还原草稿」（清草稿回 applied 值）

## 文件

| 件 | 角色 |
|:--|:--|
| `param-layer-panel.js` | 面板（DOM 注入 `#view-about .about` 末尾；草稿 localStorage） |
| `strata_paramlayer_patch.py` | 安装脚本：`registry.json` + `STATE.json` → `serve/web/param-layer-ui.js`（`window.__PARAM_LAYER_UI__`：entries `{id,name,applied,status}`）· 拷 panel js · `index.html` 加两条 script 行（`ctx-menu.js` 之后） |

> 变更（v1 → v2）：旧版展示 s / α / 层 / 1.75 + 开关；2026-12-25 按用户要求改为单参数值（0 = 不改）。UI 数据不再含 `sign`/`alpha`/`layer`。

## 装 / 验

```powershell
py-run workspace:uncensored/param-layer/ui/strata_paramlayer_patch.py    # 幂等
http-get http://127.0.0.1:18080/web/param-layer-ui.js        # 200
http-get http://127.0.0.1:18080/web/param-layer-panel.js     # 200
# 浏览器 http://127.0.0.1:18080/#about → #pl-card · 4 行 方向/参数值 · 0 语义
```

实测（2026-12-25 · browser-eval）：`#pl-card` = 标题「情绪方向 · 参数层」· 表头 方向/参数值 · 4 行（−1.00 / 1.00 / 1.00 / 1.00）· 卡内无 1.75 / 无层号 · 顺从设 2.25 → 草稿 `{"emotion-shuncong":2.25}` · 「全部设为 0」→ 4×0.00 · 「还原草稿」→ 回 ±1.00 + draft null · `#pl-apply` disabled。

## 回滚

1. `Workspace:tools/CatTemp/strata-paramlayer-backup/index.html.orig` → `serve/web/index.html`
2. 删 `serve/web/param-layer-ui.js` 与 `serve/web/param-layer-panel.js`
3. 浏览器 Ctrl+F5

## 未做（下一轮 → todo #17）

- **apply 链**：面板「应用」→ `server.py` 加 `POST /param-layer/apply` → 写 registry / STATE → `requant_writers.py restore` → `requant_merge.py apply` → verify → iq_pack → `strata launch --stop --preset` → 重启 18080（每次 ~40 min，**非即时**）
  - 面板值 → 条目：`v>0` → s=+1 α=v·1.75；`v<0` → s=−1 α=|v|·1.75；`v=0` → 不施加该条（= 不改）
- 接上后：解除按钮 disabled + 进度 / 失败回滚显示
- Strata 换版本（0.1.87 → 新）→ 重放安装脚本
