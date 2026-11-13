/* The reader's settings: text size, theme and font (the controls at the top right of every page), applied before the
   page is drawn. They are kept in this browser only, in three places, so that they stick from page to page and into new
   tabs everywhere: in localStorage; in the tab's window.name; and in the address of every link on these pages
   (?ui=<size>.<theme>.<font>[.<flow colors>]). The Anonymous GitHub website serves these pages in a sandbox where storage is blocked,
   and some browsers clear window.name there. Nothing is sent anywhere.
   The theme and font names are those of theme.py (THEMES, FONTS); assets/font-<name>.css holds a font, loaded when chosen.
   A private view can add fonts by setting window.UI_EXTRA_FONTS = [[key, label], ...] (and window.UI_LOCAL_AUTO, the
   font that "Theme's font" then means) before this script. */
window.UI_PREFS = (function () {
  "use strict";
  var STEPS = [68.75, 75, 81.25, 87.5, 93.75, 106.25, 118.75, 131.25, 143.75, 162.5], DEF_TS = 6;
  var THEMES = [["light", "Light"], ["paper", "Paper"], ["dark", "Dark"], ["night", "Night"], ["glass", "Glass"], ["contrast", "High contrast"]];
  var FONTS = [["auto", "Theme's font"], ["serif", "Source Serif 4"], ["caslon", "Libre Caslon Text"], ["garamond", "EB Garamond"],
    ["alegreya", "Alegreya"], ["inter", "Inter"]].concat(window.UI_EXTRA_FONTS || []);
  var THEME_FONT = { light: "serif", paper: "caslon", dark: "serif", night: "inter", glass: "inter", contrast: "inter" };
  var OWN_CSS = { caslon: 1, garamond: 1, alegreya: 1, inter: 1 };
  var FONT_V = "ed9cbe0379";
  var KEY = "sok-compliance-visualizer-ui-1", OLD_KEY = "sok-compliance-visualizer-text-size-2", TAG = "sokui:";
  var DEF = { ts: DEF_TS, th: "light", fn: "auto", fp: "" };
  var root = document.documentElement;
  function known(list, v) { for (var i = 0; i < list.length; i++) if (list[i][0] === v) return true; return false; }
  function parse(s) {
    var m = /^(\d+)\.([a-z0-9]+)\.([a-z0-9]+)(?:\.([a-z0-9-]+))?$/.exec(s || "");
    if (!m) return null;
    var ts = parseInt(m[1], 10);
    if (!(ts >= 0 && ts < STEPS.length)) return null;
    return { ts: ts, th: known(THEMES, m[2]) ? m[2] : DEF.th, fn: known(FONTS, m[3]) ? m[3] : DEF.fn, fp: m[4] || "" };   // e.g. a private font
  }
  function code(s) { return s.ts + "." + s.th + "." + s.fn + (s.fp ? "." + s.fp : ""); }
  var state = null;
  try {
    state = parse(window.localStorage.getItem(KEY));
    if (!state) { var old = parseInt(window.localStorage.getItem(OLD_KEY), 10); if (old >= 0 && old < STEPS.length) state = { ts: old, th: DEF.th, fn: DEF.fn, fp: DEF.fp }; }
  } catch (e) { /* storage blocked */ }
  if (!state) { var n = /^sokui:(.+)$/.exec(window.name || ""); if (n) state = parse(n[1]); }
  if (!state) { var q = /(?:^|[?&])ui=([^&#]*)/.exec(location.search); if (q) state = parse(decodeURIComponent(q[1])); }
  if (!state) state = { ts: DEF.ts, th: DEF.th, fn: DEF.fn, fp: DEF.fp };

  function fontOf(s) { return s.fn !== "auto" ? s.fn : (window.UI_LOCAL_AUTO || THEME_FONT[s.th] || "serif"); }
  function apply() {
    root.style.fontSize = state.ts === DEF_TS ? "" : STEPS[state.ts] + "%";
    if (state.th === "light") root.removeAttribute("data-theme"); else root.setAttribute("data-theme", state.th);
    var f = fontOf(state);
    root.setAttribute("data-font", f);
    if (OWN_CSS[f] && !document.getElementById("font-" + f)) {
      var l = document.createElement("link");
      l.rel = "stylesheet"; l.id = "font-" + f; l.href = "assets/font-" + f + ".css?v=" + FONT_V;
      (document.head || root).appendChild(l);
    }
  }
  function save() {
    var c = code(state);
    try { window.localStorage.setItem(KEY, c); window.localStorage.setItem(OLD_KEY, String(state.ts)); } catch (e) { /* storage blocked */ }
    try { window.name = TAG + c; } catch (e) { /* not available */ }
  }
  function set(p) { for (var k in p) if (Object.prototype.hasOwnProperty.call(p, k)) state[k] = p[k]; apply(); save(); }

  // the settings ride along in the address of every link to a page of this site (and in every search form)
  function url(h) {
    if (h == null) return h;
    h = String(h);
    if (/^[a-z][a-z0-9+.-]*:|^\/\/|^#/i.test(h)) return h;
    var hash = "", i = h.indexOf("#");
    if (i >= 0) { hash = h.slice(i); h = h.slice(0, i); }
    var qs = "", j = h.indexOf("?");
    if (j >= 0) { qs = h.slice(j + 1); h = h.slice(0, j); }
    if (h !== "" && !/\.html$/i.test(h) && !/\/$/.test(h)) return h + (qs ? "?" + qs : "") + hash;    // a data file
    var parts = qs ? qs.split("&").filter(function (x) { return x && x.split("=")[0] !== "ui"; }) : [];
    var c = code(state);
    if (c !== code(DEF)) parts.push("ui=" + c);
    return h + (parts.length ? "?" + parts.join("&") : "") + hash;
  }
  function fix(e) {
    var a = e.target && e.target.closest ? e.target.closest("a[href]") : null;
    if (!a) return;
    var h = a.getAttribute("href"), v = url(h);
    if (v !== h) a.setAttribute("href", v);
  }
  ["mousedown", "touchstart", "focusin", "keydown"].forEach(function (t) { document.addEventListener(t, fix, { capture: true, passive: true }); });
  document.addEventListener("submit", function (e) {
    var f = e.target;
    if (!f || (f.getAttribute("method") || "get").toLowerCase() !== "get") return;
    var inp = f.querySelector('input[name="ui"]'), c = code(state);
    if (c === code(DEF)) { if (inp) inp.parentNode.removeChild(inp); return; }
    if (!inp) { inp = document.createElement("input"); inp.type = "hidden"; inp.name = "ui"; f.appendChild(inp); }
    inp.value = c;
  }, true);

  apply();
  save();
  return {
    steps: STEPS, def: DEF_TS, themes: THEMES, fonts: FONTS,
    state: function () { return { ts: state.ts, th: state.th, fn: state.fn, fp: state.fp }; },
    font: function () { return fontOf(state); }, themeFont: function (th) { return window.UI_LOCAL_AUTO || THEME_FONT[th] || "serif"; },
    set: set, url: url,
  };
})();
