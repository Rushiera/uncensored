// serve/web/zh-extra.js — Strata 前端补译：Monitor / Experts / About 三个视图与标签页
// （原版 i18n 只翻 Chat 一系；这些视图是硬编码英文）。
// 只在语言为中文（StrataI18n.lang === "zh"）时生效；聊天内容不在范围内。
// 2026-12-22 · Rushiera 请求 · 配合 index.html 里的一行 <script src="web/zh-extra.js"></script>
(function () {
  "use strict";
  if (typeof window === "undefined" || !window.StrataI18n) return;

  const EXACT = {
    // 标签页
    "Monitor": "监控",
    "Experts": "专家",
    "About": "关于",
    // Monitor · 静态
    "Model state": "模型状态",
    "Idle": "空闲",
    "Unloaded": "已卸载",
    "Reading": "读取中",
    "Generating": "生成中",
    "Queued": "排队中",
    "Error": "错误",
    "Waiting for a request": "等待请求",
    "Context fill": "上下文占用",
    "Cached": "已缓存",
    "Answer": "回答",
    "Free": "空闲",
    "Waiting in the queue": "排队等待中",
    "Experts in VRAM": "显存中的专家",
    "System RAM": "系统内存",
    "GPU temperature": "GPU 温度",
    "Recent requests": "最近请求",
    "Show all": "显示全部",
    "Time": "时间",
    "Status": "状态",
    "Prompt": "提示词",
    "Reused": "复用",
    "Output": "输出",
    "Prefill t/s": "预填充 t/s",
    "Decode t/s": "解码 t/s",
    "VRAM hit rate": "显存命中率",
    "Duration": "耗时",
    "No requests yet": "暂无请求",
    "Conversation cache": "对话缓存",
    "Parked conversations": "暂存对话",
    "Their memory (RAM)": "其占用内存 (RAM)",
    "MCP servers": "MCP 服务器",
    "Their tools run on this PC with your rights, when the model decides to call them (in this page's chat only; switch it off in Sampling).": "模型决定调用时，这些工具会以你的权限在本机运行（仅限本页面的聊天；可在 Sampling 中关闭）。",
    // title 提示
    "Prompt tokens the engine already had in its cache, so they were not read again.": "引擎缓存中已有的提示词 token，因此无需重读。",
    "Prompt tokens being read now.": "正在读取的提示词 token。",
    "Tokens of the answer written so far.": "目前已写出的回答 token。",
    "Room left in this model's context window.": "该模型上下文窗口中剩余的空间。",
    "New prompt tokens per second, excluding reused cache tokens (engine prompt time)": "每秒新读提示词 token 数（不含复用的缓存 token，按引擎提示词时间计）",
    "While writing the answer: the share of the experts looked up that were already in VRAM. Experts the GPU read over PCIe (--pcie-frac) are not counted in it; their share of all routed experts is shown after it (+N% PCIe)": "写答案时：所查专家中已在显存里的比例。GPU 通过 PCIe 读取的专家（--pcie-frac）不计入其中；其占全部路由专家的比例显示在后面（+N% PCIe）",
    // Experts
    "Darker means the model used that expert more.": "颜色越深表示模型使用该专家越多。",
    // About · 静态
    "Model and engine": "模型与引擎",
    "This PC": "本机",
    "Connect your tools": "连接你的工具",
    "Any OpenAI- or Anthropic-compatible client works with these addresses.": "任何兼容 OpenAI 或 Anthropic 的客户端都可以使用这些地址。",
    "Settings": "设置",
    "API key": "API 密钥",
    "only if the server was started with one": "仅当服务端以密钥启动时需要",
    "Not needed": "不需要",
    "Dark theme": "深色主题",
    "Chats, settings and the key are kept in this browser only.": "聊天、设置和密钥只保存在此浏览器中。",
    "Strata on GitHub": "GitHub 上的 Strata",
    "Model settings": "模型设置",
    "Kept in the model's run config for every client. An empty field is the default. They take effect the next time the model starts (close Strata's window and start it again).": "保存在模型的 run config 中，对所有客户端生效。留空即默认值。下次模型启动时生效（关闭 Strata 窗口后重新启动）。",
    "Save": "保存",
    // Monitor · 动态
    "Loading": "加载中",
    "The model is loading.": "模型加载中。",
    "Generating image": "正在生成图片",
    "Generating an image": "正在生成图片",
    "An image is generating. It finishes on its own.": "图片正在生成，会自动完成。",
    "Unloading": "卸载中",
    "Freeing the GPU.": "正在释放 GPU。",
    "Reading prompt": "正在读取提示词",
    "Load brings it back. A message does too.": "点「加载」可重新载入，发消息也会。",
    "Decode now": "实时解码",
    "Decode · run average": "解码 · 本次运行平均",
    "Decode last request": "上次请求解码",
    "Decode": "解码",
    "Prefill now": "实时预填充",
    "Prefill this request": "本次请求预填充",
    "Prefill · run average": "预填充 · 本次运行平均",
    "Prefill last request": "上次请求预填充",
    "Prefill": "预填充",
    "not available": "不可用",
    "not available on Windows AMD yet": "Windows AMD 暂不可用",
    "needs psutil (setup installs it)": "需要 psutil（setup 会安装）",
    "Averages start with the first request.": "首个请求之后开始统计平均值。",
    "Decode avg": "解码平均",
    "Prefill avg": "预填充平均",
    "Per request": "每请求",
    "Prompt reused": "提示词复用",
    "Since": "起始",
    "Done": "完成",
    "Max tokens": "达到上限",
    "Stopped": "已停止",
    "Closed": "已关闭",
    "Timeout": "超时",
    "Show fewer": "收起",
    "Model": "模型",
    "Speed": "速度",
    "GPU load": "GPU 负载",
    "GPU temp": "GPU 温度",
    "Power": "功耗",
    "Disk read": "磁盘读取",
    "VRAM": "显存",
    "Engine": "引擎",
    "Context": "上下文",
    "KV cache": "KV 缓存",
    "Speculation": "推测解码",
    "Images": "图片",
    "Experimental speed projection": "实验性速度投影",
    "on": "开",
    "off": "关",
    "built from source": "源码构建",
    "not readable (NVML)": "不可读 (NVML)",
    "OpenAI base URL": "OpenAI 基础 URL",
    "Anthropic base URL": "Anthropic 基础 URL",
    "Model name": "模型名称",
    "Copy": "复制",
    "default": "默认",
    "Nothing changed.": "未做任何更改。",
    "Not saved": "未保存",
    "No image": "未生成图片",
    "API key saved": "API 密钥已保存",
    "Kept in this browser only.": "仅保存在此浏览器。",
    "API key used for this page only": "API 密钥仅用于本页",
    "Browser storage is unavailable. Enter it again after reloading.": "浏览器存储不可用。重新加载后请再输入一次。",
    "Connected": "已连接",
    "Starting": "启动中",
    "Failed": "失败",
    "Waiting": "等待中",
    "no server is connected yet (see the Monitor)": "尚无已连接的服务器（见「监控」页）",
    "Parked": "暂存",
    "Restored": "已恢复",
    "Last request": "上次请求",
    "Reused since start": "自启动复用",
    "Parked / restored": "暂存 / 恢复",
    "Last switch": "上次切换",
    "just now": "刚刚",
    "8-bit": "8 位",
    "4-bit (Hadamard-rotated)": "4 位（Hadamard 旋转）",
    "16-bit": "16 位",
    "A request that continues a parked conversation gets its state back instead of reading it again; the oldest goes when the slots or the memory are full.": "继续已暂存对话的请求会直接取回其状态，而无需重新读取；槽位或内存满时，最旧的会被挤掉。",
    "The engine keeps the last conversation's state, so a follow-up reads only what is new. To keep several conversations (agents taking turns), add \"--conversation-cache-mib\", \"8192\" to the run config's args (docs/DETAILS.md).": "引擎会保留上一个对话的状态，所以追问只需读新增的部分。若要保留多个对话（多个 agent 轮流使用），请把 \"--conversation-cache-mib\"、\"8192\" 加进 run config 的 args（docs/DETAILS.md）。",
    // About · 模型设置（服务端 /config 的 help 文案）
    "Default temperature for requests that send none (0 = greedy; without it the model card's: 1.0 thinking, 0.7 not)": "请求未指定时的默认 temperature（0 = 贪心；不设则用模型卡的默认值：思考 1.0、非思考 0.7）",
    "Default top_p for requests that send none": "请求未指定时的默认 top_p",
    "Default top_k for requests that send none (1-64)": "请求未指定时的默认 top_k（1–64）",
    "Default min_p for requests that send none": "请求未指定时的默认 min_p",
    "Cap the thinking of every request at this many tokens (0 or empty: no cap)": "把每个请求的思考长度限制在这么多 token（0 或留空：不限制）",
    "Shorten a max_tokens that does not fit the context (on by default); off: answer 400 like llama.cpp": "超出上下文时自动缩短 max_tokens（默认开）；关：像 llama.cpp 一样返回 400",
    "Anthropic requests that do not ask for thinking: think as the model does (model) or not (on_request)": "未要求思考的 Anthropic 请求：按模型默认思考（model）或不思考（on_request）",
    "Where a non-default reasoning effort goes: start (the default) or end (keeps the cache when it changes)": "非默认 reasoning effort 放在提示词开头（start，默认）还是结尾（end，改变时保留缓存）",
    "Inkling-2-Mini: MiB of RAM that keep a conversation the engine would overwrite (a title, a summary) and put it back; 0 or empty: off": "Inkling-2-Mini：保留会被引擎覆盖的对话（标题、摘要）以便恢复的 RAM（MiB）；0 或留空：关",
    "Inkling-2-Mini (CUDA): GB of disk that keep conversations across a slot overwrite or an engine restart (default 8; 0: off)": "Inkling-2-Mini (CUDA)：跨槽位覆盖或引擎重启后保留对话的磁盘空间（GB，默认 8；0：关）",
    "Other model names the server lists and answers to (comma-separated)": "服务器额外列出并响应的模型名（逗号分隔）",
    "Unload the model after this many seconds without requests (0 or empty: never)": "无请求超过这么多秒后卸载模型（0 或留空：从不）",
    "Draft layer (MTP): off starts the engine without it (about 1 GB less graphics memory, slower words per second); empty or on: as installed": "草稿层 (MTP)：off 启动时不加载（少占约 1 GB 显存，出词更慢）；留空或 on：按安装状态",
    "Start without loading the model; the first request loads it (text only)": "启动时不加载模型，首个请求再加载（仅文本）",
    "End a request when the engine says nothing for this long (default 300 s, 0 = wait)": "引擎这么久没有动静就结束请求（默认 300 秒，0 = 一直等）",
    "Keep the last 100 requests' prompts and answers in memory for /api-monitor": "在内存中保留最近 100 个请求的提示词和回答供 /api-monitor 使用",
    "Open the chat page in the browser when the model is ready": "模型就绪时在浏览器中打开聊天页",
    "VRAM in MiB the engine leaves free for other programs (engine default 700)": "引擎留给其他程序的显存（MiB，引擎默认 700）"
  };

  const ago = (s) => String(s).trim()
    .replace(/^just now$/, "刚刚")
    .replace(/^([\d,.]+) min ago$/, "$1 分钟前")
    .replace(/^([\d,.]+) h ago$/, "$1 小时前");

  const RULES = [
    [/^([\d,.]+) \/ ([\d,.]+) tokens · ([\d.]+)%$/, (m) => `${m[1]} / ${m[2]} token · ${m[3]}%`],
    [/^([\d,.]+) tokens · ([\d,.]+) tok\/s$/, (m) => `${m[1]} token · ${m[2]} tok/s`],
    [/^([\d,.]+) tokens$/, (m) => `${m[1]} token`],
    [/^last: ([\d,.]+) tokens at ([\d,.]+) tok\/s$/, (m) => `上次：${m[1]} token，${m[2]} tok/s`],
    [/^last: ([\d,.]+) tokens$/, (m) => `上次：${m[1]} token`],
    [/^([\d,.]+) experts cached$/, (m) => `已缓存 ${m[1]} 个专家`],
    [/^of ([\d,.]+) W limit$/, (m) => `上限 ${m[1]} W`],
    [/^write ([\d,.]+) MB\/s$/, (m) => `写入 ${m[1]} MB/s`],
    [/^to GPU (.*)$/, (m) => `到 GPU ${m[1]}`],
    [/^(.*) · idle Gen(\d+)$/, (m) => `${m[1]} · 空闲 Gen${m[2]}`],
    [/^min (.*) · max (.*)$/, (m) => `最小 ${m[1]} · 最大 ${m[2]}`],
    [/^avg (.*) W$/, (m) => `平均 ${m[1]} W`],
    [/^avg (.*)$/, (m) => `平均 ${m[1]}`],
    [/^([\d,]+) cores · ([\d,]+) threads$/, (m) => `${m[1]} 核 · ${m[2]} 线程`],
    [/^([\d,]+) threads$/, (m) => `${m[1]} 线程`],
    [/^(.*), ([\d,]+) threads$/, (m) => `${m[1]}，${m[2]} 线程`],
    [/^Since (.*?): ([\d,.]+) requests · ([\d,.]+) prompt tokens read(.*) \(([\d,.]+) reused\) · ([\d,.]+) written(.*)$/,
      (m) => `自 ${m[1]} 起：${m[2]} 个请求 · 读取 ${m[3]} 个提示词 token${m[4] ? "，速度 " + m[4].trim().replace(/^at\s+/, "") : ""}（复用 ${m[5]}）· 写出 ${m[6]}${m[7] ? "，速度 " + m[7].trim().replace(/^at\s+/, "") : ""}`],
    [/^Show all \((\d+)\)$/, (m) => `显示全部（${m[1]}）`],
    [/^([\d,.]+) in · ([\d,.]+) out$/, (m) => `${m[1]} 入 · ${m[2]} 出`],
    [/^(.+) · ([\d,.]+) requests$/, (m) => `${m[1]} · ${m[2]} 个请求`],
    [/^(.+) context · engine v(.*)$/, (m) => `${m[1]} 上下文 · 引擎 v${m[2]}`],
    [/^(.+) context$/, (m) => `${m[1]} 上下文`],
    [/^engine v(.*)$/, (m) => `引擎 v${m[1]}`],
    [/^([\d,.]+) of ([\d,.]+) prompt tokens reused$/, (m) => `${m[1]} / ${m[2]} 提示词 token 已复用`],
    [/^([\d,.]+) tokens \(([\d.]+)% of all prompt tokens\)$/, (m) => `${m[1]} token（占全部提示词 token 的 ${m[2]}%）`],
    [/^Parked ([\d,.]+) tokens, (.*)$/, (m) => `暂存 ${m[1]} token，${ago(m[2])}`],
    [/^Restored ([\d,.]+) tokens, (.*)$/, (m) => `恢复 ${m[1]} token，${ago(m[2])}`],
    [/^([\d,.]+) evicted$/, (m) => `驱逐 ${m[1]}`],
    [/^([\d,.]+) of ([\d,.]+) requests reused part of their prompt$/, (m) => `${m[1]} / ${m[2]} 个请求复用了部分提示词`],
    [/^([\d,.]+) tools · ([\d,]+) of ([\d,]+) servers connected$/, (m) => `${m[1]} 个工具 · ${m[2]}/${m[3]} 个服务器已连接`],
    [/^([\d,.]+) tools from (.*); the model calls them when it decides to$/, (m) => `${m[1]} 个工具（来自 ${m[2]}）；模型会自行决定何时调用`],
    [/^([\d,.]+) tools$/, (m) => `${m[1]} 个工具`],
    [/^([\d,.]+) min ago$/, (m) => `${m[1]} 分钟前`],
    [/^([\d,.]+) h ago$/, (m) => `${m[1]} 小时前`],
    [/^(.*), streamed: ([\d,.]+) positions per layer in VRAM, the rest in RAM$/, (m) => `${EXACT[m[1]] || m[1]}，流式：每层 ${m[2]} 个位置在显存，其余在内存`],
    [/^(.*), all in VRAM$/, (m) => `${EXACT[m[1]] || m[1]}，全部在显存`],
    [/^MTP drafts up to ([\d,.]+) tokens(.*)$/, (m) => `MTP 最多草拟 ${m[1]} 个 token${m[2] ? "，prompt lookup 已开启" : ""}`],
    [/^MTP draft layer on(.*)$/, (m) => `MTP 草稿层已开启${m[1] ? "，prompt lookup 已开启" : ""}`],
    [/^Saved \((.*)\); the earlier file is (.*)\.bak\. Start the model again to use it\.$/, (m) => `已保存（${m[1]}）；原文件为 ${m[2]}.bak。重启模型后生效。`],
    [/^Layer (\d+), expert (\d+): rank ([\d,]+) of ([\d,]+)$/, (m) => `第 ${m[1]} 层，专家 ${m[2]}：第 ${m[3]} 名（共 ${m[4]}）`],
    [/^Saved by the engine at (.*)\. It saves every (\d+) minutes and when it stops\.$/, (m) => `引擎保存于 ${m[1]}。每 ${m[2]} 分钟及停止时保存。`],
    [/^It saves every (\d+) minutes and when it stops\.$/, (m) => `每 ${m[1]} 分钟及停止时保存。`],
    [/^Saved by the engine at (.*)\.$/, (m) => `引擎保存于 ${m[1]}。`],
    [/^(Projection|Additive) control vector on layers (.*?)( \(layer (.*)'s direction\))?\. Per chat in Sampling\. Its package describes the vector as a refusal-direction projection; measure the speed yourself$/,
      (m) => `${m[1] === "Projection" ? "投影" : "叠加"}控制向量，作用层 ${m[2]}${m[4] ? `（第 ${m[4]} 层的方向）` : ""}。每个对话在 Sampling 中单独设置。其包将其描述为拒答方向投影；速度请自行测量。`]
  ];

  const norm = (s) => String(s).replace(/\s+/g, " ").trim();

  function translateOne(raw) {
    let t = norm(raw);
    if (!t) return null;
    const start = t;
    for (let i = 0; i < 3; i++) {
      if (Object.prototype.hasOwnProperty.call(EXACT, t)) { t = EXACT[t]; continue; }
      let hit = false;
      for (const [re, fn] of RULES) {
        const m = re.exec(t);
        if (m) { const nt = fn(m); if (nt !== t) { t = nt; hit = true; } break; }
      }
      if (!hit) break;
    }
    return t === start ? null : t;
  }

  const SKIP = {SCRIPT: 1, STYLE: 1, TEXTAREA: 1, CODE: 1, PRE: 1, CANVAS: 1, SVG: 1, INPUT: 1};
  const ATTRS = ["title", "aria-label", "placeholder"];
  const SCOPES = ["#view-monitor", "#view-experts", "#view-about", ".st-tabs"];

  const origText = new WeakMap();
  const origAttr = new WeakMap();

  function doText(node) {
    if (!origText.has(node)) origText.set(node, node.nodeValue);
    const src = origText.get(node);
    const out = translateOne(src);
    if (out != null) { if (node.nodeValue !== out) node.nodeValue = out; }
    else if (node.nodeValue !== src) node.nodeValue = src;
  }

  function doEl(el) {
    let saved = origAttr.get(el);
    if (!saved) { saved = {}; origAttr.set(el, saved); }
    for (const a of ATTRS) {
      const v = el.getAttribute(a);
      if (v == null) continue;
      if (!(a in saved)) saved[a] = v;
      const src = saved[a];
      const out = translateOne(src);
      const want = out != null ? out : src;
      if (v !== want) el.setAttribute(a, want);
    }
  }

  function walk(root) {
    if (!root || root.nodeType !== 1) return;
    if (!SKIP[root.tagName]) doEl(root);
    const els = root.querySelectorAll("*");
    for (const el of els) if (!SKIP[el.tagName]) doEl(el);
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode(n) {
        const p = n.parentElement;
        if (!p || SKIP[p.tagName]) return NodeFilter.FILTER_REJECT;
        return n.nodeValue && n.nodeValue.trim() ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT;
      }
    });
    const nodes = [];
    while (w.nextNode()) nodes.push(w.currentNode);
    for (const n of nodes) doText(n);
  }

  function applyAll() {
    if (window.StrataI18n.lang !== "zh") return;
    for (const sel of SCOPES) for (const el of document.querySelectorAll(sel)) walk(el);
  }

  let pending = false;
  function schedule() {
    if (pending) return;
    pending = true;
    setTimeout(() => { pending = false; applyAll(); }, 30);
  }

  const origSetLanguage = window.StrataI18n.setLanguage;
  window.StrataI18n.setLanguage = async function (code) {
    const r = await origSetLanguage.call(window.StrataI18n, code);
    applyAll();
    return r;
  };

  const mo = new MutationObserver(() => { if (window.StrataI18n.lang === "zh") schedule(); });
  mo.observe(document.documentElement, {subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ATTRS});

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", applyAll);
  else applyAll();
  setTimeout(applyAll, 1500);      // 等第一轮 render 之后
})();
