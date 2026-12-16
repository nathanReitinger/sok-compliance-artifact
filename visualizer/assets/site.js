/* Visualizer of the SoK artifact: a multi-page site.
   Every page is an ordinary .html file. It loads the data it needs (data/*.js, written by the build from the CSV files
   in ../data/) and this script, which fills in <main id="main"> according to <body data-page="..."> and the page's
   address (?id=..., ?q=..., filters, sorting, paging). The whole state of a page is in its address, so the browser's
   Back button returns to exactly the same view, and #section links jump to a section of a page.
   Charts: Highcharts (assets/highcharts/, non-commercial license). The codes-to-themes flows are drawn by sankey(). */
(function () {
  "use strict";
  const main = document.getElementById("main");
  const PAGE = document.body.dataset.page || "";
  const P = new URLSearchParams(location.search);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const enc = encodeURIComponent;
  const UIURL = (h) => (window.UI_PREFS ? window.UI_PREFS.url(h) : h);   // keeps the reader's settings (assets/prefs.js)
  const fmt = (n) => Number(n || 0).toLocaleString("en-US");
  const plural = (n, w, ws) => `${fmt(n)} ${+n === 1 ? w : ws || w + "s"}`;

  // ---------------------------------------------------------------- addresses of the earlier one-page version
  if (PAGE === "overview" && location.hash.startsWith("#/")) {
    const [path, query] = location.hash.slice(2).split("?"), parts = path.split("/").filter(Boolean), qs = query ? "?" + query : "";
    const id = parts[1] ? decodeURIComponent(parts[1]) : "";
    const to = { culling: id ? "culling-record.html?id=" + enc(id) : "culling.html" + qs, coding: "coding.html" + qs, papers: "coding.html",
      paper: "paper.html?id=" + enc(id), questions: "themes.html", question: "question.html?q=" + enc(id), matrix: "codes.html" + qs,
      coders: "coders.html", agreement: "irr.html", expansion: id ? "expansion-paper.html?id=" + enc(id) : "expansion.html" + qs,
      group: "list.html?g=" + enc(id), search: "search.html" + qs }[parts[0]];
    if (to) { location.replace(UIURL(to)); return; }
  }

  // ---------------------------------------------------------------- the pages are opened through a web server
  if (location.protocol === "file:") {
    main.innerHTML = `<h1>Please open these pages through your local web server</h1>
      <div class="path">python3 visualizer/serve.py</div>`;
    return;
  }

  // ---------------------------------------------------------------- data
  const C = window.CULLING, K = window.CODING, M = window.META || {}, X = window.EXPANSION, AG = window.AGREEMENT, FILES = window.FILES, HC = window.Highcharts;
  const G = M.groups || {}, N = M.numbers || {};
  const rowsOf = (cols, rows) => rows.map((r) => { const o = {}; cols.forEach((c, i) => (o[c] = r[i])); return o; });
  const CR = C ? rowsOf(C.cols, C.rows) : [];
  CR.forEach((o) => (o._s = [o.id, o.title, o.doi, o.authors, o.venue, o.year, o.found].join(" ").toLowerCase()));
  const CRid = Object.fromEntries(CR.map((o) => [o.id, o]));
  const PAP = K ? K.papers : [], PAPid = Object.fromEntries(PAP.map((p) => [p.id, p]));
  const DEC = {};
  if (K) K.decisions.forEach((r) => { const o = {}; K.dcols.forEach((c, i) => (o[c] = r[i])); (DEC[o.pid] = DEC[o.pid] || {})[o.q] = o; });
  const QS = K ? K.questions.map((q) => ({ key: q.question_key, section: q.section, label: q["question (Table 1)"], values: q.values, comment: q["comment (Table 1)"], coded: !String(q.coded || "yes").startsWith("no") })) : [];
  const QC = QS.filter((q) => q.coded), NOTCODED = new Set(QS.filter((q) => !q.coded).map((q) => q.key));
  const QLAB = Object.fromEntries(QS.map((q) => [q.key, q.label]));
  const RES = K ? Object.fromEntries(K.resolution.map((r) => [r.question_key, r])) : {};
  const THEMES = K ? K.themes : [], THEMED = new Set(THEMES.map((t) => t.question_key)), MAP = K ? K.mapping : [];
  const FINAL = PAP.filter((p) => p.status.startsWith("final")).sort((a, b) => (+a.appF || 999) - (+b.appF || 999));
  const CODE = "code_as_entered (after a.py normalization)", THEME = "theme (a.py)";
  const mapIdx = {}; MAP.forEach((m) => { (mapIdx[m.question_key] = mapIdx[m.question_key] || {})[m[CODE].toLowerCase()] = m[THEME]; });
  const FIG = (M.figsizes) || {};
  const NC_NOTE = "a quote recorded for reference; not coded, not negotiated, not in any statistic";

  // ---------------------------------------------------------------- helpers
  const ENT = { lt: "<", gt: ">", amp: "&", quot: '"', "#39": "'", "#x27": "'", nbsp: " " };
  const unent = (t) => String(t).replace(/&(lt|gt|amp|quot|#39|#x27|nbsp);/g, (m, e) => ENT[e]);
  const items = (v) => { const s = String(v ?? "").trim(); if (s.startsWith("[")) { try { return JSON.parse(s).map((x) => unent(x)); } catch (e) { /* plain text */ } } return s ? [unent(s)] : []; };
  const showCode = (v) => { const it = items(v); return it.length ? it.map((x) => `<div>${esc(x)}</div>`).join("") : '<span class="muted">—</span>'; };
  const plainCode = (v) => items(v).join("; ");
  const themesOf = (d) => (d && d.themes ? d.themes.split(" | ").filter(Boolean) : []);
  const codedOf = (o) => (o.adv && o.adv.startsWith("yes") ? o.adv.split(" ")[2] : "");
  const cmp = (a, b) => (a < b ? -1 : a > b ? 1 : 0);
  const idKey = (id) => [String(id).replace(/\d+/g, ""), parseInt(String(id).replace(/\D/g, ""), 10) || 0];
  const cmpId = (a, b) => { const x = idKey(a), y = idKey(b); return cmp(x[0], y[0]) || x[1] - y[1]; };
  const reEsc = (t) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const hl = (text, toks) => { let s = esc(text); toks.filter((t) => /^[\w.-]{2,}$/.test(t)).forEach((t) => { s = s.replace(new RegExp(`(${reEsc(t)})(?![^<]*>)`, "gi"), "<mark>$1</mark>"); }); return s; };
  const rootPx = () => parseFloat(getComputedStyle(document.documentElement).fontSize) || 16;
  const uiFont = () => getComputedStyle(document.documentElement).getPropertyValue("--font-ui").trim() || "sans-serif";
  function resLabel(how, who) {
    const m = { "agreed": "agreed", "consensus = one coder's answer": who ? `agreed with ${who}` : "agreed with one coder",
      "consensus = both coders' answers combined": "combined both codes", "consensus = revised answer": "revised in negotiation",
      "agreed; consensus edited": "agreed, then edited", "left unresolved (field not used in analysis)": "left unresolved (not analyzed)" };
    return m[how] || how || "";
  }
  const L = { paper: (id) => "paper.html?id=" + enc(id), cull: (id) => "culling-record.html?id=" + enc(id), q: (k) => "question.html?q=" + enc(k),
    list: (g) => "list.html?g=" + enc(g), xp: (id) => "expansion-paper.html?id=" + enc(id) };
  // an address on this site with the given parameters (empty ones left out)
  const addr = (page, params, hash) => { const s = new URLSearchParams(); Object.entries(params || {}).forEach(([k, v]) => { if (v !== "" && v != null && v !== false) s.set(k, String(v)); }); const t = s.toString(); return page + (t ? "?" + t : "") + (hash || ""); };

  // ---------------------------------------------------------------- tags
  const urlLink = (u) => (/^https?:\/\//i.test(String(u || "")) ? `<a href="${esc(u)}" rel="noreferrer noopener">${esc(u)}</a>` : esc(u || "—"));
  const tipBtn = (text, label) => `<button type="button" class="tipbtn" data-tip="${esc(text)}" aria-label="${esc((label || "About this") + ": " + text)}">i</button>`;
  const chip = (cls, html, title) => `<span class="chip ${cls}"${title ? ` title="${esc(title)}"` : ""}>${html}</span>`;
  const voteClass = (v) => (v === "relevant" ? "yes" : v === "not relevant" ? "no" : v === "not a paper" ? "nap" : "plain");
  const voteSym = (v) => (v === "relevant" ? "✓" : v === "not relevant" ? "✗" : v === "not a paper" ? "⊘" : "?");
  function voteChips(s) {
    if (!s) return '<span class="muted">—</span>';
    return s.split("; ").map((x) => {
      const rv = /^(Coder [A-F]): (.*) -> (.*)$/.exec(x), m = /^(Coder [A-F]|[^:]+): (.*)$/.exec(x);
      if (rv) return chip(voteClass(rv[3]), `${esc(rv[1].replace("Coder ", ""))} ${voteSym(rv[2])}→${voteSym(rv[3])}`, `${rv[1]}: ${rv[2]} → ${rv[3]}`);
      return m ? chip(voteClass(m[2]), `${esc(m[1].replace("Coder ", ""))} ${voteSym(m[2])}`, `${m[1]}: ${m[2]}`) : chip("plain", esc(x));
    }).join("");
  }
  const decClass = (f) => (f.startsWith("relevant") ? "yes" : f === "not a paper" ? "nap" : f.startsWith("still split") || f.startsWith("undecided") ? "split" : "no");
  const decBadge = (f) => (f ? chip("big " + decClass(f), esc(f.split(" (")[0]), f) : "—");
  const decNote = (f) => { const m = /\((.*)\)/.exec(f || ""); return m ? `<div class="small muted">${esc(m[1])}</div>` : ""; };
  const statusBadge = (st) => chip("big " + (String(st || "").startsWith("final") ? "yes" : "no"), esc(st || ""));
  const agreeChip = (a) => (a === "agree" ? chip("yes", "agree") : a === "disagree" ? chip("split", "disagree") : `<span class="small muted">${esc(a || "—")}</span>`);
  const cut = (t, n) => (t.length > n ? t.slice(0, n) + " …" : t);
  const outcome = (d) => `<span class="dis-a">${chip("plain", esc(d.c1))}${esc(cut(plainCode(d.c1code) || "—", 120))}</span>
    <span class="dis-a">${chip("plain", esc(d.c2))}${esc(cut(plainCode(d.c2code) || "—", 120))}</span>
    <span class="dis-o">→ ${chip("yes", "consensus")}${esc(cut(plainCode(d.cons) || "—", 140))} <span class="small muted">(${esc(resLabel(d.how, d.matches && d.matches !== "both coders" ? d.matches : ""))})</span></span>`;
  const pchip = (pid, href, title) => `<a class="pchip" href="${href || L.paper(pid)}" title="${esc(title || (PAPid[pid] || {}).title || "")}">${esc(pid)}</a>`;
  const NOT_FIG1 = new Set(["cal80", "reldispute"]);
  const listChips = (groups) => groups.map(([k, g]) => `<a class="chip plain" href="${L.list(k)}">${NOT_FIG1.has(k) ? "" : "Figure 1: "}${esc(g.label)} (${g.n})</a>`).join("");
  // Table 9's rules in its printed order: [rule code, criterion, include]; the printed table has no rule column
  const CRIT = M.criteria || [], CRITROW = Object.fromEntries(CRIT.map((c, i) => [c[0], i + 1]));
  const critChip = (o) => chip(o.cdec === "relevant" ? "yes" : "no", esc(o.ccode), `Rule ${o.ccode} (Table 9, row ${CRITROW[o.ccode] || "?"}): ${o.ctext} (${o.cdec})`);
  const NC_CHIP = `<span class="chip nc" title="${NC_NOTE}">quote · not coded</span>`;

  // ---------------------------------------------------------------- tables: sorting links, pages of 100 rows, clickable rows
  function sortTh(page, params, key, label, cls, hash) {
    const on = params.sort === key, nextDir = on && params.dir !== "desc" ? "desc" : "";
    return `<th class="sortable${on ? (params.dir === "desc" ? " desc" : " asc") : ""}${cls ? " " + cls : ""}"${on ? ` aria-sort="${params.dir === "desc" ? "descending" : "ascending"}"` : ""}><a href="${addr(page, { ...params, sort: key, dir: nextDir, page: "" }, hash)}" title="sort by this column">${esc(label)}</a></th>`;
  }
  const PER = 100;
  const pageNo = (total, p, per) => Math.min(Math.max(1, Math.ceil(total / (per || PER))), Math.max(1, parseInt(p, 10) || 1));
  function pager(page, params, total, hash, per, unit) {
    per = per || PER;
    const n = Math.max(1, Math.ceil(total / per)), cur = pageNo(total, params.page, per);
    if (n <= 1) return "";
    const ln = (p, t) => `<a href="${addr(page, { ...params, page: p > 1 ? p : "" }, hash)}">${t}</a>`;
    return `<p class="pager">${cur > 1 ? ln(1, "first") + " · " + ln(cur - 1, "← previous") + " · " : ""}${unit || "rows"} ${fmt((cur - 1) * per + 1)}–${fmt(Math.min(total, cur * per))} of ${fmt(total)}${cur < n ? " · " + ln(cur + 1, "next →") + " · " + ln(n, "last") : ""}</p>`;
  }
  document.addEventListener("click", (e) => {
    const tr = e.target.closest && e.target.closest("tr[data-href]");
    if (!tr || e.target.closest("a, button, summary, input, select, label") || String(window.getSelection ? window.getSelection() : "").length) return;
    if (e.metaKey || e.ctrlKey) window.open(UIURL(tr.dataset.href)); else location.href = UIURL(tr.dataset.href);
  });
  // filter forms: choosing in a list or ticking a box shows the result at once (the choice is in the address)
  document.addEventListener("change", (e) => {
    const f = e.target.closest && e.target.closest("form.controls");
    if (f && (e.target.tagName === "SELECT" || e.target.type === "checkbox")) { if (f.requestSubmit) f.requestSubmit(); else f.submit(); }
  });
  // "Back": the browser's back step when the previous page is on this site (you land exactly where you were)
  const back = (fallback) => `<p class="back"><a href="${fallback}" data-back="1">&larr; Back</a></p>`;
  document.addEventListener("click", (e) => {
    const a = e.target.closest && e.target.closest("a[data-back]");
    if (!a || e.button || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    let same = false; try { same = !!document.referrer && new URL(document.referrer).origin === location.origin; } catch (x) { same = false; }
    if (same && history.length > 1) { e.preventDefault(); history.back(); }
  });
  // table headers stay visible under the sticky row of sections
  const setHdr = () => { const s = document.querySelector(".sections"); document.documentElement.style.setProperty("--hdr", (s ? s.offsetHeight : 0) + "px");
    document.querySelectorAll("table.grouped").forEach((t) => { if (t.tHead) t.style.setProperty("--thh", t.tHead.offsetHeight + "px"); }); };
  setHdr(); window.addEventListener("resize", setHdr);

  // ---------------------------------------------------------------- downloads: this table as CSV (the rows shown), and the full released file
  const DLMAP = {}, DLPATH = {}; let dlN = 0;
  // The Anonymous GitHub website runs these pages in a sandbox that cannot save files: there, every file link goes to the
  // repository view of the file (it has a download button), and "Download this table" says so.
  const SANDBOX = (() => { try { return window.origin === "null"; } catch (x) { return false; } })();
  const repoView = (href) => { try { const u = new URL(href, location.href), m = /^\/w\/([^/]+)\/(.*)$/.exec(u.pathname); return m ? `${u.origin}/r/${m[1]}/${m[2]}` : ""; } catch (x) { return ""; } };
  if (SANDBOX) ["mousedown", "touchstart", "focusin", "keydown"].forEach((t) => document.addEventListener(t, (e) => {
    const a = e.target.closest && e.target.closest("a[download]"); if (!a) return;
    const v = repoView(a.getAttribute("href")); if (v) { a.removeAttribute("download"); a.setAttribute("href", v); }
  }, { capture: true, passive: true }));
  const dlBlocked = (b, path) => {
    const p = b.closest(".dl"); if (!p) return;
    let n = p.nextElementSibling; if (!n || !n.classList.contains("dlnote")) { n = document.createElement("p"); n.className = "note dlnote"; p.after(n); }
    const full = repoView("../data/" + (path || ""));
    n.innerHTML = `This website view cannot save files (Anonymous GitHub turns downloads off here). ${path ? `The full file, with a download button: <a href="${esc(full)}">${esc(path.split("/").pop())}</a>.` : `The data files, with download buttons: <a href="${esc(full)}">data/</a>.`}`;
  };
  const DL_ICON = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 1.75v8.5M4.6 6.9 8 10.3l3.4-3.4M2.5 13.75h11" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  const csvCell = (v) => { const s = String(v ?? ""); return /[",\r\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
  function saveCSV(name, header, rows) {
    const text = "﻿" + [header].concat(rows).map((r) => r.map(csvCell).join(",")).join("\r\n") + "\r\n";
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text], { type: "text/csv;charset=utf-8" })); a.download = name;
    document.body.appendChild(a); a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
  }
  document.addEventListener("click", (e) => {
    const b = e.target.closest && e.target.closest("button[data-dl]");
    if (!b || !DLMAP[b.dataset.dl]) return;
    if (SANDBOX) { dlBlocked(b, DLPATH[b.dataset.dl]); return; }
    const [name, header, rows] = DLMAP[b.dataset.dl](); saveCSV(name, header, rows);
  });
  const fileLink = (path) => `<a href="../data/${path}" download>${esc(path.split("/").pop())}</a>`;
  function dlLine(make, label, path) {
    const id = "dl" + dlN++; DLMAP[id] = make; DLPATH[id] = path || "";
    return `<p class="dl"><button type="button" data-dl="${id}">${DL_ICON}${esc(label || "Download this table (CSV)")}</button>${path ? `<span>Full data file: ${fileLink(path)}</span>` : ""}</p>`;
  }
  const figImg = (file, alt, cls) => { const s = FIG[file] || []; return `<img class="${cls || "fig"}" src="figures/${esc(file)}"${s.length ? ` width="${Math.round(s[0])}" height="${Math.round(s[1])}"` : ""} alt="${esc(alt)}">`; };
  const loaded = {};
  function loadChunk(k) {
    if (loaded[k]) return loaded[k];
    return (loaded[k] = new Promise((resolve, reject) => {
      if (window.__ABS && window.__ABS[k]) return resolve(window.__ABS[k]);
      const s = document.createElement("script"); s.src = `data/abstracts/abstracts_${k}.js${M.absv ? "?v=" + M.absv : ""}`;
      s.onload = () => resolve((window.__ABS || {})[k] || {}); s.onerror = () => reject(new Error("abstract file " + k));
      document.head.appendChild(s);
    }));
  }
  const abstractOf = (id) => loadChunk(Math.floor(parseInt(id.slice(1), 10) / 1000)).then((d) => d[id] || "");
  const allAbstracts = () => Promise.all([...Array(11).keys()].map(loadChunk)).then((ds) => { const ix = {}; ds.forEach((d) => Object.entries(d).forEach(([k, v]) => (ix[k] = String(v).toLowerCase()))); return ix; });

  // ---------------------------------------------------------------- graphics: drawn again when the text size or the width changes
  const REDRAW = [], RESIZE = [], CHARTS = [];
  // graphics read their colors from a figure surface: the page's tokens, or in the dark themes the light ones (theme.py)
  const FIGPROBE = (() => { const d = document.createElement("div"); d.className = "figsurface"; d.hidden = true; document.body.appendChild(d); return d; })();
  const cssVar = (n, d) => (getComputedStyle(FIGPROBE).getPropertyValue(n) || "").trim() || d;
  const PAL = ["#FF634A", "#5E5E66", "#994338", "#A2A2AA", "#FFA99B", "#33333A", "#C2503F", "#C3C3C9", "#FFD0C9", "#7E7E86"].map((d, i) => cssVar("--pal-" + i, d));
  function chartTheme() {
    if (!HC) return;
    const r = rootPx(), px = (f) => Math.round(r * f) + "px", ink = cssVar("--ink", "#1C1C21"), muted = cssVar("--muted", "#5E5E66"), line = cssVar("--line", "#E7E7E7");
    HC.setOptions({
      chart: { backgroundColor: "transparent", animation: false, spacing: [10, 10, 12, 6], style: { fontFamily: uiFont(), fontSize: px(0.78) } },
      title: { align: "left", style: { color: ink, fontSize: px(0.84), fontWeight: "600" } },
      colors: PAL,
      xAxis: { labels: { style: { color: ink, fontSize: px(0.72) } }, lineColor: line, tickColor: line, title: { style: { color: muted, fontSize: px(0.72) } } },
      yAxis: { labels: { style: { color: muted, fontSize: px(0.7) } }, gridLineColor: line, title: { style: { color: muted, fontSize: px(0.72), fontWeight: "normal" } } },
      legend: { itemStyle: { color: ink, fontWeight: "500", fontSize: px(0.74) }, itemHoverStyle: { color: cssVar("--accent-ink", "#994338") }, symbolRadius: 3 },
      tooltip: { animation: false, borderRadius: 6, borderColor: cssVar("--line-2", "#D2D2D4"), backgroundColor: cssVar("--panel", "#ffffff"), padding: 9, shadow: { color: "rgba(20,30,45,0.12)", offsetX: 0, offsetY: 3, width: 8 }, style: { color: ink, fontSize: px(0.76) } },
      plotOptions: { series: { animation: false, states: { inactive: { enabled: false }, hover: { brightness: -0.12 } },
        dataLabels: { style: { color: ink, textOutline: "none", fontWeight: "500", fontSize: px(0.72) } } },
        bar: { borderRadius: 3, borderWidth: 0, pointPadding: 0.06, groupPadding: 0.08 }, column: { borderRadius: 3, borderWidth: 0 } },
      credits: { enabled: false }, lang: { thousandsSep: "," },
    });
  }
  chartTheme();
  function drawChart(id, make) { if (!HC || !document.getElementById(id)) return; const i = CHARTS.findIndex(([x]) => x === id); if (i >= 0) CHARTS.splice(i, 1); CHARTS.push([id, make]); HC.chart(id, make()); }
  const dropCharts = (el) => { if (HC) HC.charts.slice().forEach((c) => { if (c && el.contains(c.renderTo)) c.destroy(); }); };
  function redrawGraphics() {
    if (HC) {
      chartTheme();
      CHARTS.forEach(([id, make]) => { const el = document.getElementById(id); if (!el) return; const old = HC.charts.find((c) => c && c.renderTo === el); if (old) old.destroy(); HC.chart(id, make()); });
    }
    REDRAW.forEach((f) => f());
  }
  let rsTimer = 0, lastW = window.innerWidth;
  window.addEventListener("resize", () => { clearTimeout(rsTimer); rsTimer = setTimeout(() => { if (Math.abs(window.innerWidth - lastW) < 8) return; lastW = window.innerWidth; RESIZE.forEach((f) => f()); }, 180); });
  const noCharts = '<p class="small muted">(The chart needs the Highcharts files in visualizer/assets/highcharts/.)</p>';

  // ---------------------------------------------------------------- the reader's settings (top right; kept by assets/prefs.js)
  const UI = window.UI_PREFS || { steps: [118.75], def: 0, themes: [], fonts: [], state: () => ({ ts: 0, th: "light", fn: "yalenew" }), set: () => {}, url: (h) => h, font: () => "yalenew", themeFont: () => "yalenew" };
  const TS = { steps: UI.steps, def: UI.def };
  let tsIdx = UI.state().ts;
  const tsButtons = () => document.querySelectorAll("button[data-textsize]").forEach((b) => { b.disabled = Number(b.dataset.textsize) < 0 ? tsIdx <= 0 : tsIdx >= TS.steps.length - 1; });
  const keepScroll = (change) => { const doc = document.documentElement, room = () => Math.max(1, doc.scrollHeight - window.innerHeight), at = window.scrollY / room();
    change(); setHdr(); redrawGraphics(); window.scrollTo(0, Math.round(at * room())); };
  document.addEventListener("click", (e) => {
    const b = e.target.closest && e.target.closest("button[data-textsize]");
    if (!b) return;
    const i = Math.min(TS.steps.length - 1, Math.max(0, tsIdx + Number(b.dataset.textsize)));
    if (i === tsIdx) return;
    keepScroll(() => { tsIdx = i; UI.set({ ts: i }); tsButtons(); });
  });
  const uiMenus = () => document.querySelectorAll("select[data-ui]").forEach((sel) => {
    const st = UI.state(), k = sel.dataset.ui, list = k === "th" ? UI.themes : UI.fonts;
    sel.innerHTML = list.map(([v, l]) => `<option value="${v}"${st[k] === v ? " selected" : ""}>${esc(l)}</option>`).join("");
  });
  document.addEventListener("change", (e) => {
    const sel = e.target.closest && e.target.closest("select[data-ui]");
    if (!sel) return;
    UI.set({ [sel.dataset.ui]: sel.value }); uiMenus();
    const redo = () => keepScroll(() => {});
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(redo); else redo();
  });

  // ---------------------------------------------------------------- culling filters
  const VENUES = [["IEEE", "S&P"], ["IPR", "IPR"], ["WPES", "WPES"], ["NDSS", "NDSS"], ["WWW", "WWW"], ["CHI", "CHI"], ["CCS", "CCS"], ["SOUPS", "SOUPS"], ["USENIX", "USENIX"], ["PoPETS", "PoPETS"]];
  const KWS = ["FERPA", "HIPAA", "COPPA", "CPRA", "CCPA", "GDPR"];
  const isConf = (o) => !!o.found && o.found.split("; ").some((p) => p && !p.startsWith("ACM DL"));
  const FILTERS = [
    ["all", "All culled papers", () => true, "Stage"],
    ["rel", "Relevant (any stage)", (o) => o.final.startsWith("relevant"), "Stage"],
    ["rel_r1", "Relevant · round 1 (every vote relevant)", (o) => o.r1 === "all voters: relevant", "Stage"],
    ["split", "Split in round 1 (revoted, or discussed in the calibration batch)", (o) => o.r1.startsWith("split"), "Stage"],
    ["rel_rv", "Relevant · after the revote", (o) => o.rv === "revote: all relevant", "Stage"],
    ["nr_rv", "Not relevant · after the revote", (o) => o.rv === "revote: all not relevant", "Stage"],
    ["exa", "Exclusionary criterion recorded", (o) => !!o.ccode, "Stage"],
    ["rel_cr", "Relevant · exclusionary criteria", (o) => !!o.ccode && o.cdec === "relevant", "Stage"],
    ["nr", "Not relevant (any stage)", (o) => o.final.startsWith("not relevant"), "Stage"],
    ["nap", "Not a paper", (o) => o.final === "not a paper", "Stage"],
    ["cal", "Calibration batch (all five members)", (o) => o.cal === "yes", "Stage"],
    ["adv", "Advanced to deep coding", (o) => o.adv.startsWith("yes"), "Stage"],
    ["dup", "Duplicate records", (o) => !!o.dup, "Stage"],
    ["conf", "Found in conference proceedings", isConf, "Source"],
    ["kw", "Found by the ACM DL keyword search", (o) => o.found.includes("ACM DL keyword search"), "Source"],
    ...VENUES.map(([v, lab]) => ["v_" + v, `Venue: ${lab}`, (o) => o.found.split("; ").some((p) => p.startsWith(v + " ")), "Source"]),
    ...KWS.map((k) => ["k_" + k, `Keyword: ${k}`, (o) => o.found.includes("ACM DL keyword search: " + k), "Source"]),
  ];
  const FIL = Object.fromEntries(FILTERS.map((f) => [f[0], f]));
  const fcount = {}; if (C) FILTERS.forEach(([k, , pred]) => (fcount[k] = CR.reduce((a, o) => a + (pred(o) ? 1 : 0), 0)));
  const NOTES = {
    conf: `Figure 1's ${fmt(N.conf)}: every paper from the ten venues' proceedings (2018 to 2022).`,
    kw: `Figure 1's ${fmt(N.kw)} are search results; they are ${fmt(fcount.kw)} distinct papers (${fmt(N.conf)} + ${fmt(fcount.kw)} = ${fmt(CR.length)}).`,
    exa: `${fmt(fcount.exa)} records have a criterion code. Figure 1's ${(G.exa65 || {}).n}: papers decided by the criteria (<a href="${L.list("exa65")}">list</a>); the other ${fmt(fcount.exa - ((G.exa65 || {}).n || 0))}: decided by the revote. By rule: <a href="culling.html?view=criteria">Exclusionary criteria (Table 9)</a>.`,
  };
  const CULL_CSV_HEAD = ["paper_id", "title", "found_via", "duplicate_group", "votes", "round1_outcome", "revote_votes (original -> revised)", "revote_outcome", "exclusionary_criterion_code", "exclusionary_criterion_decision", "final_culling_decision", "advanced_to_deep_coding"];
  const cullCsvRow = (o) => [o.id, o.title, o.found, o.dup, o.votes, o.r1, o.revotes, o.rv, o.ccode, o.cdec, o.final, o.adv];

  // ================================================================== Table of Contents: the numbered sections of this website
  // The menu (page.html) and the headings of the pages carry the same numbers.
  const TOC = [
    { page: "culling", href: "culling.html", title: "culling-table", what: `Title and abstract culling: every vote and every decision on the ${fmt(N.culled || 0)} culled papers.`, subs: [
      { key: "all", href: "culling.html", label: "All culled papers", what: `${fmt(N.culled || 0)} papers, searchable and sortable` },
      { key: "stage", href: "culling.html?f=rel", label: "By stage", more: [["culling.html?f=rel", "Relevant"], ["culling.html?f=split", "Split in round 1"], ["culling.html?f=exa", "Exclusionary criteria"], ["culling.html?f=nr", "Not relevant"], ["culling.html?f=nap", "Not a paper"], ["culling.html?f=cal", "Calibration batch"]] },
      { key: "source", href: "culling.html?f=conf", label: "By source", more: [["culling.html?f=conf", "Conference proceedings"], ["culling.html?f=kw", "ACM DL keyword search"]] },
      { key: "criteria", href: "culling.html?view=criteria", label: "Exclusionary criteria (Table 9)", what: "each rule, and the papers it decided" },
    ] },
    { page: "coding", href: "coding.html", title: "coding-table", what: "Deep coding: each coder's codes, the consensus, and how every disagreement was resolved.", subs: [
      { key: "all", href: "coding.html", label: "All deep-coded papers", what: "searchable by any code" },
      { key: "status", href: "coding.html?s=final", label: "By status", more: [["coding.html?s=final", `Final corpus (${fmt(N.final || 0)})`], ["coding.html?s=excl", "Removed at deep coding"], ["coding.html?s=seed", "Seed papers"]] },
      { key: "disagree", href: "coding.html?ag=disagree", label: "Disagreements and their outcomes", what: "one row per paper and question: both coders' answers, the consensus, how it was resolved" },
    ] },
    { page: "codes", href: "codes.html", title: "codes", what: `The codebook, and the consensus codes of the ${fmt(N.final || 0)} final papers.`, subs: [
      { key: "codebook", href: "codes.html", label: "Codebook", what: "every code of the consensus records, per question; a code opens its papers" },
      { key: "per-paper", href: "codes.html#per-paper", label: "Consensus codes per paper", what: "table" },
    ] },
    { page: "themes", href: "themes.html", title: "Themes", what: "The Question Set (Table 1), the summary table, the answers and themes (Tables 2 to 7), how codes became themes, and every table of the paper made from the data.", subs: [
      { key: "questions", href: "themes.html#questions", label: "Questions" },
      { key: "sok", href: "themes.html#sok", label: "Summary table", what: "written in LaTeX" },
      { key: "tree", href: "themes.html#tree", label: "The Question Set as a tree" },
      { key: "flows", href: "themes.html#flows", label: "Codes to themes", what: "one flow per question with themes" },
      { key: "ptables", href: "paper-tables.html", label: "The paper's tables", what: "Tables 1 to 10, Appendix F and Figure 1's numbers, made from the data and checked against the paper" },
    ] },
    { page: "irr", href: "irr.html", title: "IRR (pre-resolution)", what: "The two coders' answers compared before disagreements were resolved.", subs: [
      { key: "per-question", href: "irr.html#per-question", label: "Per question" },
      { key: "merged", href: "irr.html#merged", label: "Answers counted as the same" },
    ] },
    { page: "coders", href: "coders.html", title: "coders stats", what: "Pseudonymous coders (Coder A to Coder F): votes, coding assignments, coder pairs, and how ties were broken.", subs: [
      { key: "charts", href: "coders.html#charts", label: "Charts" },
      { key: "ties", href: "coders.html#ties", label: "How ties were broken" },
      { key: "tables", href: "coders.html#tables", label: "All counts as tables" },
    ] },
    { page: "expansion", href: "expansion.html", title: "2023-24 expansion", what: "The 2023 to 2024 pull: culling, and the papers that were fully deep-coded.", subs: [
      { key: "coded", href: "expansion.html#coded", label: "Fully deep-coded papers" },
      { key: "culling", href: "expansion.html#culling", label: "Culling" },
    ] },
    { page: "recall", href: "recall.html", title: "Recall", what: "The recall check: An LLM read the full text of culled papers to find potentially relevant papers missed on a title/abstract read. The top 3 LLM runs, the papers identified, and the coders' votes are found here.", subs: [
      { key: "top", href: "recall.html#top", label: "The top 3 runs" },
      { key: "found", href: "recall.html#found", label: "The papers they found, and the coders' votes" },
      { key: "runs", href: "recall.html#runs", label: "Every Phase 6 run" },
      { key: "calibration", href: "recall.html#calibration", label: "Calibration set", what: "the papers the runs were graded on" },
      { key: "sample", href: "recall.html#sample", label: "The 1,090", what: "a random sample of the papers the culling voted not relevant" },
      { key: "prompts", href: "recall.html#prompts", label: "Prompts (v1 to v9)", what: "each version in full, and what changed" },
      { key: "scripts", href: "recall.html#scripts", label: "Scripts", what: "as run; the identifying strings replaced are listed" },
    ] },
    { page: "downloads", href: "downloads.html", title: "Downloads", what: "The data files, scripts and documentation, with what each contains.", subs: [
      ["d-1_initial_corpus", "Initial corpus"], ["d-2_culling", "Culling"], ["d-3_deep_coding", "Deep coding"], ["d-4_thematic_analysis", "Thematic analysis"],
      ["d-5_expansion_2023_2024", "2023-24 expansion"], ["d-6_recall", "Recall"], ["d-prompts", "Recall: prompts"], ["d-scripts", "Scripts"], ["d-recall", "Recall: scripts"],
      ["d-docs", "Documentation"]].map(([key, label]) => ({ key, href: "downloads.html#" + key, label })) },
  ];
  // "4" for a section, "4.1" for one of its subsections; sn() is the number in front of a heading
  const secNum = (page, key) => { const i = TOC.findIndex((x) => x.page === page); if (i < 0) return ""; if (!key) return String(i + 1);
    const j = TOC[i].subs.findIndex((x) => x.key === key); return j < 0 ? "" : `${i + 1}.${j + 1}`; };
  const sn = (page, key) => { const n = secNum(page, key); return n ? `<span class="secno">${n}</span> ` : ""; };
  function pageOverview() {
    main.innerHTML = `<h1>Table of Contents</h1>
      <ol class="tocl">${TOC.map((x, i) => `<li><p class="t1"><span class="tn">${i + 1}</span><a href="${x.href}">${esc(x.title)}</a></p><p class="what">${x.what}</p>
        <ol>${x.subs.map((y, j) => `<li><span class="tn">${i + 1}.${j + 1}</span><a href="${y.href}">${esc(y.label)}</a>${y.what ? ` <span class="muted">${esc(y.what)}</span>` : ""}${y.more ? `<span class="t3">${y.more.map(([h, l]) => `<a href="${h}">${esc(l)}</a>`).join("")}</span>` : ""}</li>`).join("")}</ol></li>`).join("")}</ol>`;
  }

  // ---------------------------------------------------------------- the Question Set as a tree (folding branches)
  const MM_COL = { Descriptives: cssVar("--sec-descriptives", "#5E5E66"), Ethics: cssVar("--sec-ethics", "#FF634A"), Technical: cssVar("--sec-technical", "#994338"), Legal: cssVar("--sec-legal", "#9A9AA2") };
  const ynOf = (pid, k) => { const s = items(((DEC[pid] || {})[k] || {}).cons).join(" ").trim().toLowerCase(); return s.startsWith("yes") ? "yes" : "no"; };
  function mmTree() {
    const q = (k) => ({ q: k }), yn = (v, ch) => ({ yn: v, children: ch || [] });
    const lim = (k, were) => ({ q: k, children: [yn("no"), yn("yes", [q(were)])] });
    return { label: "Paper", root: true, children: [
      { label: "Descriptives", sec: "Descriptives", children: ["conference_list", "years_list", "legal_expertise_noted_options", "main_regulations_list", "evidence_of_noncompliance_options", "multiRegulation_paper"].map(q) },
      { q: "discuss_ethics", sec: "Ethics", children: [yn("no"), yn("yes", [q("ethics_methods_were"), lim("ethical_limitations_noted", "ethical_limitations_were")])] },
      { label: "Technical", sec: "Technical", children: [{ label: "Methods", children: [q("technical_type_of_study"), q("technical_target_resource_generation"), q("technical_tools_used")] }, lim("technical_limitations_noted", "technical_limitations_were")] },
      { label: "Legal", sec: "Legal", children: [{ label: "Methods", children: [q("legal_pincites"), q("legal_definition_of_law"), q("legal_application_of_definition_of_law_method")] }, lim("legal_limitations_noted", "legal_limitations_were")] },
    ] };
  }
  function mountMindMap(el, opts) { if (!el || !K) return; const folded = new Set(); const draw = () => { if (el.isConnected) mindMap(el, folded, draw, opts || {}); }; draw(); REDRAW.push(draw); }
  function mindMap(el, folded, redraw, opts) {
    const tree = mmTree();
    (function deco(n, set, color, path) {
      n.set = set; n.color = color; n.key = path.join(".") || "root";
      (n.children || []).forEach((c, i) => deco(c, c.yn ? set.filter((pid) => ynOf(pid, n.q) === c.yn) : set, n.root ? MM_COL[c.sec] : color, path.concat(i)));
    })(tree, FINAL.map((p) => p.id), "#8a949d", []);
    const isYN = (k) => /Yes/.test((QS.find((x) => x.key === k) || {}).values || "");
    const label = (n) => (n.root ? "Paper" : n.label || (n.yn ? (n.yn === "yes" ? "Yes" : "No") : QLAB[n.q] + (isYN(n.q) && n.children ? "?" : "")));
    const badge = (n) => {
      if (n.root || (!n.q && !n.yn)) return "";
      if (n.yn) return `${n.set.length}`;
      if (n.children) return "";
      if (NOTCODED.has(n.q)) return "quote · not coded";
      if (isYN(n.q)) { const y = n.set.filter((pid) => ynOf(pid, n.q) === "yes").length; return `yes ${y} · no ${n.set.length - y}`; }
      const k = catsOf(n.q).length, pre = n.set.length < FINAL.length ? `${n.set.length} papers · ` : "";
      return pre + (THEMED.has(n.q) ? `${k} themes` : n.q === "conference_list" ? `${k} venues` : n.q === "years_list" ? `${k} years` : `${k} answers`);
    };
    const R = rootPx(), FS = Math.max(11, Math.round(R * 0.74)), BS = Math.max(10, Math.round(FS * 0.8)), LH = Math.round(FS * 1.3), PX = Math.round(FS * 0.55), fam = uiFont();
    const ctx = document.createElement("canvas").getContext("2d");
    const meas = (t, w, size) => { ctx.font = `${w || 500} ${size || FS}px ${fam}`; return ctx.measureText(t).width; };
    const wrapT = (t, max) => { const out = []; let cur = ""; t.split(/\s+/).forEach((w) => { const nx = cur ? cur + " " + w : w; if (meas(nx) > max && cur) { out.push(cur); cur = w; } else cur = nx; }); if (cur) out.push(cur); return out; };
    const nodes = [];
    (function size(n, depth) {
      n.depth = depth; n.lines = n.root ? ["Paper"] : wrapT(label(n), FS * 17); n.badge = badge(n);
      const tw = Math.max(...n.lines.map((l) => meas(l, n.q ? 500 : 600)));
      n.bw = n.badge ? meas(n.badge, 600, BS) + BS * 1.1 : 0;
      n.w = n.root ? FS * 6.6 : Math.max(FS * 3.4, tw + PX * 2 + (n.bw ? n.bw + 6 : 0));
      n.h = n.root ? FS * 3.3 : n.lines.length * LH + FS;
      n.vis = folded.has(n.key) ? [] : n.children || [];
      nodes.push(n); n.vis.forEach((c) => size(c, depth + 1));
    })(tree, 0);
    let cur = FS;
    (function place(n, x) {
      n.x = x;
      if (!n.vis.length) { n.y = cur + n.h - FS * 0.45; cur += n.h + FS * 0.45; }
      else { n.vis.forEach((c) => place(c, x + n.w + (n.root ? FS * 4.4 : FS * 2.4))); n.y = (n.vis[0].y + n.vis[n.vis.length - 1].y) / 2; }
    })(tree, 10);
    const W = Math.ceil(Math.max(...nodes.map((n) => n.x + n.w))) + 30, H = Math.ceil(cur) + 6;
    const sw = (d) => (d <= 1 ? 4.6 : d === 2 ? 3.8 : 3.2), bh = Math.round(BS * 1.55);
    let links = "", gs = "";
    nodes.forEach((n) => n.vis.forEach((c) => {
      const x1 = n.x + n.w, y1 = n.y, x2 = c.x, y2 = c.y, dx = Math.max(18, (x2 - x1) * 0.62);
      links += `<path class="mmc" data-to="${c.key}" d="M${x1},${y1} C${x1 + dx},${y1} ${x2 - dx},${y2} ${x2},${y2}" stroke="${c.color}" stroke-width="${sw(c.depth)}"/>`;
    }));
    nodes.forEach((n) => {
      if (n.root) { gs += `<g class="mmn mmroot" data-key="root" tabindex="0" role="button" aria-label="Unfold all"><rect x="${n.x}" y="${n.y - n.h / 2}" width="${n.w}" height="${n.h}" rx="10"/><text x="${n.x + n.w / 2}" y="${n.y + FS * 0.45}" class="mmrt" font-size="${Math.round(FS * 1.3)}">Paper</text></g>`; return; }
      const cls = (n.q ? "q" : n.yn ? "yn" : "s") + (NOTCODED.has(n.q) ? " nc" : ""), canFold = (n.children || []).length > 0, hidden = folded.has(n.key);
      const txt = n.lines.map((l, i) => `<text x="${n.x + PX}" y="${n.y - FS * 0.5 - (n.lines.length - 1 - i) * LH}" class="mmt ${cls}">${esc(l)}</text>`).join("");
      const bdg = n.badge ? `<g class="mmbadge"><rect x="${n.x + n.w - PX - n.bw}" y="${n.y - FS * 0.5 - bh + BS * 0.35}" width="${n.bw}" height="${bh}" rx="${bh / 2}" fill="${NOTCODED.has(n.q) ? "#8a949d" : n.color}"/><text x="${n.x + n.w - PX - n.bw / 2}" y="${n.y - FS * 0.5 - bh / 2 + BS * 0.35 + BS * 0.36}" font-size="${BS}">${esc(n.badge)}</text></g>` : "";
      const fold = canFold && !n.q ? `<g class="mmfold"><circle cx="${n.x + n.w}" cy="${n.y}" r="${Math.round(FS * 0.5)}" fill="${n.color}"/><text x="${n.x + n.w}" y="${n.y + FS * 0.3}" font-size="${Math.round(FS * 0.85)}">${hidden ? "+" : "–"}</text></g>` : "";
      gs += `<g class="mmn ${cls}${hidden ? " folded" : ""}" data-key="${n.key}"${n.q ? ` data-q="${n.q}"` : ""} tabindex="0" role="${n.q ? "link" : "button"}" aria-label="${esc(label(n))}${n.badge ? ": " + esc(n.badge) : ""}">
        <rect class="mmhit" x="${n.x}" y="${n.y - n.h + FS * 0.3}" width="${n.w}" height="${n.h}" rx="6"/>${txt}<path class="mml" d="M${n.x},${n.y} H${n.x + n.w}" stroke="${n.color}" stroke-width="${sw(n.depth)}"${NOTCODED.has(n.q) ? ' stroke-dasharray="2 7"' : ""}/>${bdg}${fold}
        <title>${esc(n.q ? `${QLAB[n.q]}${NOTCODED.has(n.q) ? ": a quote recorded for reference, not coded" : ""}` : n.yn ? `${n.set.length} final papers answered "${n.yn}"` : canFold ? "fold or unfold" : "")}</title></g>`;
    });
    el.innerHTML = `<svg class="mm" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" font-size="${FS}" role="group" aria-label="The Question Set as a tree">${links}${gs}</svg>`;
    const svg = el.querySelector("svg");
    const hot = (key) => {
      svg.classList.toggle("hovering", !!key);
      const anc = new Set(); if (key) { const p = key.split("."); for (let i = 1; i <= p.length; i++) anc.add(p.slice(0, i).join(".")); anc.add("root"); }
      svg.querySelectorAll(".mmn").forEach((g) => g.classList.toggle("hot", anc.has(g.dataset.key)));
      svg.querySelectorAll(".mmc").forEach((p) => p.classList.toggle("hot", anc.has(p.dataset.to)));
    };
    svg.querySelectorAll(".mmn").forEach((g) => {
      const k = g.dataset.key;
      g.addEventListener("mouseenter", () => hot(k)); g.addEventListener("mouseleave", () => hot(""));
      const act = () => {
        if (k === "root") { folded.clear(); return redraw(); }
        if (g.dataset.q) { if (opts && opts.onQuestion) opts.onQuestion(g.dataset.q); else location.href = UIURL(L.q(g.dataset.q)); return; }
        const n = nodes.find((x) => x.key === k);
        if (n && (n.children || []).length) { if (folded.has(k)) folded.delete(k); else folded.add(k); redraw(); }
      };
      g.addEventListener("click", act);
      g.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); act(); } });
    });
  }

  // ---------------------------------------------------------------- consensus codes -> themes, as an interactive flow
  const pidsOf = (s) => String(s || "").split("; ").filter(Boolean);
  // the flows have colors of their own: the reader picks one of the sets of theme.py (meta.js); kept in this browser only
  const FLOWPAL = M.flowpal && M.flowpal.length ? M.flowpal : [{ key: "site", name: "Site colors", colors: PAL }];
  const FP_KEY = "sok-compliance-visualizer-flow-colors";
  let fpKey = FLOWPAL[0].key;
  { const u = UI.state().fp; if (FLOWPAL.some((x) => x.key === u)) fpKey = u; else try { const v = localStorage.getItem(FP_KEY); if (FLOWPAL.some((x) => x.key === v)) fpKey = v; } catch (x) { /* storage not available */ } }
  const flowColors = () => (FLOWPAL.find((x) => x.key === fpKey) || FLOWPAL[0]).colors;
  const flowSvg = (key) => `figures/themes/${fpKey === FLOWPAL[0].key ? "" : fpKey + "/"}${key}.svg`;      // the figure file in these colors
  const FLOWS = [];
  const palPicker = () => `<div class="palpick" role="group" aria-label="Colors of the flows"><span class="label">Colors</span>${FLOWPAL.map((x) => `<button type="button" data-fpal="${esc(x.key)}" aria-pressed="${x.key === fpKey}"><span class="sw" aria-hidden="true">${x.colors.map((c) => `<i style="background:${esc(c)}"></i>`).join("")}</span>${esc(x.name)}</button>`).join("")}</div>`;
  document.addEventListener("click", (e) => {
    const b = e.target.closest && e.target.closest("button[data-fpal]");
    if (!b || b.dataset.fpal === fpKey) return;
    fpKey = b.dataset.fpal;
    UI.set({ fp: fpKey === FLOWPAL[0].key ? "" : fpKey }); try { localStorage.setItem(FP_KEY, fpKey); } catch (x) { /* storage not available */ }
    document.querySelectorAll("button[data-fpal]").forEach((x) => x.setAttribute("aria-pressed", String(x.dataset.fpal === fpKey)));
    document.querySelectorAll("a[data-flowsvg]").forEach((a) => a.setAttribute("href", flowSvg(a.dataset.flowsvg)));
    FLOWS.forEach((f) => f());
  });
  function flowData(key) {
    const rows = MAP.filter((m) => m.question_key === key && +m.n_final_papers_with_this_code > 0 && !(key === "legal_limitations_were" && m[THEME] === "none"));
    const counts = {}; THEMES.filter((t) => t.question_key === key).forEach((t) => (counts[t[THEME]] = t));
    const R = new Map();                                  // one node per theme as printed in the paper (as in the figure files)
    rows.forEach((m) => {
      const lab = m.label_in_paper || m[THEME];
      if (!R.has(lab)) R.set(lab, { th: m[THEME], label: lab, w: 0, flows: [] });
      const r = R.get(lab), w = +m.n_final_papers_with_this_code;
      r.w += w; r.flows.push({ code: m[CODE], w, pids: pidsOf(m.final_papers_with_this_code), r });
    });
    const right = [...R.values()];
    right.forEach((r) => { const t = counts[r.th]; r.n = t ? +t.n_papers : r.w; r.pids = t ? pidsOf(t.papers) : [...new Set(r.flows.flatMap((f) => f.pids))];
      r.pct = t ? t.percent_from_data : ""; r.den = t ? t.denominator : ""; });
    right.sort((a, b) => b.n - a.n || cmp(a.label, b.label));
    const FC = flowColors();
    right.forEach((r, j) => { r.j = j; r.col = FC[j % FC.length]; r.flows.sort((a, b) => b.w - a.w || cmp(a.code, b.code)); });
    const left = right.flatMap((r) => r.flows);
    left.forEach((f, i) => (f.i = i));
    return { left, right };
  }
  function mountSankey(el, key, opts) { if (!el || !K) return; const draw = () => { if (el.isConnected) sankey(el, key, opts || {}); }; draw(); REDRAW.push(draw); RESIZE.push(draw); FLOWS.push(draw); }
  function sankey(holder, key, opts) {
    const D = flowData(key);
    if (!D.left.length) { holder.innerHTML = ""; return; }
    const R0 = rootPx(), FS = Math.max(13, Math.round(R0 * 0.9)), LH = Math.round(FS * 1.3), fam = uiFont();
    const ctx = document.createElement("canvas").getContext("2d");
    const meas = (t, bold) => { ctx.font = `${bold ? "600 " : ""}${FS}px ${fam}`; return ctx.measureText(t).width; };
    const wrapT = (text, max, maxLines, bold, suffix) => {
      const out = []; let cur = "";
      String(text).split(/\s+/).forEach((w) => { const nx = cur ? cur + " " + w : w; if (meas(nx, bold) > max && cur) { out.push(cur); cur = w; } else cur = nx; });
      if (cur) out.push(cur);
      if (out.length > maxLines) { out.length = maxLines; let last = out[maxLines - 1]; while (last.includes(" ") && meas(last + " …", bold) > max) last = last.replace(/\s+\S+$/, ""); out[maxLines - 1] = last + " …"; }
      if (meas(out[out.length - 1] + suffix, bold) <= max) out[out.length - 1] += suffix; else out.push(suffix.trim());
      return out;
    };
    const W = Math.max(760, Math.floor(holder.clientWidth || 960));
    const bw = Math.max(8, Math.round(FS * 0.62)), pad = Math.round(FS * 0.6);
    const leftW = Math.round(Math.min(Math.max(W * 0.34, FS * 16), FS * 30)), rightW = Math.round(Math.min(Math.max(W * 0.29, FS * 14), FS * 27));
    const xL = leftW + pad, xR = W - rightW - pad - bw;
    const u = Math.max(4.5, FS * 0.62), gap = Math.max(4, Math.round(FS * 0.42)), top = Math.round(LH * 1.9);
    let y = top;
    D.left.forEach((f) => { f.lines = wrapT(f.code, leftW - pad, 4, false, ` (${f.w})`); f.band = f.w * u; f.h = Math.max(f.band, f.lines.length * LH); f.y = y; y += f.h + gap; });
    const leftBottom = y - gap;
    D.right.forEach((r) => { r.lines = wrapT(r.label, rightW - pad, 5, true, ` (${r.n})`); r.band = r.w * u; r.h = Math.max(r.band, r.lines.length * LH);
      const a = r.flows[0], b = r.flows[r.flows.length - 1]; r.y = (a.y + b.y + b.h) / 2 - r.h / 2; });
    // themes sit next to their codes where they can, without overlapping
    let prev = top - gap;
    D.right.forEach((r) => { r.y = Math.max(r.y, prev + gap); prev = r.y + r.h; });
    let next = Math.max(leftBottom, prev) + gap;
    for (let j = D.right.length - 1; j >= 0; j--) { const r = D.right[j]; r.y = Math.min(r.y, next - gap - r.h); next = r.y; }
    prev = top - gap;
    D.right.forEach((r) => { r.y = Math.max(r.y, prev + gap); prev = r.y + r.h; });
    const H = Math.ceil(Math.max(leftBottom, prev) + LH * 0.5);
    D.right.forEach((r) => { let used = r.y + (r.h - r.band) / 2; r.flows.forEach((f) => { f.y1 = used; used += f.band; f.y0 = f.y + (f.h - f.band) / 2; }); });
    const x0 = xL + bw, x1 = xR, cx = (x0 + x1) / 2, n1 = (v) => v.toFixed(1);
    const band = (f) => `M${x0},${n1(f.y0)} C${n1(cx)},${n1(f.y0)} ${n1(cx)},${n1(f.y1)} ${x1},${n1(f.y1)} L${x1},${n1(f.y1 + f.band)} C${n1(cx)},${n1(f.y1 + f.band)} ${n1(cx)},${n1(f.y0 + f.band)} ${x0},${n1(f.y0 + f.band)} Z`;
    const text = (ls, x, mid, anchor, n, bold) => {
      const y0 = mid - ((ls.length - 1) * LH) / 2 + FS * 0.36, suf = ` (${n})`;
      return ls.map((ln, k) => {
        let body = esc(ln);
        if (k === ls.length - 1 && ln.endsWith(suf)) body = `${esc(ln.slice(0, -suf.length))}<tspan class="cnt" font-weight="400">${esc(suf)}</tspan>`;
        else if (k === ls.length - 1 && ln === suf.trim()) body = `<tspan class="cnt" font-weight="400">${esc(ln)}</tspan>`;
        return `<text class="lab" x="${x}" y="${n1(y0 + k * LH)}" text-anchor="${anchor}"${bold ? ' font-weight="600"' : ""}>${body}</text>`;
      }).join("");
    };
    const papersOf = (n) => plural(n, "paper");
    let s = `<text class="colhead" x="${xL - Math.round(pad * 0.6)}" y="${LH}" text-anchor="end">Consensus code (papers)</text>
      <text class="colhead" x="${xR + bw + Math.round(pad * 0.8)}" y="${LH}">Theme as reported (papers)</text>
      <line class="hdrline" x1="0" x2="${W}" y1="${Math.round(LH * 1.45) + 0.5}" y2="${Math.round(LH * 1.45) + 0.5}"/>`;
    s += `<g>${D.left.map((f) => `<path class="band" data-f="${f.i}" d="${band(f)}" fill="${f.r.col}"/>`).join("")}</g>`;
    s += D.left.map((f) => `<g class="node l" data-f="${f.i}" tabindex="0" role="button" aria-label="${esc(`${f.code}: ${papersOf(f.w)}, counted as ${f.r.label}`)}">
      <rect class="hit" x="0" y="${n1(f.y)}" width="${x0}" height="${n1(f.h)}"/><rect x="${xL}" y="${n1(f.y0)}" width="${bw}" height="${n1(f.band)}" rx="2" fill="${f.r.col}"/>
      ${text(f.lines, xL - Math.round(pad * 0.6), f.y + f.h / 2, "end", f.w, false)}</g>`).join("");
    s += D.right.map((r) => `<g class="node r" data-r="${r.j}" tabindex="0" role="button" aria-label="${esc(`${r.label}: ${papersOf(r.n)}`)}">
      <rect class="hit" x="${xR}" y="${n1(r.y)}" width="${W - xR}" height="${n1(r.h)}"/><rect x="${xR}" y="${n1(r.y + (r.h - r.band) / 2)}" width="${bw}" height="${n1(r.band)}" rx="2" fill="${r.col}"/>
      ${text(r.lines, xR + bw + Math.round(pad * 0.8), r.y + r.h / 2, "start", r.n, true)}</g>`).join("");
    holder.innerHTML = `<div class="sankey"><svg class="sk" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" font-size="${FS}" role="group" aria-label="${esc("Codes to themes: " + (QLAB[key] || key))}">${s}</svg><div class="sk-tip" hidden></div></div><div class="sk-detail" hidden aria-live="polite"></div>`;
    const svg = holder.querySelector("svg"), tip = holder.querySelector(".sk-tip"), det = holder.querySelector(".sk-detail"), box = holder.querySelector(".sankey");
    scrollCues(holder);
    let sel = null, hov = "";
    const same = (a, b) => !!a && !!b && a.f === b.f && a.r === b.r;
    const itemOf = (t) => { const g = t && t.closest ? t.closest("[data-f],[data-r]") : null; if (!g || !svg.contains(g)) return null; return g.dataset.f != null ? { f: +g.dataset.f } : { r: +g.dataset.r }; };
    function light(it) {
      const k = it ? (it.f != null ? "f" + it.f : "r" + it.r) : "";
      if (k === hov) return; hov = k;
      svg.classList.toggle("hl", !!it);
      svg.querySelectorAll(".on").forEach((e) => e.classList.remove("on"));
      if (!it) return;
      const fs = it.f != null ? [D.left[it.f]] : D.right[it.r].flows, rj = it.f != null ? D.left[it.f].r.j : it.r;
      fs.forEach((f) => svg.querySelectorAll(`[data-f="${f.i}"]`).forEach((e) => e.classList.add("on")));
      svg.querySelector(`.node.r[data-r="${rj}"]`).classList.add("on");
    }
    const tipHtml = (it) => {
      if (it.f != null) { const f = D.left[it.f]; return `<b>${esc(f.code)}</b> → ${esc(f.r.label)}<br>${papersOf(f.w)}`; }
      const r = D.right[it.r]; return `<b>${esc(r.label)}</b><br>${papersOf(r.n)}${r.pct !== "" ? ` (${esc(r.pct)}% of ${esc(r.den)})` : ""} · ${plural(r.flows.length, "code")}`;
    };
    svg.addEventListener("mousemove", (e) => {
      const it = itemOf(e.target);
      if (!it) { tip.hidden = true; light(sel); return; }
      light(it); tip.innerHTML = tipHtml(it); tip.hidden = false;
      const b = box.getBoundingClientRect(); let x = e.clientX - b.left + box.scrollLeft + 16; const yy = e.clientY - b.top + 16;
      if (x + tip.offsetWidth > box.scrollLeft + box.clientWidth - 4) x = e.clientX - b.left + box.scrollLeft - tip.offsetWidth - 12;
      tip.style.left = Math.max(0, x) + "px"; tip.style.top = yy + "px";
    });
    svg.addEventListener("mouseleave", () => { tip.hidden = true; light(sel); });
    const choose = (it) => { sel = it; hov = "-"; light(it); detail(it); };
    svg.addEventListener("click", (e) => { const it = itemOf(e.target); choose(it && !same(it, sel) ? it : null); });
    svg.addEventListener("keydown", (e) => { if (e.key !== "Enter" && e.key !== " ") return; const it = itemOf(e.target); if (it) { e.preventDefault(); choose(same(it, sel) ? null : it); } });
    svg.addEventListener("focusin", (e) => light(itemOf(e.target)));
    svg.addEventListener("focusout", () => light(sel));
    det.addEventListener("click", (e) => {
      const b = e.target.closest && e.target.closest("button");
      if (!b) return;
      if (b.dataset.skr != null) choose({ r: +b.dataset.skr }); else choose(null);
    });
    function detail(it) {
      if (!it) { det.hidden = true; det.innerHTML = ""; return; }
      let head, pids, act = "";
      if (it.f != null) {
        const f = D.left[it.f];
        head = `“${esc(f.code)}” → ${esc(f.r.label)} <span class="muted">· ${papersOf(f.w)}</span>`; pids = f.pids;
        act = `<button type="button" data-skr="${f.r.j}">All ${papersOf(f.r.n)} in this theme</button>`;
      } else {
        const r = D.right[it.r];
        head = `${esc(r.label)} <span class="muted">· ${papersOf(r.n)}${r.pct !== "" ? ` (${esc(r.pct)}% of ${esc(r.den)})` : ""}</span>`; pids = r.pids;
        const ci = opts.catLink ? opts.catLink(r) : "";
        if (ci) act = `<a href="${ci}">Row in the table of themes</a>`;
      }
      det.innerHTML = `<p class="sk-head">${head}</p><ul class="papers">${pids.slice().sort(cmpId).map((p) => `<li>${pchip(p)} ${esc((PAPid[p] || {}).title || "")}</li>`).join("")}</ul>
        <p class="sk-actions">${act}<button type="button" data-skclear="1">Clear</button></p>`;
      det.hidden = false;
    }
  }

  // ================================================================== the papers behind one box of Figure 1 (and other lists)
  function pageList() {
    const key = P.get("g") || "", g = G[key];
    if (!g) { main.innerHTML = back("index.html") + `<p>There is no list called "${esc(key)}".</p>`; return; }
    const coded = g.kind === "coded";
    const cRow = (id) => { const p = PAPid[id] || {}, cull = p.cull;
      return `<tr class="clickable" data-href="${L.paper(id)}"><td>${pchip(id)}</td><td class="ttl">${esc(p.title)}<div class="small muted">${esc(p.authors || "")}</div></td>
        <td class="small">${esc(p.origin || "")}${cull && cull !== id ? ` · <a href="${L.cull(cull)}">${esc(cull)}</a>` : ""}</td><td class="small">${esc(p.coders || "—")}</td><td>${statusBadge(p.status)}</td></tr>`; };
    const uRow = (id) => { const o = CRid[id]; if (!o) return cRow(id); const dups = (g.members || {})[id], cid = codedOf(o);
      return `<tr class="clickable" data-href="${L.cull(id)}"><td>${pchip(id, L.cull(id), o.title)}</td><td class="ttl">${esc(o.title)}${dups ? `<div class="small muted">records of this paper: ${dups.map(esc).join(", ")}</div>` : ""}</td>
        <td class="votes">${voteChips(o.votes)}</td><td class="votes">${o.revotes ? voteChips(o.revotes) : ""}${o.ccode ? critChip(o) : ""}${!o.revotes && !o.ccode ? '<span class="muted">—</span>' : ""}</td>
        <td>${decBadge(o.final)}${cid ? ` → ${pchip(cid)}` : ""}</td></tr>`; };
    const head = coded ? "<th>Paper</th><th>Title</th><th>Entered coding</th><th>Coders</th><th>Status</th>" : "<th>Paper</th><th>Title</th><th>Round 1</th><th>Revote / criterion</th><th>Decision → coded as</th>";
    const counts = {}; if (coded) g.ids.forEach((id) => { const st = (PAPid[id] || {}).status || ""; counts[st] = (counts[st] || 0) + 1; });
    const csv = () => coded
      ? [`list_${key}.csv`, ["paper_id", "title", "how_it_entered_coding", "coders", "coding_status"], g.ids.map((id) => { const p = PAPid[id] || {}; return [id, p.title, p.origin, p.coders, p.status]; })]
      : [`list_${key}.csv`, CULL_CSV_HEAD, g.ids.map((id) => (CRid[id] ? cullCsvRow(CRid[id]) : [id]))];
    main.innerHTML = `${back("index.html")}
      <h1><span class="bignum">${fmt(g.n)}</span>${esc(g.label)}</h1>
      <p class="lead">${esc(g.note)}</p>
      ${coded && Object.keys(counts).length > 1 ? `<p class="pillrow">${Object.entries(counts).map(([st, n]) => statusBadge(`${st}: ${n}`)).join("")}</p>` : ""}
      <div class="count">${plural(g.ids.length, "row")}</div>
      ${dlLine(csv, "Download this list (CSV)", ["r1", "rv24", "exa65", "cr12", "seed13"].includes(key) ? "2_culling/figure1_lists.csv" : coded || g.kind === "mixed" ? "3_deep_coding/coded_papers.csv" : "2_culling/culling_decisions.csv")}
      <div class="tablewrap"><table><thead><tr>${head}</tr></thead><tbody>${g.ids.map(coded ? cRow : uRow).join("")}</tbody></table></div>`;
  }

  // ================================================================== culling-table
  // 1.4: the rules of Table 9, in its printed order, with the records each rule was recorded for
  function pageCriteria() {
    const recs = CR.filter((o) => o.ccode), by = {};
    recs.forEach((o) => (by[o.ccode] = by[o.ccode] || []).push(o));
    const decided = (o) => /\(exclusionary criteria\)$/.test(o.final || "");
    const list = (arr, why) => (arr.length ? `<ul class="critlist">${arr.slice().sort((a, b) => cmpId(a.id, b.id)).map((o) =>
      `<li>${pchip(o.id, L.cull(o.id), o.title)} ${esc(o.title || "(no title)")}${why ? ` <span class="small muted">→ ${esc(o.final)}</span>` : ""}</li>`).join("")}</ul>` : '<span class="muted">—</span>');
    const csv = () => ["exclusionary_criteria.csv", ["table9_row", "rule", "criterion", "include", "paper_id", "title", "decided_by_this_rule", "final_culling_decision"],
      CRIT.flatMap(([code, text, inc], i) => (by[code] || []).slice().sort((a, b) => cmpId(a.id, b.id)).map((o) => [i + 1, code, text, inc, o.id, o.title, decided(o) ? "yes" : "no", o.final]))];
    main.innerHTML = `
      <h1>${sn("culling", "criteria")}Exclusionary criteria (Table 9)</h1>
      <p class="lead">Papers still split after the revote were decided by Coder D with these rules. ${plural(recs.length, "record")} have a rule; ${fmt(recs.filter(decided).length)} were decided by it.</p>
      <p class="small muted">Rule: the code recorded for each paper (culling_decisions.csv, column exclusionary_criterion_code). Table 9 prints the rules without codes, in this order (rule 4 above rule 3).</p>
      ${dlLine(csv, "Download this table (CSV)", "2_culling/exclusionary_criteria.csv")}
      <div class="tablewrap"><table class="crit"><thead><tr><th>Table 9 row</th><th>Rule</th><th>Exclusionary criterion</th><th>Include</th><th>Decided by this rule</th><th>Rule recorded, decided otherwise</th></tr></thead><tbody>
      ${CRIT.map(([code, text, inc], i) => { const all = by[code] || [];
        return `<tr id="rule-${esc(code)}"><td class="num">${i + 1}</td><td>${chip(inc === "Yes" ? "yes" : "no", esc(code))}</td><td class="ttl">${esc(text)}</td><td>${esc(inc)}</td>
          <td>${list(all.filter(decided), false)}</td><td>${list(all.filter((o) => !decided(o)), true)}</td></tr>`; }).join("")}
      </tbody></table></div>`;
  }
  function pageCulling() {
    if (P.get("view") === "criteria") return pageCriteria();
    const prm ={ q: (P.get("q") || "").trim(), f: FIL[P.get("f")] && P.get("f") !== "all" ? P.get("f") : "", abs: P.get("abs") === "1" ? "1" : "", sort: P.get("sort") || "", dir: P.get("dir") === "desc" ? "desc" : "", page: P.get("page") || "" };
    const opt = (grp) => FILTERS.filter((x) => x[3] === grp && x[0] !== "all").map(([k, l]) => `<option value="${k}"${prm.f === k ? " selected" : ""}>${esc(l)} (${fmt(fcount[k])})</option>`).join("");
    main.innerHTML = `
      <h1>${sn("culling")}Culling table</h1>
      <p class="lead">${fmt(CR.length)} papers, culled on title and abstract.</p>
      <p class="legend">Votes: ${chip("yes", "✓ relevant")}${chip("no", "✗ not relevant")}${chip("nap", "⊘ not a paper")} · revote: first vote → revised vote</p>
      <form class="controls" method="get" action="culling.html" role="search">
        <input type="text" name="q" value="${esc(prm.q)}" placeholder="Search titles, DOIs, ids (e.g. C308), authors" aria-label="Search culled papers">
        <select name="f" aria-label="Show"><option value=""${prm.f ? "" : " selected"}>${secNum("culling", "all")} ${esc(FIL.all[1])} (${fmt(fcount.all)})</option><optgroup label="${secNum("culling", "stage")} By stage">${opt("Stage")}</optgroup><optgroup label="${secNum("culling", "source")} By source">${opt("Source")}</optgroup></select>
        <label class="check"><input type="checkbox" name="abs" value="1"${prm.abs ? " checked" : ""}> also search the abstracts</label>
        ${prm.sort ? `<input type="hidden" name="sort" value="${esc(prm.sort)}">${prm.dir ? '<input type="hidden" name="dir" value="desc">' : ""}` : ""}
        <input type="submit" value="Search"> <a href="culling.html">Clear</a>
      </form>
      <div id="res">${prm.abs && prm.q ? '<p class="count">Loading the abstracts …</p>' : ""}</div>`;
    const render = (absIndex) => {
      const toks = prm.q.toLowerCase().split(/\s+/).filter(Boolean), pred = FIL[prm.f || "all"][2];
      const hit = CR.filter((o) => pred(o) && toks.every((t) => o._s.includes(t) || (absIndex && (absIndex[o.id] || "").includes(t))));
      const SORTS = { id: (a, b) => cmpId(a.id, b.id), title: (a, b) => cmp((a.title || "").toLowerCase(), (b.title || "").toLowerCase()),
        r1: (a, b) => cmp(a.r1, b.r1), rv: (a, b) => cmp(a.rv || "~", b.rv || "~"), crit: (a, b) => cmp(a.ccode || "~", b.ccode || "~"),
        final: (a, b) => cmp(a.final, b.final), coded: (a, b) => cmp(codedOf(a) ? 0 : 1, codedOf(b) ? 0 : 1) || cmpId(codedOf(a) || a.id, codedOf(b) || b.id) };
      if (SORTS[prm.sort]) {
        const f = SORTS[prm.sort], m = prm.dir === "desc" ? -1 : 1, blank = (o) => !(o.title || "").trim();      // untitled records always last
        hit.sort((a, b) => (prm.sort === "title" && blank(a) !== blank(b) ? (blank(a) ? 1 : -1) : m * f(a, b)) || cmpId(a.id, b.id));
      }
      const pg = pageNo(hit.length, prm.page), shown = hit.slice((pg - 1) * PER, pg * PER);
      const keep = { q: prm.q, f: prm.f, abs: prm.abs, sort: prm.sort, dir: prm.dir, page: prm.page };
      const note = NOTES[prm.f] || (prm.f.startsWith("k_") ? NOTES.kw : "");
      const th = (k, l) => sortTh("culling.html", keep, k, l);
      document.getElementById("res").innerHTML = `
        ${note ? `<div class="note">${note}</div>` : ""}
        <div class="count">${plural(hit.length, "paper")}</div>
        ${dlLine(() => ["culling_table.csv", CULL_CSV_HEAD, hit.map(cullCsvRow)], `Download these ${fmt(hit.length)} rows (CSV)`, "2_culling/culling_decisions.csv")}
        ${pager("culling.html", keep, hit.length)}
        <div class="tablewrap"><table><thead><tr>${th("id", "Paper")}${th("title", "Title")}${th("r1", "Round 1")}${th("rv", "Revote")}${th("crit", "Criterion")}${th("final", "Decision")}${th("coded", "Coded as")}</tr></thead><tbody>
        ${shown.map((o) => { const cid = codedOf(o); return `<tr class="clickable" data-href="${L.cull(o.id)}"><td>${pchip(o.id, L.cull(o.id), o.title)}</td>
          <td class="ttl">${hl(o.title || "(no title)", toks)}<div class="small muted">${esc(o.found)}${o.dup ? " · duplicate group " + esc(o.dup) : ""}</div></td>
          <td class="votes">${voteChips(o.votes)}</td><td class="votes">${voteChips(o.revotes)}</td>
          <td>${o.ccode ? critChip(o) : '<span class="muted">—</span>'}</td>
          <td>${decBadge(o.final)}${decNote(o.final)}</td><td>${cid ? pchip(cid) : '<span class="muted">—</span>'}</td></tr>`; }).join("")}
        </tbody></table></div>
        ${pager("culling.html", keep, hit.length)}`;
    };
    if (prm.abs && prm.q) return allAbstracts().then(render);
    render(null);
  }
  function pageCullRecord() {
    const id = P.get("id") || "", o = CRid[id];
    if (!o) { main.innerHTML = back("culling.html") + `<p>There is no culling record "${esc(id)}".</p>`; return; }
    const coded = codedOf(o);
    const dupLinks = o.dup ? o.dup.split("-").map((x) => (x === id ? `<b>${esc(x)}</b>` : pchip(x, L.cull(x), (CRid[x] || {}).title))).join(" ") : "";
    const inGroups = Object.entries(G).filter(([, g]) => g.ids.includes(id) || Object.values(g.members || {}).some((m) => m.includes(id)));
    main.innerHTML = `${back("culling.html")}
      <h1>${esc(o.title || "(no title)")}</h1>
      <p class="tags">${decBadge(o.final)}${o.cal === "yes" ? chip("plain big", "calibration batch") : ""}${coded ? `<a class="chip yes big" href="${L.paper(coded)}">deep-coded as ${esc(coded)}</a>` : ""}${listChips(inGroups)}</p>
      <dl class="kv">
        <dt>Paper id</dt><dd>${esc(o.id)}</dd>
        ${o.authors ? `<dt>Authors</dt><dd>${esc(o.authors)}</dd>` : ""}
        <dt>DOI / URL</dt><dd>${o.doi ? esc(o.doi) + " · " : ""}${urlLink(o.url)}</dd>
        <dt>Found via</dt><dd>${esc(o.found || "—")}</dd>
        ${o.dup ? `<dt>Duplicate group</dt><dd>${dupLinks} <span class="small muted">records of the same paper</span></dd>` : ""}
        <dt>Round 1</dt><dd>${voteChips(o.votes)} <span class="small muted">${esc(o.r1)}</span></dd>
        ${o.revotes ? `<dt>Revote</dt><dd>${voteChips(o.revotes)} <span class="small muted">${esc(o.rv)}</span></dd>` : ""}
        ${o.ccode ? `<dt>Exclusionary criterion</dt><dd>${critChip(o)} rule ${esc(o.ccode)} (Table 9, row ${CRITROW[o.ccode] || "?"}): ${esc(o.ctext)} → <b>${esc(o.cdec)}</b> <a class="small" href="culling.html?view=criteria#rule-${esc(o.ccode)}">all papers under this rule</a></dd>` : ""}
        ${o.listed ? `<dt>Authors' relevant list</dt><dd>${esc(o.listed)}</dd>` : ""}
        <dt>Decision</dt><dd>${esc(o.final)}</dd>
        <dt>Deep coding</dt><dd>${coded ? `<a href="${L.paper(coded)}">${esc(o.adv.replace("yes -> ", ""))}</a>` : esc(o.adv || "did not advance")}</dd>
        ${o.note ? `<dt>Note</dt><dd>${esc(o.note)}</dd>` : ""}
      </dl>
      ${dlLine(() => [`culling_record_${o.id}.csv`, CULL_CSV_HEAD, [cullCsvRow(o)]], "Download this record (CSV)", "2_culling/culling_decisions.csv")}
      <h3 id="decided">How the case was decided</h3><div class="path">${esc(o.path.split(" | ").join("\n"))}</div>
      <h3 id="abstract">Abstract (as shown to the coders)</h3><div class="abstract" id="abs">Loading …</div>`;
    return abstractOf(id).then((a) => { document.getElementById("abs").textContent = a || "(no abstract)"; })
      .catch(() => { document.getElementById("abs").textContent = "(the abstract could not be loaded)"; });
  }

  // ================================================================== coding-table
  // which papers: 2.1 all of them, or 2.2 by status
  const SF = [["", "All deep-coded papers"], ["final", `Final corpus (${FINAL.length})`], ["excl", "Removed at deep coding"], ["seed", "Seed papers"]];
  const sfSelect = (cur) => `<select name="s" aria-label="Which papers"><option value=""${cur ? "" : " selected"}>${secNum("coding", "all")} ${esc(SF[0][1])}</option><optgroup label="${secNum("coding", "status")} By status">${SF.slice(1).map(([k, l]) => `<option value="${k}"${k === cur ? " selected" : ""}>${esc(l)}</option>`).join("")}</optgroup></select>`;
  const qSelect = (cur, only) => `<select name="qk" aria-label="Question"><option value="">any question</option>${["General", "Technical", "Legal", "Ethics"].map((sec) => `<optgroup label="${sec}">${QS.filter((x) => x.section === sec && (!only || only(x))).map((x) => `<option value="${x.key}"${x.key === cur ? " selected" : ""}>${esc(x.label)}</option>`).join("")}</optgroup>`).join("")}</select>`;
  function pageCoding() {
    const prm = { q: (P.get("q") || "").trim(), s: P.get("s") || "", qk: P.get("qk") || "", ag: P.get("ag") || "", sort: P.get("sort") || "", dir: P.get("dir") === "desc" ? "desc" : "" };
    const toks = prm.q.toLowerCase().split(/\s+/).filter(Boolean);
    const pred = { final: (p) => p.status.startsWith("final"), excl: (p) => !p.status.startsWith("final"), seed: (p) => p.origin.startsWith("seed") }[prm.s] || (() => true);
    if (prm.ag === "disagree") return codingDisagreements({ ...prm, hw: P.get("hw") || "", page: P.get("page") || "" }, pred, toks);
    const FIELDS = ["c1code", "c2code", "cons", "themes"];
    const out = PAP.filter(pred).filter((p) => {
      const meta = [p.id, p.title, p.authors, p.doi, p.venue].join(" ").toLowerCase();
      const rows = Object.values(DEC[p.id] || {}).filter((d) => (!prm.qk || d.q === prm.qk) && (!prm.ag || (d.agree === prm.ag && !NOTCODED.has(d.q))));
      if (!toks.length) return !(prm.qk || prm.ag) || rows.length > 0;
      const codeHit = rows.some((d) => FIELDS.some((f) => { const v = String(d[f] || "").toLowerCase(); return toks.every((t) => v.includes(t)); }));
      return codeHit || (toks.every((t) => meta.includes(t)) && ((!prm.qk && !prm.ag) || rows.length > 0));
    });
    const SORTS = { id: (a, b) => cmpId(a.id, b.id), title: (a, b) => cmp(a.title.toLowerCase(), b.title.toLowerCase()), status: (a, b) => cmp(a.status, b.status) };
    if (SORTS[prm.sort]) { const f = SORTS[prm.sort], m = prm.dir === "desc" ? -1 : 1; out.sort((a, b) => m * f(a, b) || cmpId(a.id, b.id)); }
    const th = (k, l) => sortTh("coding.html", prm, k, l);
    main.innerHTML = `
      <h1>${sn("coding")}Coding table</h1>
      <p class="lead">${PAP.length} deep-coding records: the ${PAP.filter((p) => !p.status.includes("unofficial")).length} papers that advanced to deep coding (Figure 1)${PAP.some((p) => p.status.includes("unofficial")) ? " and one seed record that was never coded" : ""}. Search covers titles, authors, ids, both coders' codes, consensus codes and themes, e.g. <a href="coding.html?q=irb">irb</a>, <a href="coding.html?q=tranco">tranco</a>, <a href="coding.html?q=openwpm">openwpm</a>, <a href="coding.html?q=planet49">planet49</a>.</p>
      <form class="controls" method="get" action="coding.html" role="search">
        <input type="text" name="q" value="${esc(prm.q)}" placeholder="Search titles and codes" aria-label="Search coded papers and their codes">
        ${sfSelect(prm.s)}
        ${qSelect(prm.qk)}
        <select name="ag" aria-label="Agreement"><option value="">agreed or not</option><option value="agree"${prm.ag === "agree" ? " selected" : ""}>coders agreed</option><option value="disagree">coders disagreed</option></select>
        ${prm.sort ? `<input type="hidden" name="sort" value="${esc(prm.sort)}">${prm.dir ? '<input type="hidden" name="dir" value="desc">' : ""}` : ""}
        <input type="submit" value="Search"> <a href="coding.html">Clear</a>
      </form>
      <div class="count">${plural(out.length, "paper")}</div>
      ${dlLine(() => ["coding_table.csv", ["paper_id", "title", "coding_status"], out.map((p) => [p.id, p.title, p.status])], "Download this table (CSV)", "3_deep_coding/coding_decisions.csv")}
      <div class="tablewrap"><table><thead><tr>${th("id", "Paper")}${th("title", "Title")}${th("status", "Status")}</tr></thead><tbody>
      ${out.map((p) => `<tr class="clickable" data-href="${L.paper(p.id)}"><td>${pchip(p.id)}</td>
        <td class="ttl">${hl(p.title, toks)}<div class="small muted">${hl(p.authors || "", toks)}</div></td><td>${statusBadge(p.status)}</td></tr>`).join("")}
      </tbody></table></div>`;
  }

  // ================================================================== coding-table, disagreements: every paper and question where the two coders differed
  const HOW_KIND = { "consensus = one coder's answer": "one", "consensus = both coders' answers combined": "both", "consensus = revised answer": "revised",
    "left unresolved (field not used in analysis)": "open", "no consensus record": "none" };
  const HOW_OPT = [["one", "agreed with one coder"], ["both", "both answers combined"], ["revised", "revised in negotiation"],
    ["open", "left unresolved (field not used in analysis)"], ["none", "no consensus record (paper removed before negotiation)"]];
  function codingDisagreements(prm, pred, toks) {
    const qord = new Map(QS.map((q, i) => [q.key, i])), all = [];
    PAP.filter(pred).forEach((p) => {
      const meta = [p.id, p.title, p.authors].join(" ").toLowerCase();
      QS.forEach((q) => {
        const d = (DEC[p.id] || {})[q.key];
        if (!d || d.agree !== "disagree" || NOTCODED.has(q.key) || (prm.qk && q.key !== prm.qk)) return;
        if (toks.length) { const t = meta + " " + [d.c1code, d.c2code, d.cons, d.themes].join(" ").toLowerCase(); if (!toks.every((x) => t.includes(x))) return; }
        all.push({ p, q, d, k: HOW_KIND[d.how] || "other" });
      });
    });
    const kinds = {}; all.forEach((r) => (kinds[r.k] = (kinds[r.k] || 0) + 1));
    const rows = prm.hw ? all.filter((r) => r.k === prm.hw) : all;
    // one block per paper (named once), its disagreements in Question Set order; pages of whole papers
    const byP = new Map();
    rows.forEach((r) => { if (!byP.has(r.p.id)) byP.set(r.p.id, { p: r.p, rows: [] }); byP.get(r.p.id).rows.push(r); });
    const groups = [...byP.values()], m = prm.sort === "id" && prm.dir === "desc" ? -1 : 1;
    groups.forEach((g) => g.rows.sort((a, b) => qord.get(a.q.key) - qord.get(b.q.key)));
    groups.sort((a, b) => m * cmpId(a.p.id, b.p.id));
    const PG = 20, cur = pageNo(groups.length, prm.page, PG), shown = groups.slice((cur - 1) * PG, cur * PG);
    const how = (d) => resLabel(d.how, d.matches && d.matches !== "both coders" ? d.matches : "");
    const kindLink = ([k, l]) => (kinds[k] ? (prm.hw === k ? `<b>${esc(l)} (${fmt(kinds[k])})</b>` : `<a href="${addr("coding.html", { ...prm, hw: k, page: "" })}">${esc(l)}</a> (${fmt(kinds[k])})`) : "");
    main.innerHTML = `
      <h1>${sn("coding", "disagree")}Disagreements and their outcomes</h1>
      <p class="lead">Every paper and question where the two coders' independent answers differed, one block per paper: both answers as entered, the consensus code the coders settled on in negotiation (before themes), and how the disagreement was resolved. Each paper's page lists its disagreements first, then all its questions. The primary-conclusion quote is not coded and not listed.</p>
      <form class="controls" method="get" action="coding.html" role="search">
        <input type="text" name="q" value="${esc(prm.q)}" placeholder="Search titles and codes" aria-label="Search the disagreements">
        ${sfSelect(prm.s)}
        ${qSelect(prm.qk, (x) => !NOTCODED.has(x.key))}
        <select name="ag" aria-label="Agreement"><option value="">agreed or not</option><option value="agree">coders agreed</option><option value="disagree" selected>coders disagreed</option></select>
        <select name="hw" aria-label="How it was resolved"><option value="">any outcome</option>${HOW_OPT.map(([k, l]) => `<option value="${k}"${k === prm.hw ? " selected" : ""}>${esc(l)}</option>`).join("")}</select>
        ${prm.sort === "id" ? `<input type="hidden" name="sort" value="id">${prm.dir ? '<input type="hidden" name="dir" value="desc">' : ""}` : ""}
        <input type="submit" value="Search"> <a href="coding.html?ag=disagree">Clear</a>
      </form>
      <div class="count">${plural(rows.length, "disagreement")} on ${plural(groups.length, "paper")}${prm.hw ? ` · <a href="${addr("coding.html", { ...prm, hw: "", page: "" })}">every outcome</a>` : ""}</div>
      <p class="small">Outcomes: ${HOW_OPT.map(kindLink).filter(Boolean).join(" · ") || "—"}</p>
      ${dlLine(() => ["coding_disagreements.csv", ["paper_id", "title", "coding_status", "question_key", "question", "coder_1", "coder_1_code", "coder_2", "coder_2_code", "consensus_code", "how_resolved", "consensus_matches", "themes_counted_in_paper"],
        groups.flatMap((g) => g.rows).map(({ p, q, d }) => [p.id, p.title, p.status, q.key, q.label, d.c1, plainCode(d.c1code), d.c2, plainCode(d.c2code), plainCode(d.cons), d.how, d.matches, d.themes])],
        "Download this table (CSV)", "3_deep_coding/coding_decisions.csv")}
      ${pager("coding.html", prm, groups.length, "", PG, "papers")}
      <div class="tablewrap"><table class="distable grouped"><thead><tr>${sortTh("coding.html", prm, "id", "Paper")}<th>Question</th><th>First coder's answer</th><th>Second coder's answer</th><th>Consensus (before themes)</th><th>How resolved</th></tr></thead>
      ${shown.map((g, gi) => `<tbody class="pgroup${gi % 2 ? " alt" : ""}">${g.rows.map(({ p, q, d }, i) => `<tr class="clickable" data-href="${L.paper(p.id)}#disagreements">${i ? "" : `<th scope="rowgroup" rowspan="${g.rows.length}" class="pg"><div class="pgstick">${pchip(p.id)}<div class="pgt">${esc(p.title)}</div><div class="small muted">${plural(g.rows.length, "disagreement")}</div></div></th>`}
        <td class="qc"><a href="${L.q(q.key)}"><b>${esc(q.label)}</b></a><div class="small muted">${esc(q.section)}</div></td>
        <td class="code">${chip("plain", esc(d.c1))}${showCode(d.c1code)}</td><td class="code">${chip("plain", esc(d.c2))}${showCode(d.c2code)}</td>
        <td class="code">${showCode(d.cons)}${themesOf(d).length ? `<div class="small muted">counted as: ${themesOf(d).map(esc).join("; ")}</div>` : ""}</td>
        <td class="small">${esc(how(d))}</td></tr>`).join("")}</tbody>`).join("")}
      </table></div>
      ${pager("coding.html", prm, groups.length, "", PG, "papers")}`;
  }

  // ================================================================== one coded paper
  const DEC_CSV_HEAD = ["paper_id", "question_key", "question", "coder_1", "coder_1_code", "coder_2", "coder_2_code", "agreement", "consensus_code", "how_resolved", "consensus_matches", "themes_counted_in_paper"];
  const decCsvRow = (pid, q, x) => [pid, q, QLAB[q] || q, x.c1, plainCode(x.c1code), x.c2, plainCode(x.c2code), x.agree, plainCode(x.cons), x.how, x.matches, x.themes];
  // a theme, linked to its row in the question's table of themes
  const CATS = {};
  const catsOf = (key) => CATS[key] || (CATS[key] = categoriesFor(key));
  const catIdx = (key, theme) => catsOf(key).findIndex((c) => c.analysis === theme || c.label === theme);
  const themeLink = (key, theme, here, inline) => { const i = THEMED.has(key) ? catIdx(key, theme) : -1; return i < 0 ? chip("theme", esc(theme)) : `<a class="chip theme" href="${here ? "" : L.q(key)}#cat-${inline ? key + "-" : ""}${i}">${esc(theme)}</a>`; };
  function pagePaper() {
    const pid = P.get("id") || "", p = PAPid[pid];
    if (!p) { main.innerHTML = back("coding.html") + `<p>There is no coded paper "${esc(pid)}".</p>`; return; }
    const d = DEC[pid] || {}, cull = p.cull, c = (p.coders || "").split(";").map((s) => s.trim());
    const inGroups = Object.entries(G).filter(([, g]) => g.ids.includes(pid) || (cull && g.ids.includes(cull)));
    const QROWS = QS;
    const rows = QROWS.map((q) => {
      const x = d[q.key] || {}, mapped = items(x.cons).map((cc) => (mapIdx[q.key] || {})[cc.trim().toLowerCase()]).filter(Boolean);
      const qcell = `<td><b><a href="${L.q(q.key)}">${esc(q.label)}</a></b><div class="small muted">${esc(q.section)}</div></td>`;
      if (NOTCODED.has(q.key)) return `<tr class="ncrow">${qcell}<td class="code">${showCode(x.c1code)}</td><td class="code">${showCode(x.c2code)}</td><td colspan="4">${NC_CHIP}</td></tr>`;
      return `<tr class="${x.agree === "disagree" ? "dis" : ""}">${qcell}<td class="code">${showCode(x.c1code)}</td><td class="code">${showCode(x.c2code)}</td><td>${agreeChip(x.agree)}</td>
        <td class="code">${showCode(x.cons)}</td><td class="small">${esc(resLabel(x.how, x.matches && x.matches !== "both coders" ? x.matches : ""))}</td>
        <td>${themesOf(x).map((t) => themeLink(q.key, t)).join("") || (mapped.length ? mapped.map((t) => chip("theme", esc(t))).join("") : q.key === "years_list" && YEAR_AS[pid] ? chip("theme", `counted under ${esc(YEAR_AS[pid])}`) : '<span class="muted">—</span>')}</td></tr>`;
    }).join("");
    main.innerHTML = `${back("coding.html")}
      <h1>${esc(p.title)}</h1>
      <p class="tags">${statusBadge(p.status)}${p.appF ? chip("plain big", `Appendix F #${esc(p.appF)}${p.appFtag ? " · " + esc(p.appFtag) : ""}`) : ""}${p.ref ? chip("plain big", `reference ${esc(p.ref)}`) : ""}${listChips(inGroups)}</p>
      <dl class="kv">
        <dt>Paper id</dt><dd>${esc(p.id)}</dd>
        ${p.authors ? `<dt>Authors</dt><dd>${esc(p.authors)}</dd>` : ""}
        ${p.venue || p.year ? `<dt>Venue, year</dt><dd>${esc([p.venue, p.year].filter(Boolean).join(", "))}</dd>` : ""}
        <dt>DOI / URL</dt><dd>${p.doi ? esc(p.doi) + " · " : ""}${urlLink(p.url)}</dd>
        <dt>Entered deep coding</dt><dd>${esc(p.origin)}${cull ? ` · <a href="${L.cull(cull)}">culling record ${esc(cull)}</a>` : ""}</dd>
        <dt>How the status was decided</dt><dd>${esc(p.how)}</dd>
        <dt>Coders</dt><dd>${esc(p.coders || "—")}${p.relvotes ? `<div class="small muted">${esc(p.relvotes)}</div>` : ""}</dd>
        ${PAPER_NOTE[p.id] ? `<dt>Year</dt><dd>${PAPER_NOTE[p.id]()}</dd>` : ""}
      </dl>
      ${p.abstract ? `<details><summary><span class="cbox" aria-hidden="true"><span class="caret"></span></span>Abstract</summary><div class="abstract">${esc(p.abstract)}</div></details>` : ""}
      ${(() => { const dis = QS.filter((q) => !NOTCODED.has(q.key) && (d[q.key] || {}).agree === "disagree");
        return `<h2 id="disagreements">Disagreements and outcomes</h2>
        ${dis.length ? `<ul class="dislist">${dis.map((q) => `<li><a href="${L.q(q.key)}"><b>${esc(q.label)}</b></a> ${outcome(d[q.key])}</li>`).join("")}</ul>` : '<p class="hint">The two coders gave the same answer to every coded question.</p>'}`; })()}
      <h2 id="codes">How this paper was coded</h2>
      <p class="hint">Shaded rows: the two coders disagreed.</p>
      ${dlLine(() => [`codes_${pid}.csv`, DEC_CSV_HEAD, QROWS.filter((q) => d[q.key]).map((q) => decCsvRow(pid, q.key, d[q.key]))], "Download this table (CSV)", "3_deep_coding/coding_decisions.csv")}
      <div class="tablewrap box"><table><thead><tr><th>Question</th><th>${esc(c[0] || "Coder 1")}</th><th>${esc(c[1] || "Coder 2")}</th><th>Agreement</th><th>Consensus (before themes)</th><th>How resolved</th><th>Theme(s) (after)</th></tr></thead><tbody>${rows}</tbody></table></div>`;
  }

  // ================================================================== Themes and one question
  // the venue codes as the coders entered them -> the venue's name as printed in Table 8 of the paper
  const VENUE = { popets: "Proceedings on Privacy Enhancing Technologies", wpes: "Workshop on Privacy in the Electronic Society",
    usenix: "USENIX Security Symposium", www: "ACM Web Conference", ccs: "ACM Computer and Communications Security Conference",
    chi: "ACM Conference on Human Factors in Computing Systems", ares: "Availability, Reliability and Security", ndss: "Network and Distributed System Security",
    "ieee symposium on security and privacy": "IEEE Symposium on Security and Privacy", oakland: "IEEE Symposium on Security and Privacy",
    "acm transaction of management information systems": "ACM Transaction of Management Information Systems", "ubicomp-iswc": "Ubiquitous Computing",
    vldb: "Very Large Data Bases", imc: "Internet Measurement Conference", soups: "Symposium on Usable Privacy and Security",
    esorics: "European Symposium on Research in Computer Security (ESORICS)", "lecture notes in informatics": "Lecture Notes in Informatics",
    conpro: "Workshop on Technology and Consumer Protection", "black hat": "Black Hat", icws: "IEEE International Conference on Web Services",
    raid: "International Symposium on Research in Attacks, Intrusions and Defenses", acsac: "Annual Computer Security Applications Conference",
    "interact. mob. wearable ubiquitous technol": "Proceedings of the ACM on Interactive, Mobile, Wearable and Ubiquitous Technologies",
    teem: "Technological Ecosystems for Enhancing Multiculturality", "i-com": "Mensch und Computer 2019", icail: "International Conference on Artificial Intelligence and Law",
    idpl: "International Data Privacy Law", ipr: "Internet Policy Review Journal on Internet Regulation", eurousec: "European Symposium on Usable Security",
    clsr: "Computer Law & Security Review", "esec/fse": "Proceedings of the ACM Joint Meeting on European Software Engineering Conference and Symposium on the Foundations of Software Engineering",
    stast: "Socio-Technical Aspects in Security and Trust", mps: "Proceedings of the 2nd International Workshop on Multimedia Privacy and Security",
    icegov: "International Conference Series on Theory and Practice of Electronic Governance", nordchi: "Nordic Conference on Human-Computer Interaction", websci: "Web Science" };
  const NONE = new Set(["na", "n/a", "none", "none listed", "nothing specific mentioned", "not mentioned"]);   // placeholders: nothing named
  const QSCOPE = { ethical_limitations_noted: { f: (p) => ynOf(p.id, "discuss_ethics") === "yes", label: "papers that discuss ethics" } };
  function categoriesFor(key) {
    const themed = THEMES.filter((t) => t.question_key === key);
    if (themed.length) return themed.map((t) => ({ label: t.label_in_paper || t[THEME], analysis: t[THEME], n: +t.n_papers, pct: t.percent_from_data, ppct: t.percent_printed_in_paper,
      check: t.check, pids: t.papers.split("; ").filter(Boolean), den: t.denominator, denIs: t.denominator_is, where: t.where_in_paper, coded: "" }));
    // one category for "nothing named": blank, '--', 'na', 'none', ... (for a yes/no question: no answer)
    const yn = /Yes/.test((QS.find((x) => x.key === key) || {}).values || ""), PH = yn ? "(no answer)" : "(none named)";
    const sc = QSCOPE[key], scope = sc ? FINAL.filter(sc.f) : FINAL;
    const out = {}, codedAs = {};
    scope.forEach((p) => { const d = (DEC[p.id] || {})[key]; if (!d) return; let vals = themesOf(d);
      if (!vals.length) vals = items(d.cons).map((x) => x.trim().toLowerCase().replace(/\s+/g, " ")).filter((x) => x)
        .map((x) => (x === "disagree-pending" ? "(left unresolved in negotiation)" : NONE.has(x) || x === "--" || (key === "legal_pincites" && x === "no") ? PH : x));
      if (key === "conference_list") vals = vals.map((v) => { const name = VENUE[v] || v; (codedAs[name] = codedAs[name] || new Set()).add(v); return name; });
      if (key === "years_list") vals = YEAR_AS[p.id] ? [YEAR_AS[p.id]] : YEAR_MARK[p.id] ? vals.map((v) => v + YEAR_MARK[p.id]) : vals;
      if (vals.length > 1) vals = vals.filter((v) => v !== PH);   // a placeholder next to a real answer
      if (!vals.length) vals = [PH]; new Set(vals).forEach((v) => (out[v] = out[v] || []).push(p.id)); });
    const order = (v) => (v === PH ? 2 : v.startsWith("(") ? 1 : 0);
    return Object.entries(out).sort((a, b) => order(a[0]) - order(b[0]) || (key === "years_list" ? a[0].localeCompare(b[0]) : b[1].length - a[1].length || a[0].localeCompare(b[0])))
      .map(([v, ps]) => ({ label: v, analysis: "", n: ps.length, pct: Math.round((100 * ps.length) / scope.length), ppct: "", check: "", pids: ps, den: scope.length,
        denIs: sc ? sc.label : "papers", where: "", coded: codedAs[v] ? [...codedAs[v]].join("; ") : "" }));
  }
  // two years outside 2018 to 2022, marked where the year is shown
  const ACM_STAST = "https://dl.acm.org/doi/proceedings/10.1145/3167996";
  const YEAR_MARK = { S3: "*", C9222: "†" };
  const YEAR_AS = { C9222: "2018" };       // the year it is counted under (the coders entered 2017)
  const PAPER_NOTE = {
    S3: () => "* 2016: a seed paper (known before the 2018 to 2022 search), which is why it is outside the range.",
    C9222: () => `† A 2018 paper: it is in the proceedings of the 7th Workshop on Socio-Technical Aspects in Security and Trust (STAST 2017), published by ACM in 2018 (<a href="${ACM_STAST}" rel="noreferrer noopener">dl.acm.org/doi/proceedings/10.1145/3167996</a>). Both coders coded 2017; it is counted under 2018.`,
  };
  // facts that help to read a question's numbers next to the paper
  const QNOTE = {
    conference_list: () => `Venues are named as in Table 8 of the paper. ${pchip("S2")} was published at the DPM workshop held with ESORICS and is coded ESORICS; ${pchip("S3")} is coded Lecture Notes in Informatics (its bibliography entry is an arXiv preprint).`,
    years_list: () => `${pchip("S3")} ${PAPER_NOTE.S3()} ${pchip("C9222")} ${PAPER_NOTE.C9222()}`,
    multiRegulation_paper: () => { const n = FINAL.filter((p) => new Set(themesOf((DEC[p.id] || {}).main_regulations_list)).size > 1).length;
      return `This is the coders' own yes/no answer. Counting the laws named under "Primary law being studied", grouped as in the paper (for example, the CCPA and the CPRA as one law), ${n} papers name more than one law.`; },
  };
  const whereOf = (key) => (THEMES.find((t) => t.question_key === key) || {}).where_in_paper || "";
  const FLOW_HINT = '<p class="hint">Left: consensus codes. Right: themes as reported. Band height: final-corpus papers with the code; theme counts include each paper once. Click a code or a theme to list its papers.</p>';
  // everything about one question: on its own page (question.html), or opened under its row on the Themes page (inline)
  function questionBlocks(key, inline) {
    const H = inline ? "h3" : "h2", hid = (x) => (inline ? "" : ` id="${x}"`), uid = (x) => (inline ? `${x}-${key}` : x);
    const catId = (i) => (inline ? `cat-${key}-${i}` : `cat-${i}`);
    const everyHead = ["paper_id", "title", "coder_1", "coder_1_code", "coder_2", "coder_2_code", "agreement", "consensus_code", "themes_counted_in_paper"];
    const everyRow = (p) => { const d = (DEC[p.id] || {})[key] || {}; return [p.id, p.title, d.c1, plainCode(d.c1code), d.c2, plainCode(d.c2code), d.agree, plainCode(d.cons), d.themes]; };
    if (NOTCODED.has(key)) return { mount() {}, html: `<p class="lead">Each coder copied a quote of the paper's conclusion for reference. It was not coded or negotiated and is not part of any count or statistic.</p>
        ${dlLine(() => [`question_${key}.csv`, everyHead, FINAL.map(everyRow)], "Download this table (CSV)", "3_deep_coding/coding_decisions.csv")}
        <div class="tablewrap box"><table><thead><tr><th>Paper</th><th>Coder 1</th><th>Coder 2</th></tr></thead><tbody>
        ${FINAL.map((p) => { const d = (DEC[p.id] || {})[key] || {}; return `<tr><td>${pchip(p.id)}<div class="small muted">${esc(p.title)}</div></td><td class="code">${chip("plain", esc(d.c1))}${showCode(d.c1code)}</td><td class="code">${chip("plain", esc(d.c2))}${showCode(d.c2code)}</td></tr>`; }).join("")}</tbody></table></div>` };
    const r = RES[key] || {}, cats = catsOf(key), themed = THEMED.has(key);
    const resCols = [["consensus = one coder's answer", "agreed with one coder"], ["consensus = both coders' answers combined", "combined both codes"], ["consensus = revised answer", "revised in negotiation"], ["agreed; consensus edited", "agreed, then edited"]];
    const den = cats.length ? cats[0].den : FINAL.length, denIs = cats.length ? cats[0].denIs : "papers", top = cats.slice(0, 30), hasCoded = cats.some((c) => c.coded);
    const settled = resCols.filter(([c]) => +r[c] > 0).map(([c, l]) => chip("plain", `${l}: ${esc(r[c])}`)).join("");
    const html = `${inline && QNOTE[key] ? `<p class="hint">${QNOTE[key]()}</p>` : ""}
      <p class="tags">Disagreements settled (papers): ${settled || "—"} <a href="${addr("coding.html", { qk: key, ag: "disagree" })}">the disagreements →</a> <a href="${addr("coding.html", { qk: key })}">all codes for this question →</a></p>
      <${H}${hid("chart")}>${themed ? `Papers per theme <span class="muted">(percent of ${denIs.startsWith("all ") ? `all ${esc(den)} ${esc(denIs.slice(4))}` : `the ${esc(den)} ${esc(denIs)}`})</span>` : `Answers across ${den === FINAL.length ? `the ${FINAL.length} final papers` : `the ${den} ${esc(denIs)}`}`}</${H}>
      ${cats.length > top.length ? `<p class="hint">Chart: the ${top.length} largest of ${cats.length} categories.</p>` : ""}
      ${HC ? `<div class="card"><div id="${uid("qchart")}" class="chart" style="height:calc(${top.length} * 1.75rem + 4.2rem)"></div></div><div id="${uid("picked")}"></div>` : noCharts}
      <${H}${hid("categories")}>${themed ? "Themes and their papers" : "Answers and their papers"}</${H}>
      ${dlLine(() => [`${key}_categories.csv`, themed ? ["theme_as_printed", "theme_in_analysis_script", "papers", "percent_data", "percent_paper", "paper_ids"] : ["answer"].concat(hasCoded ? ["coded_as"] : [], ["papers", "percent", "paper_ids"]),
        cats.map((c) => (themed ? [c.label, c.analysis, c.n, c.pct, c.ppct, c.pids.join("; ")] : [c.label].concat(hasCoded ? [c.coded] : [], [c.n, c.pct, c.pids.join("; ")])))], "Download this table (CSV)", themed ? "4_thematic_analysis/theme_counts.csv" : "")}
      <div class="tablewrap"><table><thead><tr><th>${themed ? "Theme (as printed)" : key === "conference_list" ? "Venue" : "Answer"}</th>${themed ? "<th>Theme in the analysis script</th>" : ""}${hasCoded ? "<th>Coded as</th>" : ""}<th class="n">Papers</th><th class="n">% data</th>${themed ? '<th class="n">% paper</th>' : ""}<th>Papers in this category</th></tr></thead><tbody>
      ${cats.map((c, i) => `<tr id="${catId(i)}"><td><b>${esc(c.label)}</b></td>${themed ? `<td class="small muted">${esc(c.analysis)}</td>` : ""}${hasCoded ? `<td class="small muted">${esc(c.coded)}</td>` : ""}<td class="n">${c.n}</td><td class="n">${esc(c.pct)}</td>${themed ? `<td class="n">${esc(c.ppct)} ${c.check === "match" ? '<span class="ok" title="matches the paper">✓</span>' : c.check ? chip("split", esc(c.check)) : ""}</td>` : ""}<td class="pcell">${c.pids.map((x) => pchip(x)).join("")}</td></tr>`).join("")}
      </tbody></table></div>
      ${themed ? `<${H}${hid("flow")}>Codes to themes</${H}>${FLOW_HINT}${palPicker()}<div class="card flowcard"><div class="flow" id="${uid("flowbox")}"></div><p class="dl"><a href="${flowSvg(key)}" download data-flowsvg="${esc(key)}">Download this figure (SVG)</a></p></div>` : ""}
      <${H}${hid("every")}>Every final paper's codes for this question</${H}>
      ${dlLine(() => [`question_${key}.csv`, everyHead, FINAL.map(everyRow)], "Download this table (CSV)", "3_deep_coding/coding_decisions.csv")}
      <details class="every"${!inline && location.hash === "#every" ? " open" : ""}><summary><span class="cbox" aria-hidden="true"><span class="caret"></span></span>Show all ${FINAL.length} papers</summary>
      <div class="tablewrap box"><table><thead><tr><th>Paper</th><th>Coder 1</th><th>Coder 2</th><th>Agreement</th><th>Consensus (before themes)</th><th>Theme(s) counted</th></tr></thead><tbody>
      ${FINAL.map((p) => { const d = (DEC[p.id] || {})[key] || {}; return `<tr class="${d.agree === "disagree" ? "dis" : ""}"><td>${pchip(p.id)}<div class="small muted">${esc(p.title)}</div></td><td class="code">${chip("plain", esc(d.c1))}${showCode(d.c1code)}</td><td class="code">${chip("plain", esc(d.c2))}${showCode(d.c2code)}</td><td>${agreeChip(d.agree)}</td><td class="code">${showCode(d.cons)}</td><td>${themesOf(d).map((t) => themeLink(key, t, true, inline)).join("") || '<span class="muted">—</span>'}</td></tr>`; }).join("")}
      </tbody></table></div></details>`;
    const mount = () => {
      const pick = (c) => { const bx = document.getElementById(uid("picked")); if (!bx) return;
        bx.innerHTML = `<div class="card picked-card"><div class="head"><span>${esc(c.label)} <span class="muted">· ${plural(c.n, "paper")}</span></span><button type="button" class="linkbtn" aria-label="Close">✕</button></div>
          <div class="plist">${c.pids.map((pid) => `<a href="${L.paper(pid)}"><span class="pid">${esc(pid)}</span>${esc((PAPid[pid] || {}).title || "")}</a>`).join("")}</div></div>`;
        bx.querySelector("button").addEventListener("click", () => (bx.innerHTML = "")); scrollCues(bx); };
      drawChart(uid("qchart"), () => ({
        chart: { type: "bar" }, title: { text: null }, legend: { enabled: false },
        xAxis: { categories: top.map((c) => c.label), labels: { style: { width: Math.round(Math.min(rootPx() * 19, ((document.getElementById(uid("qchart")) || {}).clientWidth || 800) * 0.42)) + "px", textOverflow: "ellipsis" } } },
        yAxis: { title: { text: "papers" }, allowDecimals: false, max: den ? +den : undefined, endOnTick: false },
        tooltip: { formatter() { const c = top[this.point.index]; return `<b>${esc(c.label)}</b><br>${c.n} papers · ${esc(c.pct)}% of ${esc(den)}${c.ppct !== "" ? ` (paper: ${esc(c.ppct)}%)` : ""}<br><span style="color:#5a6470">click for the papers</span>`; } },
        plotOptions: { series: { color: PAL[0], cursor: "pointer", point: { events: { click() { pick(top[this.index]); } } }, dataLabels: { enabled: true, format: "{y}" } } },
        series: [{ name: "papers", data: top.map((c) => c.n) }],
      }));
      if (themed) mountSankey(document.getElementById(uid("flowbox")), key, { catLink: (rn) => { const i = catIdx(key, rn.th); return i < 0 ? "" : `#${catId(i)}`; } });
    };
    return { html, mount };
  }
  // the summary table written in LaTeX (scripts/soktable.py → figures/sok_table.*), on the Themes page
  function sokTable() {
    const sz = FIG["sok_table.svg"] || [680, 1100];
    const html = `
      <h2 id="sok">${sn("themes", "sok")}Summary table (LaTeX)</h2>
      <p class="lead">The same ${FINAL.length} papers, grouped by type of study, with everything coded as symbols: ● yes, ○ no, – does not apply. Made by <code>scripts/soktable.py</code> from the released CSV files.</p>
      <p class="dl"><a class="btnlink" href="figures/sok_table.tex" download>${DL_ICON}LaTeX source (.tex)</a><a class="btnlink" href="figures/sok_table.svg" download>${DL_ICON}Rendered table (SVG)</a><a class="btnlink" href="figures/sok_table.csv" download>${DL_ICON}The table as data (CSV)</a>
        <span class="zoom" role="group" aria-label="Zoom">Zoom <button type="button" data-z="-1" aria-label="Smaller">−</button><span class="zv"></span><button type="button" data-z="1" aria-label="Larger">+</button><button type="button" data-z="fit">Fit</button></span></p>
      <div class="card sokbox"><div class="soksvg"><img src="figures/sok_table.svg" width="${Math.round(sz[0])}" height="${Math.round(sz[1])}" alt="Summary table of the ${FINAL.length} final papers, grouped by type of study: one row per paper, one column per theme or answer"></div></div>`;
    const mount = () => {
      // the LaTeX table's width is in rem, so the Text size buttons scale it as well; it is drawn into the page (not as an
      // image) so that its papers are links (each to the paper's landing page)
      const box = main.querySelector(".sokbox"), Z = [0.5, 0.6, 0.75, 0.9, 1, 1.15, 1.35, 1.6, 2]; let zi = 4, fig = box.querySelector("img");
      const apply = (z) => { fig.style.width = (sz[0] * 0.11 * z).toFixed(1) + "rem"; fig.style.height = "auto"; main.querySelector(".zv").textContent = Math.round(z * 100) + "%"; };
      const useSvg = (t) => {
        const holder = box.querySelector(".soksvg"); holder.innerHTML = t;
        const svg = holder.querySelector("svg"); if (!svg) return;
        svg.setAttribute("role", "img"); svg.setAttribute("aria-label", `Summary table of the ${FINAL.length} final papers; each paper links to the paper's page at its publisher or venue`);
        svg.removeAttribute("width"); svg.removeAttribute("height");
        // a new tab opened from the Anonymous GitHub website inherits its sandbox (no cookies, no storage), which can break
        // a publisher's page; there a paper opens in this tab, as every other outside link of the site does
        svg.querySelectorAll("a").forEach((a) => { if (!SANDBOX) a.setAttribute("target", "_blank"); a.setAttribute("rel", "noopener noreferrer"); });
        fig = svg; apply(Z[zi]);
      };
      // the SVG text comes in a script (the Anonymous GitHub website refuses fetch); until then, or without it, the image stays
      if (window.SOK_SVG) useSvg(window.SOK_SVG);
      else { const sc = document.createElement("script"); sc.src = "data/soktable.js" + (M.sokv ? "?v=" + M.sokv : ""); sc.onload = () => { if (window.SOK_SVG) useSvg(window.SOK_SVG); }; document.head.appendChild(sc); }
      main.querySelectorAll("[data-z]").forEach((b) => b.addEventListener("click", () => {
        if (b.dataset.z === "fit") { const z = (box.clientWidth - 30) / (sz[0] * 0.11 * rootPx()); apply(z); zi = Z.reduce((best, v, i) => (Math.abs(v - z) < Math.abs(Z[best] - z) ? i : best), 0); return; }
        zi = Math.min(Z.length - 1, Math.max(0, zi + +b.dataset.z)); apply(Z[zi]); }));
      apply(Z[zi]);
    };
    return { html, mount };
  }
  // not on the Themes page: the conclusion quote (not coded) and "Partially relevant"
  const THEMES_HIDE = new Set(["papers_main_conclusion_is", "multiMethods_paperFlag"]);
  function pageThemes() {
    const secs = [["General", "Descriptives"], ["Technical", "Technical"], ["Legal", "Legal"], ["Ethics", "Ethics"]];
    const TQ = QS.filter((q) => !THEMES_HIDE.has(q.key)), sok = sokTable();
    const wanted = (P.get("open") || "").split(",").filter((k) => TQ.some((q) => q.key === k));
    main.innerHTML = `
      <h1>${sn("themes")}Themes</h1>
      <p class="lead">The Question Set (Table 1). Click a question to open its answers, themes and papers. Every table of the paper, made from the data: <a href="paper-tables.html">${secNum("themes", "ptables")} The paper's tables</a>.</p>
      <h2 id="questions">${sn("themes", "questions")}Questions</h2>
      ${dlLine(() => ["question_set.csv", ["section", "question", "question_key", "values", "comment (Table 1)", "reported_in", "categories"],
        TQ.map((q) => [q.section, q.label, q.key, q.values, q.comment, whereOf(q.key), q.coded ? catsOf(q.key).length : "not coded"])], "Download this table (CSV)", "3_deep_coding/question_set.csv")}
      <div class="tablewrap"><table class="qtable"><thead><tr><th>Question</th><th>Values</th><th>Comment (Table 1)</th><th class="n">Categories</th></tr></thead><tbody>
      ${secs.map(([s, lab]) => `<tr class="secrow" id="sec-${s}"><td colspan="4">${esc(lab)}</td></tr>` + TQ.filter((q) => q.section === s).map((q) => `
        <tr class="qrow" id="q-${esc(q.key)}" data-q="${esc(q.key)}"><td><button type="button" class="qtoggle" aria-expanded="false" aria-controls="qd-${esc(q.key)}"><span class="cbox" aria-hidden="true"><span class="caret"></span></span><b>${esc(q.label)}</b></button> ${whereOf(q.key) ? chip("plain", esc(whereOf(q.key))) : ""}${q.coded ? "" : NC_CHIP}</td>
          <td>${esc(q.values)}</td><td class="small">${esc(q.comment)}</td><td class="n">${q.coded ? catsOf(q.key).length : "—"}</td></tr>
        <tr class="qdetail" id="qd-${esc(q.key)}" hidden><td colspan="4"><div class="qbody"></div></td></tr>`).join("")).join("")}
      </tbody></table></div>
      <p class="small muted">Files: ${fileLink("4_thematic_analysis/theme_counts.csv")}, ${fileLink("4_thematic_analysis/code_to_theme_mapping.csv")}.</p>
      ${sok.html}
      <h2 id="tree">${sn("themes", "tree")}The Question Set as a tree</h2>
      <p class="hint">Counts: consensus answers of the ${FINAL.length} final papers. A question opens in the table above; a branch folds.</p>
      <div class="card mmcard"><div id="mm" class="mmwrap"></div></div>
      <h2 id="flows">${sn("themes", "flows")}Codes to themes</h2>
      ${FLOW_HINT}
      ${palPicker()}
      ${QS.filter((q) => THEMED.has(q.key)).map((q) => `<section class="card flowcard"><h3 id="flow-${esc(q.key)}"><button type="button" class="linkbtn qopen" data-q="${esc(q.key)}">${esc(q.label)}</button> ${chip("plain", esc(whereOf(q.key)))}</h3>
        <div class="flow" data-flow="${esc(q.key)}"></div>
        <p class="dl"><a href="${flowSvg(q.key)}" download data-flowsvg="${esc(q.key)}">Download this figure (SVG)</a></p></section>`).join("")}`;
    const isOpen = new Set();
    const remember = () => { const u = new URLSearchParams(location.search); if (isOpen.size) u.set("open", [...isOpen].join(",")); else u.delete("open");
      const q = u.toString(); history.replaceState(history.state, "", location.pathname + (q ? "?" + q : "") + location.hash); };
    function toggle(key, want, scroll) {
      const row = document.getElementById("q-" + key), det = document.getElementById("qd-" + key); if (!row || !det) return;
      const on = want == null ? det.hidden : want, body = det.querySelector(".qbody");
      if (on && det.hidden) {
        const b = questionBlocks(key, true), lab = esc(QLAB[key] || key);
        body.innerHTML = `<div class="qbar"><span>${lab}</span><button type="button" class="qclose" data-q="${esc(key)}">Close ▲</button></div>${b.html}
          <p class="qend"><button type="button" class="qclose" data-q="${esc(key)}">▲ Close ${lab}</button></p>`;
        det.hidden = false; b.mount(); scrollCues(body); isOpen.add(key);
      }
      else if (!on && !det.hidden) { dropCharts(body); body.innerHTML = ""; det.hidden = true; isOpen.delete(key); }
      row.classList.toggle("open", !det.hidden); row.querySelector(".qtoggle").setAttribute("aria-expanded", String(!det.hidden));
      remember();
      if (scroll && !det.hidden) row.scrollIntoView({ block: "start" });
    }
    main.querySelector(".qtable").addEventListener("click", (e) => {
      const row = e.target.closest && e.target.closest("tr.qrow"); if (!row) return;
      if ((e.target.closest("a") && !e.target.closest(".qtoggle")) || (window.getSelection && String(window.getSelection()).trim())) return;
      toggle(row.dataset.q);
    });
    main.addEventListener("click", (e) => {
      const b = e.target.closest && e.target.closest("button.qopen"); if (b) { toggle(b.dataset.q, true, true); return; }
      const c = e.target.closest && e.target.closest("button.qclose");
      if (c) { const row = document.getElementById("q-" + c.dataset.q); toggle(c.dataset.q, false); if (row) row.scrollIntoView({ block: "nearest" }); return; }
      const a = e.target.closest && e.target.closest('a[href^="#cat-"]'); if (!a) return;
      const h = a.getAttribute("href"), m = /^#cat-(.+)-(\d+)$/.exec(h); if (!m || document.getElementById(h.slice(1))) return;
      e.preventDefault(); toggle(m[1], true);
      const t = document.getElementById(h.slice(1)); if (t) { history.replaceState(history.state, "", location.pathname + location.search + h); t.scrollIntoView(); }
    });
    wanted.forEach((k) => toggle(k, true));
    mountMindMap(document.getElementById("mm"), { onQuestion: (k) => toggle(k, true, true) });
    sok.mount();
    main.querySelectorAll("[data-flow]").forEach((el) => { const key = el.dataset.flow;
      mountSankey(el, key, { catLink: (r) => { const i = catIdx(key, r.th); return i < 0 ? "" : `#cat-${key}-${i}`; } }); });
  }
  function pageQuestion() {
    const key = P.get("q") || "", q = QS.find((x) => x.key === key);
    if (!q) { main.innerHTML = back("themes.html") + `<p>There is no question "${esc(key)}".</p>`; return; }
    const b = questionBlocks(key, false);
    main.innerHTML = `${back("themes.html")}<h1>${esc(q.label)}</h1>
      <p class="tags">${chip("plain big", esc(q.section))}${whereOf(key) ? chip("plain big", esc(whereOf(key))) : ""}${NOTCODED.has(key) ? NC_CHIP : ""}</p>
      <dl class="kv"><dt>Values</dt><dd>${esc(q.values)}</dd><dt>Comment (Table 1)</dt><dd>${esc(q.comment)}</dd>${QNOTE[key] ? `<dt>Note</dt><dd>${QNOTE[key]()}</dd>` : ""}</dl>
      ${b.html}`;
    b.mount();
  }

  // ================================================================== IRR (pre-resolution)
  function pageIRR() {
    if (!AG) { main.innerHTML = "<p>No agreement data.</p>"; return; }
    const qs = AG.questions;
    const qrows = qs.filter((r) => r.question_key !== "ALL" && r.question_key !== "include" && r.krippendorff_alpha !== "");
    const nComp = qrows.length ? +qrows[0].n_papers_compared : FINAL.length, nOne = FINAL.length - nComp;
    const ALPHA_TIP = `One value per question: Krippendorff's α computed once from both coders' answers on all ${nComp} papers together ` +
      `(each paper is one unit with two answers). It is not an average of per-paper values. α = 1 − observed disagreement / disagreement ` +
      `expected by chance. 1 means perfect agreement, 0 means agreement at chance level. Because α corrects for chance, it is low when almost ` +
      `all answers are the same (for example, nearly every answer to Evidence of non-compliance is yes): there, a few disagreements lower it a lot.`;
    const RL = { case: "case & spacing", placeholder: "placeholder", encoding: "HTML code", punctuation: "punctuation", plural: "plural", example: "example text",
      typo: "misspelling", pincite: "pincite notation", split: "several in one entry", epd53: "Article 5(3)", wp29: "Art. 29 Working Party", name: "venue name", ccpa: "CCPA/CPRA", meaning: "same meaning" };
    const rules = AG.rules || {}, col = AG.collapsed || [], qorder = new Map(QS.map((q, i) => [q.key, i]));
    const nRule = {}; col.forEach((r) => (r.rule ? r.rule.split("; ") : []).forEach((x) => (nRule[x] = (nRule[x] || 0) + 1)));
    const prm = { cq: P.get("cq") || "", cr: P.get("cr") || "" };
    const gm = new Map();
    col.forEach((r) => { const k = r.question_key + "\u0000" + r.treated_as; if (!gm.has(k)) gm.set(k, { q: r.question_key, t: r.treated_as, items: [], rules: new Set() });
      const g = gm.get(k); g.items.push(r); (r.rule ? r.rule.split("; ") : []).forEach((x) => g.rules.add(x)); });
    const groups = [...gm.values()].sort((x, y) => (qorder.get(x.q) ?? 99) - (qorder.get(y.q) ?? 99) || (x.t.startsWith("(") - y.t.startsWith("(")) || x.t.localeCompare(y.t));
    const shown = groups.filter((g) => (!prm.cq || g.q === prm.cq) && (!prm.cr || g.rules.has(prm.cr)));
    const qlab = (k) => QLAB[k] || k, ruleChip = (x) => `<span class="chip rule" data-tip="${esc(rules[x] || "")}">${esc(RL[x] || x)}</span>`;
    // each compared paper's two answers per question, as compared (after the merging); written by scripts/compute_agreement.py
    const ansOf = {}; (AG.answers ? rowsOf(AG.answers.cols, AG.answers.rows) : []).forEach((r) => (ansOf[r.q] = ansOf[r.q] || []).push(r));
    const ansCell = (v) => (v === "(nothing named)" ? '<i class="muted">nothing named</i>' : showCode(v));
    const sameAns = (a, b) => items(a).sort().join("\u0000") === items(b).sort().join("\u0000");
    const wanted = (P.get("open") || "").split(",").filter((k) => ansOf[k]);
    const openMerged = !!(prm.cq || prm.cr) || location.hash === "#merged";
    main.innerHTML = `
      <h1>${sn("irr")}Inter-rater agreement (IRR), pre-resolution</h1>
      <p class="lead">The two coders' independent answers before disagreements were negotiated (paper Section 3.4), on the ${nComp} final papers both coders coded${nOne > 0 ? ` (in the other ${nOne}, one coder voted the paper not relevant and entered noGoodFit in place of codes for most or all questions)` : ""}. Krippendorff's α with the MASI set distance (partial credit when two lists of codes overlap; the ordinary α for single answers). Answers that differ only in wording, spelling or notation are merged first (<a href="#merged">list</a>). The primary-conclusion quote is not coded and not included. Computed by <code>scripts/compute_agreement.py</code> from the released CSV files. Every disagreement and how it was resolved: <a href="coding.html?ag=disagree">coding-table, disagreements</a>.</p>
      <h2 id="per-question">${sn("irr", "per-question")}Per question</h2>
      <p class="hint">One α per question, computed over all ${nComp} papers at once. Not an average. ${tipBtn(ALPHA_TIP, "How α is computed")} Click a question for each paper's two answers.</p>
      ${dlLine(() => ["irr_pre_resolution_by_question.csv", ["question_key", "section", "question", "answer_type", "krippendorff_alpha"], qrows.map((r) => [r.question_key, r.section, r.question, r.answer_type, r.krippendorff_alpha])], "Download this table (CSV)", "3_deep_coding/irr_pre_resolution_by_question.csv")}
      <div class="tablewrap"><table class="qtable irrq"><thead><tr><th>Question</th><th>Section</th><th>Answer type</th><th class="n">Krippendorff's α <span class="sub">one value per question, ${nComp} papers</span> ${tipBtn(ALPHA_TIP, "How α is computed")}</th></tr></thead><tbody>
        ${qrows.map((r) => { const k = esc(r.question_key); return `<tr class="qrow" id="q-${k}" data-q="${k}"><td><button type="button" class="qtoggle" aria-expanded="false" aria-controls="qd-${k}"><span class="cbox" aria-hidden="true"><span class="caret"></span></span><b>${esc(r.question)}</b></button></td><td class="small">${esc(r.section)}</td><td class="small">${esc(r.answer_type)}</td><td class="n">${esc(r.krippendorff_alpha)}</td></tr>
          <tr class="qdetail" id="qd-${k}" hidden><td colspan="4"><div class="qbody"></div></td></tr>`; }).join("")}
      </tbody></table></div>
      <details class="acc" id="merged"${openMerged ? " open" : ""}><summary><span class="cbox" aria-hidden="true"><span class="caret"></span></span><h2>${sn("irr", "merged")}Answers counted as the same</h2></summary><div class="acc-body">
      <p class="lead">Entries merged because they are the same; all other entries count as written.</p>
      <dl class="rules">${Object.keys(rules).filter((x) => nRule[x]).map((x) => `<div><dt>${ruleChip(x)} ${plural(nRule[x], "entry", "entries")}</dt><dd>${esc(rules[x])}</dd></div>`).join("")}</dl>
      <form class="controls" method="get" action="irr.html#merged">
        ${wanted.length ? `<input type="hidden" name="open" value="${esc(wanted.join(","))}">` : ""}
        <label class="check">question <select name="cq"><option value="">all questions</option>${[...new Set(groups.map((g) => g.q))].map((k) => `<option value="${esc(k)}"${k === prm.cq ? " selected" : ""}>${esc(qlab(k))}</option>`).join("")}</select></label>
        <label class="check">rule <select name="cr"><option value="">all rules</option>${Object.keys(rules).filter((x) => nRule[x]).map((x) => `<option value="${esc(x)}"${x === prm.cr ? " selected" : ""}>${esc(RL[x] || x)}</option>`).join("")}</select></label>
        <a href="irr.html#merged">Clear</a>
      </form>
      <div class="count">${plural(shown.length, "group")} · ${plural(shown.reduce((n, g) => n + g.items.length, 0), "entry", "entries")}</div>
      ${dlLine(() => ["irr_merged_answers.csv", ["question_key", "question", "treated_as", "answer_as_entered", "times_entered", "rule"], shown.flatMap((g) => g.items.map((r) => [r.question_key, r.question, r.treated_as, r.answer_as_entered, r.times_entered, r.rule]))], "Download this table (CSV)", "3_deep_coding/irr_pre_resolution_collapsed_answers.csv")}
      <div class="tablewrap box"><table><thead><tr><th>Question</th><th>Counted as</th><th>Entered as <span class="small">(times entered · rule)</span></th></tr></thead><tbody>
      ${shown.map((g) => `<tr><td class="small">${esc(qlab(g.q))}</td><td>${g.t === "(nothing named)" ? "<i>nothing named</i>" : esc(g.t)}</td><td><ul class="ents">${g.items.map((r) =>
        `<li>${r.answer_as_entered === "(left blank)" ? "<i>left blank</i>" : esc(r.answer_as_entered)} <span class="small muted">×${esc(r.times_entered)}</span> ${r.rule ? r.rule.split("; ").map(ruleChip).join("") : '<span class="small muted">as entered</span>'}</li>`).join("")}</ul></td></tr>`).join("")}
      </tbody></table></div></div></details>`;
    // a question's papers: the two answers as compared, and the outcome of the negotiation
    const panel = (key) => {
      const rows = ansOf[key] || [], lab = esc(qlab(key)), res = (r) => (DEC[r.pid] || {})[key] || {};
      const head = ["paper_id", "title", "coder_1", "coder_1_answer_as_compared", "coder_2", "coder_2_answer_as_compared", "consensus_code", "how_resolved"];
      return `<div class="qbar"><span>${lab}</span><button type="button" class="qclose" data-q="${esc(key)}">Close ▲</button></div>
        <p class="hint">Each paper's two answers as they were compared (answers that say the same thing merged, ${secNum("irr", "merged")}) and the outcome of the negotiation. Shaded: the two answers differ.</p>
        ${dlLine(() => [`irr_answers_${key}.csv`, head, rows.map((r) => [r.pid, (PAPid[r.pid] || {}).title || "", r.c1, plainCode(r.a1), r.c2, plainCode(r.a2), plainCode(res(r).cons), res(r).how || ""])], "Download this table (CSV)", "3_deep_coding/irr_pre_resolution_compared_answers.csv")}
        <div class="tablewrap box"><table><thead><tr><th>Paper</th><th>First coder</th><th>Second coder</th><th>Resolution</th></tr></thead><tbody>
        ${rows.map((r) => { const d = res(r); return `<tr${sameAns(r.a1, r.a2) ? "" : ' class="dis"'}><td>${pchip(r.pid)}<div class="small muted">${esc((PAPid[r.pid] || {}).title || "")}</div></td>
          <td class="code">${chip("plain", esc(r.c1))}${ansCell(r.a1)}</td><td class="code">${chip("plain", esc(r.c2))}${ansCell(r.a2)}</td>
          <td class="code">${showCode(d.cons)}<div class="small muted">${esc(resLabel(d.how, d.matches && d.matches !== "both coders" ? d.matches : ""))}</div></td></tr>`; }).join("")}
        </tbody></table></div>
        <p class="qend"><button type="button" class="qclose" data-q="${esc(key)}">▲ Close ${lab}</button></p>`;
    };
    const isOpen = new Set();
    const remember = () => { const u = new URLSearchParams(location.search); if (isOpen.size) u.set("open", [...isOpen].join(",")); else u.delete("open");
      const q = u.toString(); history.replaceState(history.state, "", location.pathname + (q ? "?" + q : "") + location.hash); };
    function toggle(key, want, scroll) {
      const row = document.getElementById("q-" + key), det = document.getElementById("qd-" + key); if (!row || !det) return;
      const on = want == null ? det.hidden : want, body = det.querySelector(".qbody");
      if (on && det.hidden) { body.innerHTML = panel(key); det.hidden = false; scrollCues(body); isOpen.add(key); }
      else if (!on && !det.hidden) { body.innerHTML = ""; det.hidden = true; isOpen.delete(key); }
      row.classList.toggle("open", !det.hidden); row.querySelector(".qtoggle").setAttribute("aria-expanded", String(!det.hidden));
      remember();
      if (scroll && !det.hidden) row.scrollIntoView({ block: "start" });
    }
    main.querySelector(".irrq").addEventListener("click", (e) => {
      const row = e.target.closest && e.target.closest("tr.qrow"); if (!row) return;
      if (window.getSelection && String(window.getSelection()).trim()) return;
      toggle(row.dataset.q);
    });
    main.addEventListener("click", (e) => {
      const c = e.target.closest && e.target.closest("button.qclose"); if (!c) return;
      const row = document.getElementById("q-" + c.dataset.q); toggle(c.dataset.q, false); if (row) row.scrollIntoView({ block: "nearest" });
    });
    wanted.forEach((k) => toggle(k, true));
  }

  // ================================================================== Codes: the codebook, every paper's codes, the summary table
  // the codebook as it was used: every code the coders entered per question (data/3_deep_coding/codebook.csv, by
  // scripts/codebook.py); the wordings of one code are merged
  const CBK = window.CODEBOOK ? rowsOf(window.CODEBOOK.cols, window.CODEBOOK.rows) : [], CB_NONE = (window.CODEBOOK || {}).nocode || {};
  const CB_RULES = {      // the rules page of the coding tool (data/3_deep_coding/coding_guidelines.md)
    lim: "technical v. legal limitations: is this a matter of interpretation (legal) or a hard limitation in the paper (technical)",
    pin: "legal pincites: turn to binary (yes,no) rather than listing them all" };
  const CB_RULE_OF = { technical_limitations_noted: "lim", technical_limitations_were: "lim", legal_limitations_noted: "lim", legal_limitations_were: "lim", legal_pincites: "pin" };
  // what is needed to read a question's codes
  const CB_NOTE = {
    conference_list: () => "Venues by their abbreviation in the paper (Table 8); a code's full name and the coders' wordings are in its tooltip. S2 (the DPM workshop held with ESORICS) is coded ESORICS; S3 is coded LNI (Lecture Notes in Informatics).",
    years_list: () => "2016: S3, a seed paper. 2017: C9222, published in 2018 in the STAST 2017 proceedings; on the other tabs it is counted under 2018.",
    multiRegulation_paper: () => QNOTE.multiRegulation_paper(),
  };
  const jsonList = (v) => { if (!v) return []; try { return JSON.parse(v); } catch (x) { return []; } };
  const natural = new Intl.Collator("en", { numeric: true, sensitivity: "base" }).compare;
  const PIN_GROUPS = [["GDPR: articles", (l) => /^Art\. .* GDPR$/.test(l)], ["GDPR: recitals", (l) => /^Recital .* GDPR$/.test(l)],
    ["ePrivacy Directive", (l) => /ePrivacy Directive$/.test(l)], ["CCPA and its regulations", (l) => /CCPA$/.test(l)],
    ["US Code of Federal Regulations", (l) => /CFR §/.test(l)],
    ["Other laws", (l) => /Working Party|UWG$|e-Commerce Directive$|Data Protection Directive$|^Swiss Federal Ordinance/.test(l)],
    ["Not a provision", () => true]];
  function codebookHtml() {
    if (!CBK.length) return '<p class="small muted">(The codebook needs data/codebook.js.)</p>';
    const by = {}; CBK.forEach((r) => (by[r.question_key] = by[r.question_key] || []).push(r));
    const FC = flowColors(), neutral = cssVar("--line-2", "#A2A2A2");
    const venueName = (r) => { for (const w of [r.code].concat(jsonList(r.also_entered_as))) { const v = VENUE[String(w).toLowerCase()]; if (v) return v; } return ""; };
    const pill = (r, inGroup) => {
      const n = +r.papers_consensus, m = +r.papers_coders, also = jsonList(r.also_entered_as), th = jsonList(r.themes), venue = r.question_key === "conference_list" ? venueName(r) : "";
      const tip = [r.code + (venue ? ": " + venue : ""),
        `In the consensus record of ${plural(n, "paper")}; ${m ? `a coder entered it for ${plural(m, "paper")}` : "set in the negotiation (no coder had entered it)"}.`,
        also.length ? "Also written: " + also.join(" · ") : "", th.length && !inGroup ? "Counted under: " + th.join("; ") : ""].filter(Boolean).join("\n");
      const text = r.code.length > 72 ? r.code.slice(0, 70).replace(/\s+\S*$/, "") + " …" : r.code;
      return `<button type="button" class="cbp" data-cbq="${esc(r.question_key)}" data-cbc="${esc(r.code)}" data-tip="${esc(tip + "\nClick for its papers.")}" aria-pressed="false">${esc(text)}<span class="n" aria-label="${plural(n, "paper")}">${n}</span></button>`;
    };
    const box = (g) => `<div class="cbg" style="--tc:${esc(g.col)}"><div class="cbgh"><span class="cbgn">${esc(g.label)}</span>${g.n != null ? `<span class="cbgc">${plural(g.n, "paper")}</span>` : `<span class="cbgc">${plural(g.rows.length, "code")}</span>`}</div><div class="pills">${g.rows.map((r) => pill(r, true)).join("")}</div></div>`;
    // the boxes of a question: the paper's themes (in the colors of the codes-to-themes flows), the laws as the paper
    // groups them, or, for pincites, the law of the provision
    const CAPTION = {
      theme: (q) => `<b>Grouped by theme</b> The paper's themes for this question${whereOf(q.key) ? ` (${esc(whereOf(q.key))})` : ""}, in the colors of the codes-to-themes flows; a code sits under each theme it was counted under. The number on a box: the papers counted under the theme.`,
      law: () => "<b>Grouped by law</b> The laws as the paper counts them (the CCPA and the CPRA together, as CCPA/CPRA). The number on a box: the papers counted under the law.",
      provision: () => "<b>Grouped by law</b> Every provision in one notation (Art., Recital, §), in the order of its number; the coders' wordings are in the tooltips. The number on a box: its codes.",
    };
    const kindOf = (q) => (THEMED.has(q.key) ? "theme" : q.key === "main_regulations_list" ? "law" : q.key === "legal_pincites" ? "provision" : "");
    const groupsFor = (q, rows) => {
      let G = null;
      if (THEMED.has(q.key)) G = flowData(q.key).right.map((r) => ({ key: r.th, label: r.label, n: r.n, col: r.col }));
      else if (q.key === "main_regulations_list") G = catsOf(q.key).map((c, j) => ({ key: c.label, label: c.label, n: c.n, col: FC[j % FC.length] }));
      if (G) {
        const at = new Map(G.map((g) => [g.key, Object.assign(g, { rows: [] })])), rest = [];
        rows.forEach((r) => { const th = jsonList(r.themes).filter((t) => at.has(t)); if (th.length) th.forEach((t) => at.get(t).rows.push(r)); else rest.push(r); });
        const out = G.filter((g) => g.rows.length);
        if (rest.length) out.push({ label: "Not counted under a theme", n: null, col: neutral, rows: rest });
        return out;
      }
      if (q.key === "legal_pincites") {
        const out = PIN_GROUPS.map(([label, test]) => ({ label, test, n: null, rows: [] }));
        rows.forEach((r) => out.find((g) => g.test(r.code)).rows.push(r));
        return out.filter((g) => g.rows.length).map((g, j) => Object.assign(g, { col: g.label === "Not a provision" ? neutral : FC[j % FC.length], rows: g.rows.slice().sort((a, b) => natural(a.code, b.code)) }));
      }
      return null;
    };
    const card = (q) => {
      const rows = by[q.key] || [], groups = groupsFor(q, rows), rule = CB_RULES[CB_RULE_OF[q.key]], none = +CB_NONE[q.key] || 0, note = CB_NOTE[q.key] ? CB_NOTE[q.key]() : "";
      const wide = !!groups || rows.length > 16, capped = groups ? groups.length > 9 : rows.length > 40;
      const body = groups ? `<p class="cbcap">${CAPTION[kindOf(q)](q)}</p><div class="cbgroups">${groups.map(box).join("")}</div>` : `<div class="pills">${rows.map((r) => pill(r, false)).join("")}</div>`;
      return `<section class="cbq${wide ? " wide" : ""}" id="cb-${esc(q.key)}">
        <div class="cbhead"><h4>${esc(q.label)}</h4><span class="chip plain">${plural(rows.length, "code")}</span>${whereOf(q.key) ? chip("plain", esc(whereOf(q.key))) : ""}${THEMED.has(q.key) ? `<a class="cblink" href="themes.html#flow-${esc(q.key)}">codes to themes →</a>` : ""}</div>
        <p class="cbdesc">${esc(q.comment || "")}${q.values ? ` <span class="muted">Values: ${esc(q.values)}.</span>` : ""}</p>
        ${rule ? `<p class="cbrule"><b>Coding rule</b> ${esc(rule)}</p>` : ""}${note ? `<p class="cbnote">${note}</p>` : ""}
        <div class="cbbody${capped ? " capped" : ""}">${body}</div>
        ${capped ? `<button type="button" class="linkbtn cbmore" aria-expanded="false">Show all ${rows.length} codes ▼</button>` : ""}
        <div class="cbpanel" hidden></div>
        ${none ? `<p class="cbnone">No code for ${plural(none, "paper")}: the answer was blank, “--”, “na” or “none”.</p>` : ""}</section>`;
    };
    const head = ["section", "question_key", "question", "code", "also_entered_as", "papers_consensus", "papers_coders", "themes"];
    return `<p class="lead">Every code of the consensus records of the ${FINAL.length} final papers, for the ${QC.length} coded questions; different wordings of one code, the coders' own included, are one code. The number on a code: the final papers whose consensus record has it. Each code's wordings and counts are in its tooltip; a click on a code lists its papers.</p>
      ${dlLine(() => ["codebook.csv", head, CBK.map((r) => head.map((h) => r[h]))], "Download the codebook (CSV)", "3_deep_coding/codebook.csv")}
      ${["General", "Technical", "Legal", "Ethics"].map((sec) => `<h3 class="cbsech">${sec}</h3><div class="cbgrid">${QC.filter((q) => q.section === sec).map(card).join("")}</div>`).join("")}`;
  }
  const cbNorm = (t) => unent(String(t)).toLowerCase().replace(/\s+/g, " ").trim();
  function codePanel(r) {
    const key = r.question_key, pids = String(r.consensus_papers || "").split("; ").filter(Boolean).sort(cmpId);
    const words = new Set([r.code].concat(jsonList(r.also_entered_as)).map(cbNorm));
    const venueOf = (pid) => { const v = items(((DEC[pid] || {}).conference_list || {}).cons)[0] || "";
      const hit = CBK.find((x) => x.question_key === "conference_list" && [x.code].concat(jsonList(x.also_entered_as)).map(cbNorm).includes(cbNorm(v))); return hit ? hit.code : v; };
    const yearOf = (pid) => { const c = catsOf("years_list").find((x) => x.pids.includes(pid)); return c ? c.label : ""; };
    // the papers of the code, counted by the categories of another question (each paper once per category)
    const by = (q, label) => {
      if (q === key) return "";
      const cats = catsOf(q).map((c) => [c.label, c.pids.filter((x) => pids.includes(x)).length]).filter((c) => c[1])
        .sort((a, b) => (q === "years_list" ? natural(a[0], b[0]) : b[1] - a[1] || natural(a[0], b[0])));      // years in date order
      return cats.length ? `<div class="cbbk"><span class="bkl">${esc(label)}</span>${cats.map(([l, n]) => `<span class="bkc">${esc(l)}<b>${n}</b></span>`).join("")}</div>` : "";
    };
    const answer = (pid) => items(((DEC[pid] || {})[key] || {}).cons).map((x) => (words.has(cbNorm(x)) ? `<mark>${esc(x)}</mark>` : esc(x))).map((x) => `<div>${x}</div>`).join("") || '<span class="muted">—</span>';
    const head = ["paper_id", "title", "year", "venue", "consensus_answer"];
    return `<div class="cbph"><span><b>${esc(r.code)}</b> <span class="muted">· ${esc(QLAB[key] || key)} · ${plural(pids.length, "paper")}</span></span><button type="button" class="qclose cbclose">Close ▲</button></div>
      <div class="cbbks">${by("years_list", "Year")}${by("main_regulations_list", "Primary law")}${by("technical_type_of_study", "Type of study")}</div>
      ${dlLine(() => [`code_${key}_${r.code.replace(/[^\w.-]+/g, "_").slice(0, 40)}.csv`, head, pids.map((pid) => [pid, (PAPid[pid] || {}).title || "", yearOf(pid), venueOf(pid), plainCode(((DEC[pid] || {})[key] || {}).cons)])], "Download these papers (CSV)")}
      <div class="tablewrap box"><table><thead><tr><th>Paper</th><th>Year</th><th>Venue</th><th>Consensus answer (${esc(QLAB[key] || key)})</th></tr></thead><tbody>
      ${pids.map((pid) => `<tr class="clickable" data-href="${L.paper(pid)}#codes"><td>${pchip(pid)}<div class="small">${esc((PAPid[pid] || {}).title || "")}</div></td><td class="nowrap">${esc(yearOf(pid))}</td><td class="nowrap">${esc(venueOf(pid))}</td><td class="code">${answer(pid)}</td></tr>`).join("")}
      </tbody></table></div>`;
  }
  // a click on a code: its panel under the card (state in the address: ?cb=question~code#cb-question)
  function openCode(q, code, scroll) {
    const card = document.getElementById("cb-" + q), r = CBK.find((x) => x.question_key === q && x.code === code); if (!card || !r) return;
    const panel = card.querySelector(".cbpanel"), same = !panel.hidden && panel.dataset.code === code;
    document.querySelectorAll(".cbpanel:not([hidden])").forEach((x) => { x.hidden = true; x.innerHTML = ""; x.dataset.code = ""; });
    document.querySelectorAll("button.cbp.on").forEach((x) => { x.classList.remove("on"); x.setAttribute("aria-pressed", "false"); });
    const u = new URLSearchParams(location.search);
    if (same) { u.delete("cb"); }
    else {
      panel.innerHTML = codePanel(r); panel.hidden = false; panel.dataset.code = code; scrollCues(panel);
      card.querySelectorAll("button.cbp").forEach((x) => { if (x.dataset.cbc === code) { x.classList.add("on"); x.setAttribute("aria-pressed", "true"); } });
      u.set("cb", q + "~" + code);
      if (scroll) panel.scrollIntoView({ block: "nearest" });
    }
    const t = u.toString(); history.replaceState(history.state, "", location.pathname + (t ? "?" + t : "") + (same ? location.hash : "#cb-" + q));
  }
  document.addEventListener("click", (e) => {
    const c = e.target.closest && e.target.closest("button.cbp"); if (c) { openCode(c.dataset.cbq, c.dataset.cbc, true); return; }
    const x = e.target.closest && e.target.closest("button.cbclose"); if (x) { const card = x.closest(".cbq"); openCode(card.id.slice(3), card.querySelector(".cbpanel").dataset.code, false); }
  });
  document.addEventListener("click", (e) => {
    const b = e.target.closest && e.target.closest("button.cbmore"); if (!b) return;
    if (!b.dataset.more) b.dataset.more = b.textContent;
    const capped = b.previousElementSibling.classList.toggle("capped");
    b.setAttribute("aria-expanded", String(!capped)); b.textContent = capped ? b.dataset.more : "Show fewer ▲";
  });
  function pageCodes() {
    const mode = P.get("mode") === "themes" ? "themes" : "codes";
    const cell = (p, q) => { const d = (DEC[p.id] || {})[q.key] || {}, t = themesOf(d), v = mode === "themes" && t.length ? t : items(d.cons);
      if (q.key !== "years_list" || !YEAR_MARK[p.id]) return v;
      return (mode === "themes" && YEAR_AS[p.id] ? [YEAR_AS[p.id]] : v).map((x) => x + YEAR_MARK[p.id]); };
    if (location.hash === "#sok") { location.replace(UIURL("themes.html#sok")); return; }      // the summary table is on Themes now
    const wantCode = (P.get("cb") || "").split("~");
    main.innerHTML = `
      <h1>${sn("codes")}Codes</h1>
      <h2 id="codebook">${sn("codes", "codebook")}Codebook</h2>
      ${codebookHtml()}
      <h2 id="per-paper">${sn("codes", "per-paper")}Consensus codes per paper</h2>
      <p class="lead">Rows: the ${FINAL.length} final papers (Appendix F order). Columns: the ${QC.length} coded questions. Cells: ${mode === "themes" ? "themes, or the consensus answer where a question has no themes" : "consensus codes as entered, before themes"}.</p>
      <p class="switch">Show: ${mode === "codes" ? "<b>consensus codes (before themes)</b>" : `<a href="codes.html">consensus codes (before themes)</a>`} · ${mode === "themes" ? "<b>themes</b>" : `<a href="codes.html?mode=themes">themes</a>`}</p>
      ${dlLine(() => [`all_codes_${mode}.csv`, ["paper_id", "appendix_F_number", "title"].concat(QC.map((q) => q.label)), FINAL.map((p) => [p.id, p.appF, p.title].concat(QC.map((q) => cell(p, q).join("; "))))], "Download this table (CSV)", "3_deep_coding/coding_decisions.csv")}
      <div class="tablewrap box" id="matrix"><table class="matrix"><thead><tr><th>Paper</th>${QC.map((q) => `<th><a href="${L.q(q.key)}">${esc(q.label)}</a></th>`).join("")}</tr></thead><tbody>
      ${FINAL.map((p) => `<tr><td>${pchip(p.id)} <span class="small muted">#${esc(p.appF)}</span><div class="small">${esc(p.title)}</div></td>${QC.map((q) => `<td>${cell(p, q).map((x) => `<div>${esc(x)}</div>`).join("") || '<span class="muted">—</span>'}</td>`).join("")}</tr>`).join("")}
      </tbody></table></div>`;
    if (wantCode.length > 1) openCode(wantCode[0], wantCode.slice(1).join("~"), false);
  }

  // ================================================================== Who coded
  function pageCoders() {
    const c = M.coders || {};
    const tbl = (h, rows) => `<div class="tablewrap"><table><thead><tr>${h.map((x, i) => `<th${i ? ' class="n"' : ""}>${esc(x)}</th>`).join("")}</tr></thead><tbody>${(rows || []).map((r) => `<tr>${r.map((x, i) => `<td${i ? ' class="n"' : ""}>${esc(i ? fmt(x) : x)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
    const cc = (c.cull_counts || []).slice().sort((a, b) => +b[4] - +a[4]), dc = (c.code_counts || []).slice().sort((a, b) => +b[1] - +a[1]);
    const cpairs = (c.cull_pairs || []).slice().sort((a, b) => +b[1] - +a[1]), dpairs = (c.code_pairs || []).slice().sort((a, b) => +b[1] - +a[1]);
    const totVotes = cc.reduce((a, r) => a + +r[4], 0), totCoded = dc.reduce((a, r) => a + +r[1], 0), exa = (G.exa65 || {}).n;
    main.innerHTML = `
      <h1>${sn("coders")}Coders stats</h1>
      <p class="lead">Pseudonyms Coder A to Coder F, the same in culling and deep coding. Culling: ${fmt(totVotes)} votes by ${cc.length} coders. Deep coding: ${fmt(totCoded)} coder-paper assignments by ${dc.length} coders (two coders per final-corpus paper).</p>
      <h2 id="charts">${sn("coders", "charts")}Charts</h2>
      <div class="grid2">
        <div class="card">${HC ? '<div id="ch_cv" class="chart" style="height:19rem"></div>' : noCharts}</div>
        <div class="card">${HC ? '<div id="ch_cp" class="chart" style="height:19rem"></div>' : noCharts}</div>
        <div class="card">${HC ? '<div id="ch_dv" class="chart" style="height:18rem"></div>' : noCharts}</div>
        <div class="card">${HC ? '<div id="ch_dp" class="chart" style="height:18rem"></div>' : noCharts}</div>
      </div>
      <h2 id="ties">${sn("coders", "ties")}How ties were broken</h2>
      <div class="grid2">
        <div class="card"><h3>Culling</h3><p>Split votes: revote by the same two coders (<a href="${L.list("split")}">${fmt((G.split || {}).n)} papers</a>). Still split: Coder D applied the exclusionary criteria of Table 9 (<a href="${L.list("exa65")}">${exa} papers</a>${c.n_criteria && exa ? `; ${c.n_criteria - exa} other records have a criterion code but were decided by the revote` : ""}).</p></div>
        <div class="card"><h3>Deep coding</h3><p>Two independent coder records and one negotiated consensus record per paper; Coder D broke ties when the two coders could not agree (the consensus record is the outcome; ties are not counted per paper). ${esc(c.n_relevance_disputes_final)} final-corpus papers: one coder first voted not relevant; the consensus kept the paper (<a href="${L.list("reldispute")}">list</a>).</p></div>
      </div>
      <details class="acc" id="tables"${location.hash === "#tables" ? " open" : ""}><summary><span class="cbox" aria-hidden="true"><span class="caret"></span></span><h2>${sn("coders", "tables")}All counts as tables</h2></summary><div class="acc-body">
        <h3>Culling</h3>${tbl(["Coder", "Calibration votes", "Round-1 votes", "Revote votes", "Total"], cc)}${tbl(["Coders who voted on the same paper (round 1)", "Papers"], cpairs)}
        <p class="dl">Data files: ${fileLink("2_culling/coder_counts.csv")}, ${fileLink("2_culling/coder_pairs.csv")}</p>
        <h3>Deep coding</h3>${tbl(["Coder", "Papers coded", "Final corpus", "Removed"], dc)}${tbl(["Coder pair", "Papers coded", "Final corpus"], dpairs)}
        <p class="dl">Data files: ${fileLink("3_deep_coding/coder_counts.csv")}, ${fileLink("3_deep_coding/coder_pairs.csv")}</p>
      </div></details>`;
    if (!HC) return;
    const col = (title, cats, series, ytitle) => ({ chart: { type: "column" }, title: { text: title }, xAxis: { categories: cats },
      yAxis: { title: { text: ytitle }, stackLabels: { enabled: true, style: { color: cssVar("--ink", "#1C1C21"), textOutline: "none", fontWeight: "600", fontSize: Math.round(rootPx() * 0.7) + "px" } } },
      plotOptions: { column: { stacking: "normal", pointPadding: 0.08, groupPadding: 0.12 } }, tooltip: { shared: true }, series });
    drawChart("ch_cv", () => col("Culling: votes per coder", cc.map((r) => r[0]), [
      { name: "round 1 (pairs)", data: cc.map((r) => +r[2]), color: PAL[0] }, { name: "calibration (all five)", data: cc.map((r) => +r[1]), color: PAL[5] }, { name: "revote", data: cc.map((r) => +r[3]), color: PAL[1] }], "votes"));
    drawChart("ch_dv", () => col("Deep coding: papers per coder", dc.map((r) => r[0]), [
      { name: "final corpus", data: dc.map((r) => +r[2]), color: PAL[2] }, { name: "removed at deep coding", data: dc.map((r) => +r[3]), color: PAL[8] }], "papers"));
    const heat = (el, title, pairs, coders, unit) => {
      const idx = Object.fromEntries(coders.map((x, i) => [x, i])), data = [];
      pairs.forEach(([pair, n]) => { const pp = String(pair).split(" + ").map((s) => s.trim()); if (pp.length === 2 && pp.every((x) => x in idx)) data.push([idx[pp[0]], idx[pp[1]], +n], [idx[pp[1]], idx[pp[0]], +n]); });
      drawChart(el, () => ({ chart: { type: "heatmap", plotBorderWidth: 0 }, title: { text: title }, xAxis: { categories: coders, opposite: true, lineWidth: 0 }, yAxis: { categories: coders, title: null, reversed: true },
        colorAxis: { min: 0, minColor: cssVar("--bg", "#F4F4F6"), maxColor: PAL[0] }, legend: { align: "right", layout: "vertical", verticalAlign: "middle", symbolHeight: Math.round(rootPx() * 9) },
        tooltip: { formatter() { return `<b>${coders[this.point.x]} + ${coders[this.point.y]}</b>: ${fmt(this.point.value)} ${unit}`; } },
        series: [{ name: unit, borderWidth: 2, borderColor: cssVar("--panel", "#ffffff"), nullColor: "transparent", data,
          dataLabels: { enabled: true, formatter() { return this.point.value ? fmt(this.point.value) : ""; }, style: { color: "contrast", textOutline: "none", fontWeight: "600" } } }] }));
    };
    heat("ch_cp", "Culling: coders who voted on the same paper", cpairs, cc.map((r) => r[0]), "records");
    heat("ch_dp", "Deep coding: coder pairs", dpairs.map((r) => [r[0], r[1]]), dc.map((r) => r[0]), "papers");
  }

  // ================================================================== 2023-2024 expansion
  const XR = X ? rowsOf(X.cols, X.rows) : [];
  XR.forEach((o) => (o._s = [o.id, o.title, o.doi, o.found].join(" ").toLowerCase()));
  const XP = X ? Object.fromEntries(X.papers.map((p) => [p.paper_id, p])) : {};
  const XD = {}; if (X) X.decisions.forEach((r) => { const o = {}; X.dcols.forEach((c, i) => (o[c] = r[i])); (XD[o.pid] = XD[o.pid] || {})[o.q] = o; });
  function pageExpansion() {
    if (!X) { main.innerHTML = "<p>No expansion data.</p>"; return; }
    const XI = M.xinfo || {};
    const cnt = {}; XR.forEach((o) => { const k = o.final.split(" (")[0]; cnt[k] = (cnt[k] || 0) + 1; });
    const rel = XR.filter((o) => o.final.startsWith("relevant")).length, full = X.papers.length;
    const XF = [["", "All papers", () => true], ["rel", "Relevant", (o) => o.final.startsWith("relevant")], ["full", "Fully deep-coded", (o) => !!o.adv],
      ["nr", "Not relevant", (o) => o.final.startsWith("not relevant")], ["nap", "Not a paper", (o) => o.final === "not a paper"], ["rv", "Went to the revote", (o) => !!o.rvv]];
    const prm = { xq: (P.get("xq") || "").trim(), xf: XF.some((x) => x[0] === P.get("xf")) ? P.get("xf") : "", page: P.get("page") || "" };
    const toks = prm.xq.toLowerCase().split(/\s+/).filter(Boolean), pred = XF.find((x) => x[0] === prm.xf)[2];
    const hit = XR.filter((o) => pred(o) && toks.every((t) => o._s.includes(t)));
    const pg = pageNo(hit.length, prm.page), shown = hit.slice((pg - 1) * PER, pg * PER);
    const XHEAD = ["paper_id", "title", "doi", "url", "found_via", "round1_votes", "revote_votes", "round1_outcome", "revote_outcome", "final_culling_decision", "fully_deep_coded"];
    const xrow = (o) => [o.id, o.title, o.doi, o.url, o.found, o.r1v, o.rvv, o.r1, o.rv, o.final, o.adv];
    const outKey = (k) => (k.startsWith("relevant") ? "rel" : k.startsWith("not relevant") ? "nr" : k === "not a paper" ? "nap" : "");
    const stat = (title, big, sub, href) => `<a class="card stat" href="${href}"><span class="small muted">${title}</span><span class="statbig">${big}</span><span class="small">${sub}</span></a>`;
    main.innerHTML = `
      <h1>${sn("expansion")}2023-2024 expansion</h1>
      <p class="lead">Papers published in 2023 and 2024, culled${XI.cull_coders ? " by " + esc(XI.cull_coders.join(", ")) : ""} and deep-coded${XI.code_coders ? " by " + esc(XI.code_coders.join(", ")) : ""} (same pseudonyms as for 2018-2022) with the same Question Set. As for 2018-2022, papers still split after the revote went through the exclusionary criteria; all of them were excluded. Deep coding stopped after ${full} papers; only those are included. Ids start with E. Data: <a href="downloads.html#d-5_expansion_2023_2024">data/5_expansion_2023_2024/</a>.</p>
      <div class="stats">
        ${stat("Culled", fmt(XR.length), `records${XI.n_culled_distinct ? ` (${fmt(XI.n_culled_distinct)} distinct papers)` : ""}; title and abstract, two coders each`, "expansion.html#culling")}
        ${stat("Relevant", fmt(rel), `records${XI.n_relevant_distinct ? ` (${fmt(XI.n_relevant_distinct)} distinct papers; some were pulled twice)` : ""}; both coders, in round 1 or after the revote`, addr("expansion.html", { xf: "rel" }, "#culling"))}
        ${stat("Fully deep-coded", fmt(full), "two coders and a negotiated consensus record", "#coded")}
      </div>
      ${HC ? '<div class="card"><div id="x_c" class="chart" style="height:15rem"></div></div>' : noCharts}
      <h2 id="coded">${sn("expansion", "coded")}Fully deep-coded papers</h2>
      ${dlLine(() => ["expansion_coded_papers.csv", ["paper_id", "title", "doi", "url", "coders", "coder_relevance_votes", "consensus_date_utc"], X.papers.map((p) => [p.paper_id, p.title, p.doi, p.url, p.coders, p.coder_relevance_votes, p.consensus_date_utc])], "Download this table (CSV)", "5_expansion_2023_2024/coded_papers.csv")}
      <div class="tablewrap"><table><thead><tr><th>Paper</th><th>Title</th><th>Coders</th></tr></thead><tbody>
      ${X.papers.map((p) => `<tr class="clickable" data-href="${L.xp(p.paper_id)}"><td>${pchip(p.paper_id, L.xp(p.paper_id), p.title)}</td><td class="ttl">${esc(p.title)}</td><td class="small">${esc(p.coders || "—")}</td></tr>`).join("")}</tbody></table></div>
      <h2 id="culling">${sn("expansion", "culling")}Culling</h2>
      <form class="controls" method="get" action="expansion.html#culling" role="search">
        <input type="text" name="xq" value="${esc(prm.xq)}" placeholder="Search titles, DOIs, ids" aria-label="Search expansion papers">
        <select name="xf" aria-label="Show">${XF.map(([k, l]) => `<option value="${k}"${k === prm.xf ? " selected" : ""}>${esc(l)}</option>`).join("")}</select>
        <input type="submit" value="Search"> <a href="expansion.html#culling">Clear</a>
      </form>
      <div class="count">${plural(hit.length, "paper")}</div>
      ${dlLine(() => ["expansion_culling.csv", XHEAD, hit.map(xrow)], `Download these ${fmt(hit.length)} rows (CSV)`, "5_expansion_2023_2024/culling_decisions.csv")}
      ${pager("expansion.html", prm, hit.length, "#culling")}
      <div class="tablewrap"><table><thead><tr><th>Paper</th><th>Title</th><th>Round 1</th><th>Revote</th><th>Decision</th><th>Fully deep-coded</th></tr></thead><tbody>
      ${shown.map((o) => `<tr${o.adv && XP[o.id] ? ` class="clickable" data-href="${L.xp(o.id)}"` : ""}><td><span class="pchip">${esc(o.id)}</span></td><td class="ttl">${hl(o.title, toks)}<div class="small muted">${esc(o.found)}</div></td><td class="votes">${voteChips(o.r1v)}</td><td class="votes">${voteChips(o.rvv)}</td>
        <td>${decBadge(o.final)}${decNote(o.final)}</td><td>${o.adv && XP[o.id] ? pchip(o.id, L.xp(o.id), o.title) : '<span class="muted">—</span>'}</td></tr>`).join("")}
      </tbody></table></div>
      ${pager("expansion.html", prm, hit.length, "#culling")}`;
    const ce = Object.entries(cnt).sort((a, b) => b[1] - a[1]);
    drawChart("x_c", () => ({ chart: { type: "bar" }, title: { text: "Culling outcome (log scale)" }, xAxis: { categories: ce.map((e) => e[0]) }, yAxis: { type: "logarithmic", title: { text: "records" } }, legend: { enabled: false },
      tooltip: { pointFormat: "<b>{point.y:,.0f}</b> records<br><span style=\"color:#5a6470\">click for the list</span>" },
      colors: ce.map(([k]) => (k.startsWith("relevant") ? PAL[2] : k === "not a paper" ? PAL[8] : k.startsWith("not relevant") ? PAL[3] : PAL[5])),
      plotOptions: { series: { colorByPoint: true, cursor: "pointer", point: { events: { click() { const k = outKey(ce[this.index][0]); location.href = UIURL(addr("expansion.html", { xf: k }, "#culling")); } } },
        dataLabels: { enabled: true, format: "{point.y:,.0f}" } } },
      series: [{ name: "records", data: ce.map((e) => e[1]) }] }));
  }
  function pageXPaper() {
    const pid = P.get("id") || "", p = XP[pid], c = XR.find((o) => o.id === pid);
    if (!p && !c) { main.innerHTML = back("expansion.html") + `<p>There is no expansion record "${esc(pid)}".</p>`; return; }
    const d = XD[pid] || {};
    const QROWS = QS.filter((q) => d[q.key]);
    const rows = QROWS.map((q) => { const x = d[q.key];
      const qcell = `<td><b>${esc(q.label)}</b><div class="small muted">${esc(q.section)}</div></td>`, c1 = `<td class="code">${chip("plain", esc(x.c1))}${showCode(x.c1code)}</td>`, c2 = `<td class="code">${chip("plain", esc(x.c2))}${showCode(x.c2code)}</td>`;
      if (NOTCODED.has(q.key)) return `<tr class="ncrow">${qcell}${c1}${c2}<td colspan="3">${NC_CHIP}</td></tr>`;
      return `<tr class="${x.agree === "disagree" ? "dis" : ""}">${qcell}${c1}${c2}<td>${agreeChip(x.agree)}</td><td class="code">${showCode(x.cons)}</td><td class="small">${esc(resLabel(x.how, x.matches && x.matches !== "both coders" ? x.matches : ""))}</td></tr>`; }).join("");
    main.innerHTML = `${back("expansion.html")}
      <h1>${esc((p && p.title) || (c && c.title) || pid)}</h1>
      <p class="tags">${p ? chip("big yes", "fully deep-coded") : ""}${c ? decBadge(c.final) : ""}</p>
      <dl class="kv"><dt>Paper id</dt><dd>${esc(pid)}</dd>
        ${c ? `<dt>DOI / URL</dt><dd>${c.doi ? esc(c.doi) + " · " : ""}${urlLink(c.url)}</dd><dt>Culling</dt><dd>${voteChips(c.r1v)}${c.rvv ? ` <span class="small muted">revote</span> ${voteChips(c.rvv)}` : ""}<div class="small muted">${esc(c.final)}</div></dd>` : ""}
        ${p ? `<dt>Coders</dt><dd>${esc(p.coders || "—")} <span class="small muted">${esc(p.coder_relevance_votes)}</span></dd>` : ""}</dl>
      ${rows ? `<h2 id="codes">How this paper was coded</h2>
        ${dlLine(() => [`expansion_codes_${pid}.csv`, DEC_CSV_HEAD.slice(0, 11), QROWS.map((q) => decCsvRow(pid, q.key, d[q.key]).slice(0, 11))], "Download this table (CSV)", "5_expansion_2023_2024/coding_decisions.csv")}
        <div class="tablewrap box"><table><thead><tr><th>Question</th><th>Coder 1</th><th>Coder 2</th><th>Agreement</th><th>Consensus</th><th>How resolved</th></tr></thead><tbody>${rows}</tbody></table></div>` : ""}`;
  }

  // ================================================================== The paper's tables (scripts/paper_tables.py)
  // Every data-driven table of the paper, made from the released CSV files: the HTML version of each table, its LaTeX
  // source and the table as data. The papers behind each row are listed (each opens its page).
  function pageTables() {
    const T = window.PAPER_TABLES;
    if (!T) { main.innerHTML = "<p>No tables.</p>"; return; }
    const chips = (ids, link) => ids.map((id) => pchip(id, link(id), "")).join("");
    const papersCell = (ids, link) => (ids && ids.length ? `<details class="pcell"><summary>${plural(ids.length, "paper")}</summary><div class="pchips">${chips(ids, link)}</div></details>` : '<span class="muted">—</span>');
    const srcLink = (s) => { const m = /^data\/(\S+)(.*)$/.exec(s); return m ? fileLink(m[1]) + esc(m[2]) : esc(s); };
    // the paper's value next to the computed one: ✓ same, ✗ differs
    const same = (r, shown) => (r.same === undefined || r.same === null ? '<span class="muted">—</span>'
      : (shown === "" || shown === null || shown === undefined ? "" : esc(shown) + " ") + (r.same ? chip("yes", "✓", "same as the paper") : chip("split", "✗", "differs from the paper")));
    // the columns each table adds to the paper's own (header, cell, class)
    const EXTRA = {
      figure1: [["Paper", (r) => same(r, r.in_paper === null ? "not in the figure" : fmt(r.in_paper)), "n"], ["From", (r) => `<span class="small">${esc(r.extra.how)}</span>`]],
      questions: [["Key", (r) => `<code>${esc(r.extra.question_key)}</code>${String(r.extra.coded || "yes").startsWith("no") ? " " + chip("nc", "not coded", r.extra.coded) : ""}`], ["Paper", (r) => same(r, "")]],
      venues: [["Short", (r) => esc(r.extra.short || "")], ["Paper", (r) => same(r, r.in_paper === null ? "not in the paper" : r.in_paper), "n"], ["Papers", (r, link) => papersCell(r.papers, link)]],
      exclusionary_criteria: [["Paper", (r) => same(r, r.in_paper)], ["Rule", (r) => `<code>${esc(r.extra.code)}</code>`], ["Records", (r) => fmt(r.extra.records), "n"], ["Decided", (r) => fmt(r.extra.decided), "n"], ["Papers", (r, link) => papersCell(r.papers, link)]],
      pincites: [["Paper", (r) => same(r, r.in_paper === null ? "not in the paper" : r.in_paper), "n"], ["Papers", (r, link) => papersCell(r.papers, link)]],
      final_corpus: [["Paper", (r) => same(r, "")], ["Id", (r, link) => chips(r.papers || [], link)]],
      themed: [["n", (r) => fmt(r.n), "n"], ["Paper", (r) => same(r, r.in_paper === null ? "not in the paper" : r.in_paper + "%"), "n"], ["Papers", (r, link) => papersCell(r.papers, link)]],
    };
    const verdict = (t) => {
      const c = t.compare || {};
      const where = c.page ? ` (page ${esc(c.page)} of the paper)` : "";
      if (c.same === null || c.same === undefined) return `<p class="hint">Not compared: ${esc(c.what || "")}.</p>`;
      if (c.same) return `<p class="note">${chip("yes", "✓ same as the paper")} ${esc(c.what)}${where}.</p>`;
      return `<div class="note">${chip("split", "✗ differs from the paper")} in ${plural(c.differences.length, "point")}${where}:<ul>${c.differences.map((d) => `<li>${esc(d)}</li>`).join("")}</ul></div>`;
    };
    const one = (t) => {
      const link = t.key === "exclusionary_criteria" ? L.cull : L.paper, themed = !!t.denominator;
      const ex = EXTRA[themed ? "themed" : t.key] || [], exCol = themed ? t.columns.indexOf("Example") : -1, last = t.columns.length - 1;
      const numCol = (i) => (themed && i === last) || ["Count", "#", "Papers"].includes(t.columns[i]);
      const head = t.columns.map((c, i) => `<th${numCol(i) ? ' class="n"' : ""}>${esc(c)}</th>`).join("") + ex.map(([h, , c]) => `<th${c ? ` class="${c}"` : ""}>${esc(h)}</th>`).join("");
      const ncol = t.columns.length + ex.length;
      let group = null;
      const body = t.rows.map((r) => {
        const sec = r.group && r.group !== group ? `<tr class="secrow"><td colspan="${ncol}">${esc(r.group)}</td></tr>` : "";
        group = r.group || group;
        const cells = r.cells.map((c, i) => {
          if (i === exCol) {
            const miss = r.examples_counted === false ? " " + chip("split", "not counted in this row in the data", "The data does not count this example paper in this row (see the check above the table)") : "";
            return `<td class="small">${esc(c)}${(r.example_papers || []).length ? " " + chips(r.example_papers, link) : ""}${miss}</td>`;
          }
          return `<td${numCol(i) ? ' class="n"' : ""}>${typeof c === "number" ? fmt(c) : esc(c)}${themed && i === last ? "%" : ""}</td>`;
        }).join("");
        return `${sec}<tr>${cells}${ex.map(([, f, c]) => `<td${c ? ` class="${c}"` : ""}>${f(r, link)}</td>`).join("")}</tr>`;
      }).join("");
      const unpr = (t.unprinted_themes || []).filter((x) => x.n);
      return `<h2 id="t-${esc(t.key)}">${esc(t.number)}: ${esc(t.caption)}</h2>
        <p class="hint">${esc(t.what)} From ${t.sources.map(srcLink).join(", ")}.</p>
        ${verdict(t)}
        ${(t.checks || []).map((c) => `<p class="note"><b>Check</b> (scripts/paper_tables.py): ${esc(c)}</p>`).join("")}
        ${(t.info || []).map((c) => `<p class="hint">${esc(c)}</p>`).join("")}
        ${unpr.length ? `<p class="hint">Counted in the data but not a row of the paper's table: ${unpr.map((x) => `${esc(x.theme)} (${fmt(x.n)})`).join("; ")}.</p>` : ""}
        <p class="dl"><a class="btnlink" href="figures/paper_tables/${esc(t.files.tex)}" download>${DL_ICON}LaTeX source (.tex)</a><a class="btnlink" href="figures/paper_tables/${esc(t.files.csv)}" download>${DL_ICON}The table as data (CSV)</a></p>
        <div class="tablewrap"><table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>
        <details class="texsrc"><summary>LaTeX source of ${esc(t.number)}</summary><pre class="ptext">${esc(t.tex)}</pre></details>`;
    };
    const differ = T.tables.filter((t) => t.compare && t.compare.same === false);
    const link = (t) => `<a href="#t-${esc(t.key)}">${esc(t.number)}</a>`;
    main.innerHTML = `
      <h1>${sn("themes", "ptables")}The paper's tables</h1>
      <p class="lead">Every table of the paper (Tables 1 to 10, Appendix F) and the numbers of Figure 1, computed by <code>scripts/paper_tables.py</code> from the released CSV files and compared with what the paper prints (<code>scripts/paper_values.json</code>, taken from the paper's PDF). The <b>Paper</b> column shows the paper's value: ${chip("yes", "✓")} same, ${chip("split", "✗")} differs. Percentages are rounded half up.</p>
      <p class="note">${T.compared - differ.length} of ${T.compared} are the same as the paper: ${T.tables.filter((t) => t.compare && t.compare.same).map(link).join(", ")}.${differ.length ? ` Different: ${differ.map(link).join(", ")}.` : ""}</p>
      <p class="hint">Run it yourself: <code>python3 scripts/paper_tables.py</code> (every table, and the files below) or <code>python3 scripts/paper_tables.py --check</code> (the comparison only). In Python, <code>paper_tables.dataframes()</code> returns each table as a pandas DataFrame.</p>
      ${T.tables.map(one).join("")}`;
  }

  // ================================================================== Recall (data/6_recall/, scripts/recall/)
  function pageRecall() {
    const R = window.RECALL;
    if (!R) { main.innerHTML = "<p>No recall data.</p>"; return; }
    const CAL = rowsOf(R.cal.cols, R.cal.rows), SMP = rowsOf(R.sample.cols, R.sample.rows), H = R.how || {}, I = R.info || {};
    const TOP = R.top, F = R.found, TN = TOP.map((t, i) => "top_run_" + (i + 1));
    const short = (m) => String(m || "").replace(/^[^/]*\//, "");
    const isYes = (a) => /^yes/.test(a || "");
    const calHref = (o) => (o.coding_status ? L.paper(o.paper_id) : L.cull(o.paper_id));
    // one top run's answer; orange when it differs from the ground truth
    const ansChip = (a, gt, place) => {
      if (!a) return '<span class="muted">—</span>';
      const y = isYes(a), wrong = !!gt && y !== isYes(gt);
      const t = `${place} said ${y ? "yes, is relevant" : "no, not relevant"}` + (gt ? (wrong ? (y ? "; wrong: the paper is not relevant (a false positive)" : "; wrong: the paper is relevant (a false negative)") : "; right") : "");
      return chip(wrong ? "split" : y ? "yes" : "plain", (wrong ? "✗ " : "") + (y ? "yes" : "no"), t);
    };
    const ansCells = (o, gt) => TOP.map((t, i) => `<td class="nowrap">${ansChip(o[TN[i]], gt, t.place)}</td>`).join("");
    const ansHead = TOP.map((t) => `<th title="${esc(`${t.place}: ${short(t.model)}, prompt ${t.prompt_version}, ${t.test}, ${t.run_of_this_answer}`)}">${esc(t.place)}</th>`).join("");
    const gtChip = (g) => (!g ? '<span class="muted">—</span>' : isYes(g) ? chip("yes", "relevant", g) : chip("no", "not relevant", g));
    // "Coder D: relevant (coded all questions); Coder F: ..." -> chips
    const relChips = (s) => (!s ? '<span class="muted">—</span>' : s.split("; ").map((x) => { const m = /^(Coder [A-F]): (.*)$/.exec(x);
      return m ? chip(/^relevant/.test(m[2]) ? "yes" : /^not relevant/.test(m[2]) ? "no" : "plain", `${esc(m[1].replace("Coder ", ""))} ${/^relevant/.test(m[2]) ? "✓" : /^not relevant/.test(m[2]) ? "✗" : "?"}`, x) : chip("plain", esc(x)); }).join(""));
    // the coders' votes on the papers a top run called relevant
    const VOTES = {}; R.votes.forEach((v) => (VOTES[v.paper_id] = VOTES[v.paper_id] || []).push(v));
    const vChip = (v) => chip(v.vote === "yes" ? "yes" : "no", `${esc(v.reviewer.replace("Coder ", ""))} ${v.vote === "yes" ? "✓" : "✗"}`,
      `${v.reviewer}${v.role === "tie-breaker" ? " (tie-breaker; had not reviewed this paper)" : ""}: ${v.vote === "yes" ? "relevant" : "not relevant"}, ${v.date}`);
    const peopleCell = (pid, dec) => { const vs = VOTES[pid] || []; if (!vs.length) return '<span class="muted">—</span>';
      const rv = vs.filter((v) => v.role === "reviewer"), tb = vs.filter((v) => v.role === "tie-breaker");
      return `${rv.map(vChip).join("")}${tb.length ? `<span class="small muted"> tie-breaker </span>${tb.map(vChip).join("")}` : ""}<div>${decBadge(dec)}</div>`; };
    const reviewers = [...new Set(R.votes.filter((v) => v.role === "reviewer").map((v) => v.reviewer))];
    const breakers = [...new Set(R.votes.filter((v) => v.role === "tie-breaker").map((v) => v.reviewer))];
    const agreeNo = [], agreeYes = [], split = [];
    F.forEach((f) => { const rv = (VOTES[f.paper_id] || []).filter((v) => v.role === "reviewer"), ys = rv.filter((v) => v.vote === "yes").length;
      (ys === 0 ? agreeNo : ys === rv.length ? agreeYes : split).push(f); });
    const nRel = F.filter((f) => f.human_decision === "relevant").length;
    const ids = (fs) => fs.map((f) => pchip(f.paper_id, L.cull(f.paper_id), f.title)).join(" ");
    const vy = (o) => esc([o.venue, o.year].filter(Boolean).join(" · "));
    // calibration set: counts
    const inSet = CAL.filter((o) => o.in_calibration_set === "yes (both tests)"), zsOnly = CAL.filter((o) => o.in_calibration_set.startsWith("yes (zero-shot"));
    const leftOut = CAL.filter((o) => o.in_calibration_set === "no"), special = CAL.filter((o) => o.in_calibration_set.startsWith("no (special"));
    const nY = inSet.filter((o) => isYes(o.ground_truth)).length, nN = inSet.length - nY;
    const whyOut = {}; leftOut.forEach((o) => { const w = o.why.replace(/^left out: /, ""); whyOut[w] = (whyOut[w] || 0) + 1; });
    const wrongBy = (o) => !!o.ground_truth && TN.some((k) => o[k] && isYes(o[k]) !== isYes(o.ground_truth));
    const CS = [["", "All papers considered", () => true],
      ["set", "In the calibration set (both tests)", (o) => o.in_calibration_set === "yes (both tests)"],
      ["rel", "In the set: relevant", (o) => o.in_calibration_set === "yes (both tests)" && isYes(o.ground_truth)],
      ["nrel", "In the set: not relevant", (o) => o.in_calibration_set === "yes (both tests)" && !!o.ground_truth && !isYes(o.ground_truth)],
      ["wrong", "A top run answered wrong", wrongBy],
      ["zs", "Zero-shot test only (few-shot examples)", (o) => o.in_calibration_set.startsWith("yes (zero-shot")],
      ["out", "Left out", (o) => o.in_calibration_set === "no"],
      ["special", "Special papers (Phase 1 only)", (o) => o.in_calibration_set.startsWith("no (special")]];
    const venues = Object.entries(SMP.reduce((a, o) => ((a[o.venue] = (a[o.venue] || 0) + 1), a), {})).sort((a, b) => b[1] - a[1]).map((e) => e[0]);
    const SF = [["", "All 1,090 papers", () => true],
      ["any", "Called relevant by a top run", (o) => TN.some((k) => isYes(o[k]))],
      ...TOP.map((t, i) => ["r" + (i + 1), `Called relevant by ${t.place}`, (o) => isYes(o[TN[i]])]),
      ["rel", "Relevant after the coders' review", (o) => o.human_decision === "relevant"],
      ...venues.map((v) => ["v:" + v, "Venue: " + v, (o) => o.venue === v])];
    const prm = { cs: CS.some((x) => x[0] === P.get("cs")) ? P.get("cs") : "", cq: (P.get("cq") || "").trim(),
      sf: SF.some((x) => x[0] === P.get("sf")) ? P.get("sf") : "", sq: (P.get("sq") || "").trim(), page: P.get("page") || "" };
    const ctoks = prm.cq.toLowerCase().split(/\s+/).filter(Boolean), stoks = prm.sq.toLowerCase().split(/\s+/).filter(Boolean);
    const chit = CAL.filter((o) => CS.find((x) => x[0] === prm.cs)[2](o) && ctoks.every((t) => [o.paper_id, o.title, o.why, o.coders].join(" ").toLowerCase().includes(t)));
    const shit = SMP.filter((o) => SF.find((x) => x[0] === prm.sf)[2](o) && stoks.every((t) => [o.paper_id, o.title, o.venue, o.year, o.found_via].join(" ").toLowerCase().includes(t)));
    const pg = pageNo(shit.length, prm.page), shown = shit.slice((pg - 1) * PER, pg * PER);
    const hidden = (keys) => keys.filter((k) => prm[k]).map((k) => `<input type="hidden" name="${k}" value="${esc(prm[k])}">`).join("");
    const stat = (title, big, sub, href) => `<a class="card stat" href="${href}"><span class="small muted">${title}</span><span class="statbig">${big}</span><span class="small">${sub}</span></a>`;
    // the settings of the top runs (one value when all agree)
    const SET = TOP.map((t) => R.settings.find((s) => s.run_id === t.run_id && s.prompt_version === t.prompt_version && s.test === t.test) || {});
    const SKEYS = [["model", "Model"], ["model_revision", "Model files (revision)"], ["vllm", "vLLM"], ["thinking", "Thinking"], ["think_max_tokens", "Thinking budget (tokens)"],
      ["reasoning_effort", "Reasoning effort"], ["temperature", "Temperature"], ["top_p", "top_p"], ["top_k", "top_k"], ["min_p", "min_p"], ["presence_penalty", "Presence penalty"],
      ["repetition_penalty", "Repetition penalty"], ["seed", "Seed"], ["max_model_len", "Context (tokens)"], ["text_extractor", "Text of the PDFs"]];
    const setVal = (k) => { const v = [...new Set(SET.map((s) => s[k] || ""))]; return v.length === 1 ? esc(v[0]) : SET.map((s, i) => `${esc(TOP[i].place)}: ${esc(s[k] || "")}`).join(" · "); };
    const runIn = new Set(R.runs.map((r) => r.prompt_version)), topV = new Set(TOP.map((t) => t.prompt_version + " " + t.test));
    const lines = {}; (R.lines || []).forEach((l) => (lines[l[0]] = (lines[l[0]] || 0) + 1));
    const runLine = (r) => `${esc(short(r.model))}, prompt ${esc(r.prompt_version)}, ${esc(r.test)}`;
    const diffHtml = (d) => d.map(([op, t]) => (op === "+" ? `<ins>${esc(t)}</ins>` : op === "-" ? `<del>${esc(t)}</del>` : esc(t))).join("");
    const V = R.prompts.map((p) => p.v);
    // v3's notes number the paper's tables as its draft did then; the final paper's numbers, next to them
    const draftNum = (s) => /Table 10|Appendix G/.test(s || "") ? ' <span class="muted">(These notes use the draft\'s numbering: the refined exclusions are Table 9 (Appendix E) of the final paper, and the list of laws is its Appendix C. The prompts themselves name no table.)</span>' : "";
    const pv = { v: V.includes(P.get("pv")) ? P.get("pv") : V[V.length - 1], t: P.get("pt") === "zs" ? "zs" : "fs", d: P.get("pd") === "full" ? "full" : "diff" };
    const CALHEAD = ["paper_id", "paper_number", "title", "in_calibration_set", "ground_truth", "why", "how_it_entered_coding", "coding_status", "coders", "coder_relevance_votes", ...TN];
    const SMPHEAD = ["order", "paper_id", "title", "venue", "year", "found_via", "culling_votes", ...TN, "called_relevant_by", "human_votes", "human_decision"];
    main.innerHTML = `
      <h1>${sn("recall")}Recall</h1>
      <p class="lead">How many relevant papers did the culling miss? A language model, run on our HPC cluster, read the full text of papers that the culling had voted not relevant. Each run was first graded on a <a href="#calibration">calibration set</a>: papers the coders had decided after reading them in full. In the same run (Phase 6) it decided <a href="#sample">the 1,090</a>: the first 1,090 papers with a readable PDF in a random order of the culled papers that both culling coders voted not relevant. Two coders then read every paper that the top 3 runs called relevant. Data: <a href="downloads.html#d-6_recall">data/6_recall/</a>; scripts: <a href="downloads.html#d-recall">scripts/recall/</a>; recomputed by <code>python3 scripts/recall_tables.py</code>.</p>
      <div class="stats">
        ${stat("Calibration set", `${fmt(nY)} + ${fmt(nN)}`, `relevant + not relevant papers${zsOnly.length ? `; the zero-shot test adds the ${zsOnly.length} not-relevant few-shot examples` : ""}`, "#calibration")}
        ${stat("The 1,090", fmt(SMP.length), `papers read in full and decided${I.pool ? `: those with a readable PDF among orders ${fmt(I.first)} to ${fmt(I.last)} of ${fmt(I.pool)} in random order` : ""}${I.skipped ? `; the other ${fmt(I.skipped)} were skipped` : ""}`, "#sample")}
        ${stat("Called relevant by a top run", fmt(F.length), TOP.map((t) => `${esc(t.place)}: ${esc(t.sample_1090_called_relevant)}`).join(" · ") + " of the 1,090", "#found")}
        ${stat("Relevant after the coders' review", fmt(nRel), `of the ${fmt(F.length)}; two coders read each paper`, "#found")}
      </div>

      <h2 id="top">${sn("recall", "top")}The top 3 runs</h2>
      <p class="hint">Every finished Phase 6 run competes, each of its answers (model, prompt version, test) on its own; they are ranked by sensitivity on the calibration set only (tied runs share a rank and are listed by specificity). The top 3: rank 3 or better. Rule: <code>scripts/recall/calibration_report2.py</code>; recomputed from the answers by <code>scripts/recall_tables.py</code>.</p>
      ${dlLine(() => ["top_runs.csv", ["place", "rank", "model", "prompt_version", "test", "run_of_this_answer", "run_id", "sensitivity", "specificity", "sample_1090_called_relevant"], TOP.map((t) => [t.place, t.rank, t.model, t.prompt_version, t.test, t.run_of_this_answer, t.run_id, t.sensitivity, t.specificity, t.sample_1090_called_relevant])], "Download this table (CSV)", "6_recall/top_runs.csv")}
      <div class="tablewrap"><table><thead><tr><th>Place</th><th>Model, prompt, test</th><th>Run</th><th>Sensitivity ${tipBtn("Relevant papers of the calibration set the run called relevant")}</th><th>Specificity ${tipBtn("Not-relevant papers of the calibration set the run called not relevant")}</th><th class="n">The 1,090: called relevant</th></tr></thead><tbody>
      ${TOP.map((t) => `<tr><td>${chip("big yes", esc(t.place))}<div class="small muted">rank ${esc(t.rank)}</div></td><td>${runLine(t)}</td><td class="small">${esc(t.run_of_this_answer)}<div class="muted">${esc(t.run_id)}</div></td><td class="nowrap">${esc(t.sensitivity)}</td><td class="nowrap">${esc(t.specificity)}</td><td class="n">${esc(t.sample_1090_called_relevant)}</td></tr>`).join("")}
      </tbody></table></div>
      <details class="texsrc"><summary>The settings of the top 3 runs</summary>
        <div class="tablewrap"><table><tbody>${SKEYS.map(([k, l]) => `<tr><th scope="row">${esc(l)}</th><td class="small">${setVal(k)}</td></tr>`).join("")}</tbody></table></div>
        <p class="small muted">Every run's settings: ${fileLink("6_recall/phase6_run_settings.csv")}.</p></details>

      <h2 id="found">${sn("recall", "found")}The papers they found, and the coders' votes</h2>
      <p class="lead">The top 3 runs called ${plural(F.length, "paper")} of the 1,090 relevant. Each was read in full by ${esc(reviewers.join(" and "))}; exactly two votes count per paper. They agreed on ${fmt(agreeNo.length + agreeYes.length)}: ${fmt(agreeNo.length)} not relevant, ${fmt(agreeYes.length)} relevant${agreeYes.length ? ` (${ids(agreeYes)})` : ""}.${split.length ? ` They split on ${fmt(split.length)} (${ids(split)}); ${esc(breakers.join(" and "))}, who had not reviewed ${split.length > 1 ? "them" : "it"}, broke the tie${split.length > 1 ? "s" : ""}: ${split.map((f) => `${esc(f.paper_id)} ${esc(f.human_decision)}`).join(", ")}.` : ""} In all: <b>${fmt(nRel)} relevant</b>, ${fmt(F.length - nRel)} not relevant.</p>
      ${dlLine(() => ["papers_found.csv", ["paper_id", "title", "venue", "year", "called_relevant_by", "how_many_top_runs", "human_votes", "human_decision"], F.map((f) => [f.paper_id, f.title, f.venue, f.year, f.called_relevant_by, f.how_many_top_runs, f.human_votes, f.human_decision])], "Download this table (CSV)", "6_recall/papers_found.csv")}
      <div class="tablewrap"><table><thead><tr><th>Paper</th><th>Title</th><th>Called relevant by</th><th>The coders' votes and decision</th></tr></thead><tbody>
      ${F.map((f) => `<tr class="clickable" data-href="${L.cull(f.paper_id)}"><td>${pchip(f.paper_id, L.cull(f.paper_id), f.title)}</td><td class="ttl">${esc(f.title)}<div class="small muted">${vy(f)}</div></td><td class="nowrap">${f.called_relevant_by.split("; ").map((p) => chip("plain", esc(p))).join("")}</td><td class="votes">${peopleCell(f.paper_id, f.human_decision)}</td></tr>`).join("")}
      </tbody></table></div>
      <p class="small muted">Every counted vote, with its date: ${fileLink("6_recall/human_review_votes.csv")}.</p>

      <h2 id="runs">${sn("recall", "runs")}Every Phase 6 run</h2>
      <p class="hint">One row per run and answer (a run can answer with two prompt versions and both tests). Forced: answers given after the thinking ran out of its budget (the answer was then constrained to yes or no). ${H.stopped && H.stopped.length ? `${plural(H.stopped.length, "run")} had not finished when the results were copied from the cluster and ${H.stopped.length > 1 ? "are" : "is"} left out (${H.stopped.map(esc).join(", ")}).` : ""}</p>
      ${dlLine(() => ["phase6_runs.csv", ["rank", "competes", "in_top_3", "place", "model", "prompt_version", "test", "run_id", "run_of_this_answer", "sensitivity", "specificity", "calibration_forced", "sample_1090_called_relevant", "sample_1090_forced"], R.runs.map((r) => [r.rank, r.competes, r.in_top_3, r.place, r.model, r.prompt_version, r.test, r.run_id, r.run_of_this_answer, r.sensitivity, r.specificity, r.calibration_forced, r.sample_1090_called_relevant, r.sample_1090_forced])], "Download this table (CSV)", "6_recall/phase6_runs.csv")}
      <div class="tablewrap"><table><thead><tr><th class="n">Rank</th><th>Model, prompt, test</th><th>Run</th><th>Sensitivity</th><th>Specificity</th><th class="n">Forced</th><th class="n">The 1,090: called relevant</th></tr></thead><tbody>
      ${R.runs.map((r) => `<tr><td class="n">${esc(r.rank || "—")}${r.place ? `<div>${chip("yes", "top 3: " + esc(r.place))}</div>` : ""}</td><td>${runLine(r)}${r.competes === "yes" ? "" : ` <span class="small muted">(does not compete)</span>`}</td><td class="small">${esc(r.run_of_this_answer)}<div class="muted">${esc(r.run_id)}</div></td><td class="nowrap">${esc(r.sensitivity)}</td><td class="nowrap">${esc(r.specificity)}</td><td class="n">${esc(r.calibration_forced)}${+r.sample_1090_forced ? ` + ${esc(r.sample_1090_forced)}` : ""}</td><td class="n">${esc(r.sample_1090_called_relevant)}</td></tr>`).join("")}
      </tbody></table></div>
      <p class="small muted">Every answer of every finished run: ${fileLink("6_recall/phase6_results.csv")}.</p>

      <h2 id="calibration">${sn("recall", "calibration")}Calibration set</h2>
      <p class="lead">The papers the runs were graded on, with the coders' decision as the ground truth: ${fmt(inSet.length)} papers in both tests (${fmt(nY)} relevant, ${fmt(nN)} not relevant)${zsOnly.length ? `, and ${fmt(zsOnly.length)} more in the zero-shot test only (${zsOnly.map((o) => pchip(o.paper_id, calHref(o), o.title)).join(" ")}: shown to the few-shot test as examples, so left out of it)` : ""}. ${fmt(leftOut.length)} papers were considered and left out: ${Object.entries(whyOut).sort((a, b) => b[1] - a[1]).map(([w, n]) => `${esc(w)} (${fmt(n)})`).join("; ")}.${special.length ? ` The ${fmt(special.length)} special papers (${special.map((o) => pchip(o.paper_id, calHref(o), o.title)).join(" ")}) were decided in Phase 1 only and are in no statistic.` : ""}</p>
      <form class="controls" method="get" action="recall.html#calibration" role="search">${hidden(["sf", "sq", "page"])}
        <input type="text" name="cq" value="${esc(prm.cq)}" placeholder="Search titles, ids, reasons" aria-label="Search the calibration set">
        <select name="cs" aria-label="Show">${CS.map(([k, l, f]) => `<option value="${k}"${k === prm.cs ? " selected" : ""}>${esc(l)} (${fmt(CAL.filter(f).length)})</option>`).join("")}</select>
        <input type="submit" value="Search"> <a href="${addr("recall.html", { sf: prm.sf, sq: prm.sq, page: prm.page }, "#calibration")}">Clear</a>
      </form>
      <div class="count">${plural(chit.length, "paper")}</div>
      <p class="hint">${TOP.map((t) => `${esc(t.place)}: ${runLine(t)}, ${esc(t.run_of_this_answer)}`).join(" · ")}. ${chip("split", "✗ yes")} an answer that differs from the ground truth.</p>
      ${dlLine(() => ["calibration_set.csv", CALHEAD, chit.map((o) => CALHEAD.map((k) => o[k]))], `Download these ${fmt(chit.length)} rows (CSV)`, "6_recall/calibration_set.csv")}
      <div class="tablewrap box"><table><thead><tr><th>Paper</th><th>Title</th><th>In the set</th><th>Ground truth</th><th>Coders' votes</th>${ansHead}</tr></thead><tbody>
      ${chit.map((o) => `<tr class="clickable" data-href="${calHref(o)}"><td>${pchip(o.paper_id, calHref(o), o.title)}</td><td class="ttl">${hl(o.title, ctoks)}<div class="small muted">${esc([o.how_it_entered_coding, o.coding_status].filter(Boolean).join(" · ") || (o.final_culling_decision ? "culling: " + o.final_culling_decision : ""))}</div></td>
        <td class="small">${esc(o.in_calibration_set)}<div class="muted">${hl(o.why, ctoks)}</div>${o.special_paper_phase1_answer ? `<div>${esc(o.special_paper_phase1_answer)}</div>` : ""}</td><td>${gtChip(o.ground_truth)}</td>
        <td class="votes">${o.coder_relevance_votes ? relChips(o.coder_relevance_votes) : voteChips(o.culling_votes)}</td>${ansCells(o, o.in_calibration_set === "yes (both tests)" ? o.ground_truth : "")}</tr>`).join("")}
      </tbody></table></div>

      <h2 id="sample">${sn("recall", "sample")}The 1,090</h2>
      <p class="lead">${fmt(SMP.length)} papers that both culling coders voted not relevant, each read in full, in their random order${I.pool ? ` (those with a readable PDF among orders ${fmt(I.first)} to ${fmt(I.last)} of the ${fmt(I.pool)} such papers${R.skipped.length ? `; the other ${fmt(R.skipped.length)} are listed below the table` : ""})` : ""}; each top run's answer, and for the papers a top run called relevant, the coders' votes. A row opens the paper's culling record.</p>
      <form class="controls" method="get" action="recall.html#sample" role="search">${hidden(["cs", "cq"])}
        <input type="text" name="sq" value="${esc(prm.sq)}" placeholder="Search titles, ids, venues" aria-label="Search the 1,090">
        <select name="sf" aria-label="Show">${SF.map(([k, l, f]) => `<option value="${esc(k)}"${k === prm.sf ? " selected" : ""}>${esc(l)} (${fmt(SMP.filter(f).length)})</option>`).join("")}</select>
        <input type="submit" value="Search"> <a href="${addr("recall.html", { cs: prm.cs, cq: prm.cq }, "#sample")}">Clear</a>
      </form>
      <div class="count">${plural(shit.length, "paper")}</div>
      ${dlLine(() => ["sample_1090.csv", SMPHEAD, shit.map((o) => SMPHEAD.map((k) => o[k]))], `Download these ${fmt(shit.length)} rows (CSV)`, "6_recall/sample_1090.csv")}
      ${pager("recall.html", prm, shit.length, "#sample", PER, "papers")}
      <div class="tablewrap"><table><thead><tr><th class="n">Order</th><th>Paper</th><th>Title</th><th>Culling votes</th>${ansHead}<th>The coders</th></tr></thead><tbody>
      ${shown.map((o) => `<tr class="clickable" data-href="${L.cull(o.paper_id)}"><td class="n">${esc(o.order)}</td><td>${pchip(o.paper_id, L.cull(o.paper_id), o.title)}</td><td class="ttl">${hl(o.title, stoks)}<div class="small muted">${vy(o)} · PDF: ${esc(o.pdf_source)}</div></td><td class="votes">${voteChips(o.culling_votes)}</td>${ansCells(o, "")}<td class="votes">${o.human_decision ? peopleCell(o.paper_id, o.human_decision) : '<span class="muted">—</span>'}</td></tr>`).join("")}
      </tbody></table></div>
      ${pager("recall.html", prm, shit.length, "#sample", PER, "papers")}
      <details class="texsrc"><summary>The other ${plural(R.skipped.length, "paper")}${I.pool ? ` of orders ${fmt(I.first)} to ${fmt(I.last)}` : ""}: skipped, no readable PDF was obtained; not among the 1,090</summary>
        <p class="small">${Object.entries(R.skipped.reduce((a, s) => ((a[s.why_skipped] = (a[s.why_skipped] || 0) + 1), a), {})).sort((a, b) => b[1] - a[1]).map(([w, n]) => `<b>${fmt(n)}</b> ${esc(w)}`).join(" · ")}</p>
        <div class="tablewrap box"><table><thead><tr><th class="n">Order</th><th>Paper</th><th>Title</th><th>Why</th></tr></thead><tbody>
        ${R.skipped.map((s) => `<tr><td class="n">${esc(s.order)}</td><td>${pchip(s.paper_id, L.cull(s.paper_id), s.title)}</td><td class="ttl">${esc(s.title)}<div class="small muted">${vy(s)}</div></td><td class="small">${esc(s.why_skipped)}</td></tr>`).join("")}
        </tbody></table></div><p class="small muted">${fileLink("6_recall/sample_1090_skipped.csv")}</p></details>

      <h2 id="prompts">${sn("recall", "prompts")}Prompts (v1 to v9)</h2>
      <p class="lead">Every prompt version as the model received it (from <code>scripts/recall/relevance_qwen.py</code>). Choose a version: its changes against the version before it are marked (added, <del>removed</del>), or show its full text. The top 3 runs used ${[...topV].map(esc).join(", ")}.</p>
      <h3 id="prompt-ask">How one decision is asked</h3>
      <ol class="small steps">
        <li><b>System</b>: the version's system prompt (below). The zero-shot and few-shot prompts differ only by the sentence that announces the examples.</li>
        <li><b>Few-shot test only</b>: the ${fmt(R.few.length)} example papers below, each as a user turn (the user template with the first ${fmt(H.example_chars)} characters of the example's text), followed by an assistant turn with the coders' answer.</li>
        <li><b>User</b>: the user template with the whole text of the paper to decide (its PDF's text, references included). Only a paper too long for the model's context loses the end of its text, marked by <code>${esc(H.cut_mark || "")}</code>.</li>
      </ol>
      <p class="small muted">The model's chat template wraps these turns in its own markup. For ${esc(short(H.model))} it is called with reasoning effort <code>${esc(H.reasoning_effort || "")}</code>, which adds the line “Reasoning effort is set to ${esc(H.reasoning_effort || "")}.” in a system turn before the system prompt, and shows each example's answer after an empty thinking block.</p>
      <p class="small"><b>User template</b></p>
      <pre class="ptext">${esc(H.user_template || "")}</pre>
      <details class="texsrc"><summary>The zero-shot prompt against the few-shot prompt (${esc(V[V.length - 1])})</summary><pre class="ptext">${diffHtml(R.fsdiff || [])}</pre></details>
      <h3 id="prompt-versions">The versions</h3>
      <div class="palpick" role="group" aria-label="Prompt version"><span class="label">Version</span>${V.map((v) => `<button type="button" data-pv="${esc(v)}" aria-pressed="${v === pv.v}">${esc(v)}</button>`).join("")}</div>
      <div class="palpick" role="group" aria-label="Test"><span class="label">Test</span><button type="button" data-pt="zs" aria-pressed="${pv.t === "zs"}">zero-shot</button><button type="button" data-pt="fs" aria-pressed="${pv.t === "fs"}">few-shot</button>
        <span class="label" style="margin-left:0.8rem">Show</span><button type="button" data-pd="diff" aria-pressed="${pv.d === "diff"}">Changes against the version before</button><button type="button" data-pd="full" aria-pressed="${pv.d === "full"}">Full text</button></div>
      <div id="pvbody"></div>
      <details class="texsrc"><summary>All versions at a glance</summary>
        <div class="tablewrap"><table><thead><tr><th>Version</th><th>What changed (the script's notes)</th><th class="n">Words: zero-shot</th><th class="n">few-shot</th><th>In Phase 6</th></tr></thead><tbody>
        ${R.prompts.map((p) => `<tr><td><b>${esc(p.v)}</b></td><td class="small">${esc(p.changed)}${draftNum(p.changed)}</td><td class="n">${fmt(p.zs.words)}</td><td class="n">${fmt(p.fs.words)}</td><td class="small">${runIn.has(p.v) ? "yes" : "—"}${[...topV].some((x) => x.startsWith(p.v + " ")) ? " " + chip("yes", "top 3") : ""}</td></tr>`).join("")}
        </tbody></table></div></details>
      <h3 id="prompt-examples">The few-shot examples, in the order shown</h3>
      ${dlLine(() => ["few_shot_examples.csv", ["position", "paper_id", "title", "shown_with_the_answer", "coders_final_decision"], R.few.map((f) => [f.position, f.paper_id, f.title, f.shown_with_the_answer, f.coders_final_decision])], "Download this table (CSV)", "6_recall/prompts/few_shot_examples.csv")}
      <div class="tablewrap"><table><thead><tr><th class="n">#</th><th>Paper</th><th>Title</th><th>Answer shown</th><th>The coders' final decision</th></tr></thead><tbody>
      ${R.few.map((f) => { const h = f.coders_final_decision.startsWith("culling:") ? L.cull(f.paper_id) : L.paper(f.paper_id); return `<tr class="clickable" data-href="${h}"><td class="n">${esc(f.position)}</td><td>${pchip(f.paper_id, h, f.title)}</td><td class="ttl">${esc(f.title)}<div class="small muted">${esc(f.what_the_prompt_shows)}</div></td><td>${gtChip(f.shown_with_the_answer)}</td><td class="small">${esc(f.coders_final_decision)}</td></tr>`; }).join("")}
      </tbody></table></div>
      <p class="small muted">Every version in full, in one file: ${fileLink("6_recall/prompts/prompts.md")}; as a table: ${fileLink("6_recall/prompts/prompt_versions.csv")}. The examples' texts are not included (they are the publishers' text).</p>

      <h2 id="scripts">${sn("recall", "scripts")}Scripts</h2>
      <p class="lead">The Python scripts of the recall check, as they were run. Only identifying strings were replaced; nothing else in a script changed. Each replacement is listed, by file and line, in <a href="../scripts/recall/README.md" download>scripts/recall/README.md</a>.</p>
      <div class="tablewrap"><table><thead><tr><th>Replaced</th><th>By</th></tr></thead><tbody>
      ${(H.replaced || []).map(([w, n]) => `<tr><td class="small">${esc(w)}</td><td><code>${esc(n)}</code></td></tr>`).join("")}
      </tbody></table></div>
      <div class="tablewrap"><table><thead><tr><th>File</th><th>What it does</th><th>Replaced lines</th><th>Ran in the top runs ${tipBtn("The file is byte for byte the copy that each top run saved when it started (its code snapshot)")}</th></tr></thead><tbody>
      ${R.scripts.map((s) => `<tr><td class="nowrap"><a href="../scripts/recall/${esc(s.name)}" download><b>${esc(s.name)}</b></a></td><td class="small">${esc(cut(s.about || "", 260))}</td><td class="n">${lines[s.name] ? fmt(lines[s.name]) : '<span class="muted">none</span>'}</td><td>${s.ran === true ? chip("yes", "yes, the same file") : s.ran === false ? chip("split", "no: differs") : '<span class="muted">—</span>'}</td></tr>`).join("")}
      </tbody></table></div>
      <details class="texsrc"><summary>Every replaced line (${fmt((R.lines || []).length)})</summary>
        <div class="tablewrap"><table><thead><tr><th>File</th><th class="n">Line</th><th>Replaced</th><th>By</th><th class="n">Times</th></tr></thead><tbody>
        ${(R.lines || []).map(([f, l, w, n, k]) => `<tr><td class="nowrap">${esc(f)}</td><td class="n">${esc(l)}</td><td class="small">${esc(w)}</td><td><code>${esc(n)}</code></td><td class="n">${esc(k)}</td></tr>`).join("")}
        </tbody></table></div></details>`;
    // the prompt versions: the choice is kept in the address (?pv=, pt=, pd=)
    const drawPrompt = (remember) => {
      const i = V.indexOf(pv.v), p = R.prompts[i], x = p[pv.t], prev = i > 0 ? V[i - 1] : "";
      const body = pv.d === "diff" && prev ? diffHtml(x.diff) : esc(x.text);
      main.querySelector("#pvbody").innerHTML = `<p class="small"><b>${esc(p.v)}</b>, ${pv.t === "zs" ? "zero-shot" : "few-shot"}: ${fmt(x.words)} words${runIn.has(p.v) ? "; used in Phase 6" : ""}${topV.has(p.v + " " + (pv.t === "zs" ? "zero-shot" : "few-shot")) ? " " + chip("yes", "the top 3 runs") : ""}.
        ${pv.d === "diff" ? (prev ? `Marked: the changes against ${esc(prev)} (<ins>added</ins>, <del>removed</del>).` : "The first version (nothing to compare with).") : ""}</p>
        <p class="note"><b>What changed</b> (the script's notes): ${esc(p.changed)}${draftNum(p.changed)}</p>
        <pre class="ptext">${body}</pre>`;
      main.querySelectorAll("[data-pv]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.pv === pv.v)));
      main.querySelectorAll("[data-pt]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.pt === pv.t)));
      main.querySelectorAll("[data-pd]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.pd === pv.d)));
      if (!remember) return;
      const u = new URLSearchParams(location.search); u.set("pv", pv.v); u.set("pt", pv.t); u.set("pd", pv.d);
      history.replaceState(history.state, "", location.pathname + "?" + u.toString() + "#prompt-versions");
    };
    main.addEventListener("click", (e) => {
      const b = e.target.closest && e.target.closest("button[data-pv], button[data-pt], button[data-pd]"); if (!b) return;
      if (b.dataset.pv) pv.v = b.dataset.pv; else if (b.dataset.pt) pv.t = b.dataset.pt; else pv.d = b.dataset.pd;
      drawPrompt(true);
    });
    drawPrompt(false);
  }

  // ================================================================== Downloads
  function pageDownloads() {
    const fs = (FILES && FILES.files) || [];
    const byDir = {}; fs.forEach((f) => { const dir = f.path.includes("/") ? f.path.split("/").slice(0, -1).join("/") : "."; (byDir[dir] = byDir[dir] || []).push(f); });
    const size = (b) => (b >= 1e6 ? (b / 1e6).toFixed(1) + " MB" : b >= 1e3 ? Math.round(b / 1e3) + " KB" : b + " bytes");
    const dirTitle = { "data/1_initial_corpus": "Initial corpus (everything pulled for 2018 to 2022)", "data/2_culling": "Culling (title and abstract votes)", "data/3_deep_coding": "Deep coding (full-paper codes)",
      "data/4_thematic_analysis": "Thematic analysis (codes to themes)", "data/5_expansion_2023_2024": "The 2023-2024 expansion", "data/6_recall": "The recall check (Recall page)",
      "data/6_recall/prompts": "The recall check's prompts (v1 to v9)", scripts: "Scripts (Python 3, standard library only)",
      "scripts/recall": "The recall check's scripts, as run (they need a GPU cluster and vLLM; identifying strings replaced)", ".": "Documentation" };
    const dirKey = (dir) => "d-" + (dir === "." ? "docs" : dir.split("/").pop());
    main.innerHTML = `
      <h1>${sn("downloads")}Downloads</h1>
      <p class="lead">CSV files: UTF-8, comma-separated, with a header row; list-valued codes are JSON arrays. The visualizer is built from these files.</p>
      ${Object.keys(byDir).sort((a, b) => (a === "." ? 1 : b === "." ? -1 : a.localeCompare(b))).map((dir) => `
        <h2 id="${esc(dirKey(dir))}">${sn("downloads", dirKey(dir))}${esc(dirTitle[dir] || dir)}</h2>
        <div class="tablewrap"><table><thead><tr><th>File</th><th>What it contains</th><th class="n">Rows</th><th class="n">Size</th></tr></thead><tbody>
        ${byDir[dir].map((f) => `<tr><td class="nowrap"><a href="../${esc(f.path)}" download><b>${esc(f.path.split("/").pop())}</b></a></td><td class="small">${esc(f.about || "")}</td><td class="n">${f.rows == null ? "" : fmt(f.rows)}</td><td class="n">${size(f.bytes)}</td></tr>`).join("")}
        </tbody></table></div>`).join("")}`;
  }

  // ================================================================== Search
  function pageSearch() {
    const q = (P.get("q") || "").trim(), box = document.querySelector('#search input[name="q"]'); if (box) box.value = q;
    const toks = q.toLowerCase().split(/\s+/).filter(Boolean), has = (s) => toks.length && toks.every((t) => String(s).toLowerCase().includes(t));
    const coded = PAP.filter((p) => has([p.id, p.title, p.authors, p.doi, p.venue].join(" "))), culled = CR.filter((o) => has(o._s));
    const ques = QS.filter((x) => has([x.label, x.comment, x.key].join(" "))), th = THEMES.filter((x) => has([x[THEME], x.label_in_paper, x.question].join(" "))), cod = MAP.filter((m) => has(m[CODE]));
    const grp = (id, title, n, body, more) => `<div class="hit-group"><h2 id="${id}">${esc(title)} <span class="muted small">(${fmt(n)})</span></h2>${n ? body : '<p class="muted small">No matches.</p>'}${more || ""}</div>`;
    main.innerHTML = `<h1>Search${q ? `: “${esc(q)}”` : ""}</h1>
      <p class="lead">Searched: deep-coded papers, ${fmt(CR.length)} culled papers, ${QS.length} questions, themes, consensus codes. Each coder's codes: <a href="${addr("coding.html", { q })}">coding-table</a>.</p>
      ${grp("coded", "Deep-coded papers", coded.length, `<div class="plist card">${coded.slice(0, 80).map((p) => `<a href="${L.paper(p.id)}"><span class="pid">${esc(p.id)}</span>${hl(p.title, toks)} ${statusBadge(p.status)}</a>`).join("")}</div>`)}
      ${grp("culled", "Culled papers", culled.length, `<div class="tablewrap"><table><tbody>${culled.slice(0, 60).map((o) => `<tr class="clickable" data-href="${L.cull(o.id)}"><td>${pchip(o.id, L.cull(o.id), o.title)}</td><td class="ttl">${hl(o.title, toks)}</td><td>${voteChips(o.votes)}</td><td>${decBadge(o.final)}</td></tr>`).join("")}</tbody></table></div>`, culled.length > 60 ? `<p class="small"><a href="${addr("culling.html", { q })}">All ${fmt(culled.length)} in the culling-table →</a></p>` : "")}
      ${grp("questions", "Questions", ques.length, `<ul class="results">${ques.map((x) => `<li><a href="${L.q(x.key)}"><b>${esc(x.label)}</b></a> <span class="small muted">${esc(x.comment)}</span></li>`).join("")}</ul>`)}
      ${grp("themes", "Themes", th.length, `<ul class="results">${th.map((x) => `<li>${themeLink(x.question_key, x[THEME])} <span class="small muted">${esc(x.question)} · ${esc(x.n_papers)} papers</span></li>`).join("")}</ul>`)}
      ${grp("codes", "Consensus codes", cod.length, `<ul class="results">${cod.slice(0, 80).map((m) => `<li><a href="${L.q(m.question_key)}"><code>${esc(m[CODE])}</code></a> → ${esc(m.label_in_paper || m[THEME])} <span class="small muted">${esc(m.question)}</span></li>`).join("")}</ul>`)}`;
  }

  // ================================================================== start
  const PAGES = { overview: pageOverview, culling: pageCulling, cullrec: pageCullRecord, list: pageList, coding: pageCoding, paper: pagePaper,
    themes: pageThemes, question: pageQuestion, irr: pageIRR, codes: pageCodes, coders: pageCoders, expansion: pageExpansion, xpaper: pageXPaper,
    ptables: pageTables, recall: pageRecall, downloads: pageDownloads, search: pageSearch };
  const PARENT = { cullrec: "culling", list: "overview", paper: "coding", question: "themes", xpaper: "expansion", ptables: "themes" };
  document.querySelectorAll("#menu li").forEach((li) => { const on = li.dataset.page === (PARENT[PAGE] || PAGE); li.classList.toggle("on", on); const a = li.querySelector("a"); if (on && a) a.setAttribute("aria-current", "page"); });
  tsButtons(); uiMenus();
  // section links: a "#" next to every section heading, and "On this page" on pages with several sections
  function decorate() {
    main.querySelectorAll("h2[id], h3[id]").forEach((h) => { if (!h.querySelector(".anchor")) h.insertAdjacentHTML("beforeend", `<a class="anchor" href="#${esc(h.id)}" aria-label="Link to this section">#</a>`); });
    const h2s = [...main.querySelectorAll("h2[id]")], h1 = main.querySelector("h1");
    if (h2s.length < 3 || !h1 || main.querySelector(".toc") || PAGE === "downloads") return;
    const label = (h) => { const c = h.cloneNode(true); c.querySelectorAll(".anchor, .muted").forEach((a) => a.remove()); const t = c.textContent.replace(/\s+/g, " ").trim(); return t.length > 48 ? t.slice(0, 45).replace(/\s+\S*$/, "") + " …" : t; };
    let at = h1; while (at.nextElementSibling && (["P", "DL"].includes(at.nextElementSibling.tagName) && !at.nextElementSibling.classList.contains("dl"))) at = at.nextElementSibling;
    at.insertAdjacentHTML("afterend", `<nav class="toc" aria-label="On this page"><span class="label">On this page</span>${h2s.map((h) => `<a href="#${esc(h.id)}">${esc(label(h))}</a>`).join("")}</nav>`);
  }
  // boxes that scroll inside (long tables, lists, wide figures): a fade and a "Scroll for more" button while there is more
  function scrollCues(root) {
    (root || main).querySelectorAll(".tablewrap, .plist, .sankey, .mmwrap, .figwrap, .sokbox").forEach((el) => {
      if (el.dataset.cue) return;
      el.dataset.cue = "1";
      const wrap = document.createElement("div"), cs = getComputedStyle(el);
      wrap.className = "scrollwrap"; wrap.style.margin = cs.margin; el.style.margin = "0";
      el.parentNode.insertBefore(wrap, el); wrap.appendChild(el);
      const mk = (cls, text, label, go) => { const b = document.createElement("button"); b.type = "button"; b.className = "scrollcue " + cls; b.hidden = true;
        b.textContent = text; b.setAttribute("aria-label", label); b.addEventListener("click", go); wrap.appendChild(b); return b; };
      const down = mk("down", "Scroll for more ↓", "Scroll down inside this box", () => el.scrollBy({ top: Math.round(el.clientHeight * 0.8), behavior: "smooth" }));
      const right = mk("right", "Scroll for more →", "Scroll right inside this box", () => el.scrollBy({ left: Math.round(el.clientWidth * 0.8), behavior: "smooth" }));
      const upd = () => { if (!el.isConnected) return;
        const y = el.scrollHeight - el.clientHeight - el.scrollTop > 4, x = el.scrollWidth - el.clientWidth - el.scrollLeft > 4;
        down.hidden = !y; right.hidden = !x; wrap.classList.toggle("more-y", y); wrap.classList.toggle("more-x", x); };
      el.addEventListener("scroll", upd, { passive: true });
      if (window.ResizeObserver) { const ro = new ResizeObserver(upd); ro.observe(el); if (el.firstElementChild) ro.observe(el.firstElementChild); }
      upd(); RESIZE.push(upd); REDRAW.push(upd);
    });
  }
  // the "i" buttons: the explanation shows on hover, on keyboard focus, and on a tap
  (function tips() {
    let box = null, cur = null;
    const show = (b) => {
      if (!box) { box = document.createElement("div"); box.className = "tipbox"; box.setAttribute("role", "tooltip"); document.body.appendChild(box); }
      box.textContent = b.dataset.tip; box.hidden = false; cur = b;
      const r = b.getBoundingClientRect(), w = box.offsetWidth, h = box.offsetHeight;
      const x = Math.min(Math.max(8, r.left + r.width / 2 - w / 2), window.innerWidth - w - 8);
      let y = r.bottom + 8; if (y + h > window.innerHeight - 8) y = Math.max(8, r.top - h - 8);
      box.style.left = Math.round(x) + "px"; box.style.top = Math.round(y) + "px";
    };
    const hide = () => { if (box) box.hidden = true; cur = null; };
    document.addEventListener("mouseover", (e) => { const b = e.target.closest && e.target.closest("[data-tip]"); if (b) { if (b !== cur) show(b); } else if (cur) hide(); });
    document.addEventListener("focusin", (e) => { const b = e.target.closest && e.target.closest("[data-tip]"); if (b) show(b); });
    document.addEventListener("focusout", (e) => { if (e.target.closest && e.target.closest("[data-tip]")) hide(); });
    document.addEventListener("click", (e) => { const b = e.target.closest && e.target.closest("[data-tip]");
      if (b && !b.matches("button.cbp")) { e.preventDefault(); e.stopPropagation(); if (cur === b && box && !box.hidden) hide(); else show(b); } else if (cur) hide(); }, true);
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") hide(); });
    window.addEventListener("scroll", () => { if (cur) hide(); }, { passive: true });
  })();
  // a link to something inside a closed accordion (<details>) opens it
  const openTarget = (id) => { let d = id ? document.getElementById(id) : null; d = d && d.closest ? d.closest("details") : null;
    while (d) { d.open = true; d = d.parentElement ? d.parentElement.closest("details") : null; } };
  window.addEventListener("hashchange", () => openTarget(decodeURIComponent(location.hash.slice(1))));
  document.addEventListener("click", (e) => { const a = e.target.closest && e.target.closest('a[href^="#"]'); if (a && a.getAttribute("href").length > 1) openTarget(decodeURIComponent(a.getAttribute("href").slice(1))); });
  // remember where the reader was on this page, and go back there when they return to it
  const scrollKey = () => "y:" + location.pathname + location.search;
  window.addEventListener("pagehide", () => { try { sessionStorage.setItem(scrollKey(), String(Math.round(window.scrollY))); } catch (e) { /* storage not available */ } });
  function afterRender() {
    decorate(); setHdr(); scrollCues(main);
    const nav = (performance.getEntriesByType && performance.getEntriesByType("navigation")[0]) || {};
    let y = null; try { y = sessionStorage.getItem(scrollKey()); } catch (e) { y = null; }
    if ((nav.type === "back_forward" || nav.type === "reload") && y !== null) {
      requestAnimationFrame(() => { if (Math.abs(window.scrollY - +y) > 2) window.scrollTo(0, +y); });
    } else if (location.hash.length > 1) {
      const id = decodeURIComponent(location.hash.slice(1)), el = document.getElementById(id);
      openTarget(id);
      if (el) el.scrollIntoView();
    }
  }
  let result;
  try { result = (PAGES[PAGE] || (() => { main.innerHTML = "<p>Unknown page.</p>"; }))(); }
  catch (err) { main.innerHTML = `<p>This page could not be built: ${esc(err.message)}</p>`; }
  Promise.resolve(result).then(afterRender).catch((err) => { main.insertAdjacentHTML("beforeend", `<p>Error: ${esc(err.message)}</p>`); });
})();
