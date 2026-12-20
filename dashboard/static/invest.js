"use strict";
/* Invest page: search, long-term analysis, portfolio plan (backtest + projection).
   Uses the helpers from app.js ($, esc, num, usd, api, toast, busy, chart, emptyChart, kpi, ic, C, tok). */

window.Invest = (() => {
  const I = { tab: "research", symbol: null, cache: {}, port: null, plan: null, planErr: null, booted: false, saveTimer: null,
    dir: null, dirErr: null, dirType: "all", dirLetter: "A", dirBy: "symbol", top: null, topErr: null, topType: "Stock", topTimer: null,
    favs: [], favData: null, topAll: {}, topExpanded: false, topSort: { key: "score", dir: -1 } };
  const COL = { asset: C.pop, bench: tok("info"), invested: C.subtle, warn: tok("warn") };
  const FREQ_WORD = { weekly: "week", biweekly: "2 weeks", monthly: "month", quarterly: "quarter" };

  /* ---------------------------------------------------------------- formatting */
  const ok = (v) => v != null && !isNaN(v);
  const pc = (v, d = 1) => (ok(v) ? (v * 100).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d }) + "%" : "—");
  const spc = (v, d = 1) => (ok(v) ? (v > 0 ? "+" : "") + pc(v, d) : "—");
  const compact = (v) => Intl.NumberFormat("en-US", { notation: "compact", maximumFractionDigits: 2 }).format(v);
  const cusd = (v) => (ok(v) ? (v < 0 ? "-$" : "$") + compact(Math.abs(v)) : "—");
  const xx = (v, d = 2) => (ok(v) ? num(v, d) + "x" : "—");
  const n2 = (v, d = 2) => (ok(v) ? num(v, d) : "—");
  const ccy = (v, c, d = 2) => (!ok(v) ? "—" : c && c !== "USD" ? `${num(v, d)} ${esc(c)}` : usd(v, d));
  const dur = (d) => (d == null ? "Not yet" : d < 60 ? `${d} days` : d < 730 ? `${Math.round(d / 30.4)} months` : `${(d / 365.25).toFixed(1)} years`);
  const ymd = (s) => (s ? new Date(s + "T00:00:00").toLocaleDateString("en-US", { year: "numeric", month: "short", day: "numeric" }) : "—");
  const ym = (s) => (s ? new Date(s + "T00:00:00").toLocaleDateString("en-US", { year: "numeric", month: "short" }) : "—");
  const ago = (ms) => {
    const m = Math.max(0, Math.round((Date.now() - ms) / 60000));
    return m < 1 ? "just now" : m < 60 ? `${m} min ago` : m < 1440 ? `${Math.round(m / 60)} h ago` : `${Math.round(m / 1440)} days ago`;
  };
  const STALE_MS = 60 * 60 * 1000;   // re-fetch an open analysis after an hour, like the server's price cache
  const gcls = (g) => (g ? `grade g-${g}` : "grade");
  /* Logo tile: the first letter shows until (and unless) the logo image loads. */
  const logo = (sym, size = "") => `<span class="logo ${size}" aria-hidden="true">${esc(String(sym).replace(/^\^/, "").charAt(0))}<img
    src="/api/invest/logo/${encodeURIComponent(sym)}?v=2" alt="" loading="lazy" decoding="async" onload="this.parentNode.classList.add('has-img')" onerror="this.remove()"></span>`;
  const pfmt = { type: "custom", formatter: (p) => (p * 100).toFixed(0) + "%", minMove: 0.001 };
  const mfmt = { type: "custom", formatter: (p) => cusd(p), minMove: 1 };

  /* ---------------------------------------------------------------- charts */
  function lineChart(id, list, { fmt = mfmt, log = false } = {}) {
    const c = chart(id);
    if (!c) return null;
    if (!list.some((s) => s.data?.length)) { emptyChart(id, "No data to chart"); return null; }
    for (const s of list) {
      const ser = s.area
        ? c.addBaselineSeries({ baseValue: { type: "price", price: 0 }, lineWidth: 2, priceFormat: fmt, priceLineVisible: false,
          lastValueVisible: s.last !== false, topLineColor: s.color, topFillColor1: s.color + "05", topFillColor2: s.color + "05",
          bottomLineColor: s.color, bottomFillColor1: s.color + "10", bottomFillColor2: s.color + "50" })
        : c.addLineSeries({ color: s.color, lineWidth: s.width || 2, lineStyle: s.dash ? 2 : 0, priceFormat: fmt,
          priceLineVisible: false, lastValueVisible: s.last !== false, crosshairMarkerVisible: true });
      ser.setData(s.data.filter((p) => p.value != null));
    }
    if (log) c.priceScale("right").applyOptions({ mode: 1 });
    c.timeScale().applyOptions({ minBarSpacing: 0.02 });   // long histories: fit every week on screen
    c.timeScale().fitContent();
    return c;
  }
  const legend = (items) => items.map((x) => `<span><i class="${x.dash ? "dash" : ""}" style="--c:${x.color}"></i>${esc(x.name)}</span>`).join("");

  /* ---------------------------------------------------------------- search combobox */
  function searchBox(input, list, onPick) {
    let timer, items = [], active = -1, seq = 0;
    const close = () => { list.hidden = true; input.setAttribute("aria-expanded", "false"); input.removeAttribute("aria-activedescendant"); };
    const open = () => { list.hidden = false; input.setAttribute("aria-expanded", "true"); };
    const render = () => {
      list.innerHTML = items.length ? items.map((r, i) => `<li role="option" id="${list.id}-${i}" data-i="${i}" aria-selected="${i === active}">
          ${logo(r.symbol, "sm")}<span class="mono sym">${esc(r.symbol)}</span><span class="nm">${esc(r.name)}</span><span class="tp">${esc(r.type)}${r.exchange ? " · " + esc(r.exchange) : ""}</span></li>`).join("")
        : `<li class="none">No matches. Try the ticker itself, e.g. VOO, MSFT or BTC-USD, and press Enter.</li>`;
      open();
      if (active >= 0) input.setAttribute("aria-activedescendant", `${list.id}-${active}`); else input.removeAttribute("aria-activedescendant");
    };
    const pick = (r) => { close(); input.value = ""; items = []; onPick(r); };
    input.addEventListener("input", () => {
      clearTimeout(timer); items = []; active = -1;
      const q = input.value.trim();
      if (!q) { close(); return; }
      timer = setTimeout(async () => {
        const my = ++seq;
        list.innerHTML = `<li class="none">Searching…</li>`; open();
        try {
          const r = await api(`/api/invest/search?q=${encodeURIComponent(q)}`);
          if (my !== seq) return;
          items = r.results; active = items.length ? 0 : -1; render();
        } catch (e) { if (my === seq) list.innerHTML = `<li class="none">${esc(e.message)}. Type the exact ticker and press Enter.</li>`; }
      }, 250);
    });
    input.addEventListener("keydown", (e) => {
      if (e.key === "ArrowDown" && items.length) { e.preventDefault(); active = (active + 1) % items.length; render(); }
      else if (e.key === "ArrowUp" && items.length) { e.preventDefault(); active = (active - 1 + items.length) % items.length; render(); }
      else if (e.key === "Enter") {
        e.preventDefault();
        const typed = input.value.trim().toUpperCase();
        const r = items[active] || (typed ? { symbol: typed, name: typed, type: "" } : null);
        if (r) pick(r);
      } else if (e.key === "Escape") close();
    });
    list.addEventListener("mousedown", (e) => {
      const li = e.target.closest("li[data-i]");
      if (!li) return;
      e.preventDefault();
      pick(items[+li.dataset.i]);
    });
    input.addEventListener("blur", () => setTimeout(close, 150));
  }

  /* ---------------------------------------------------------------- tabs */
  function setTab(tab) {
    I.tab = tab;
    document.querySelectorAll("[data-invtab]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.invtab === tab)));
    $("#invResearch").hidden = tab !== "research";
    $("#invPlan").hidden = tab !== "plan";
    $("#invSearch").hidden = tab !== "research";
    if (tab === "plan") { renderHoldings(); if (I.plan) renderPlan(); }
    else if (I.symbol && I.cache[I.symbol]) renderAsset(I.cache[I.symbol]);
  }

  /* ---------------------------------------------------------------- research: start state */
  /* Top 10 by the rules-based scorecard, per asset type. Scores are not comparable across types
     (stocks are also graded on valuation, profitability, health and growth), so each type ranks on its own.
     The S&P 500 (VOO) is pinned above every table as the benchmark. */
  const TOP_TYPES = [["Fav", "Favorites"], ["Stock", "Stocks"], ["ETF", "ETFs"], ["Crypto", "Crypto"]];
  const TYPE_WORD = { Stock: "stocks", ETF: "ETFs", Crypto: "coins", Fav: "favorites" };
  const SORTS = [["symbol", "Asset", ""], ["score", "Score", ""], ["cagr", "Return a year", "num"], ["excess", "vs S&P 500", "num"],
    ["max_drawdown", "Worst fall", "num"], ["volatility", "Volatility", "num"], ["sharpe", "Sharpe", "num"], ["price", "Price", "num"]];

  function renderStart() {
    $("#invStart").innerHTML = `<div class="card-head"><h3 id="topTitle">Top 10 by scorecard</h3><span class="card-note" id="topNote"></span></div>
      <div class="dir-tools"><div class="seg" role="group" aria-label="List" id="topTabs"></div><div id="topProgress" class="top-progress"></div></div>
      <div class="table-wrap" id="topWrap"><table class="table rank-table" id="topTable"></table></div>
      <div class="top-more" id="topMore"></div>
      <p class="card-note top-foot">Ranked by each asset's overall score from the same scorecard as its analysis page: return and risk against the S&amp;P 500,
        consistency and track record, plus valuation, profitability, financial health and growth for stocks and cost for funds.
        Returns, falls and volatility are over the last 10 years, or the full history if shorter. Only assets with ${I.top?.min_years || 3}+ years of history are ranked.
        A high score describes the past; it is not a recommendation to buy.</p>`;
    renderTop10();
    renderDirectory();
  }

  async function loadTop() {
    clearTimeout(I.topTimer);
    const prev = I.top?.updated;
    try { I.top = await api("/api/invest/top10"); I.topErr = null; }
    catch (e) { I.topErr = e.message; }
    if (I.top && I.top.updated !== prev) I.topAll = {};          // a new ranking replaces the expanded lists
    if (I.topExpanded && I.topType !== "Fav" && !I.topAll[I.topType]) loadAll(I.topType);
    renderTop10();
    if (I.top?.running) I.topTimer = setTimeout(loadTop, 4000);   // the list fills in while scoring runs
  }
  async function loadAll(type) {
    try { I.topAll[type] = (await api(`/api/invest/top10?type=${type}&n=all`)).lists[type].top; }
    catch (e) { toast(`Could not load the full list: ${e.message}`, "err"); I.topExpanded = false; }
    renderTop10();
  }
  async function loadFavs() {
    try { I.favData = await api("/api/invest/favorites"); I.favs = I.favData.symbols; }
    catch (e) { I.favData = { rows: [], missing: [], error: e.message }; }
    renderTop10();
  }

  /* ---- favorites: one star button pattern everywhere (tables and the asset header) */
  const isFav = (s) => I.favs.includes(s);
  const star = (s, cls = "star") => `<button class="${cls}" type="button" data-fav="${esc(s)}" aria-pressed="${isFav(s)}"
    aria-label="${isFav(s) ? "Remove" : "Add"} ${esc(s)} ${isFav(s) ? "from" : "to"} favorites" title="${isFav(s) ? "Remove from favorites" : "Add to favorites"}">${ic("star")}${cls.includes("btn") ? `<span>${isFav(s) ? "Favorited" : "Favorite"}</span>` : ""}</button>`;
  async function toggleFav(sym) {
    const on = !isFav(sym);
    I.favs = on ? [...I.favs, sym] : I.favs.filter((x) => x !== sym);
    document.querySelectorAll(`[data-fav="${CSS.escape(sym)}"]`).forEach((b) => {
      b.outerHTML = star(sym, b.className);
    });
    renderTop10();
    try {
      await api("/api/invest/favorites", { method: "PUT", body: { symbols: I.favs } });
      toast(on ? `${sym} added to favorites.` : `${sym} removed from favorites.`, "ok");
    } catch (e) { toast(`Could not save favorites: ${e.message}`, "err"); }
    loadFavs();
  }

  function currentRows() {
    let rows;
    if (I.topType === "Fav") rows = I.favData ? I.favData.rows : null;
    else if (I.topExpanded) rows = I.topAll[I.topType] || null;
    else rows = I.top ? I.top.lists[I.topType].top : null;
    if (!rows) return null;
    const { key, dir } = I.topSort;
    const val = (r) => (key === "symbol" ? r.symbol : r[key]);
    return rows.slice().sort((a, b) => {
      const x = val(a), y = val(b);
      if (x == null && y == null) return 0;
      if (x == null) return 1;                  // missing values always last
      if (y == null) return -1;
      return (typeof x === "string" ? x.localeCompare(y) : x - y) * dir;
    });
  }

  function rowHtml(r, i, bench = false) {
    const rank = bench ? `<span class="ref">S&amp;P</span>`
      : I.topType === "Fav" ? (r.rank ? `${r.rank}<div class="cell-sub">of ${r.of}</div>` : "—") : (r.rank ?? i + 1);
    const typeTag = I.topType === "Fav" && r.type !== "Stock" ? `<span class="badge">${esc(r.type)}</span>` : "";
    return `<tr class="${bench ? "bench-row" : ""}">
      <td class="star-cell">${star(r.symbol)}</td>
      <td class="num rank-num">${rank}</td>
      <td><button class="asset-btn" type="button" data-analyze="${esc(r.symbol)}" aria-label="Open the analysis of ${esc(r.name)}">${logo(r.symbol)}
        <span class="dir-text"><span class="dir-top"><b class="mono">${esc(r.symbol)}</b>${typeTag}${bench ? `<span class="badge ok">Benchmark</span>` : ""}</span>
        <span class="dir-name">${esc(r.name)}</span></span></button></td>
      <td><div class="score-cell" title="${esc((r.categories || []).map((c) => `${c.name}: ${c.grade}`).join(" · "))}"><span class="${gcls(r.grade)}">${r.grade}</span>
        <span class="mono">${r.score}</span><span class="meter" aria-hidden="true"><b style="width:${r.score}%;--c:${r.score >= 65 ? C.up : r.score >= 50 ? COL.warn : C.down}"></b></span></div></td>
      <td class="num ${cls(r.cagr)}">${pc(r.cagr)}${r.years < 9.5 ? `<div class="cell-sub">${n2(r.years, 0)} yrs</div>` : ""}</td>
      <td class="num ${bench ? "" : cls(r.excess)}">${bench ? "—" : spc(r.excess)}</td>
      <td class="num down">${pc(r.max_drawdown, 0)}</td>
      <td class="num">${pc(r.volatility, 0)}</td>
      <td class="num">${n2(r.sharpe)}</td>
      <td class="num">${ccy(r.price, r.currency)}</td></tr>`;
  }

  function renderTop10() {
    const tbl = $("#topTable");
    if (!tbl) return;
    if (I.topErr && !I.top) { tbl.innerHTML = `<tbody><tr><td>${errorState(I.topErr, "invtop")}</td></tr></tbody>`; return; }
    const t = I.top, type = I.topType, fav = type === "Fav";
    $("#topTabs").innerHTML = TOP_TYPES.map(([k, n]) => {
      const c = k === "Fav" ? I.favs.length : t ? t.lists[k].scored : null;
      return `<button type="button" data-toptype="${k}" aria-pressed="${type === k}">${k === "Fav" ? ic("star") : ""}${n}${c != null ? `<span class="count">${c}</span>` : ""}</button>`;
    }).join("");
    $("#topTitle").textContent = fav ? "Favorites" : I.topExpanded ? `All ${TYPE_WORD[type]} by scorecard` : "Top 10 by scorecard";
    if (!t) { tbl.innerHTML = skRows(9, 6); return; }
    $("#topNote").textContent = t.updated ? `Scored ${ago(t.updated)} · re-scored daily` : "";
    $("#topProgress").innerHTML = t.running ? `<span>Scoring ${t.done} of ${t.total}</span><span class="bar" role="progressbar" aria-label="Scoring progress"
      aria-valuemin="0" aria-valuemax="${t.total}" aria-valuenow="${t.done}"><b style="width:${t.total ? (t.done / t.total) * 100 : 0}%"></b></span>` : "";

    const rows = currentRows();
    const bench = (fav ? I.favData?.benchmark : t.benchmark) || null;
    const head = `<thead><tr><th class="star-cell"><span class="sr-only">Favorite</span></th><th class="num">#</th>${SORTS.map(([k, n, c]) => {
      const on = I.topSort.key === k;
      return `<th class="${c}" ${on ? `aria-sort="${I.topSort.dir < 0 ? "descending" : "ascending"}"` : ""}><button class="th-sort" type="button" data-sort="${k}">${n}${on ? ic(I.topSort.dir < 0 ? "down" : "up") : ""}</button></th>`;
    }).join("")}</tr></thead>`;
    let body;
    if (!rows) body = skRows(10, 5).replace(/^<tbody>|<\/tbody>$/g, "");
    else if (!rows.length) body = `<tr><td colspan="10" class="empty">${fav
      ? (I.favData?.error ? esc(I.favData.error) : "No favorites yet. Tap the star on any row, or on an asset's own page, to keep it here.")
      : t.running ? `Scoring is under way. The best-scoring ${TYPE_WORD[type]} appear here as they are scored.` : `No ${TYPE_WORD[type]} have ${t.min_years}+ years of history yet.`}</td></tr>`;
    else body = rows.map((r, i) => rowHtml(r, i)).join("");
    tbl.innerHTML = head + `<tbody>${bench ? rowHtml(bench, -1, true) : ""}${body}</tbody>`;
    $("#topWrap").classList.toggle("scroll", I.topExpanded && !fav);
    $("#topWrap").classList.toggle("tall", I.topExpanded && !fav);

    const more = $("#topMore");
    if (fav) more.innerHTML = I.favData?.missing?.length ? `<span class="card-note">No data right now for ${I.favData.missing.map(esc).join(", ")}.</span>` : "";
    else more.innerHTML = `<button class="btn sm" type="button" data-topmore="1">${I.topExpanded
      ? `${ic("up")}<span>Show the top 10 only</span>` : `${ic("down")}<span>See all ${t.lists[type].scored} ${TYPE_WORD[type]}</span>`}</button>`;
  }

  /* ---------------------------------------------------------------- research: A-Z directory */
  const LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ".split("");
  const DIR_TYPES = [["all", "All"], ["Stock", "Stocks"], ["ETF", "ETFs"], ["Crypto", "Crypto"]];
  const initial = (r) => (I.dirBy === "name" ? r.name : r.symbol).replace(/^[^A-Za-z]+/, "").charAt(0).toUpperCase();

  async function loadDirectory() {
    try { I.dir = (await api("/api/invest/directory")).items; I.dirErr = null; }
    catch (e) { I.dir = null; I.dirErr = e.message; }
    renderDirectory();
  }

  function renderDirectory() {
    const box = $("#invDir");
    if (!box) return;
    if (I.dirErr) { box.innerHTML = errorState(I.dirErr, "invdir"); return; }
    if (!I.dir) { box.innerHTML = `<div class="skeleton sk-line" style="width:60%"></div><div class="skeleton sk-block" style="min-height:160px;margin-top:12px"></div>`; return; }
    const pool = I.dir.filter((r) => I.dirType === "all" || r.type === I.dirType);
    const counts = {};
    pool.forEach((r) => { const l = initial(r); counts[l] = (counts[l] || 0) + 1; });
    if (!counts[I.dirLetter]) I.dirLetter = LETTERS.find((l) => counts[l]) || "A";
    const rows = pool.filter((r) => initial(r) === I.dirLetter).sort((a, b) => (I.dirBy === "name" ? a.name.localeCompare(b.name) : a.symbol.localeCompare(b.symbol)));
    const typeWord = { all: "", Stock: "stocks", ETF: "ETFs", Crypto: "cryptocurrencies" }[I.dirType];
    box.innerHTML = `
      <div class="dir-tools">
        <div class="seg" role="group" aria-label="Asset type">${DIR_TYPES.map(([k, n]) => {
          const c = k === "all" ? I.dir.length : I.dir.filter((r) => r.type === k).length;
          return `<button type="button" data-dirtype="${k}" aria-pressed="${I.dirType === k}">${n}<span class="count">${c}</span></button>`;
        }).join("")}</div>
        <div class="seg" role="group" aria-label="Letter matches">
          <button type="button" data-dirby="symbol" aria-pressed="${I.dirBy === "symbol"}">By ticker</button>
          <button type="button" data-dirby="name" aria-pressed="${I.dirBy === "name"}">By name</button></div>
      </div>
      <div class="az" role="group" aria-label="First letter">${LETTERS.map((l) => `<button type="button" data-letter="${l}" aria-pressed="${l === I.dirLetter}"
        ${counts[l] ? `aria-label="${l}, ${counts[l]} results"` : `disabled aria-label="${l}, none"`}>${l}</button>`).join("")}</div>
      <p class="dir-note">${rows.length} ${typeWord || "results"} with ${I.dirBy === "name" ? "names" : "tickers"} starting with <b>${I.dirLetter}</b></p>
      <div class="dir-grid">${rows.map((r) => `<button class="dir-item" type="button" data-analyze="${esc(r.symbol)}">${logo(r.symbol)}
          <span class="dir-text"><span class="dir-top"><b>${esc(r.symbol)}</b>${r.type !== "Stock" ? `<span class="badge">${esc(r.type)}</span>` : ""}</span>
          <span class="dir-name">${esc(r.name)}</span><span class="dir-sub">${esc(r.group || "")}${r.index ? " · " + esc(r.index) : ""}</span></span></button>`).join("")}</div>`;
  }

  /* Back to the browse list, where the reader left it (same letter, filter and scroll position). */
  function showList() {
    I.symbol = null;
    $("#invAsset").hidden = true;
    $("#invStart").hidden = false;
    $("#invDirCard").hidden = false;
    window.scrollTo(0, I.listScroll || 0);
  }
  function goBack() {
    if (history.state && history.state.inv) history.back();   // popstate below shows the list
    else showList();
  }

  async function analyze(sym, { push = true } = {}) {
    sym = String(sym).toUpperCase();
    if (!I.symbol) I.listScroll = window.scrollY;
    if (push && I.symbol !== sym) history.pushState({ inv: sym }, "", "#invest");
    I.symbol = sym;
    setTab("research");
    window.scrollTo(0, 0);
    $("#invStart").hidden = true;
    $("#invDirCard").hidden = true;
    $("#invAsset").hidden = false;
    if (I.cache[sym] && Date.now() - I.cache[sym].loadedAt > STALE_MS) delete I.cache[sym];
    if (!I.cache[sym]) {
      $("#invHead").innerHTML = `<div><div class="skeleton sk-line" style="width:40%;height:20px"></div><div class="skeleton sk-line" style="width:25%;height:28px;margin-top:12px"></div>
        <div class="skeleton sk-line" style="width:90%"></div><div class="skeleton sk-line" style="width:80%"></div></div><div></div>`;
      $("#invKpis").innerHTML = skKpis(6);
      ["invGrowth", "invDD"].forEach((id) => { emptyChart(id, ""); $("#" + id).innerHTML = skBlock(); });
      ["invTrailing", "invRolling"].forEach((id) => ($("#" + id).innerHTML = skRows(4, 4)));
      ["invScore", "invStats", "invFund", "invYears"].forEach((id) => ($("#" + id).innerHTML = `<div class="skeleton sk-line"></div><div class="skeleton sk-line"></div><div class="skeleton sk-line" style="width:70%"></div>`));
      try { I.cache[sym] = { ...(await api(`/api/invest/analyze/${encodeURIComponent(sym)}`)), loadedAt: Date.now() }; }
      catch (e) {
        if (I.symbol !== sym) return;
        $("#invAsset").hidden = true; $("#invStart").hidden = false; $("#invDirCard").hidden = false;
        renderStart();
        $("#invStart").insertAdjacentHTML("afterbegin", `<div class="state-msg err" role="alert" style="padding:0"><strong>Could not analyze ${esc(sym)}.</strong><span>${esc(e.message)}</span></div>`);
        return;
      }
    }
    if (I.symbol === sym) renderAsset(I.cache[sym]);
  }

  /* ---------------------------------------------------------------- research: asset */
  function renderAsset(a) {
    const p = a.profile, f = a.fundamentals, s = a.stats, w = a.window;
    const inPort = (I.port?.holdings || []).some((h) => h.symbol === a.symbol);
    const lo = f.low_52w, hi = f.high_52w, pos = ok(lo) && ok(hi) && hi > lo && ok(f.price) ? Math.min(100, Math.max(0, (f.price - lo) / (hi - lo) * 100)) : null;
    const chg1y = a.trailing["1y"];
    $("#invHead").innerHTML = `<div>
        <div class="asset-title">${logo(a.symbol, "lg")}<h2>${esc(p.name)}</h2><span class="mono">${esc(a.symbol)}</span><span class="badge">${esc(a.kind)}</span>
          ${p.exchange ? `<span class="tag">${esc(p.exchange)}</span>` : ""}${p.currency && p.currency !== "USD" ? `<span class="badge warn">Prices in ${esc(p.currency)}</span>` : ""}</div>
        <div class="asset-price">${ccy(f.price, p.currency)}<small class="${cls(chg1y)}">${spc(chg1y)} past year</small></div>
        <div class="tags">${[p.sector, p.industry, p.country].filter(Boolean).map((t) => `<span class="tag">${esc(t)}</span>`).join("")}
          <span class="tag">Data ${ymd(s.start)} to ${ymd(a.as_of)}</span></div>
        ${p.summary ? `<p class="summary clamp" id="invSummary">${esc(p.summary)}</p><button class="link-btn" type="button" id="invMore" aria-expanded="false">Read more</button>` : ""}
      </div>
      <div class="asset-side">
        <div class="head-actions"><button class="btn ${inPort ? "" : "primary"}" type="button" data-addport="${esc(a.symbol)}" ${inPort ? "disabled" : ""}>
          ${ic(inPort ? "check" : "plus")}<span>${inPort ? "In your portfolio plan" : "Add to portfolio plan"}</span></button>${star(a.symbol, "btn fav-btn")}</div>
        <div class="fresh"><span class="fresh-text"><span class="dot on" aria-hidden="true"></span>Prices updated <b data-ago="${a.updated}">${ago(a.updated)}</b>
          <span class="muted">· last close ${ymd(a.as_of)}</span></span>
          <button class="btn sm" type="button" data-refresh="${esc(a.symbol)}">${ic("retry")}<span>Refresh now</span></button></div>
        <dl class="facts">
          ${f.market_cap ? `<dt>Market value</dt><dd>${cusd(f.market_cap)}</dd>` : ""}
          ${f.fund_assets ? `<dt>Fund size</dt><dd>${cusd(f.fund_assets)}</dd>` : ""}
          ${ok(f.expense_ratio) ? `<dt>Expense ratio</dt><dd>${pc(f.expense_ratio, 2)} a year</dd>` : ""}
          ${ok(f.dividend_yield) ? `<dt>Dividend yield</dt><dd>${pc(f.dividend_yield, 2)}</dd>` : ""}
          ${ok(f.pe) ? `<dt>P/E</dt><dd>${n2(f.pe, 1)}</dd>` : ""}
          <dt>Beta vs S&amp;P 500</dt><dd>${n2(s.beta)}</dd>
        </dl>
        ${pos != null ? `<div><div class="range-lbl"><span>52-week low</span><span>52-week high</span></div>
          <div class="range" role="img" aria-label="Price is ${Math.round(pos)}% of the way from the 52-week low to the high"><i style="left:${pos}%"></i></div>
          <div class="range-lbl"><span>${ccy(lo, p.currency)}</span><span>${ccy(hi, p.currency)}</span></div></div>` : ""}
      </div>`;
    $("#invMore")?.addEventListener("click", (e) => {
      const el = $("#invSummary"), open = el.classList.toggle("clamp");
      e.currentTarget.textContent = open ? "Read more" : "Show less";
      e.currentTarget.setAttribute("aria-expanded", String(!open));
    });

    const t10 = a.trailing["10y"], b10 = a.bench_trailing["10y"];
    $("#invKpis").innerHTML = [
      kpi("$10,000 grew to", usd(s.growth_10k, 0), `Invested ${ym(s.start)}, ${n2(s.years, 1)} years`, "", "lead"),
      kpi("Yearly return", pc(s.cagr), "Since start, compounded", cls(s.cagr)),
      kpi("Last 10 years", t10 != null ? pc(t10) : "—", t10 != null ? `S&P 500 ${pc(b10)} a year` : "Less than 10 years of data", cls(t10)),
      kpi("Volatility", pc(s.volatility), "Typical yearly swing"),
      kpi("Worst fall", pc(s.max_drawdown, 0), `${ym(s.peak)} to ${ym(s.trough)}`, "down"),
      kpi("Sharpe ratio", n2(s.sharpe), `Sortino ${n2(s.sortino)}`),
    ].join("");

    const log = $("#invLog").checked;
    $("#invLegend").innerHTML = legend([{ name: a.symbol, color: COL.asset }, { name: "S&P 500 (SPY)", color: COL.bench }]) +
      `<span>From ${ym(a.chart_start)}${a.chart_start > s.start ? ", when S&amp;P 500 fund data starts" : ""}</span>`;
    const g = lineChart("invGrowth", [{ data: a.series.bench_growth, color: COL.bench }, { data: a.series.growth, color: COL.asset }], { log });
    const d = lineChart("invDD", [{ data: a.series.bench_drawdown, color: COL.bench, width: 1 }, { data: a.series.drawdown, color: C.down, area: true }], { fmt: pfmt });
    syncCharts(g, d);
    $("#invDDNote").textContent = `Now ${pc(s.current_drawdown, 0)} below its high`;

    const rows = [["ytd", "This year"], ["1y", "1 year"], ["3y", "3 years"], ["5y", "5 years"], ["10y", "10 years"], ["15y", "15 years"], ["20y", "20 years"], ["30y", "30 years"], ["max", "Since start"]];
    $("#invTrailing").innerHTML = `<thead><tr><th>Period</th><th class="num">${esc(a.symbol)}</th><th class="num">S&amp;P 500</th><th class="num">Difference</th></tr></thead><tbody>` +
      rows.filter(([k]) => a.trailing[k] != null).map(([k, n]) => {
        const v = a.trailing[k], b = k === "max" ? null : a.bench_trailing[k];
        return `<tr><td>${n}${k === "max" ? ` <span class="cell-sub">${ym(s.start)}</span>` : ""}</td><td class="num ${cls(v)}">${pc(v)}</td>
          <td class="num">${b != null ? pc(b) : "—"}</td><td class="num ${cls(b != null ? v - b : null)}">${b != null ? spc(v - b) : "—"}</td></tr>`;
      }).join("") + "</tbody>";

    const sc = a.scorecard;
    $("#invScoreNote").textContent = `Last ${Math.round(w.asset.years)} years vs the S&P 500`;
    $("#invScore").innerHTML = `<div class="score-top"><span class="${gcls(sc.grade)} big">${sc.grade || "—"}</span>
        <div><div class="lbl">Overall</div><div class="val">${sc.overall ?? "—"} / 100</div></div>
        <p class="card-note" style="margin:0;flex:1;min-width:160px">Fixed rules on public data. 50 means "like the S&amp;P 500" where compared. Not a buy or sell rating.</p></div>` +
      sc.categories.map((c) => `<div class="score-row"><span class="${gcls(c.grade)}">${c.grade}</span><span class="nm">${esc(c.name)}</span><span class="sc">${c.score}</span>
        <span class="meter" aria-hidden="true"><b style="width:${c.score}%;--c:${c.score >= 65 ? C.up : c.score >= 50 ? COL.warn : C.down}"></b></span><span></span>
        <span class="dt">${esc(c.detail)}</span>
        <details><summary>How this is scored</summary><p>${esc(c.rule)}</p></details></div>`).join("");

    const ymax = Math.max(0.01, ...a.years.map((y) => Math.abs(y.return || 0)));
    $("#invYears").innerHTML = a.years.slice().reverse().map((y) => {
      const al = Math.round(8 + 30 * Math.min(1, Math.abs(y.return || 0) / ymax));
      return `<div class="year ${y.return >= 0 ? "up" : "down"} ${y.partial ? "partial" : ""}" style="--a:${al}%" title="${y.partial ? "Part year" : ""}">
        <b>${y.year}</b>${spc(y.return, 0)}${y.bench != null ? `<small>S&amp;P ${spc(y.bench, 0)}</small>` : ""}</div>`;
    }).join("");

    $("#invRolling").innerHTML = `<thead><tr><th>Held for</th><th class="num">Worst</th><th class="num">Typical (median)</th><th class="num">Best</th>
      <th class="num">Made money</th><th class="num">Start months</th></tr></thead><tbody>` +
      (a.rolling.length ? a.rolling.map((r) => `<tr><td>${r.years} year${r.years > 1 ? "s" : ""}</td><td class="num ${cls(r.worst)}">${pc(r.worst)}</td>
        <td class="num ${cls(r.median)}">${pc(r.median)}</td><td class="num ${cls(r.best)}">${pc(r.best)}</td>
        <td class="num">${pc(r.positive, 0)}</td><td class="num">${r.windows}</td></tr>`).join("")
        : `<tr><td colspan="6" class="empty">Not enough history for holding-period returns yet.</td></tr>`) + "</tbody>";

    $("#invStatsNote").textContent = `${ym(s.start)} to ${ym(s.end)}`;
    const grp = (title, rows) => {
      const r = rows.filter((x) => x && x[1] !== "—");
      return r.length ? `<div><h4>${title}</h4>${r.map(([k, v, sub]) => `<div class="stat"><span>${k}</span><span>${v}${sub ? `<span class="sub">${sub}</span>` : ""}</span></div>`).join("")}</div>` : "";
    };
    $("#invStats").innerHTML = [
      grp("Return", [["Yearly return (CAGR)", pc(s.cagr)], ["Total return", pc(s.total_return, 0)], ["Best year", spc(s.best_year)],
        ["Worst year", spc(s.worst_year)], ["Years up", pc(s.years_positive, 0)], ["Best month", spc(s.best_month)], ["Worst month", spc(s.worst_month)],
        ["Months up", pc(s.months_positive, 0)]]),
      grp("Risk", [["Volatility", pc(s.volatility)], ["Downside deviation", pc(s.downside_deviation)], ["Max drawdown", pc(s.max_drawdown)],
        ["Time to recover", dur(s.recovery_days), s.recovered ? ym(s.recovered) : ""], ["Longest below a high", dur(s.longest_underwater_days)],
        ["Worst 1 month in 20 (VaR 95%)", pc(s.var95_month)], ["Average of those months (CVaR)", pc(s.cvar95_month)], ["Skew (monthly)", n2(s.skew)]]),
      grp("Risk-adjusted", [["Sharpe ratio", n2(s.sharpe)], ["Sortino ratio", n2(s.sortino)], ["Calmar ratio", n2(s.calmar)],
        ["Risk-free rate used", pc(s.risk_free, 2), "T-bills"]]),
      grp("Versus the S&amp;P 500", [["Beta", n2(s.beta)], ["Correlation", n2(s.correlation)], ["Alpha (a year)", spc(s.alpha)],
        ["Up-market capture", ok(s.up_capture) ? pc(s.up_capture, 0) : "—"], ["Down-market capture", ok(s.down_capture) ? pc(s.down_capture, 0) : "—"],
        ["Tracking error", pc(s.tracking_error)]]),
    ].join("");

    const money = (v) => (p.currency && p.currency !== "USD" ? `${compact(v)} ${esc(p.currency)}` : cusd(v));
    const fg = [];
    if (a.kind === "Stock") {
      fg.push(grp("Valuation", [["Price / earnings", n2(f.pe, 1)], ["Forward P/E", n2(f.forward_pe, 1)], ["PEG", n2(f.peg)],
        ["Price / book", n2(f.price_to_book, 1)], ["Price / sales", n2(f.price_to_sales, 1)], ["EV / EBITDA", n2(f.ev_ebitda, 1)],
        ["Free-cash-flow yield", pc(f.fcf_yield)]]));
      fg.push(grp("Profitability", [["Gross margin", pc(f.gross_margin)], ["Operating margin", pc(f.operating_margin)], ["Net margin", pc(f.net_margin)],
        ["Return on equity", pc(f.roe)], ["Return on assets", pc(f.roa)]]));
      fg.push(grp("Growth", [["Revenue growth", spc(f.revenue_growth)], ["Earnings growth", spc(f.earnings_growth)],
        ["Revenue (12 months)", ok(f.revenue) ? money(f.revenue) : "—"], ["Earnings per share", n2(f.eps)], ["Forward EPS", n2(f.forward_eps)]]));
      fg.push(grp("Financial health", [["Debt / equity", xx(f.debt_to_equity)], ["Current ratio", n2(f.current_ratio)],
        ["Cash", ok(f.total_cash) ? money(f.total_cash) : "—"], ["Debt", ok(f.total_debt) ? money(f.total_debt) : "—"],
        ["Free cash flow", ok(f.free_cash_flow) ? money(f.free_cash_flow) : "—"]]));
      fg.push(grp("Dividends", [["Dividend yield", pc(f.dividend_yield, 2)], ["5-year average yield", pc(f.five_year_avg_yield, 2)], ["Payout ratio", pc(f.payout_ratio, 0)]]));
      fg.push(grp("Analysts (Yahoo consensus)", [["Average target", ccy(f.target_mean, p.currency)],
        ["Target range", ok(f.target_low) ? `${ccy(f.target_low, p.currency, 0)} to ${ccy(f.target_high, p.currency, 0)}` : "—"],
        ["Analysts", ok(f.analysts) ? String(f.analysts) : "—"], ["Rating (1 buy, 5 sell)", n2(f.recommendation_mean, 1)],
        ["Insiders own", pc(f.held_insiders)], ["Institutions own", pc(f.held_institutions, 0)]]));
    } else if (a.kind === "ETF" || a.kind === "Fund") {
      fg.push(grp("Fund", [["Expense ratio", pc(f.expense_ratio, 2)], ["Fund size", cusd(f.fund_assets)], ["Category", esc(p.sector || "—")],
        ["Fund family", esc(p.industry || "—")], ["Dividend yield", pc(f.dividend_yield, 2)], ["P/E of holdings", n2(f.pe, 1)], ["Beta (Yahoo, 3 years)", n2(f.beta_yahoo)]]));
    } else {
      fg.push(grp("Market", [["Market value", cusd(f.market_cap)], ["52-week high", ccy(f.high_52w, p.currency)], ["52-week low", ccy(f.low_52w, p.currency)]]));
    }
    const fh = fg.join("");
    $("#invFund").innerHTML = fh + (a.kind === "Crypto" ? `<p class="card-note" style="grid-column:1/-1;margin:0">Crypto has no earnings, cash flow or dividends,
      so it is judged on price history alone.</p>` : "") || `<div class="state-msg">Yahoo Finance has no fundamentals for ${esc(a.symbol)}.</div>`;
  }

  async function refreshAsset(sym, btn) {
    await busy(btn, async () => {
      try {
        const prev = I.cache[sym];
        I.cache[sym] = { ...(await api(`/api/invest/refresh/${encodeURIComponent(sym)}`, { method: "POST", body: {} })), loadedAt: Date.now() };
        const a = I.cache[sym];
        const moved = prev && prev.last_price !== a.last_price;
        toast(moved ? `${sym} updated: latest close ${ymd(a.as_of)}.` : `${sym} is up to date (last close ${ymd(a.as_of)}).`, "ok");
      } catch (e) { toast(e.message, "err"); }
    });
    if (I.symbol === sym && I.cache[sym]) renderAsset(I.cache[sym]);
  }
  /* Keep "updated X min ago" current while the page is open. */
  setInterval(() => document.querySelectorAll("[data-ago]").forEach((el) => (el.textContent = ago(Number(el.dataset.ago)))), 30000);

  /* ---------------------------------------------------------------- portfolio: holdings */
  const holds = () => I.port.holdings;
  const total = () => holds().reduce((t, h) => t + (Number(h.weight) || 0), 0);

  function save() {
    clearTimeout(I.saveTimer);
    I.saveTimer = setTimeout(async () => {
      try { await api("/api/invest/portfolio", { method: "PUT", body: I.port }); }
      catch (e) { toast(`Could not save the portfolio plan: ${e.message}`, "err"); }
    }, 500);
  }

  function addHolding(r) {
    const sym = r.symbol.toUpperCase();
    if (holds().some((h) => h.symbol === sym)) { toast(`${sym} is already in the plan.`); return; }
    if (holds().length >= 25) { toast("A plan can hold up to 25 assets.", "err"); return; }
    const left = Math.max(0, Math.round((100 - total()) * 10) / 10);
    holds().push({ symbol: sym, name: r.name || sym, type: r.type || "", weight: left });
    save(); renderHoldings();
    if (I.tab === "research" && I.cache[I.symbol]) renderAsset(I.cache[I.symbol]);
    toast(left ? `Added ${sym} at ${left}%.` : `Added ${sym} at 0%. Set its weight on the Portfolio plan tab.`, "ok");
  }

  function renderHoldings() {
    if (!I.port) return;
    const h = holds();
    $("#invCount").textContent = h.length ? ` ${h.length}` : "";
    $("#holdTable").innerHTML = `<thead><tr><th>Holding</th><th class="num">Target weight</th><th class="num"><span class="sr-only">Actions</span></th></tr></thead><tbody>` +
      (h.length ? h.map((x, i) => `<tr><td><div class="hold-cell">${logo(x.symbol)}<div><div class="cell-name"><button class="link-btn" type="button" data-analyze="${esc(x.symbol)}" style="margin:0;color:inherit">${esc(x.symbol)}</button></div>
          <div class="cell-sub">${esc(x.name)}${x.type ? " · " + esc(x.type) : ""}</div></div></div></td>
        <td class="num"><span class="w-wrap"><input class="w-input" type="number" min="0" max="100" step="any" inputmode="decimal" value="${x.weight}" data-w="${i}"
          aria-label="Target weight for ${esc(x.symbol)} in percent"><span class="muted">%</span></span></td>
        <td><div class="actions"><button class="btn sm ghost" type="button" data-rm="${i}" aria-label="Remove ${esc(x.symbol)}">${ic("trash")}<span>Remove</span></button></div></td></tr>`).join("")
        : `<tr><td colspan="3" class="empty">No holdings yet. Search above, or analyze an asset on the Research tab and choose "Add to portfolio plan".</td></tr>`) + "</tbody>";
    renderTotal();
  }
  function renderTotal() {
    const t = Math.round(total() * 100) / 100, good = Math.abs(t - 100) <= 0.5;
    $("#wTotal").innerHTML = holds().length ? `<span>Total <b class="${good ? "up" : "down"}">${num(t, t % 1 ? 1 : 0)}%</b></span>
      <span class="${good ? "muted" : "down"}">${good ? `${ic("check")} Weights add up to 100%` : `${ic("alert")} Weights must add up to 100%`}</span>` : "";
    $("#eqWeights").disabled = holds().length < 2;
  }

  /* ---------------------------------------------------------------- portfolio: settings form */
  const pf = () => $("#planForm");
  function fillForm() {
    const s = I.port.settings, f = pf();
    const now = new Date().getFullYear();
    $("#planStart").innerHTML = `<option value="max">Earliest shared history</option>` +
      Array.from({ length: now - 1994 }, (_, i) => now - 2 - i).map((y) => `<option value="${y}">${y}</option>`).join("");
    for (const [k, v] of Object.entries(s)) if (f.elements[k]) f.elements[k].value = v;
    $("#customFields").hidden = s.assumption !== "custom";
  }
  function readForm() {
    const f = pf(), s = { ...I.port.settings };
    for (const k of Object.keys(s)) {
      const el = f.elements[k];
      if (!el) continue;
      s[k] = el.type === "number" ? (el.value === "" ? 0 : Number(el.value)) : el.value;
    }
    return s;
  }

  async function runPlan(btn) {
    const msg = $("#planMsg");
    msg.textContent = ""; msg.className = "form-msg";
    if (!holds().length) { msg.textContent = "Add at least one holding first."; msg.className = "form-msg err"; $("#holdQ").focus(); return; }
    if (Math.abs(total() - 100) > 0.5) { msg.textContent = `Weights add up to ${num(total(), 1)}%. Make them 100% (or use Equal weights).`; msg.className = "form-msg err"; return; }
    I.port.settings = readForm(); save();
    $("#planOut").innerHTML = `<div class="kpis">${skKpis(6)}</div><div class="card"><div class="chart tall">${skBlock()}</div></div>`;
    await busy(btn, async () => {
      try { I.plan = await api("/api/invest/plan", { method: "POST", body: { holdings: holds(), ...I.port.settings } }); I.planErr = null; }
      catch (e) { I.plan = null; I.planErr = e.message; }
    });
    renderPlan();
    $("#planOut").scrollIntoView({ block: "start" });
  }

  /* ---------------------------------------------------------------- portfolio: results */
  function renderPlan() {
    const out = $("#planOut");
    if (I.planErr) { out.innerHTML = `<div class="card">${errorState(I.planErr, "invplan")}</div>`; return; }
    const r = I.plan;
    if (!r) { out.innerHTML = ""; return; }
    const st = r.settings, sm = r.summary, bs = r.bench_summary, ps = r.portfolio_stats, pr = r.projection;
    const every = FREQ_WORD[st.frequency];
    const plan = `${usd(st.initial, 0)} to start, then ${usd(st.amount, 0)} every ${every}${st.step_up ? `, raised ${pc(st.step_up, 0)} a year` : ""}`;
    const diff = sm.value - bs.value;
    const real = (k) => pr.final_real[k];

    out.innerHTML = `
      ${r.warnings.length ? `<div class="banner" role="note">${ic("alert", "")}<div class="banner-text">${r.warnings.map((w) => `<span>${esc(w)}</span>`).join("")}</div></div>` : ""}
      <div class="section-head"><h2>Backtest: this plan since ${ym(r.start)}</h2><p>${esc(plan)}. Bought at each close, dividends reinvested.</p></div>
      <div class="kpis">
        ${kpi("Value now", usd(sm.value, 0), `From ${usd(sm.invested, 0)} put in`, "", "lead")}
        ${kpi("Profit", susd(sm.gain, 0), `${spc(sm.gain_pct, 0)} on your money, ${xx(sm.multiple)}`, cls(sm.gain))}
        ${kpi("Yearly return on your money", pc(sm.irr), `Time-weighted ${pc(sm.twr)} a year`, cls(sm.irr))}
        ${kpi("Worst fall", pc(sm.max_drawdown, 0), `Largest drop ${usd(Math.abs(sm.max_drop_usd), 0)}`, "down")}
        ${kpi("Months below what you put in", `${sm.months_below_invested} of ${sm.months}`, sm.worst_vs_invested < 0 ? `Worst ${usd(sm.worst_vs_invested, 0)} on ${ym(sm.worst_vs_invested_date)}` : "Never below")}
        ${kpi("Same plan in the S&P 500", usd(bs.value, 0), `This portfolio ${diff >= 0 ? "ahead by" : "behind by"} ${usd(Math.abs(diff), 0)}; ${pc(bs.irr)} a year`)}
      </div>
      <div class="card">
        <div class="card-head"><h3>Portfolio value</h3><div class="legend">${legend([{ name: "This portfolio", color: COL.asset }, { name: "Same plan in the S&P 500", color: COL.bench }, { name: "Money put in", color: COL.invested, dash: true }])}</div>
          <label class="toggle"><input type="checkbox" id="planLog">Log scale</label></div>
        <div class="chart tall" id="planChart"></div>
      </div>
      <div class="grid-2">
        <div class="card">
          <div class="card-head"><h3>Year by year</h3><span class="card-note">Market gain = change in value not from your deposits</span></div>
          <div class="table-wrap scroll"><table class="table" id="planYears"></table></div>
        </div>
        <div class="card">
          <div class="card-head"><h3>Portfolio statistics</h3><span class="card-note">Time-weighted, ${ym(r.start)} to ${ym(r.end)}</span></div>
          <div class="stats-grid">${[["Yearly return (CAGR)", pc(ps.cagr)], ["Volatility", pc(ps.volatility)], ["Sharpe ratio", n2(ps.sharpe)],
            ["Sortino ratio", n2(ps.sortino)], ["Max drawdown", pc(ps.max_drawdown)], ["Time to recover", dur(ps.recovery_days)],
            ["Best year", spc(ps.best_year)], ["Worst year", spc(ps.worst_year)], ["Years up", pc(ps.years_positive, 0)],
            ["Beta vs S&P 500", n2(ps.beta)], ["Correlation with S&P 500", n2(ps.correlation)], ["Worst month", spc(ps.worst_month)]]
            .map(([k, v]) => `<div class="stat"><span>${k}</span><span>${v}</span></div>`).join("")}</div>
          <div class="card-head sub"><h3>Holdings over the same period</h3></div>
          <div class="table-wrap"><table class="table">
            <thead><tr><th>Holding</th><th class="num">Weight</th><th class="num">A year</th><th class="num">Volatility</th><th class="num">Worst fall</th><th>Data from</th></tr></thead>
            <tbody>${r.assets.map((x) => `<tr><td><div class="cell-name">${esc(x.symbol)}</div><div class="cell-sub">${esc(x.name)}</div></td>
              <td class="num">${pc(x.weight, 0)}</td><td class="num ${cls(x.cagr)}">${pc(x.cagr)}</td><td class="num">${pc(x.volatility)}</td>
              <td class="num down">${pc(x.max_drawdown, 0)}</td><td class="mono">${ym(x.history_from)}</td></tr>`).join("")}</tbody></table></div>
          ${r.correlation ? `<div class="card-head sub"><h3>How the holdings move together</h3><span class="card-note">Monthly correlation: 1 = in step, 0 = unrelated</span></div>
            <div class="table-wrap"><table class="table corr"><thead><tr><th></th>${r.correlation.symbols.map((s) => `<th class="num">${esc(s)}</th>`).join("")}</tr></thead>
            <tbody>${r.correlation.matrix.map((row, i) => `<tr><th scope="row">${esc(r.correlation.symbols[i])}</th>${row.map((v) =>
              `<td class="cell" style="--c:${v >= 0 ? COL.bench : C.down};--a:${Math.round(Math.abs(v) * 40)}%">${n2(v)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>` : ""}
          <p class="card-note" style="margin:12px 0 0">The backtest starts ${ym(r.start)} because ${esc(r.start_reason)}.</p>
        </div>
      </div>

      <div class="section-head"><h2>Projection: the next ${pr.years} years</h2>
        <p>${num(pr.sims, 0)} simulated futures, ${pr.assumption === "historical" ? "built from 12-month blocks of this portfolio's own history" : `${pc(I.port.settings.exp_return / 100)} a year median, ${pc(I.port.settings.exp_vol / 100, 0)} volatility`}. Same deposits as above, starting today.</p></div>
      <div class="kpis">
        ${kpi("Middle outcome", usd(pr.final.p50, 0), `${usd(real("p50"), 0)} in today's money`, "", "lead")}
        ${kpi("Weak outcome (1 in 10 worse)", usd(pr.final.p10, 0), `${usd(real("p10"), 0)} in today's money`)}
        ${kpi("Strong outcome (1 in 10 better)", usd(pr.final.p90, 0), `${usd(real("p90"), 0)} in today's money`)}
        ${kpi("You put in", usd(pr.invested, 0), `${pr.years} years of deposits`)}
        ${kpi("Chance of ending below that", pc(pr.prob_loss, 0), `Chance of doubling it ${pc(pr.prob_double, 0)}`, pr.prob_loss > 0.1 ? "down" : "")}
        ${kpi("Middle yearly return", pc(pr.annual_return.p50), `Range ${pc(pr.annual_return.p10)} to ${pc(pr.annual_return.p90)}`)}
      </div>
      <div class="card">
        <div class="card-head"><h3>Range of outcomes</h3><div class="legend">${legend([{ name: "Strong (90th percentile)", color: C.up, dash: true },
          { name: "Middle (median)", color: COL.asset }, { name: "Weak (10th percentile)", color: COL.warn, dash: true }, { name: "Money put in", color: COL.invested, dash: true }])}</div>
          <label class="toggle"><input type="checkbox" id="projReal">In today's money</label></div>
        <div class="chart tall" id="projChart"></div>
        ${pr.goal ? goalBox(pr.goal, st) : ""}
      </div>
      <div class="card">
        <div class="card-head"><h3>Milestones</h3><span class="card-note">Nominal dollars, with today's money in grey</span></div>
        <div class="table-wrap"><table class="table">
          <thead><tr><th>After</th><th class="num">Put in</th><th class="num">Weak</th><th class="num">Middle</th><th class="num">Strong</th><th class="num">Middle, today's money</th></tr></thead>
          <tbody>${pr.band.filter((b, i) => b.year % 5 === 0 || b.year === 1 || i === pr.band.length - 1).map((b) => `<tr><td>${b.year} year${b.year === 1 ? "" : "s"}</td>
            <td class="num">${usd(b.invested, 0)}</td><td class="num">${usd(b.p10, 0)}</td><td class="num">${usd(b.p50, 0)}</td><td class="num">${usd(b.p90, 0)}</td>
            <td class="num muted">${usd(b.r50, 0)}</td></tr>`).join("")}</tbody></table></div>
      </div>`;

    const drawValue = () => lineChart("planChart", [
      { data: r.series.invested, color: COL.invested, dash: true, width: 1 },
      { data: r.series.bench, color: COL.bench },
      { data: r.series.value, color: COL.asset },
    ], { log: $("#planLog").checked });
    const drawProj = () => {
      const rl = $("#projReal").checked, k = (q) => (rl ? "r" : "p") + q;
      const today = new Date().toISOString().slice(0, 10);
      const start = { time: today, value: st.initial };
      const pts = (q) => [start, ...pr.band.map((b) => ({ time: b.time, value: b[k(q)] }))];
      const defl = (b) => (rl ? b.invested / Math.pow(1 + pr.inflation, b.year) : b.invested);
      lineChart("projChart", [
        { data: [start, ...pr.band.map((b) => ({ time: b.time, value: defl(b) }))], color: COL.invested, dash: true, width: 1 },
        { data: pts(90), color: C.up, dash: true },
        { data: pts(10), color: COL.warn, dash: true },
        { data: pts(50), color: COL.asset },
      ]);
    };
    drawValue(); drawProj();
    $("#planLog").addEventListener("change", drawValue);
    $("#projReal").addEventListener("change", drawProj);

    $("#planYears").innerHTML = `<thead><tr><th>Year</th><th class="num">Added</th><th class="num">Market gain</th><th class="num">Value at year end</th><th class="num">Total profit</th></tr></thead><tbody>` +
      r.yearly.slice().reverse().map((y) => `<tr><td>${y.year}</td><td class="num">${usd(y.added, 0)}</td><td class="num ${cls(y.market_gain)}">${susd(y.market_gain, 0)}</td>
        <td class="num">${usd(y.value, 0)}</td><td class="num ${cls(y.total_gain)}">${susd(y.total_gain, 0)}</td></tr>`).join("") + "</tbody>";
  }

  function goalBox(g, st) {
    const every = FREQ_WORD[st.frequency];
    return `<div class="card-head sub"><h3>Your goal: ${usd(g.target_today, 0)} in today's money</h3>
        <span class="card-note">${usd(g.target_nominal, 0)} after inflation. With your current plan the chance is <b>${pc(g.probability, 0)}</b>.</span></div>
      <p class="callout">To reach it with your ${usd(st.initial, 0)} start, you would need to put in about this much every ${every}${st.step_up ? ` (raised ${pc(st.step_up, 0)} a year)` : ""}:</p>
      <div class="goal-box">
        ${kpi("Even odds (50%)", usd(g.need_50, 0), `every ${every}`)}
        ${kpi("Good odds (75%)", usd(g.need_75, 0), `every ${every}`)}
        ${kpi("High odds (90%)", usd(g.need_90, 0), `every ${every}`)}
      </div>`;
  }

  /* ---------------------------------------------------------------- events */
  function bind() {
    $("#invBack").addEventListener("click", goBack);
    /* Browser back/forward between the list and an analysis. */
    window.addEventListener("popstate", (e) => {
      if (location.hash !== "#invest") return;
      const s = e.state && e.state.inv;
      if (s) analyze(s, { push: false }); else if (I.symbol) showList();
    });
    searchBox($("#invQ"), $("#invList"), (r) => analyze(r.symbol));
    searchBox($("#holdQ"), $("#holdList"), addHolding);
    document.addEventListener("click", (e) => {
      const t = e.target.closest("button");
      if (!t || !t.closest("#view-invest")) return;
      if (t.dataset.invtab) setTab(t.dataset.invtab);
      else if (t.dataset.analyze) analyze(t.dataset.analyze);
      else if (t.dataset.refresh) refreshAsset(t.dataset.refresh, t);
      else if (t.dataset.letter) { I.dirLetter = t.dataset.letter; renderDirectory(); }
      else if (t.dataset.dirtype) { I.dirType = t.dataset.dirtype; renderDirectory(); }
      else if (t.dataset.dirby) { I.dirBy = t.dataset.dirby; renderDirectory(); }
      else if (t.dataset.retry === "invdir") { I.dirErr = null; renderDirectory(); loadDirectory(); }
      else if (t.dataset.toptype) {
        I.topType = t.dataset.toptype; I.topSort = { key: "score", dir: -1 };
        if (I.topExpanded && I.topType !== "Fav" && !I.topAll[I.topType]) loadAll(I.topType);
        renderTop10();
      }
      else if (t.dataset.topmore) {
        I.topExpanded = !I.topExpanded; I.topSort = { key: "score", dir: -1 };
        if (I.topExpanded && !I.topAll[I.topType]) loadAll(I.topType);
        renderTop10();
        if (!I.topExpanded) $("#invStart").scrollIntoView({ block: "start" });
      }
      else if (t.dataset.sort) {
        const k = t.dataset.sort;
        I.topSort = I.topSort.key === k ? { key: k, dir: -I.topSort.dir } : { key: k, dir: k === "symbol" || k === "volatility" ? 1 : -1 };
        renderTop10();
      }
      else if (t.dataset.fav) toggleFav(t.dataset.fav);
      else if (t.dataset.retry === "invtop") { I.topErr = null; I.top = null; renderTop10(); loadTop(); }
      else if (t.dataset.addport) {
        const a = I.cache[t.dataset.addport];
        addHolding({ symbol: a.symbol, name: a.profile.name, type: a.kind });
      } else if (t.dataset.rm != null) {
        holds().splice(Number(t.dataset.rm), 1); save(); renderHoldings();
      } else if (t.dataset.retry === "invplan") runPlan($("#planRun"));
    });
    $("#holdTable").addEventListener("input", (e) => {
      const i = e.target.dataset.w;
      if (i == null) return;
      holds()[i].weight = Math.max(0, Math.min(100, Number(e.target.value) || 0));
      renderTotal(); save();
    });
    $("#eqWeights").addEventListener("click", () => {
      const n = holds().length, base = Math.floor(1000 / n) / 10;
      holds().forEach((h, i) => (h.weight = i === 0 ? Math.round((100 - base * (n - 1)) * 10) / 10 : base));
      save(); renderHoldings();
    });
    $("#invLog").addEventListener("change", () => I.symbol && I.cache[I.symbol] && renderAsset(I.cache[I.symbol]));
    pf().addEventListener("submit", (e) => { e.preventDefault(); runPlan($("#planRun")); });
    pf().addEventListener("change", () => {
      $("#customFields").hidden = pf().elements.assumption.value !== "custom";
      I.port.settings = readForm(); save();
    });
  }

  async function show() {
    if (!I.booted) {
      I.booted = true;
      bind();
      renderStart();
      loadDirectory();
      loadTop();
      loadFavs();
      try { I.port = await api("/api/invest/portfolio"); }
      catch (e) { I.port = { holdings: [], settings: {} }; toast(`Could not load the saved portfolio plan: ${e.message}`, "err"); }
      fillForm();
      renderHoldings();
    }
    setTab(I.tab);
  }

  return { show };
})();
