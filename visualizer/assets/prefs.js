/* The reader's text size (the "Text size" buttons at the top of every page), applied before the page is drawn.
   The choice is kept in this browser only: in localStorage, and in the tab's window.name, which keeps it from page to
   page where storage is blocked (the Anonymous GitHub website serves these pages in a sandbox). Nothing is sent
   anywhere. TEXT_SIZE.save(i) is called by the buttons (assets/site.js). */
window.TEXT_SIZE = { steps: [68.75, 75, 81.25, 87.5, 93.75, 106.25, 118.75, 131.25, 143.75, 162.5], def: 6, key: "sok-compliance-visualizer-text-size-2", tag: "sokts:" };
(function (t) {
  var ok = function (i) { return i >= 0 && i < t.steps.length; }, i = NaN;
  try { i = parseInt(window.localStorage.getItem(t.key), 10); } catch (e) { /* storage blocked */ }
  if (!ok(i)) {
    var m = /^sokts:(\d+)$/.exec(window.name || "");
    if (m) i = parseInt(m[1], 10);
  }
  if (ok(i) && i !== t.def) document.documentElement.style.fontSize = t.steps[i] + "%";
  t.save = function (k) {
    try { window.localStorage.setItem(t.key, String(k)); } catch (e) { /* storage blocked */ }
    try { window.name = t.tag + k; } catch (e) { /* not available */ }
  };
})(window.TEXT_SIZE);
