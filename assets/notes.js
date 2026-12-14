// ノートの一覧（/notes/）：並んだ記事カードを、ことばと分類のボタンでその場で絞り込み、決まった本数ずつ見せる。
// あしたの転機観測所の観測ノート（2026-12-14）と同じ仕組み。カードはビルドが全部書き出し、
// 分類は各カードの data-cat（「|」区切り）、検索だけに使う言葉は data-search に入っている。
// 条件は URL（?q=…&<data-param>=…）に残し、記事を読んで戻ったときも同じ条件・同じ本数で開く。
(function () {
  var form = document.getElementById("nfilters");
  var list = document.getElementById("note-list");
  if (!form || !list) return;
  var PAGE = parseInt(form.getAttribute("data-page"), 10) || 24;
  var PARAM = form.getAttribute("data-param") || "cat";
  var NOUN = form.getAttribute("data-noun") || "記事";
  var cards = Array.prototype.slice.call(list.children);
  var qInput = document.getElementById("nq");
  var chips = Array.prototype.slice.call(form.querySelectorAll("[data-cat]"));
  var titleEl = document.getElementById("note-results-title");
  var countEl = document.getElementById("note-results-count");
  var resetBtn = document.getElementById("note-reset");
  var emptyEl = document.getElementById("note-empty");
  var moreBtn = document.getElementById("note-more");
  var shownEl = document.getElementById("note-shown");
  var cat = "", results = cards, shown = 0;

  // 全角・半角、大文字・小文字、ひらがな・カタカナの違いを気にせず探せるようにそろえる
  function normalize(s) {
    s = (s || "").normalize("NFKC").toLowerCase();
    return s.replace(/[ぁ-ゖ]/g, function (c) { return String.fromCharCode(c.charCodeAt(0) + 0x60); });
  }
  cards.forEach(function (el) {
    el._text = normalize(el.textContent + " " + (el.getAttribute("data-search") || ""));
    el._cat = (el.getAttribute("data-cat") || "").split("|").filter(Boolean);
  });

  function words() { return normalize(qInput.value).split(/\s+/).filter(Boolean); }

  function render() {
    var w = words(), filtered = !!cat || w.length > 0;
    cards.forEach(function (el) { el.hidden = true; });
    results.slice(0, shown).forEach(function (el) { el.hidden = false; });
    var title = "すべての" + NOUN;
    if (filtered) {
      var parts = [];
      if (cat) parts.push("「" + cat + "」");
      if (w.length) parts.push("「" + qInput.value.trim().replace(/\s+/g, " ") + "」を含む");
      title = parts.join("で") + (w.length ? "" : "の") + NOUN;  // 「社内」の記事／「本」を含む記事／「社内」で「本」を含む記事
    }
    titleEl.textContent = title;
    countEl.textContent = results.length + "本";
    chips.forEach(function (c) {
      var on = c.getAttribute("data-cat") === cat;
      c.setAttribute("aria-pressed", on ? "true" : "false");
      c.classList.toggle("on", on);
    });
    resetBtn.hidden = !filtered;
    emptyEl.hidden = results.length > 0;
    list.hidden = results.length === 0;
    var rest = results.length - shown;
    moreBtn.hidden = shownEl.hidden = rest <= 0;
    moreBtn.textContent = "もっと見る（あと" + rest + "本）";
    shownEl.textContent = results.length + "本のうち " + shown + "本を表示中";
  }

  function save() {
    var p = new URLSearchParams();
    if (qInput.value.trim()) p.set("q", qInput.value.trim());
    if (cat) p.set(PARAM, cat);
    var qs = p.toString();
    history.replaceState({ shown: shown }, "", location.pathname + (qs ? "?" + qs : "") + location.hash);
  }

  function apply(keep) {
    var w = words();
    results = cards.filter(function (el) {
      if (cat && el._cat.indexOf(cat) < 0) return false;
      return w.every(function (x) { return el._text.indexOf(x) >= 0; });
    });
    shown = Math.min(results.length, Math.max(PAGE, keep || 0));
    render();
    save();
  }

  function reset() {
    qInput.value = "";
    cat = "";
    apply();
  }

  chips.forEach(function (c) {
    c.addEventListener("click", function () { cat = c.getAttribute("data-cat"); apply(); });
  });
  qInput.addEventListener("input", function () { apply(); });
  form.addEventListener("submit", function (ev) { ev.preventDefault(); qInput.blur(); });
  resetBtn.addEventListener("click", reset);
  document.getElementById("note-empty-reset").addEventListener("click", function () { reset(); qInput.focus(); });
  moreBtn.addEventListener("click", function () {
    var first = shown;
    shown = Math.min(results.length, shown + PAGE);
    render();
    save();
    // 足したカードの先頭へ移る（キーボードで続けて読めるように）
    var el = results[first];
    var a = el && (el.tagName === "A" ? el : el.querySelector("a"));
    if (a) a.focus();
  });

  var p = new URLSearchParams(location.search);
  qInput.value = p.get("q") || "";
  var t = p.get(PARAM) || "";
  cat = chips.some(function (c) { return c.getAttribute("data-cat") === t; }) ? t : "";
  form.hidden = false;
  apply(history.state && history.state.shown);
})();
