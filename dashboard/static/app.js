"use strict";

/* ------------------------------------------------------------------ helpers */
const $ = (s, el = document) => el.querySelector(s);
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const num = (v, d = 2) => (v == null || isNaN(v) ? "—" : Number(v).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d }));
const usd = (v, d = 2) => (v == null || isNaN(v) ? "—" : (v < 0 ? "-$" : "$") + num(Math.abs(v), d));
const susd = (v, d = 2) => (v == null || isNaN(v) ? "—" : (v > 0 ? "+" : v < 0 ? "-" : "") + "$" + num(Math.abs(v), d));
const pct = (v, d = 1) => (v == null || isNaN(v) ? "—" : num(v, d) + "%");
const cls = (v) => (v > 0 ? "up" : v < 0 ? "down" : "");
const ic = (name, size = "sm") => `<svg class="ic ${size}" aria-hidden="true"><use href="#i-${name}"/></svg>`;

/* Chart colours come from the CSS tokens so the palette lives in one place. */
const css = getComputedStyle(document.documentElement);
const tok = (n) => css.getPropertyValue(`--${n}`).trim();
const C = { up: tok("up"), down: tok("down"), pop: tok("pop"), subtle: tok("subtle"), line: tok("line"), lineStrong: tok("line-strong"), mono: tok("ff-mono") };

async function api(path, opts = {}) {
  const o = { headers: { "Content-Type": "application/json" }, ...opts };
  if (o.body && typeof o.body !== "string") o.body = JSON.stringify(o.body);
  const r = await fetch(path, o);
  let data = {};
  try { data = await r.json(); } catch (_) { /* non-JSON */ }
  if (!r.ok || data.ok === false) throw new Error(data.error || `Request failed (${r.status})`);
  return data;
}

let toastTimer;
function toast(msg, kind = "") {
  const t = $("#toast");
  t.innerHTML = (kind === "err" ? ic("alert", "") : kind === "ok" ? ic("check", "") : ic("info", "")) + `<span>${esc(msg)}</span>`;
  t.className = "toast " + kind;
  t.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (t.hidden = true), kind === "err" ? 8000 : 5000);
}

/* Native <dialog>: focus trap, Esc to cancel and focus return come from the browser. */
function modal({ title, html, okText = "Confirm", danger = false, requireText = null }) {
  return new Promise((resolve) => {
    const m = $("#modal"), ok = $("#modalOk");
    $("#modalTitle").textContent = title;
    $("#modalBody").innerHTML = html;
    ok.textContent = okText;
    ok.className = "btn " + (danger ? "danger" : "primary");
    const input = $("#modalBody .confirm-input");
    const check = () => { ok.disabled = requireText != null && (input?.value.trim() !== String(requireText)); };
    input?.addEventListener("input", check);
    check();
    m.returnValue = "";
    m.addEventListener("close", () => {
      const val = m.returnValue === "ok" ? (input ? input.value.trim() : true) : null;
      resolve(val);
    }, { once: true });
    m.showModal();
    (input || $("#modalCancel")).focus();
  });
}

/* Busy state on a button while an async action runs; the button keeps its width. */
async function busy(btn, fn) {
  if (!btn) return fn();
  const w = btn.offsetWidth;
  btn.style.minWidth = w + "px";
  btn.setAttribute("aria-busy", "true");
  btn.disabled = true;
  try { return await fn(); } finally { btn.removeAttribute("aria-busy"); btn.disabled = false; btn.style.minWidth = ""; }
}

/* ------------------------------------------------------------------ states */
const skKpis = (n) => Array.from({ length: n }, () => `<div class="kpi"><div class="skeleton sk-line" style="width:50%"></div><div class="skeleton sk-line" style="width:75%;height:20px"></div></div>`).join("");
const skBlock = () => `<div class="skeleton sk-block" aria-label="Loading"></div>`;
const skRows = (cols, rows = 3) => `<tbody>${Array.from({ length: rows }, () => `<tr>${Array.from({ length: cols }, () => `<td><div class="skeleton sk-line"></div></td>`).join("")}</tr>`).join("")}</tbody>`;
function errorState(msg, retry) {
  return `<div class="state-msg err" role="alert"><strong>Could not load this.</strong><span>${esc(msg)}</span>
    <button class="btn sm" type="button" data-retry="${retry}">${ic("retry")}<span>Try again</span></button></div>`;
}

/* ------------------------------------------------------------------ charts */
const charts = {};
function chart(id, height) {
  if (charts[id]) { charts[id].remove(); delete charts[id]; }
  const el = document.getElementById(id);
  el.innerHTML = "";
  if (!window.LightweightCharts) {
    el.innerHTML = '<div class="state-msg">Charts need an internet connection to load TradingView Lightweight Charts. Reconnect and reload the page.</div>';
    return null;
  }
  const c = LightweightCharts.createChart(el, {
    autoSize: true,
    height: height || el.clientHeight || 280,
    layout: { background: { type: "solid", color: "transparent" }, textColor: C.subtle, fontFamily: C.mono, fontSize: 11 },
    grid: { vertLines: { visible: false }, horzLines: { color: C.line } },
    rightPriceScale: { borderColor: C.lineStrong },
    timeScale: { borderColor: C.lineStrong },
    crosshair: { mode: 0 },
    handleScroll: { mouseWheel: false, pressedMouseMove: true },
    handleScale: { mouseWheel: false, axisPressedMouseMove: false, pinch: true },
  });
  charts[id] = c;
  return c;
}
const money = { type: "custom", formatter: (p) => usd(p, 0), minMove: 1 };

function areaChart(id, data, color = C.pop, opts = {}) {
  const c = chart(id);
  if (!c) return null;
  if (!data.length) { emptyChart(id, opts.empty || "No data yet"); return null; }
  const s = c.addAreaSeries({
    lineColor: color, lineWidth: 2, topColor: color + "40", bottomColor: color + "03",
    priceFormat: money, lastValueVisible: true, priceLineVisible: false,
    ...(opts.invert ? { topColor: color + "03", bottomColor: color + "40" } : {}),
  });
  s.setData(data);
  if (opts.baseline != null) s.createPriceLine({ price: opts.baseline, color: C.subtle, lineStyle: 2, lineWidth: 1, axisLabelVisible: false, title: "start" });
  c.timeScale().fitContent();
  return c;
}

function histChart(id, data) {
  const c = chart(id);
  if (!c) return null;
  if (!data.length) { emptyChart(id, "No data yet"); return null; }
  const s = c.addHistogramSeries({ priceFormat: money, priceLineVisible: false, lastValueVisible: false });
  s.setData(data.map((d) => ({ ...d, color: d.value >= 0 ? C.up + "cc" : C.down + "cc" })));
  c.timeScale().fitContent();
  return c;
}

function emptyChart(id, msg) {
  if (charts[id]) { charts[id].remove(); delete charts[id]; }
  document.getElementById(id).innerHTML = `<div class="state-msg">${esc(msg)}</div>`;
}

function syncCharts(a, b) {
  if (!a || !b) return;
  let lock = false;
  const link = (src, dst) => src.timeScale().subscribeVisibleLogicalRangeChange((r) => {
    if (lock || !r) return;
    lock = true; dst.timeScale().setVisibleLogicalRange(r); lock = false;
  });
  link(a, b); link(b, a);
}

/* ------------------------------------------------------------------ state */
const S = { state: null, accounts: [], backtest: null, btCapital: null, results: null, stratKey: "portfolio", view: "overview", set: null, btSet: null };

/* ------------------------------------------------------------------ bot sets */
const setBots = () => (S.state?.bots || []).filter((b) => b.set === S.set);
const curSet = () => (S.state?.sets || []).find((x) => x.key === S.set);
const isBeside = (key) => !!(S.state?.sets || []).find((x) => x.key === key)?.beside;      /* may run next to another set */
const runningSet = (skipBeside = false) => { const b = (S.state?.bots || []).find((x) => x.running && !(skipBeside && isBeside(x.set))); return b && S.state.sets.find((x) => x.key === b.set); };
/* First load: the set that is running, else the one picked last time, else the first. */
function pickSet() {
  if (S.set || !S.state?.sets) return;
  let saved = null;
  try { saved = localStorage.getItem("botSet"); } catch (_) { /* storage off */ }
  S.set = runningSet()?.key || (S.state.sets.some((x) => x.key === saved) ? saved : S.state.sets[0].key);
}
function renderSetTabs() {
  if (!S.state?.sets) return;
  const html = S.state.sets.map((x) => {
    const on = S.state.bots.some((b) => b.set === x.key && b.running);
    return `<button type="button" data-set="${x.key}" aria-pressed="${x.key === S.set}">${esc(x.name)}${on ? '<span class="dot on"></span><span class="sr-only"> running</span>' : ""}</button>`;
  }).join("");
  for (const id of ["#setTabs", "#stratSets"]) { const el = $(id); if (el.dataset.sig !== html) { el.innerHTML = html; el.dataset.sig = html; } }
}
/* Why the selected set can't be started now, or "" when it can. */
function setBlock() {
  const m = S.state?.mt5 || {}, other = isBeside(S.set) ? null : runningSet(true);
  if (!m.connected) return "Connect MetaTrader 5 first";
  if (other && other.key !== S.set) return `Stop ${other.name} first: two sets together would double the same bets`;
  if (curSet()?.demo_only && m.type !== "DEMO") return "This set is for demo accounts only";
  return "";
}
async function chooseSet(key) {
  S.set = key; S.stratKey = "portfolio";
  try { localStorage.setItem("botSet", key); } catch (_) { /* storage off */ }
  renderSetTabs(); renderTop();
  if (S.view === "overview") renderOverview();
  await show(S.view);
  $(`${S.view === "strategies" ? "#stratSets" : "#setTabs"} [data-set="${key}"]`)?.focus();
}

function kpi(k, v, s = "", vcls = "", extra = "") {
  return `<div class="kpi ${extra}"><div class="k">${esc(k)}</div><div class="v ${vcls}">${v}</div>${s ? `<div class="s">${s}</div>` : ""}</div>`;
}
function typeBadge(t) {
  const c = t === "REAL" ? "real" : t === "DEMO" ? "demo" : "warn";
  return `<span class="badge ${c}">${esc(t || "Unverified")}</span>`;
}
const side = (s) => `<span class="side ${s === "LONG" ? "up" : "down"}">${ic(s === "LONG" ? "up" : "down")}${s === "LONG" ? "Long" : "Short"}</span>`;

/* ------------------------------------------------------------------ top bar */
function renderTop() {
  const st = S.state, m = st?.mt5 || {};
  const live = m.connected && m.terminal_connected;
  $("#connDot").className = "dot" + (live ? " on" : "");
  $("#serverTime").textContent = st?.server_time ? "Server " + st.server_time.slice(11, 16) : (m.connected ? "Connected" : "MT5 offline");
  const b = $("#acctBadge");
  b.className = "badge " + (m.type === "REAL" ? "real" : m.type === "DEMO" ? "demo" : "");
  b.textContent = m.connected ? m.type : "Offline";
  $("#topStats").innerHTML = m.connected ? [
    ["Balance", usd(m.balance)], ["Equity", usd(m.equity)],
    ["Floating", `<span class="${cls(m.profit)}">${susd(m.profit)}</span>`],
    ["Today (bots)", `<span class="${cls(st.today_realized)}">${susd(st.today_realized)}</span>`, "opt"],
    ["Capital", usd(st.account?.capital, 0), "opt"],
  ].map(([k, v, o = ""]) => `<div class="ts ${o}"><span class="ts-k">${k}</span><span class="ts-v">${v}</span></div>`).join("") : "";
  const running = (st?.bots || []).filter((x) => x.running).length;
  const sb = $("#startAllBtn");
  if (sb.getAttribute("aria-busy") !== "true") {
    $("span", sb).textContent = `Start ${curSet()?.name || "bots"}`;
    sb.className = "btn " + (m.type === "REAL" ? "danger" : "primary");
    sb.disabled = !!setBlock();
    sb.title = setBlock();
  }
  const xb = $("#stopAllBtn");
  if (xb.getAttribute("aria-busy") !== "true") {
    xb.disabled = running === 0;
    $("span", xb).textContent = running ? `Stop all (${running})` : "Stop all";
    xb.title = running ? "" : "No bots are running";
  }

  const ban = $("#banner");
  const warn = [];
  if (!m.connected) warn.push("MetaTrader 5 is not connected. Open the MT5 terminal and log in; bots can't start until it is.");
  else {
    if (!m.algo_allowed) warn.push("Algo Trading is switched off in MT5. Bots cannot place orders until you enable it.");
    if ((st.bots || []).some((x) => x.account_mismatch)) warn.push("Some bots were started on a different account than the one MT5 is logged into now.");
    if (m.type === "REAL") warn.push("Real-money account. Every trade the bots place uses real funds.");
  }
  ban.hidden = !warn.length;
  ban.className = "banner" + (m.type === "REAL" ? " real" : "");
  ban.innerHTML = ic("alert", "") + `<div class="banner-text">${warn.map((w) => `<span>${esc(w)}</span>`).join("")}</div>`;
  renderAcctSelect();
}

function renderAcctSelect() {
  const sel = $("#acctSelect"), cur = S.state?.mt5?.login;
  const opts = S.accounts.map((a) => `<option value="${a.login}" ${a.login === cur ? "selected" : ""}>${esc(a.label)} (${a.login}, ${esc(a.type || "unverified")})</option>`);
  if (!S.accounts.length) opts.push('<option value="">No accounts yet</option>');
  if (sel.dataset.sig !== opts.join("")) { sel.innerHTML = opts.join(""); sel.dataset.sig = opts.join(""); }
  if (cur) sel.value = String(cur);
}

/* ------------------------------------------------------------------ overview */
function renderOverview() {
  const st = S.state;
  if (!st) return;
  const m = st.mt5 || {}, bots = setBots(), block = setBlock();
  const running = bots.filter((b) => b.running).length;
  renderSetTabs();
  $("#setNote").textContent = (curSet()?.note || "") + (m.connected && block ? ` ${block}.` : "");
  const go = $("#setStartBtn");
  if (go.getAttribute("aria-busy") !== "true") {
    $("span", go).textContent = running === bots.length ? "All running" : bots.length === 1 ? "Start bot" : `Start all ${bots.length}`;
    go.className = "btn sm " + (m.type === "REAL" ? "danger" : "primary");
    go.disabled = !!block || running === bots.length;
    go.title = block;
  }
  $("#ovKpis").innerHTML = m.connected ? [
    kpi("Equity", usd(m.equity), `Balance ${usd(m.balance)}`, "", "lead"),
    kpi("Floating P&L", susd(m.profit), `${st.positions.length} open bot position${st.positions.length === 1 ? "" : "s"}`, cls(m.profit)),
    kpi("Today realized", susd(st.today_realized), "Bot trades, server day", cls(st.today_realized)),
    kpi("Free margin", usd(m.free_margin), `${esc(m.company || "")}, leverage 1:${m.leverage ?? "—"}`),
    kpi("Bots running", `${running} of ${bots.length}`, `${esc(curSet()?.name || "")}, ${bots.filter((b) => b.tradable).length} can trade at this balance`),
  ].join("") : kpi("MetaTrader 5", "Offline", esc(m.error || "Open the MT5 terminal and log in."));

  $("#botTable").innerHTML = `<thead><tr><th>Strategy</th><th>Style</th><th>Status</th><th class="num">Risk / trade</th>
    <th class="num">Positions</th><th class="num">Floating</th><th class="num"><span class="sr-only">Actions</span></th></tr></thead><tbody>` +
    (bots.length ? bots.map((b) => {
      let status = b.running ? `<span class="badge ok"><span class="dot on"></span>Running</span>` : `<span class="badge">Stopped</span>`;
      if (b.running && b.source === "launcher") status += ` <span class="cell-sub">via .bat</span>`;
      if (b.account_mismatch) status += ` <span class="badge warn">Other account</span>`;
      const act = b.running
        ? `<button class="btn sm" type="button" data-stop="${b.key}">${ic("stop")}<span>Stop</span></button>`
        : b.tradable ? `<button class="btn sm" type="button" data-start="${b.key}" ${block ? `disabled title="${esc(block)}"` : ""}>${ic("play")}<span>Start</span></button>`
          : `<span class="cell-sub">Needs ${usd(b.min_capital, 0)}</span>`;
      return `<tr><td><div class="cell-name">${esc(b.name)}</div><div class="cell-sub">${esc(b.symbol)}, ${esc(b.timeframe)}</div></td>
        <td>${esc(b.style)}</td><td>${status}</td><td class="num">${usd(b.risk_per_trade)}</td>
        <td class="num">${b.positions}</td><td class="num ${cls(b.floating)}">${b.positions ? susd(b.floating) : "—"}</td>
        <td><div class="actions">${act}<button class="btn sm ghost" type="button" data-log="${b.key}" aria-label="Open ${esc(b.name)} log">${ic("log")}<span>Log</span></button></div></td></tr>`;
    }).join("") : `<tr><td colspan="7" class="empty">No bots are registered. Add a strategy config to the registry to see it here.</td></tr>`) + "</tbody>";

  $("#ovPositions").innerHTML = positionsTable(st.positions);
}

function positionsTable(ps) {
  const head = `<thead><tr><th>Strategy</th><th>Symbol</th><th>Side</th><th class="num">Lots</th><th class="num">Open</th>
    <th class="num">Price</th><th class="num">Stop</th><th class="num">Target</th><th>Opened</th><th class="num">P&L</th></tr></thead>`;
  if (!ps?.length) return head + `<tbody><tr><td colspan="10" class="empty">No open positions. Running bots open trades when their setup appears.</td></tr></tbody>`;
  const name = (k) => { const b = (S.state?.bots || []).find((x) => x.key === k); return b ? `${b.name} (${b.set_name})` : k; };
  return head + "<tbody>" + ps.map((p) => `<tr><td>${esc(name(p.bot))}</td><td>${esc(p.symbol)}</td>
    <td>${side(p.side)}</td><td class="num">${num(p.lots)}</td>
    <td class="num">${num(p.open_price)}</td><td class="num">${num(p.price)}</td><td class="num">${p.sl ? num(p.sl) : "—"}</td>
    <td class="num">${p.tp ? num(p.tp) : "—"}</td><td class="mono">${esc(p.open_time)}</td>
    <td class="num ${cls(p.profit)}">${susd(p.profit)}</td></tr>`).join("") + "</tbody>";
}

function renderOverviewCharts() {
  const r = S.results;
  if (r?.connected && r.series.equity.length) {
    areaChart("ovEquity", r.series.equity, C.pop, { baseline: r.capital });
    $("#ovEqNote").textContent = `${r.metrics.trades} closed bot trades`;
  } else {
    emptyChart("ovEquity", r?.connected === false ? "MetaTrader 5 is offline, so there is no live equity to show." : "No closed bot trades on this account yet. The curve starts with the first closed trade.");
    $("#ovEqNote").textContent = "";
  }
  if (S.btError) { $("#ovExpected").innerHTML = errorState(S.btError, "overview"); $("#ovExpNote").textContent = ""; return; }
  const bt = S.backtest;
  if (!bt) return;
  const p = bt.portfolio, recent = p.periods.find((x) => x.period === "2025-26");
  $("#ovExpNote").textContent = `${bt.set_name}, ${p.included.length} bot${p.included.length === 1 ? "" : "s"} at ${usd(bt.capital, 0)}`;
  const rows = bt.strategies.filter((s) => s.tradable).map((s) => ({ name: s.name, v: s.metrics.per_month || 0 }));
  const max = Math.max(1, ...rows.map((x) => Math.abs(x.v)));
  $("#ovExpected").innerHTML = `<div class="exp-row">
      ${kpi("Average month", susd(p.metrics.per_month, 0), `${bt.start.slice(0, 4)} to ${(bt.end || "").slice(0, 4)}`, cls(p.metrics.per_month))}
      ${kpi("Recent month", susd(recent?.per_month, 0), "2025-26 average", cls(recent?.per_month))}
      ${kpi("Worst month", susd(p.metrics.worst_month, 0), `${pct(p.metrics.months_up_pct, 0)} of months up`, "down")}
    </div><div class="bars">${rows.length ? rows.map((x) => `<div class="bar-line"><span title="${esc(x.name)}">${esc(x.name)}</span>
      <div class="bar-track"><div class="bar-fill ${x.v < 0 ? "down" : ""}" style="width:${(Math.abs(x.v) / max) * 100}%"></div></div>
      <span class="num ${cls(x.v)}">${susd(x.v, 0)}/mo</span></div>`).join("")
      : `<div class="state-msg">No strategy can trade at ${usd(bt.capital, 0)}. Raise the account's capital on the Accounts page.</div>`}</div>`;
}

/* ------------------------------------------------------------------ strategies */
function renderStrategies() {
  renderSetTabs();
  if (S.btError) { $("#stratHead").innerHTML = errorState(S.btError, "strategies"); return; }
  const bt = S.backtest;
  if (!bt) return;
  const tabs = [{ key: "portfolio", name: "All together" }, ...bt.strategies.map((s) => ({ key: s.key, name: s.name, na: !s.tradable }))];
  $("#stratTabs").innerHTML = tabs.map((t) => `<button type="button" data-strat="${t.key}" aria-pressed="${t.key === S.stratKey}" class="${t.na ? "na" : ""}"
    ${t.na ? 'title="Needs more capital than this simulation"' : ""}>${esc(t.name)}</button>`).join("");
  const isPort = S.stratKey === "portfolio";
  const s = isPort ? null : bt.strategies.find((x) => x.key === S.stratKey);
  const d = isPort ? bt.portfolio : s;
  const m = d.metrics;

  if (isPort) {
    const inc = bt.strategies.filter((x) => x.tradable).map((x) => esc(x.name));
    const exc = bt.strategies.filter((x) => !x.tradable).map((x) => `${esc(x.name)} (needs ${usd(x.min_capital, 0)})`);
    $("#stratHead").innerHTML = `<div><div class="strat-title">${esc(bt.set_name)} <span class="badge ok">All together</span></div>
      <div class="tags"><span class="tag">${inc.length} bots</span><span class="tag">${num(bt.strategies[0].risk_pct, 1).replace(".0", "")}% risk each</span><span class="tag">Fixed size, no compounding</span><span class="tag">XM spreads + swaps</span></div>
      <p>Every bot of this set that can trade at ${usd(bt.capital, 0)} runs on the same account, each risking ${num(bt.strategies[0].risk_pct, 1).replace(".0", "")}% per trade.</p></div>
      <div><div class="lbl">Included</div><p>${inc.join(", ") || "None"}</p>${exc.length ? `<div class="lbl">Left out at this capital</div><p>${exc.join(", ")}</p>` : ""}</div>`;
  } else {
    const st = s.status === "Proven" ? "ok" : s.status === "Strong" ? "demo" : "warn";
    $("#stratHead").innerHTML = `<div><div class="strat-title">${esc(s.name)} <span class="badge ${st}">${esc(s.status)}</span>
      ${s.tradable ? "" : `<span class="badge warn">Needs ${usd(s.min_capital, 0)}</span>`}</div>
      <div class="tags"><span class="tag">${esc(s.symbol)}</span><span class="tag">${esc(s.timeframe)}</span><span class="tag">${esc(s.style)}</span>
      <span class="tag">Risk ${usd(s.risk_per_trade)} / trade</span><span class="tag">Min capital ${usd(s.min_capital, 0)}</span></div>
      <div class="lbl">Rule</div><p>${esc(s.rule)}</p></div>
      <div><div class="lbl">Evidence</div><p>${esc(s.evidence)}</p></div>`;
  }

  $("#stratKpis").innerHTML = m.trades ? [
    kpi("Net profit", susd(m.net_profit, 0), `${pct(m.return_pct, 0)} on ${usd(bt.capital, 0)}`, cls(m.net_profit), "lead"),
    kpi("Average month", susd(m.per_month, 0), `${pct(m.months_up_pct, 0)} of months up`, cls(m.per_month)),
    kpi("Annual return", pct(m.annual_return_pct), "On starting capital"),
    kpi("Max drawdown", usd(m.max_drawdown, 0), pct(m.max_drawdown_pct) + " from peak", "down"),
    kpi("Sharpe", num(m.sharpe), `Sortino ${num(m.sortino)}`),
    kpi("Profit factor", num(m.profit_factor), `Win rate ${pct(m.win_rate)}`),
    kpi("Trades", num(m.trades, 0), `${num(m.trades_per_month, 1)} a month`),
    kpi("Expectancy", susd(m.expectancy), "Per trade", cls(m.expectancy)),
  ].join("") : kpi("Trades", "0", "This strategy has no backtest trades at this capital.");

  $("#stratRange").textContent = m.trades ? `${m.first} to ${m.last}` : "";
  const eq = areaChart("stratEquity", d.series.equity, C.pop, { baseline: bt.capital });
  const dd = areaChart("stratDD", d.series.drawdown, C.down, { invert: true });
  syncCharts(eq, dd);
  histChart("stratMonthly", d.series.monthly);

  $("#stratPeriodNote").textContent = curSet()?.seen ? "All years were known when this rule was picked, so none is an unseen exam" : "Built on 2017-22, checked on 2023-24, unseen exam 2025-26";
  $("#stratPeriods").innerHTML = `<thead><tr><th>Period</th><th class="num">Trades</th><th class="num">Net</th><th class="num">Per month</th>
    <th class="num">Per trade</th><th class="num">Win rate</th></tr></thead><tbody>` + d.periods.map((p) =>
    `<tr><td>${esc(p.period)}${p.period === "2025-26" && !curSet()?.seen ? ' <span class="cell-sub">unseen</span>' : ""}</td><td class="num">${p.trades}</td>
     <td class="num ${cls(p.net)}">${susd(p.net, 0)}</td><td class="num ${cls(p.per_month)}">${susd(p.per_month, 0)}</td>
     <td class="num ${cls(p.per_trade)}">${susd(p.per_trade)}</td><td class="num">${pct(p.win_rate)}</td></tr>`).join("") + "</tbody>";

  const ymax = Math.max(1, ...d.series.yearly.map((y) => Math.abs(y.value)));
  $("#stratYears").innerHTML = d.series.yearly.map((y) => {
    const a = Math.round(8 + 30 * Math.abs(y.value) / ymax);
    return `<div class="year ${y.value >= 0 ? "up" : "down"}" style="--a:${a}%"><b>${y.year}</b>${susd(y.value, 0)}</div>`;
  }).join("");

  const stats = [
    ["Net profit", susd(m.net_profit)], ["Return on capital", pct(m.return_pct)], ["Annual return", pct(m.annual_return_pct)],
    ["Average month", susd(m.per_month)], ["Best month", susd(m.best_month)], ["Worst month", susd(m.worst_month)],
    ["Months up", pct(m.months_up_pct, 0)], ["Max drawdown", usd(m.max_drawdown)], ["Max drawdown %", pct(m.max_drawdown_pct)],
    ["Recovery factor", num(m.recovery_factor)], ["Calmar ratio", num(m.calmar)], ["Sharpe ratio", num(m.sharpe)],
    ["Sortino ratio", num(m.sortino)], ["Profit factor", num(m.profit_factor)], ["Total trades", num(m.trades, 0)],
    ["Trades a month", num(m.trades_per_month, 1)], ["Win rate", pct(m.win_rate)], ["Expectancy / trade", susd(m.expectancy)],
    ["Average win", susd(m.avg_win)], ["Average loss", susd(m.avg_loss)], ["Payoff ratio", num(m.payoff)],
    ["Largest win", susd(m.largest_win)], ["Largest loss", susd(m.largest_loss)], ["Longest losing streak", m.max_losing_streak ?? "—"],
  ];
  $("#stratStats").innerHTML = stats.map(([k, v]) => `<div class="stat"><span>${k}</span><span>${v}</span></div>`).join("");
}

/* ------------------------------------------------------------------ results */
function renderResults() {
  const r = S.results;
  if (!r) return;
  if (!r.connected) {
    $("#resKpis").innerHTML = kpi("MetaTrader 5", "Offline", esc(r.error || "Open the MT5 terminal and log in."));
    emptyChart("resEquity", "MetaTrader 5 is offline.");
    $("#resCompare").innerHTML = `<tbody><tr><td class="empty">Connect MetaTrader 5 to compare live trades with the backtest.</td></tr></tbody>`;
    $("#resTrades").innerHTML = `<tbody><tr><td class="empty">Connect MetaTrader 5 to load the trade history.</td></tr></tbody>`;
    return;
  }
  const m = r.metrics, shown = r.per_bot.filter((b) => b.trades || b.set === S.set);     /* the picked set, plus any bot that has traded */
  $("#resKpis").innerHTML = [
    kpi("Net P&L (bots)", susd(m.net_profit), `${num(m.trades || 0, 0)} closed trades`, cls(m.net_profit), "lead"),
    kpi("Account", esc(r.account?.label || "—"), `${r.mt5.login} ${typeBadge(r.mt5.type)}`, "text"),
    kpi("Win rate", pct(m.win_rate), `Profit factor ${num(m.profit_factor)}`),
    kpi("Expectancy", susd(m.expectancy), "Per trade", cls(m.expectancy)),
    kpi("Max drawdown", usd(m.max_drawdown), pct(m.max_drawdown_pct), m.max_drawdown < 0 ? "down" : ""),
    kpi("Average month", susd(m.per_month), m.trades ? `${pct(m.months_up_pct, 0)} of months up` : "", cls(m.per_month)),
  ].join("");
  if (r.series.equity.length) areaChart("resEquity", r.series.equity, C.pop, { baseline: r.capital });
  else emptyChart("resEquity", "No closed bot trades on this account yet. Start a bot from the Dashboard.");

  $("#resCompare").innerHTML = `<thead><tr><th>Strategy</th><th class="num">Trades</th><th class="num">Live</th>
    <th class="num">Backtest</th><th class="num">Win live</th><th class="num">Win test</th><th class="num">Net</th></tr></thead><tbody>` +
    (shown.length ? shown.map((b) => {
      const flag = b.trades >= 30 && b.per_trade != null && b.expected_per_trade != null && b.per_trade < b.expected_per_trade * 0.25;
      return `<tr><td>${esc(b.name)} ${flag ? `<span class="badge warn" title="Live per-trade result is under a quarter of the backtest after 30+ trades">${ic("alert")}Below test</span>` : ""}</td><td class="num">${b.trades}</td>
      <td class="num ${cls(b.per_trade)}">${susd(b.per_trade)}</td><td class="num">${susd(b.expected_per_trade)}</td>
      <td class="num">${pct(b.win_rate)}</td><td class="num">${pct(b.expected_win_rate)}</td><td class="num ${cls(b.net)}">${susd(b.net)}</td></tr>`;
    }).join("") : `<tr><td colspan="7" class="empty">No bot has closed a trade on this account yet.</td></tr>`) + `</tbody>`;

  const f = $("#resFilter");
  const sig = shown.map((b) => b.key).join();
  if (f.dataset.sig !== sig) {
    f.innerHTML = '<option value="">All bots</option>' + shown.map((b) => `<option value="${b.key}">${esc(b.name)}</option>`).join("");
    f.dataset.sig = sig;
  }
  const rows = r.trades.filter((t) => !f.value || t.bot === f.value);
  $("#resTrades").innerHTML = `<thead><tr><th>Closed</th><th>Strategy</th><th>Symbol</th><th>Side</th><th class="num">Lots</th>
    <th class="num">Open</th><th class="num">Close</th><th>Opened</th><th class="num">P&L</th></tr></thead><tbody>` +
    (rows.length ? rows.map((t) => `<tr><td class="mono">${esc(t.close_time)}</td><td>${esc(t.bot_name)}</td><td>${esc(t.symbol)}</td>
      <td>${side(t.side)}</td><td class="num">${num(t.lots)}</td><td class="num">${num(t.open_price)}</td>
      <td class="num">${num(t.close_price)}</td><td class="mono">${esc(t.open_time)}</td><td class="num ${cls(t.pnl)}">${susd(t.pnl)}</td></tr>`).join("")
      : `<tr><td colspan="9" class="empty">${f.value ? 'This bot has no closed trades yet. Choose "All bots" to see every trade.' : "No closed bot trades yet."}</td></tr>`) + "</tbody>";
}

/* ------------------------------------------------------------------ accounts */
function renderAccounts() {
  const cur = S.state?.mt5?.login;
  const running = (S.state?.bots || []).some((b) => b.running);
  $("#acctTable").innerHTML = `<thead><tr><th>Name</th><th>Login</th><th>Server</th><th>Type</th><th class="num">Capital</th>
    <th class="num">Last balance</th><th>Status</th><th class="num"><span class="sr-only">Actions</span></th></tr></thead><tbody>` +
    (S.accounts.length ? S.accounts.map((a) => `<tr><td class="cell-name">${esc(a.label)}</td><td class="mono">${a.login}</td>
      <td>${esc(a.server)}</td><td>${typeBadge(a.type)}</td><td class="num">${usd(a.capital, 0)}</td>
      <td class="num">${a.last_balance != null ? usd(a.last_balance) : "—"}</td>
      <td>${a.login === cur ? '<span class="badge ok"><span class="dot on"></span>Logged in</span>' : running ? '<span class="cell-sub">Stop bots to switch</span>' : '<span class="muted">—</span>'}</td>
      <td><div class="actions">
        ${a.login === cur ? "" : `<button class="btn sm primary" type="button" data-switch="${a.login}" ${running ? 'disabled title="Stop all bots first"' : ""}>${ic("switch")}<span>Switch</span></button>`}
        <button class="btn sm" type="button" data-edit="${a.login}">${ic("edit")}<span>Edit</span></button>
        ${a.login === cur ? "" : `<button class="btn sm ghost" type="button" data-remove="${a.login}" aria-label="Remove ${esc(a.label)}">${ic("trash")}<span>Remove</span></button>`}
      </div></td></tr>`).join("")
      : `<tr><td colspan="8" class="empty">No accounts yet. Log in to MT5 and the account appears here, or add one with the form below.</td></tr>`) + "</tbody>";
}

/* ------------------------------------------------------------------ actions */
async function startBots(keys, btn) {
  const st = S.state, m = st.mt5, block = setBlock();
  if (block) { toast(block + ".", "err"); return; }
  const list = st.bots.filter((b) => keys.includes(b.key) && !b.running && b.tradable);
  if (!list.length) { toast("Nothing to start: every bot that can trade at this balance is already running."); return; }
  const small = st.bots.filter((b) => keys.includes(b.key) && !b.running && !b.tradable);
  const left = new Set(st.positions.map((p) => st.bots.find((b) => b.key === p.bot)).filter((b) => b && b.set !== S.set && !b.running).map((b) => b.set_name));
  const real = m.type === "REAL";
  const html = `<div class="summary-list"><span>Account</span><span>${esc(st.account?.label || "")} (${m.login}) ${typeBadge(m.type)}</span>
      <span>Server</span><span>${esc(m.server)}</span><span>Bot set</span><span>${esc(curSet().name)}</span>
      <span>Risk per trade</span><span><span class="mono">${usd(list[0].risk_per_trade)}</span> (${num(list[0].risk_pct, 1).replace(".0", "")}% of the balance) per bot</span>
      <span>Bots</span><span>${list.map((b) => esc(b.name)).join("<br>")}</span>
      ${small.length ? `<span>Left out</span><span>${small.map((b) => `${esc(b.name)}, needs ${usd(b.min_capital, 0)}`).join("<br>")}</span>` : ""}</div>
      ${left.size ? `<p><b>Trades from ${esc([...left].join(" and "))} are still open.</b> No bot is managing them; only their stop-loss is. They add to the risk of this set.</p>` : ""}
      ${real ? `<p><b>This is a real-money account.</b> The bots will place real trades. Type the account number <b class="mono">${m.login}</b> to confirm.</p>
        <label class="sr-only" for="confirmLogin">Account number</label>
        <input id="confirmLogin" class="confirm-input" inputmode="numeric" autocomplete="off" placeholder="${m.login}">`
      : `<p class="muted">Bots keep running in the background after you close this page. Stop them here at any time; open positions keep their stop-loss on the broker's server.</p>`}`;
  const ans = await modal({ title: real ? "Start bots on a real account" : keys.length > 1 ? `Start ${curSet().name} on demo?` : `Start ${list[0].name} on demo?`, html, okText: real ? "Start real trading" : "Start", danger: real, requireText: real ? m.login : null });
  if (ans == null) return;
  const confirm = real ? ans : undefined;
  await busy(btn, async () => {
    try {
      if (keys.length > 1) {
        const r = await api("/api/bots/start-all", { method: "POST", body: { set: S.set, confirm } });
        const bad = r.results.filter((x) => !x.ok);
        toast(`Started ${r.results.filter((x) => x.ok).length} bot(s)` + (bad.length ? `; ${bad.length} not started` : ""), bad.length ? "err" : "ok");
      } else {
        const r = await api(`/api/bots/${list[0].key}/start`, { method: "POST", body: { confirm } });
        toast(r.message, "ok");
      }
    } catch (e) { toast(e.message, "err"); }
  });
  refreshState();
}

async function stopBot(key, btn) {
  const b = S.state.bots.find((x) => x.key === key);
  const ok = await modal({ title: `Stop ${b.name}?`, html: "<p>The bot stops placing and managing trades. An open position stays open with its stop-loss on the broker's server.</p>", okText: "Stop bot" });
  if (!ok) return;
  await busy(btn, async () => {
    try { toast((await api(`/api/bots/${key}/stop`, { method: "POST", body: {} })).message, "ok"); } catch (e) { toast(e.message, "err"); }
  });
  refreshState();
}

async function stopAll(btn) {
  const ok = await modal({ title: "Stop all bots?", html: "<p>Every running bot stops. Open positions stay open with their stop-loss on the broker's server.</p>", okText: "Stop all" });
  if (!ok) return;
  await busy(btn, async () => {
    try { const r = await api("/api/bots/stop-all", { method: "POST", body: {} }); toast(`Stopped ${r.results.length} bot(s)`, "ok"); } catch (e) { toast(e.message, "err"); }
  });
  refreshState();
}

async function showLog(key) {
  const b = S.state.bots.find((x) => x.key === key);
  $("#drawerTitle").textContent = `${b.name} log`;
  $("#drawerBody").textContent = "Loading the log…";
  $("#drawer").showModal();
  try {
    const r = await api(`/api/bots/${key}/log`);
    $("#drawerBody").textContent = r.log || "This bot has not written anything to its log yet.";
    $("#drawerBody").scrollTop = 1e9;
  } catch (e) { $("#drawerBody").textContent = `Could not load the log: ${e.message}`; }
}

async function switchAccount(login) {
  const a = S.accounts.find((x) => x.login === Number(login));
  if (!a) return;
  if ((S.state?.bots || []).some((b) => b.running)) { toast("Stop all bots before switching accounts.", "err"); renderAcctSelect(); return; }
  const ok = await modal({ title: "Switch account", html: `<p>Log MetaTrader 5 in to <b>${esc(a.label)}</b> (${a.login}, ${esc(a.server)})?</p><p class="muted">Uses the password saved in the MT5 terminal.</p>`, okText: "Switch" });
  if (!ok) { renderAcctSelect(); return; }
  try { toast((await api(`/api/accounts/${a.login}/switch`, { method: "POST", body: {} })).message, "ok"); } catch (e) { toast(e.message, "err"); }
  S.backtest = null; S.btCapital = null; S.results = null; $("#simCapital").value = "";
  await refreshAll();
}

async function editAccount(login) {
  const a = S.accounts.find((x) => x.login === Number(login));
  const html = `<div class="form"><label class="field">Name<input id="edLabel" value="${esc(a.label)}" autocomplete="off"></label>
    <label class="field">Capital the bots trade ($)<input id="edCap" type="number" inputmode="numeric" min="1" value="${esc(a.capital)}">
    <span class="hint">Used for the backtest figures and the daily loss limit. Bots size trades from the live balance. Stop this account's bots before changing it.</span></label></div>`;
  const ok = await modal({ title: `Edit ${a.label}`, html, okText: "Save" });
  if (!ok) return;
  const label = $("#edLabel").value.trim(), capital = Number($("#edCap").value);
  if (!label || !(capital > 0)) { toast("Name can't be empty and capital must be above $0. Nothing was saved.", "err"); return; }
  try {
    await api(`/api/accounts/${a.login}`, { method: "PATCH", body: { label, capital } });
    toast("Saved", "ok");
    S.backtest = null; S.btCapital = null; $("#simCapital").value = "";
    await refreshAll();
  } catch (e) { toast(e.message, "err"); }
}
async function removeAccount(login) {
  const ok = await modal({ title: "Remove account?", html: "<p>Removes it from this list only. Nothing changes in MetaTrader 5 or at the broker.</p>", okText: "Remove", danger: true });
  if (!ok) return;
  try { await api(`/api/accounts/${login}`, { method: "DELETE", body: {} }); toast("Removed", "ok"); } catch (e) { toast(e.message, "err"); }
  loadAccounts();
}

/* ------------------------------------------------------------------ add-account form */
const form = $("#addAcct");
function validateField(input) {
  const err = input.parentElement.querySelector(".err");
  let msg = "";
  if (input.required && !input.value.trim()) msg = "Required";
  else if (input.type === "number" && input.value && !(Number(input.value) > 0)) msg = "Enter a number above 0";
  input.setAttribute("aria-invalid", msg ? "true" : "false");
  if (err) { err.textContent = msg; err.hidden = !msg; }
  return !msg;
}
form.querySelectorAll("input").forEach((i) => {
  i.addEventListener("blur", () => validateField(i));
  i.addEventListener("input", () => { if (i.getAttribute("aria-invalid") === "true") validateField(i); });
});
form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const inputs = [...form.querySelectorAll("input")];
  const okAll = inputs.map(validateField).every(Boolean);
  const msg = $("#addAcctMsg");
  if (!okAll) { inputs.find((i) => i.getAttribute("aria-invalid") === "true")?.focus(); return; }
  msg.textContent = ""; msg.className = "form-msg";
  await busy(form.querySelector("button[type=submit]"), async () => {
    try {
      await api("/api/accounts", { method: "POST", body: Object.fromEntries(new FormData(form).entries()) });
      form.reset();
      inputs.forEach((i) => i.removeAttribute("aria-invalid"));
      msg.textContent = "Account added. Switch to it from the table above."; msg.className = "form-msg ok";
      loadAccounts();
    } catch (err) {
      msg.textContent = err.message; msg.className = "form-msg err";   // the typed values stay in the form
    }
  });
});

/* ------------------------------------------------------------------ data loading */
async function refreshState() {
  try { S.state = await api("/api/state"); S.stateError = null; pickSet(); }
  catch (e) {
    if (!S.state) { $("#ovKpis").innerHTML = `<div class="kpi">${errorState(e.message, "all")}</div>`; }
    else if (S.stateError !== e.message) toast(`Lost contact with the dashboard server: ${e.message}`, "err");
    S.stateError = e.message;
    return;
  }
  renderTop();
  if (S.view === "overview") renderOverview();
  if (S.view === "accounts") renderAccounts();
}
async function loadAccounts() {
  try { S.accounts = (await api("/api/accounts")).accounts; } catch (_) { S.accounts = []; }
  renderAcctSelect();
  if (S.view === "accounts") renderAccounts();
}
async function loadBacktest(capital) {
  const cap = capital || S.state?.account?.capital || 0;
  if (S.backtest && S.btCapital === cap && S.btSet === S.set) return;
  try {
    S.backtest = await api(`/api/backtest?capital=${encodeURIComponent(cap)}&set=${encodeURIComponent(S.set || "team")}`);
    S.btCapital = cap; S.btSet = S.set; S.btError = null;
    if (!$("#simCapital").value || !capital) $("#simCapital").value = Math.round(S.backtest.capital);
  } catch (e) { S.btError = e.message; }
}
async function loadResults() {
  try { S.results = await api("/api/results"); } catch (e) { S.results = { connected: false, error: e.message }; }
}
async function refreshAll() {
  await Promise.all([refreshState(), loadAccounts()]);
  await show(S.view);
}

/* Skeletons shown until a view's first data arrives. */
function paintLoading(view) {
  if (view === "overview" && !S.state) { $("#ovKpis").innerHTML = skKpis(5); $("#botTable").innerHTML = skRows(7); $("#ovPositions").innerHTML = skRows(10, 1); }
  if (view === "overview" && !S.results) $("#ovEquity").innerHTML = skBlock();
  if (view === "overview" && !S.backtest) $("#ovExpected").innerHTML = skKpis(3);
  if (view === "strategies" && !S.backtest) {
    $("#stratHead").innerHTML = `<div><div class="skeleton sk-line" style="width:40%;height:18px"></div><div class="skeleton sk-line" style="width:80%"></div></div>`;
    $("#stratKpis").innerHTML = skKpis(8); $("#stratEquity").innerHTML = skBlock(); $("#stratMonthly").innerHTML = skBlock();
  }
  if (view === "results" && !S.results) { $("#resKpis").innerHTML = skKpis(6); $("#resEquity").innerHTML = skBlock(); $("#resTrades").innerHTML = skRows(9); }
  if (view === "accounts" && !S.accounts.length) $("#acctTable").innerHTML = skRows(8, 2);
}

/* ------------------------------------------------------------------ router */
async function show(view) {
  if (!["overview", "strategies", "results", "byhand", "invest", "accounts"].includes(view)) view = "overview";
  S.view = view;
  document.querySelectorAll(".view").forEach((v) => (v.hidden = v.id !== `view-${view}`));
  document.querySelectorAll(".nav a").forEach((a) => {
    if (a.dataset.view === view) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  });
  paintLoading(view);
  if (view === "overview") {
    renderOverview();
    await Promise.all([loadBacktest(), loadResults()]);
    renderOverviewCharts();
  } else if (view === "strategies") {
    const sim = Number($("#simCapital").value);
    await loadBacktest(sim > 0 && S.btCapital != null ? sim : 0);
    renderStrategies();
  } else if (view === "results") {
    await loadResults();
    renderResults();
  } else if (view === "accounts") {
    await loadAccounts();
    renderAccounts();
  } else if (view === "byhand") {
    await window.ByHand?.show();
  } else if (view === "invest") {
    await window.Invest?.show();
  }
}

/* ------------------------------------------------------------------ events */
document.addEventListener("click", (e) => {
  const t = e.target.closest("button");
  if (!t) return;
  if (t.dataset.set) chooseSet(t.dataset.set);
  else if (t.dataset.start) startBots([t.dataset.start], t);
  else if (t.dataset.stop) stopBot(t.dataset.stop, t);
  else if (t.dataset.log) showLog(t.dataset.log);
  else if (t.dataset.strat) { S.stratKey = t.dataset.strat; renderStrategies(); }
  else if (t.dataset.switch) switchAccount(t.dataset.switch);
  else if (t.dataset.edit) editAccount(t.dataset.edit);
  else if (t.dataset.remove) removeAccount(t.dataset.remove);
  else if (t.dataset.retry) { S.btError = null; S.backtest = null; t.dataset.retry === "all" ? refreshAll() : show(S.view); }
});
for (const id of ["#startAllBtn", "#setStartBtn"]) $(id).addEventListener("click", (e) => S.state && startBots(setBots().map((b) => b.key), e.currentTarget));
$("#stopAllBtn").addEventListener("click", (e) => stopAll(e.currentTarget));
$("#drawerClose").addEventListener("click", () => $("#drawer").close());
$("#drawer").addEventListener("click", (e) => { if (e.target === e.currentTarget) e.currentTarget.close(); });
$("#acctSelect").addEventListener("change", (e) => { if (Number(e.target.value) !== S.state?.mt5?.login) switchAccount(e.target.value); });
$("#resFilter").addEventListener("change", renderResults);
let simTimer;
$("#simCapital").addEventListener("input", (e) => {
  clearTimeout(simTimer);
  simTimer = setTimeout(async () => {
    const v = Number(e.target.value);
    e.target.setAttribute("aria-invalid", v >= 50 ? "false" : "true");
    if (v >= 50) { await loadBacktest(v); renderStrategies(); }
  }, 400);
});
window.addEventListener("hashchange", () => show(location.hash.slice(1)));

/* ------------------------------------------------------------------ boot */
(async function boot() {
  S.view = location.hash.slice(1) || "overview";
  paintLoading(S.view);
  await refreshAll();
  setInterval(refreshState, 5000);
  setInterval(async () => {
    if (S.view === "results") { await loadResults(); renderResults(); }
    if (S.view === "overview") { await loadResults(); renderOverviewCharts(); }
  }, 30000);
})();
