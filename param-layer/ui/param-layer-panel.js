/* param-layer-panel.js — Strata About 页「情绪方向 · 参数层」面板（v3 · 应用链接线）
 *
 * 数据：web/param-layer-ui.js（window.__PARAM_LAYER_UI__ · 由 ui/strata_paramlayer_patch.py 从 registry.json + STATE.json 生成）
 *       + GET param-layer/status（applied 现值 / 当前 job 状态，5 s 轮询）
 * 口径：每项一个「参数值」：0 = 不改（默认）· 正值放大 · 负值压制 · 范围 −1.00 ~ 1.00（可超）。
 *       面板值 = s·α / 1.75（= 旧 LoRA scale 口径）→ 当前 applied = ±1.00。
 * 行为：改值 → 本机草稿（localStorage 'strata.paramLayer.draft.v2'）；
 *       点「应用」→ POST param-layer/apply {values:{id:值}} → 服务端 detached worker：
 *       registry.pending → 快照 → restore → requant_merge → verify → iq_pack → unload/load 18080 → 3 探针
 *       （约 30 分钟；失败自动用快照回滚）。本面板只轮询状态，不阻塞。
 * 位置：#view-about .about 末尾（cfg-card 之后）。
 */
(function () {
  "use strict";
  var DRAFT_KEY = "strata.paramLayer.draft.v2";
  var API_STATUS = "param-layer/status";
  var API_APPLY = "param-layer/apply";
  var POLL_MS = 5000;

  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function loadDraft() {
    try { localStorage.removeItem("strata.paramLayer.draft.v1"); } catch (e) {}
    try { return JSON.parse(localStorage.getItem(DRAFT_KEY) || "{}") || {}; }
    catch (e) { return {}; }
  }
  function saveDraft(d) {
    try { localStorage.setItem(DRAFT_KEY, JSON.stringify(d)); } catch (e) {}
  }
  function clearDraft() {
    draft = {};
    try { localStorage.removeItem(DRAFT_KEY); } catch (e) {}
  }
  function fmt(v) { return (Math.round(Number(v) * 100) / 100).toFixed(2); }

  var data = null;
  var draft = loadDraft();
  var card = null;
  var job = null;
  var pollTimer = null;
  var busy = false;

  function has(o, k) { return Object.prototype.hasOwnProperty.call(o, k); }

  function valOf(entry) {
    if (has(draft, entry.id) && draft[entry.id] !== null && draft[entry.id] !== undefined) {
      var v = Number(draft[entry.id]);
      return isFinite(v) ? v : 0;
    }
    return Number(entry.applied) || 0;
  }

  function rowsHtml() {
    return data.entries.map(function (e) {
      return '<tr data-id="' + esc(e.id) + '">' +
        '<td><span class="pl-name">' + esc(e.name) + '</span></td>' +
        '<td class="num"><input class="st-input" type="number" step="0.05" ' +
        'value="' + fmt(valOf(e)) + '" data-role="val" ' +
        (busy ? 'disabled ' : '') +
        'aria-label="' + esc(e.name) + ' 参数值" ' +
        'style="width:110px;text-align:right"></td>' +
        '</tr>';
    }).join("");
  }

  function msg(t) {
    var el = document.getElementById("pl-msg");
    if (el) el.textContent = t;
  }

  function jobActive(j) {
    return !!j && (j.state === "queued" || j.state === "running" || j.state === "rolling_back");
  }

  function jobText(j) {
    if (!j) return "";
    if (j.state === "queued") return "已排队…";
    if (j.state === "rolling_back") return "失败 → 回滚中（" + (j.stage || "") + "）";
    if (j.state === "running") {
      var s = j.stage || "";
      if (s === "merge" && j.progress) s = "合并 " + j.progress.done + "/" + j.progress.total;
      if (s === "verify") s = "复验 realized";
      if (s === "pack") s = "重打包 iq_pack";
      if (s === "reload") s = "重载引擎";
      if (s === "probe") s = "探针";
      if (s === "snapshot") s = "快照当前权重";
      if (s === "restore") s = "restore → W0";
      if (s === "promote") s = "落盘 registry/STATE";
      return "应用运行中：" + s + (j.elapsed_s ? "（" + Math.round(j.elapsed_s) + " s）" : "");
    }
    if (j.state === "done") {
      var tail = j.result && j.result.probes ? " · 探针 " + j.result.probes.length + "/" + j.result.probes.length + " 200" : "";
      return "应用完成（" + (j.values ? Object.keys(j.values).length : "") + " 项）" + tail;
    }
    if (j.state === "failed") {
      var rb = j.rollback || {};
      var rbt = rb.needed ? (rb.ok ? "已回滚到上一状态" : "回滚失败：" + (rb.error || "")) : "未改权重";
      return "应用失败：" + (j.error || "") + "（" + rbt + "）";
    }
    return String(j.state || "");
  }

  function syncFromStatus(st) {
    if (!st) return;
    if (st.applied && st.applied.length && data && data.entries) {
      var by = {};
      st.applied.forEach(function (e) { by[e.id] = e; });
      data.entries.forEach(function (e) {
        if (by[e.id]) {
          e.applied = Number(by[e.id].value) || 0;
          if (by[e.id].name) e.name = by[e.id].name;
        }
      });
      if (st.applied_at) data.applied_at = st.applied_at;
    }
  }

  function rerender() {
    if (!card) return;
    var tb = card.querySelector("tbody");
    if (tb) tb.innerHTML = rowsHtml();
    var ap = document.getElementById("pl-apply");
    if (ap) ap.disabled = busy;
  }

  function build() {
    var about = document.querySelector("#view-about .about");
    if (!about || card) return !!card;

    card = document.createElement("div");
    card.className = "st-card";
    card.id = "pl-card";
    card.innerHTML =
      '<div class="req-head"><span class="card-title">情绪方向 · 参数层</span>' +
      '<span class="muted small">' + esc(data.applied_count) + ' 条生效 · ' + esc(data.applied_at) + '</span></div>' +
      '<p class="muted small">每项一个参数值：<b>0 = 不改（默认）</b> · 正值放大 · 负值压制 · 范围 −1.00 ~ 1.00（可超）。' +
      '改值先存本机草稿；点「应用」写进权重（链路约 30 分钟，途中可关页，回来可看进度）。</p>' +
      '<div class="table-wrap"><table class="st-table"><thead><tr>' +
      '<th>方向</th><th class="num">参数值</th></tr></thead>' +
      '<tbody>' + rowsHtml() + '</tbody></table></div>' +
      '<p class="muted small pl-note">参考：' + esc(data.readout) + '</p>' +
      '<div class="cfg-actions pl-actions">' +
      '<button class="st-btn st-btn--primary" id="pl-apply" type="button">应用</button>' +
      '<button class="st-btn st-btn--secondary" id="pl-zero" type="button">全部设为 0</button>' +
      '<button class="st-btn st-btn--secondary" id="pl-reset" type="button">还原草稿</button>' +
      '<span class="muted small" id="pl-msg"></span></div>';

    var st = document.createElement("style");
    st.textContent = "#pl-card .pl-name{font-weight:600;color:var(--st-ink)}" +
      "#pl-card .pl-note{margin:10px 0 0}" +
      "#pl-card .pl-actions{margin-top:var(--st-s-4)}";
    card.appendChild(st);

    about.appendChild(card);

    card.addEventListener("click", function (ev) {
      var id = ev.target && ev.target.id;
      if (id === "pl-zero") {
        if (busy) return;
        data.entries.forEach(function (e) { draft[e.id] = 0; });
        saveDraft(draft);
        rerender();
        msg("全部设为 0（草稿，未应用）");
      }
      if (id === "pl-reset") {
        if (busy) return;
        clearDraft();
        rerender();
        msg("草稿已清，回到当前生效值");
      }
      if (id === "pl-apply") {
        if (!busy) submitApply();
      }
    });

    card.addEventListener("input", function (ev) {
      var inp = ev.target;
      if (!inp || inp.getAttribute("data-role") !== "val") return;
      var tr = inp.closest("tr");
      var id = tr && tr.getAttribute("data-id");
      if (!id) return;
      var s = inp.value.trim();
      var v = s === "" ? 0 : Number(s);
      if (!isFinite(v)) return;
      draft[id] = v;
      saveDraft(draft);
      if (!busy) msg("草稿已存（未应用）");
    });

    card.addEventListener("change", function (ev) {
      var inp = ev.target;
      if (!inp || inp.getAttribute("data-role") !== "val") return;
      var v = Number(inp.value);
      if (!isFinite(v)) v = 0;
      inp.value = fmt(v);
    });
  }

  function setBusy(b) {
    busy = !!b;
    rerender();
  }

  function submitApply() {
    var vals = {};
    data.entries.forEach(function (e) { vals[e.id] = Number(valOf(e)) || 0; });
    msg("提交中…");
    fetch(API_APPLY, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ values: vals })
    }).then(function (r) {
      return r.json().then(function (j) { return { status: r.status, body: j }; });
    }).then(function (res) {
      if (res.status === 202) {
        setBusy(true);
        msg("已提交，启动 worker…");
        schedulePoll(1200);
      } else {
        var m = res.body && res.body.error && res.body.error.message;
        msg("提交失败：" + (m || ("HTTP " + res.status)));
      }
    }).catch(function (e) {
      msg("提交失败：" + e);
    });
  }

  function schedulePoll(ms) {
    if (pollTimer) clearTimeout(pollTimer);
    pollTimer = setTimeout(pollOnce, ms || POLL_MS);
  }

  function pollOnce() {
    pollTimer = null;
    fetch(API_STATUS, { cache: "no-store" }).then(function (r) { return r.json(); }).then(function (st) {
      syncFromStatus(st);
      if (st.job) job = st.job;
      if (jobActive(job)) {
        if (!busy) setBusy(true);
        msg(jobText(job));
        schedulePoll(POLL_MS);
        return;
      }
      var wasBusy = busy;
      if (busy) setBusy(false);
      if (wasBusy) {
        // job 刚结束：完成 → 草稿清空并回显新 applied；失败 → 保留草稿再看输入
        if (job && job.state === "done") {
          clearDraft();
          rerender();
        } else {
          rerender();
        }
        msg(jobText(job));
      }
    }).catch(function () {
      if (busy) { msg("等待服务…（轮询中）"); schedulePoll(POLL_MS); }
    });
  }

  function boot() {
    var d = window.__PARAM_LAYER_UI__;
    if (d && d.entries) { data = d; build(); }
    else {
      var about = document.querySelector("#view-about .about");
      if (about && !document.getElementById("pl-card")) {
        var c = document.createElement("div");
        c.className = "st-card";
        c.id = "pl-card";
        c.innerHTML = '<span class="card-title">情绪方向 · 参数层</span>' +
          '<p class="muted small">状态数据读不到——确认 serve/web/param-layer-ui.js 已装（window.__PARAM_LAYER_UI__）。</p>';
        about.appendChild(c);
      }
      return;
    }
    // 取最新状态（applied 现值 + 是否已有 job 在跑）
    fetch(API_STATUS, { cache: "no-store" }).then(function (r) { return r.json(); }).then(function (st) {
      syncFromStatus(st);
      if (st.job) job = st.job;
      if (jobActive(job)) { setBusy(true); msg(jobText(job)); schedulePoll(POLL_MS); }
      else if (job && (job.state === "done" || job.state === "failed")) {
        if (job.state === "done") { clearDraft(); }
        rerender();
        msg(jobText(job));
      } else {
        rerender();
      }
    }).catch(function () { /* 忽略：页面初始数据仍可显示 */ });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
