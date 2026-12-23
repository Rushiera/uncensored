# Strata web 前端中文补译（2026-12-22）

> 目的：Strata 网页（http://127.0.0.1:18080/）原版 i18n 只翻了 Chat 一系；Monitor / Experts / About 三个视图是硬编码英文。本补丁把这三块和标签页补成中文。
> 目标目录：`C:\Users\<user>\AppData\Local\Strata\terminal\0.1.87\serve\web\`（`terminal\current` junction 指向它）

## 改了什么

| 文件 | 改动 |
|:--|:--|
| `serve/web/zh-extra.js` | 新增（DOM 级补译：EXACT 词典 + 正则规则 + MutationObserver；只在 `StrataI18n.lang === "zh"` 时生效；作用域限 `#view-monitor` / `#view-experts` / `#view-about` / `.st-tabs`，不碰聊天内容） |
| `serve/web/index.html` | 在 `<script src="web/app.js"></script>` 后加一行 `<script src="web/zh-extra.js"></script>` |
| `serve/web/locales/zh.json` | `settings.languageNote` 改成「界面已全部中文化（聊天、监控、图片、专家、关于）。」 |

备份（原件）：`index.html.orig` · `zh.json.orig`（本目录）。

## 回滚

1. `index.html.orig` → `serve/web/index.html`
2. `zh.json.orig` → `serve/web/locales/zh.json`
3. 删 `serve/web/zh-extra.js`
4. 浏览器 Ctrl+F5

## 注意

- Strata 更新换 terminal 版本（0.1.87 → 新版）时，改动会随版本目录丢失；重放 = 拷 `zh-extra.js` + index.html 加一行 + zh.json 改 languageNote。
- 语言要在 关于 → 设置 → 语言 选「中文」（或 `/?lang=zh` 临时）；否则补译不生效（脚本按 lang==zh 门控）。
- 验证（2026-12-22 browser-eval）：?lang=zh 下 Monitor/About/Experts/标签页 全中文；残留仅技术标识（模型名 / v0.1.89 / GPU / PCIe / tok/s 等）。
