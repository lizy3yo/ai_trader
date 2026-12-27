"use strict";
/* Trade by hand page: reads static/byhand.json (built by tools/dashboard_byhand.py). Shows results only, places no trades.
   Uses the helpers from app.js ($, esc, num, usd, susd, C, tok, errorState). */

window.ByHand = (() => {
  const B = { data: null, key: null, frame: "1h", trade: 0, market: "Y", side: "buy", view: "near" };
  const MN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const LONG = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  const MK = { Y: "All three", G: "Gold", B: "Bitcoin", E: "Ethereum" };
  const L1 = tok("info"), L2 = tok("warn");
  const S0 = () => { const s = B.data.find((q) => q.key === B.key); return s.frames ? { ...s, ...s.frames[B.frame] } : s; };
  const list = (s) => (s.guide ? s.guide[B.side].items : s.trades);
  const p0 = (v) => num(v, v < 10000 ? 1 : 0);
  const buttons = (el, list, attr, now) => { $(el).innerHTML = list.map(([k, t]) => `<button type="button" data-${attr}="${k}" aria-pressed="${String(k) === String(now)}">${esc(t)}</button>`).join(""); };

  /* close-up of a guide example: from the pullback (or a recent crossover) to a few candles after the signal */
  function near(t) {
    const cr = t.cross, a = Math.max(0, Math.min(Math.min(t.mark ?? t.sig, t.sig - 1) - 12, cr >= 0 && cr > t.sig - 32 ? cr - 2 : t.sig)), e = Math.min(t.c.length, Math.max(t.sig + 7, cr > t.sig ? cr + 4 : 0));
    return { ...t, c: t.c.slice(a, e), cross: cr - a, sig: t.sig - a, ent: t.ent - a, mark: t.mark == null ? null : t.mark - a, out: Math.min(t.out, e - 1) - a, open: t.out >= e };
  }

  function drawTrade() {
    const t0 = list(S0())[B.trade], t = t0.checks && B.view === "near" ? near(t0) : t0, c = t.c, plain = t.checks && t.skip,   /* plain: a skipped signal of the guide, drawn without entry, stop and target */
       x0 = 10, W = 750, top = 46, bot = 400;
    let hi = Math.max(plain ? -Infinity : t.stop, ...c.map((q) => Math.max(q[1], q[4]))), lo = Math.min(plain ? Infinity : t.stop, ...c.map((q) => Math.min(q[2], q[4])));
    const inside = (v) => v <= hi && v >= lo;
    if (c.every((q) => q[5] > lo - (hi - lo) * 0.4 && q[5] < hi + (hi - lo) * 0.4)) { hi = Math.max(hi, ...c.map((q) => q[5])); lo = Math.min(lo, ...c.map((q) => q[5])); }
    if (!plain && t.target != null && Math.max(hi, t.target) - Math.min(lo, t.target) < (t === t0 ? 1.7 : 1.2) * (hi - lo)) { hi = Math.max(hi, t.target); lo = Math.min(lo, t.target); }
    const y = (v) => bot - ((v - lo) / (hi - lo)) * (bot - top), st = W / c.length, x = (i) => x0 + st * (i + 0.5), end = x(t.out) + st / 2;
    let h = `<defs><clipPath id="bhClip"><rect x="${x0}" y="${top - 6}" width="${W}" height="${bot - top + 12}"/></clipPath></defs><g clip-path="url(#bhClip)">`;
    const line = (j, col) => `<polyline fill="none" stroke="${col}" stroke-width="1.8" points="${c.map((q, i) => x(i) + "," + y(q[j])).join(" ")}"/>`;
    if (t.cross != null) {
      const z = c.map((q, i) => [x(i), q]).slice(Math.max(0, t.cross));   /* below 0: the crossover came before the drawn candles */
      h += `<polygon fill="${L1}" opacity="0.12" points="${z.map((q) => q[0] + "," + y(q[1][4])).join(" ")} ${z.reverse().map((q) => q[0] + "," + y(q[1][5])).join(" ")}"/>`;
      if (t.cross >= 0) h += `<line x1="${x(t.cross)}" x2="${x(t.cross)}" y1="${top}" y2="${bot}" stroke="${C.subtle}" stroke-dasharray="2 4"/>`;
    }
    const from = t.cross != null ? t.sig - (t.back || 1) : t.sig;
    h += `<rect x="${x(from) - st / 2}" y="${top - 6}" width="${st * (t.sig - from + 1)}" height="${bot - top + 12}" fill="${L1}" opacity="0.18"/>`;
    /* candles that closed on the wrong side of the 20 line before the signal, numbered (the "your rule" page) */
    (t.past || []).forEach((i, n) => { h += `<rect x="${x(i) - st / 2}" y="${top - 6}" width="${st}" height="${bot - top + 12}" fill="${L2}" opacity="0.22"/><text x="${x(i)}" y="${bot}" text-anchor="middle">${n + 1}</text>`; });
    if (t.label) h += `<rect x="${x(t.mark) - st / 2}" y="${top - 6}" width="${st}" height="${bot - top + 12}" fill="${C.down}" opacity="0.38"/>`;
    h += line(4, L1) + line(5, L2);
    const lvl = (v, col) => `<line x1="${x(t.sig) + st / 2}" x2="${end}" y1="${y(v)}" y2="${y(v)}" stroke="${col}" stroke-width="1.5" stroke-dasharray="5 3"/>`;
    if (!plain) h += lvl(t.stop, C.down) + lvl(t.entry, C.subtle) + (t.target != null && inside(t.target) ? lvl(t.target, C.up) : "");
    c.forEach((q, i) => {
      const col = q[3] >= q[0] ? C.up : C.down, a = y(Math.max(q[0], q[3])), b = y(Math.min(q[0], q[3]));
      h += `<line x1="${x(i)}" x2="${x(i)}" y1="${y(q[1])}" y2="${y(q[2])}" stroke="${col}"/><rect x="${x(i) - st * 0.34}" y="${a}" width="${st * 0.68}" height="${Math.max(1.5, b - a)}" fill="${col}"/>`;
    });
    h += "</g>";
    if (t.label) h += `<text x="${Math.min(W - 60, Math.max(70, x(t.mark)))}" y="${bot + 22}" text-anchor="middle">${esc(t.label)}</text>`;
    const dot = (i, v, col) => `<circle cx="${i}" cy="${y(Math.min(hi, Math.max(lo, v)))}" r="5" fill="${col}" stroke="${tok("ink")}"/>`;
    if (!plain) h += dot(x(t.ent) - st / 2, t.entry, L1) + (t.open ? "" : dot(x(t.out), t.exit, t.r > 0 ? C.up : C.down));
    if (t.cross != null && t.cross >= 0) h += `<text class="q" x="${Math.max(40, x(t.cross))}" y="${t.checks && Math.abs(x(t.cross) - x(t.sig)) < 110 ? top - 34 : top - 18}" text-anchor="middle">Crossover</text>`;
    h += `<text x="${x(from) + (st * (t.sig - from)) / 2}" y="${top - 18}" text-anchor="middle">${t.skip ? "Skip this signal" : t.tag ? t.tag : t.cross != null ? "Pullback + signal" : "Signal candle"}</text>`;
    /* labels on the right, pushed apart when two prices are close together */
    const lab = plain ? [] : [[t.entry, `${t.d > 0 ? "Buy" : "Sell"} ${p0(t.entry)}`], [t.stop, `Stop ${p0(t.stop)}`]];
    if (!plain && t.target != null && inside(t.target)) lab.push([t.target, `Target ${p0(t.target)}`]);
    lab.sort((a, b) => b[0] - a[0]);
    let last = -99;
    lab.forEach(([v, s1]) => { last = Math.max(y(v) + 4, last + 16); h += `<text x="${x0 + W + 8}" y="${last}">${s1}</text>`; });
    if (!plain && t.target != null && !inside(t.target)) h += `<text class="q" x="896" text-anchor="end" y="${t.d > 0 ? top - 18 : bot + 18}">Target ${p0(t.target)} (off chart)</text>`;
    $("#bhChart").innerHTML = h;
    $("#bhLegend").innerHTML = [[L1, t.lines[0]], [L2, t.lines[1] + (t.checks && !c.some((q) => inside(q[5])) ? " (outside this view)" : "")]].map(([c1, n]) => `<span><i style="background:${c1}"></i>${esc(n)}</span>`).join("") + (t.past ? `<span>Numbers: candles that closed past the 20 line</span>` : "");
    $("#bhText").textContent = t.text;
  }

  /* "Take it or skip it": the page elements are made here, so an open dashboard only needs a refresh */
  function guideDom() {
    if ($("#bhPick")) return;
    const card = $("#bhTrades").closest(".card"), svg = card.querySelector(".bh-scroll");
    svg.insertAdjacentHTML("beforebegin", `<div id="bhPick"></div>`);
    $("#bhText").insertAdjacentHTML("afterend", `<div id="bhMore"></div>`);
  }

  function chart4(t) {
    const c = t.c4, W = 520, top = 10, bot = 210, st = W / c.length;
    const v = c.flatMap((q) => [q[1], q[2], q[4], q[5], q[6]]), hi = Math.max(...v), lo = Math.min(...v), y = (p) => bot - ((p - lo) / (hi - lo)) * (bot - top), x = (i) => st * (i + 0.5);
    const line = (j, col, w) => `<polyline fill="none" stroke="${col}" stroke-width="${w}" points="${c.map((q, i) => x(i) + "," + y(q[j])).join(" ")}"/>`;
    return `<svg class="bh-c4" viewBox="0 0 ${W} 220" role="img" aria-label="4h chart when the signal came">` + c.map((q, i) => { const col = q[3] >= q[0] ? C.up : C.down, a = y(Math.max(q[0], q[3])), b = y(Math.min(q[0], q[3])); return `<line x1="${x(i)}" x2="${x(i)}" y1="${y(q[1])}" y2="${y(q[2])}" stroke="${col}"/><rect x="${x(i) - st * 0.34}" y="${a}" width="${st * 0.68}" height="${Math.max(1.5, b - a)}" fill="${col}"/>`; }).join("")
      + line(4, L1, 1.8) + line(5, L2, 1.8) + line(6, tok("ink"), 2.4) + "</svg>";
  }

  function drawGuide(g) {
    guideDom();
    const card = $("#bhTrades").closest(".card"), h3 = card.querySelector("h3");
    $("#bhPick").hidden = $("#bhMore").hidden = !g;
    h3.textContent = g ? "Take it or skip it?" : "Real trades from the test";
    if (!g) return;
    const s = g[B.side], t = s.items[B.trade], q = t.c4[t.c4.length - 1], up = q[3] > q[6], fast = q[4] > q[5];
    buttons("#bhTrades", [["buy", "Buys"], ["sell", "Sells"]], "bhside", B.side);
    const row = (take, title) => `<div class="bh-row"><span class="bh-k ${take ? "up" : "down"}">${title}</span><div class="bh-chips">${s.items.map((v, i) => (v.take === take ? `<button type="button" data-bhtrade="${i}" aria-pressed="${i === B.trade}">${esc(v.name)}</button>` : "")).join("")}</div></div>`;
    $("#bhPick").innerHTML = row(true, "Take it") + row(false, "Skip it") + `<div class="bh-row"><span class="bh-k">Chart</span><div class="bh-chips">${[["near", "Close-up"], ["all", "What happened after"]].map(([k, n]) => `<button type="button" data-bhview="${k}" aria-pressed="${B.view === k}">${n}</button>`).join("")}</div></div>` + `<p class="bh-why ${t.take ? "up" : "down"}"><b>${t.take ? "Take it." : "Skip it."}</b> ${esc(t.why)}</p>`;
    const side = up === fast ? `Price and the 20 line are both ${up ? "above" : "below"}, so only ${up ? "buys" : "sells"} are allowed.` : `Price is ${up ? "above" : "below"} the 200, but the 20 line is ${fast ? "above" : "below"} the 50. They disagree, so no trades.`;
    $("#bhMore").innerHTML = `<div class="bh-two"><div><h4>Checklist for this ${B.side}</h4><ul class="bh-check">${s.rules.map((r, i) => { const v = t.checks[i]; return `<li class="${v == null ? "none" : v ? "up" : "down"}"><span aria-hidden="true">${v == null ? "·" : v ? "✓" : "✗"}</span><span>${esc(r)}${v == null ? " (counts only after the crossover)" : v ? "" : " <b>(no)</b>"}</span></li>`; }).join("")}</ul></div>`
      + `<div><h4>The 4h chart at that moment</h4>${chart4(t)}<div class="bh-lg"><span><i style="background:${L1}"></i>20 EMA</span><span><i style="background:${L2}"></i>50 EMA</span><span><i style="background:${tok("ink")}"></i>200 EMA</span></div><p>${side}</p></div></div>`
      + `<h4>What each kind of pullback earned in the test</h4><div class="table-wrap"><table class="table"><thead><tr><th scope="col">The pullback candle</th><th scope="col" class="num">Trades</th><th scope="col" class="num">Won</th><th scope="col" class="num">Average trade at $750</th><th scope="col" class="num">Total</th></tr></thead><tbody>${g.types.map((r, i) => `<tr${i ? "" : ' class="bh-now"'}><td>${esc(r[0])}</td><td class="num">${num(r[1], 0)}</td><td class="num">${r[2]}%</td><td class="num ${r[3] > 0 ? "up" : "down"}">${susd(r[3], 0)}</td><td class="num ${r[4] > 0 ? "up" : "down"}">${susd(r[4], 0)}</td></tr>`).join("")}</tbody></table></div>`
      + `<p class="card-note bh-foot bh-gap">Trades really taken, one at a time. All three made money, so take all three. The groups are small, so do not drop one because of these numbers.</p>`
      + `<h4>What each mistake earned in the test</h4><div class="table-wrap"><table class="table"><thead><tr><th scope="col">Signals where</th><th scope="col" class="num">How many</th><th scope="col" class="num">Won</th><th scope="col" class="num">Average trade at $750</th></tr></thead><tbody>${g.stats.map((r, i) => `<tr${i ? "" : ' class="bh-now"'}><td>${esc(r[0])}</td><td class="num">${num(r[1], 0)}</td><td class="num">${r[2]}%</td><td class="num ${r[3] > 0 ? "up" : "down"}">${susd(r[3], 0)}</td></tr>`).join("")}</tbody></table></div>`
      + `<p class="card-note bh-foot">Every signal, also those that came while another trade was open. Buys and sells together, March 2015 to November 2026. In each row only that one rule was broken. The charts are recent examples that fit on one screen.</p>`;
  }

  /* the 4h chart under an example of a tab without the "Take it or skip it" part */
  function drawFour(t) {
    if (!t.c4) return;
    guideDom();
    const q = t.c4[t.c4.length - 1], up = q[3] > q[6], fast = q[4] > q[5];
    $("#bhPick").hidden = true;
    $("#bhMore").hidden = false;
    $("#bhMore").innerHTML = `<div class="bh-one"><div><h4>The 4h chart at that moment</h4>${chart4(t)}<div class="bh-lg"><span><i style="background:${L1}"></i>20 EMA</span><span><i style="background:${L2}"></i>50 EMA</span><span><i style="background:${tok("ink")}"></i>200 EMA</span></div><p>${up === fast ? `Price is ${up ? "above" : "below"} the 200 and the 20 line is ${up ? "above" : "below"} the 50, so only ${up ? "buys" : "sells"} are allowed.` : `Price is ${up ? "above" : "below"} the 200, but the 20 line is ${fast ? "above" : "below"} the 50. They disagree, so no trades.`}</p></div></div>`;
  }

  function drawMonths() {
    const s = S0(), rows = s.months[B.market], first = s.first || 2017, count = s.count?.[B.market];
    const trades = (n) => (n == null ? "" : `<small>${n} trade${n === 1 ? "" : "s"}</small>`);
    const cell = (v, n, extra = "") => (v == null ? `<td class="none">·</td>` : `<td class="${v > 0 ? "up" : v < 0 ? "down" : ""}${extra}" style="--a:${Math.round(Math.min(58, 10 + Math.abs(v) / (extra ? 500 : 110)))}%">${num(v, 0)}${trades(n)}</td>`);
    const all = rows.flatMap((r, i) => r.slice(0, 12).map((v, j) => [v, `${LONG[j]} ${first + i}`])).filter((q) => q[0] != null).sort((a, b) => b[0] - a[0]);
    const yr = rows.map((r, i) => [r[12], first + i]).sort((a, b) => b[0] - a[0]), z = all.length - 1, w = yr.length - 1;
    $("#bhBest").textContent = `${s.notes ? s.notes[B.market] + " " : ""}Best month: ${all[0][1]}, ${susd(all[0][0], 0)}. Worst month: ${all[z][1]}, ${susd(all[z][0], 0)}. Best year: ${yr[0][1]}, ${susd(yr[0][0], 0)}. Worst year: ${yr[w][1]}, ${susd(yr[w][0], 0)}.`;
    $("#bhMonths").innerHTML = `<caption class="sr-only">Profit in dollars${count ? " and number of trades" : ""} for each month and year</caption><thead><tr><th scope="col">Year</th>${MN.map((m) => `<th scope="col">${m}</th>`).join("")}<th scope="col">Total</th></tr></thead><tbody>`
      + rows.map((r, i) => `<tr><th scope="row">${first + i}</th>${r.map((v, j) => cell(v, count?.[i][j], j === 12 ? " total" : "")).join("")}</tr>`).join("") + "</tbody>";
    const cov = $("#bhCovers");
    if (!cov) return;
    const [head, tail] = [cov.previousSibling, cov.nextSibling];   /* the words around the dates; a tab can bring its own (s.foot) */
    B.foot = B.foot || [head.textContent, tail.textContent];
    head.textContent = s.foot ? s.foot[0] : B.foot[0];
    tail.textContent = s.foot ? s.foot[1] : B.foot[1];
    cov.textContent = s.foot ? "" : `Covers ${s.covers || "January 2017 to November 2026"}.${count ? " A trade counts in the month it closed." : ""}`;
  }

  function drawFrames(frames) {
    $("#bhFrameCard").hidden = !frames;
    if (!frames) return;
    buttons("#bhFrames", Object.keys(frames).map((k) => [k, k]), "bhframe", B.frame);
    const tone = (v) => (/^[-+]/.test(v) ? (v[0] === "-" ? " down" : " up") : "");
    $("#bhFrameTable").innerHTML = `<thead><tr><th scope="col">Chart</th>${["Trades a month", "Winning trades", "Average month", "Middle month", "Worst drop", "$100K passed"].map((t) => `<th scope="col" class="num">${t}</th>`).join("")}</tr></thead><tbody>`
      + Object.entries(frames).map(([k, f]) => `<tr${k === B.frame ? ' class="bh-now"' : ""}><th scope="row">${k}</th>${f.row.map((v) => `<td class="num${tone(v)}">${esc(v)}</td>`).join("")}</tr>`).join("") + "</tbody>";
  }

  /* trading hours in Philippine time with exact dates: US summer time runs from the second Sunday of March to the first Sunday of November */
  function hoursBox(s, now = new Date()) {
    const all = s.guide || s.hours ? "gold" : JSON.stringify(s.rules).includes("US summer") ? "note" : "";
    if (!all) return "";
    const HR = s.hours || { summer: "3:00 PM to 9:45 PM", winter: "4:00 PM to 10:45 PM", note: "The 15m entry candle must close inside these hours. After that, open no new trades. Trades that are already open keep running to their stop or target." };
    const DAY = 864e5, t = new Date(now.getTime() + (HR.night ? 3 : 8) * 36e5)   /* a night that runs past midnight belongs to the day it began: until 5 AM it is still "tonight" */, today = Date.UTC(t.getUTCFullYear(), t.getUTCMonth(), t.getUTCDate()), y0 = t.getUTCFullYear();
    const sunday = (y, m, n) => Date.UTC(y, m, 1 + ((7 - new Date(Date.UTC(y, m, 1)).getUTCDay()) % 7) + 7 * (n - 1));
    const say = (d) => new Date(d).toLocaleDateString("en-US", { timeZone: "UTC", weekday: "long", month: "long", day: "numeric", year: "numeric" });
    const ch = [y0 - 1, y0, y0 + 1, y0 + 2].flatMap((y) => [[sunday(y, 2, 2), true], [sunday(y, 10, 1), false]]);
    const shut = (d) => { const q = new Date(d), w = q.getUTCDay(), m = q.getUTCMonth(), n = q.getUTCDate(); return w === 0 || w === 6 || (HR.closed ? HR.closed.includes(q.toISOString().slice(0, 10)) : (m === 11 && n === 25) || (m === 0 && n === 1)); };
    let next = today;   /* the next day the market trades: weekends, Christmas and New Year's Day are closed for gold; other markets bring their own list */
    while (shut(next)) next += DAY;
    const k = ch.findLastIndex((q) => q[0] <= next), H = (on) => (on ? HR.summer : HR.winter), at = (d) => ch.findLast((q) => q[0] <= d)[1];
    const span = (i) => `${i === k ? "Now" : say(ch[i][0] + DAY)} to ${say(ch[i + 1][0] - 2 * DAY)}`;   /* from the Monday after a change to the Friday before the next one */
    if (all === "note") { const i = ch[k][1] ? k : k + 1; return `<div class="bh-lines bh-hours"><p>US summer time in the hours above means: ${span(i)}.</p></div>`; }
    const line = next === today ? `<b>${HR.night ? "Tonight" : "Today"}, ${say(today)}: enter from ${H(at(today))}.</b>` : `<b>${esc(HR.market || "Gold")} ${HR.night ? "has no trades tonight" : "is closed today"}, ${say(today)}.</b> Next: ${say(next)}, enter from ${H(at(next))}.`;
    return `<div class="bh-lines bh-hours"><h4>When you can enter (Philippine time)</h4><p>${line}</p><div class="table-wrap"><table class="table"><thead><tr><th scope="col">Dates</th><th scope="col">Enter from</th></tr></thead><tbody>`
      + [k, k + 1, k + 2].map((i, n) => `<tr${n ? "" : ' class="bh-now"'}><td>${span(i)}</td><td>${H(ch[i][1])}</td></tr>`).join("")
      + `</tbody></table></div><p>${esc(HR.note)}</p></div>`;
  }

  function render() {
    const s = S0();
    drawFrames(s.frames);
    buttons("#bhTabs", B.data.map((q) => [q.key, q.name]), "bhtab", B.key);
    $("#bhVerdict").innerHTML = `<div class="strat-title">${esc(s.name)} <span class="badge ${s.good ? "ok" : "warn"}">${esc(s.badge)}</span></div><p>${esc(s.verdict)}</p>`;
    $("#bhKpis").innerHTML = s.kpis.map((k, i) => `<div class="kpi${i ? "" : " lead"}"><div class="k">${esc(k[0])}</div><div class="v ${k[3] || ""}">${esc(k[1])}</div><div class="s">${esc(k[2])}</div></div>`).join("");
    $("#bhRules").innerHTML = s.rules.map((r) => `<div><h4>${esc(r[0])}</h4><ol>${r[1].map((v) => `<li>${esc(v)}</li>`).join("")}</ol></div>`).join("");
    document.querySelectorAll("#view-byhand .bh-lines").forEach((q) => q.remove());   /* after the columns, not inside them: a full-width row there keeps an empty column open */
    $("#bhRules").insertAdjacentHTML("afterend", s.lines ? `<div class="bh-lines"><h4>${esc(s.lines.title)}</h4><div class="table-wrap"><table class="table"><thead><tr>${s.lines.head.map((v) => `<th scope="col">${esc(v)}</th>`).join("")}</tr></thead><tbody>${s.lines.rows.map((r) => `<tr><td>${esc(r[0])}</td>${r.slice(1).map((v) => `<td><b class="${v[0] ? "up" : "down"}" aria-hidden="true">${v[0] ? "✓" : "✗"}</b> ${esc(v[1])}</td>`).join("")}</tr>`).join("")}</tbody></table></div><p>${esc(s.lines.note)}</p></div>` : "");
    $("#bhRules").insertAdjacentHTML("afterend", hoursBox(s));
    if (!s.guide) buttons("#bhTrades", s.trades.map((t, i) => [i, t.name]), "bhtrade", B.trade);
    drawGuide(s.guide);
    if (!s.months[B.market]) B.market = Object.keys(s.months)[0];
    buttons("#bhMarkets", Object.entries(s.views || MK).filter(([k]) => s.months[k]), "bhmarket", B.market);
    drawTrade();
    if (!s.guide) drawFour(s.trades[B.trade]);
    drawMonths();
  }

  async function show() {
    if (!B.data) {
      try {
        const r = await fetch("/static/byhand.json");
        if (!r.ok) throw new Error(`Could not load the page data (${r.status})`);
        B.data = await r.json();
        B.key = B.data[0].key;
      } catch (e) { $("#bhVerdict").innerHTML = errorState(e.message, "byhand"); return; }
    }
    render();
  }

  document.addEventListener("click", (e) => {
    const d = e.target.closest("#view-byhand button")?.dataset;
    if (!d || !B.data) return;
    const focus = Object.entries(d)[0];
    if (d.bhtab) { B.key = d.bhtab; B.trade = 0; B.market = "Y"; } else if (d.bhframe) { B.frame = d.bhframe; B.trade = 0; } else if (d.bhtrade) B.trade = Number(d.bhtrade); else if (d.bhview) B.view = d.bhview; else if (d.bhside) { B.side = d.bhside; B.trade = 0; } else if (d.bhmarket) B.market = d.bhmarket; else return;
    render();
    $(`#view-byhand button[data-${focus[0]}="${focus[1]}"]`)?.focus();   /* the buttons were redrawn: keep keyboard focus */
  });
  return { show, hoursBox };
})();
