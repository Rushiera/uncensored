/* param-layer-panel.js — Strata About 页「情绪方向 · 参数层」面板（界面先行 · 应用链未接线）
 *
 * 数据：web/param-layer-ui.js（window.__PARAM_LAYER_UI__ · 由 ui/strata_paramlayer_patch.py 从 registry.json + STATE.json 生成）
 * 口径：每项一个「参数值」：0 = 不改（默认）· 正值放大 · 负值压制 · 范围 −1.00 ~ 1.00（可超）。
 *       面板值 = s·α / 1.75（= 旧 LoRA scale 口径）→ 当前 applied = ±1.00。
 * 行为：只读展示 + 本机草稿（localStorage 'strata.paramLayer.draft.v2'）——不改权重、不发请求。
 * 位置：#view-about .about 末尾（cfg-card 之后）。
 */
(function () {
  "use strict";
  var DRAFT_KEY = "strata.paramLayer.draft.v2";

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
  function fmt(v) { return (Math.round(Number(v) * 100) / 100).toFixed(2); }

  var data = null;
  var draft = loadDraft();
  var card = null;

  function valOf(entry) {
    if (Object.prototype.hasOwnProperty.call(draft, entry.id) &&
        draft[entry.id] !== null && draft[entry.id] !== undefined) {
      var v = Number(draft[entry.id]);
      return isFinite(v) ? v : 0;
    }
    return Number(entry.applied);
  }

  function rowsHtml() {
    return data.entries.map(function (e) {
      return '<tr data-id="' + esc(e.id) + '">' +
        '<td><span class="pl-name">' + esc(e.name) + '</span></td>' +
        '<td class="num"><input class="st-input" type="number" step="0.05" ' +
        'value="' + fmt(valOf(e)) + '" data-role="val" ' +
        'aria-label="' + esc(e.name) + ' 参数值" ' +
        'style="width:110px;text-align:right"></td>' +
        '</tr>';
    }).join("");
  }

  function msg(t) {
    var el = document.getElementById("pl-msg");
    if (el) el.textContent = t;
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
      '改动只存本浏览器草稿，<b>应用链未接线</b>。</p>' +
      '<div class="table-wrap"><table class="st-table"><thead><tr>' +
      '<th>方向</th><th class="num">参数值</th></tr></thead>' +
      '<tbody>' + rowsHtml() + '</tbody></table></div>' +
      '<p class="muted small pl-note">参考：' + esc(data.readout) + '</p>' +
      '<div class="cfg-actions pl-actions">' +
      '<button class="st-btn st-btn--primary" id="pl-apply" type="button" disabled title="应用链未接线">应用（未接线）</button>' +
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
        data.entries.forEach(function (e) { draft[e.id] = 0; });
        saveDraft(draft);
        var tb = card.querySelector("tbody");
        if (tb) tb.innerHTML = rowsHtml();
        msg("全部设为 0（草稿，未应用）");
      }
      if (id === "pl-reset") {
        draft = {};
        try { localStorage.removeItem(DRAFT_KEY); } catch (e) {}
        var tb2 = card.querySelector("tbody");
        if (tb2) tb2.innerHTML = rowsHtml();
        msg("草稿已清，回到当前生效值");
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
      msg("草稿已存（未应用）");
    });

    card.addEventListener("change", function (ev) {
      var inp = ev.target;
      if (!inp || inp.getAttribute("data-role") !== "val") return;
      var v = Number(inp.value);
      if (!isFinite(v)) v = 0;
      inp.value = fmt(v);
    });
  }

  function boot() {
    var d = window.__PARAM_LAYER_UI__;
    if (d && d.entries) { data = d; build(); return; }
    var about = document.querySelector("#view-about .about");
    if (!about || document.getElementById("pl-card")) return;
    var c = document.createElement("div");
    c.className = "st-card";
    c.id = "pl-card";
    c.innerHTML = '<span class="card-title">情绪方向 · 参数层</span>' +
      '<p class="muted small">状态数据读不到——确认 serve/web/param-layer-ui.js 已装（window.__PARAM_LAYER_UI__）。</p>';
    about.appendChild(c);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
