/* The reader's text size (the "Text size" buttons at the top of every page), applied before the page is drawn.
   The choice is kept in this browser only (localStorage); nothing is sent anywhere. */
window.TEXT_SIZE = { steps: [68.75, 75, 81.25, 87.5, 93.75, 106.25, 118.75, 131.25, 143.75, 162.5], def: 6, key: "sok-compliance-visualizer-text-size-2" };
(function (t) {
  try {
    var i = parseInt(window.localStorage.getItem(t.key), 10);
    if (i >= 0 && i < t.steps.length && i !== t.def) document.documentElement.style.fontSize = t.steps[i] + "%";
  } catch (e) { /* storage not available: the default size is used */ }
})(window.TEXT_SIZE);
