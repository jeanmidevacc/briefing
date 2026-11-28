/* briefing lab: ResponseCompare (#242) — pick a case (click, or the arrow keys in the list) to
   see its answers side by side; search prompts and answers; sort by the largest score gap.
   Python rendered every case's view, sanitised (lab/_render_responses.py); they travel packed
   in script.bf-rsp__data with each case's text for the search, and this only swaps them in.
   Vanilla JS. */
(function () {
  'use strict';

  // Interface strings, kept together for a later string catalogue.
  var TEXT = { of: ' of ', cases: ' cases', none: 'No case matches' };

  function number(button, name) {
    var raw = button.getAttribute(name);
    return raw === null || raw === '' ? null : parseFloat(raw);
  }

  function setup(block) {
    var script = block.querySelector('script.bf-rsp__data');
    var toolbar = block.querySelector('.bf-rsp__toolbar');
    var list = block.querySelector('.bf-rsp__list');
    var view = block.querySelector('.bf-rsp__view');
    if (!script || !toolbar || !list || !view || !window.briefingUnpack) return;
    var data;
    try {
      data = JSON.parse(window.briefingUnpack(JSON.parse(script.textContent), Number(script.getAttribute('data-size'))));
    } catch (e) { return; }
    var search = toolbar.querySelector('.bf-rsp__search'), sort = toolbar.querySelector('.bf-rsp__sort');
    var shown = toolbar.querySelector('.bf-rsp__shown');
    toolbar.hidden = false;

    function buttons() { return Array.prototype.slice.call(list.querySelectorAll('.bf-rsp__case')); }

    // The views were rendered and sanitised by Python, so they go in as they are.
    function show(i) {
      if (!data.views[i]) return;
      view.innerHTML = data.views[i];
      view.setAttribute('data-i', String(i));
      buttons().forEach(function (b) { b.setAttribute('aria-pressed', String(+b.getAttribute('data-i') === i)); });
    }

    // As order() in Python: the largest gap first, missing gaps last, then the order listed.
    function reorder() {
      var metric = sort.value;
      block.setAttribute('data-sort', metric);
      var items = buttons().map(function (b) {
        var i = +b.getAttribute('data-i'), gap = metric === 'case' ? null : number(b, 'data-gap-' + metric);
        b.querySelector('.bf-rsp__gap').textContent = metric === 'case' ? '' : b.getAttribute('data-gap-text-' + metric);
        return { item: b.parentNode, key: metric === 'case' ? [0, 0, i] : gap === null ? [1, 0, i] : [0, -gap, i] };
      });
      items.sort(function (a, b) {
        for (var k = 0; k < 3; k++) if (a.key[k] !== b.key[k]) return a.key[k] < b.key[k] ? -1 : 1;
        return 0;
      });
      items.forEach(function (x) { list.appendChild(x.item); });
    }

    function filter() {
      var query = search.value.trim().toLowerCase(), visible = 0, all = buttons();
      all.forEach(function (b) {
        var hit = data.search[+b.getAttribute('data-i')].indexOf(query) !== -1;
        b.parentNode.hidden = !hit;
        if (hit) visible += 1;
      });
      shown.textContent = visible === all.length ? '' : visible ? visible + TEXT.of + all.length + TEXT.cases : TEXT.none;
    }

    list.addEventListener('click', function (e) {
      var b = e.target.closest && e.target.closest('.bf-rsp__case');
      if (b) show(+b.getAttribute('data-i'));
    });
    // Up and Down move to the next case shown, and open it.
    list.addEventListener('keydown', function (e) {
      if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
      var visible = buttons().filter(function (b) { return !b.parentNode.hidden; });
      var at = visible.indexOf(e.target.closest ? e.target.closest('.bf-rsp__case') : null);
      if (at < 0) return;
      var next = visible[at + (e.key === 'ArrowDown' ? 1 : -1)];
      if (!next) return;
      e.preventDefault();
      next.focus();
      show(+next.getAttribute('data-i'));
    });
    search.addEventListener('input', filter);
    sort.addEventListener('change', reorder);
    block.briefingResponses = { show: show };  // for tests
  }

  window.briefing.register('responses', function () {
    return function (root) { root.querySelectorAll('.bf-responses').forEach(setup); };
  });
})();
