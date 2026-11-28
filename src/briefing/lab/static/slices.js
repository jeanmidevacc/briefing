/* briefing lab: SliceCompare (#241) — switch the metric, sort the slices (lowest mean, largest
   drop from the baseline, furthest from the overall mean, size) for a model, search them,
   raise the minimum size, and hide models. Python wrote every row, its text and its sort keys
   (lab/_render_slices.py); this only shows, reorders and filters, sorting as order() does there.
   Vanilla JS. */
(function () {
  'use strict';

  // Interface strings, kept together for a later string catalogue.
  var TEXT = { of: ' of ', slices: ' slices' };

  function number(row, name) {
    var raw = row.getAttribute(name);
    return raw === null || raw === '' ? null : parseFloat(raw);
  }

  // As order() in Python: missing values last, then the value (the largest first for "far",
  // the biggest slice first for "size"), then the order the slices were listed in.
  function sortKey(row, sort, focus) {
    var i = +row.getAttribute('data-i');
    if (sort === 'size') return [0, -number(row, 'data-size'), i];
    var value = number(row, 'data-' + { drop: 'gap', lowest: 'mean', far: 'dev' }[sort] + '-' + focus);
    if (value === null) return [1, 0, i];
    return [0, sort === 'far' ? -value : value, i];
  }

  function compare(a, b) {
    for (var k = 0; k < 3; k++) if (a[k] !== b[k]) return a[k] < b[k] ? -1 : 1;
    return 0;
  }

  function setup(block) {
    var controls = block.querySelector('.bf-slc__controls');
    if (!controls) return;
    var metric = controls.querySelector('.bf-slc__metric'), sort = controls.querySelector('.bf-slc__sort');
    var focus = controls.querySelector('.bf-slc__focus'), search = controls.querySelector('.bf-slc__search');
    var least = controls.querySelector('.bf-slc__min'), shown = controls.querySelector('.bf-slc__shown');
    var tables = block.querySelectorAll('.bf-slc__table');
    controls.hidden = false;

    function reorder() {
      var model = focus.value;
      block.setAttribute('data-focus', model);
      block.querySelectorAll('.bf-slc__gap').forEach(function (gap) {
        gap.textContent = gap.getAttribute('data-gap-text-' + model);
      });
      tables.forEach(function (table) {
        var list = table.querySelector('.bf-slc__rows');
        var rows = Array.prototype.slice.call(list.children);
        rows.map(function (row) { return { row: row, key: sortKey(row, sort.value, model) }; })
          .sort(function (a, b) { return compare(a.key, b.key); })
          .forEach(function (item) { list.appendChild(item.row); });
      });
    }

    function filter() {
      var query = search.value.trim().toLowerCase(), floor = parseInt(least.value, 10) || 0, visible = 0, total = 0;
      tables.forEach(function (table, t) {
        table.querySelectorAll('.bf-slc__rows > .bf-slc__row').forEach(function (row) {
          var keep = row.getAttribute('data-name').toLowerCase().indexOf(query) !== -1 &&
            number(row, 'data-size') >= floor;
          row.hidden = !keep;
          if (t === 0) { total += 1; if (keep) visible += 1; }
        });
      });
      shown.textContent = visible === total ? '' : visible + TEXT.of + total + TEXT.slices;
    }

    metric.addEventListener('change', function () {
      tables.forEach(function (table) { table.hidden = table.getAttribute('data-metric') !== metric.value; });
    });
    sort.addEventListener('change', reorder);
    focus.addEventListener('change', reorder);
    search.addEventListener('input', filter);
    least.addEventListener('input', filter);
    controls.querySelectorAll('.bf-slc__model').forEach(function (box) {
      box.addEventListener('change', function () {
        if (box.checked) block.removeAttribute('data-hide-' + box.value);
        else block.setAttribute('data-hide-' + box.value, '');
      });
    });
    block.briefingSlices = { reorder: reorder, filter: filter };  // for tests
  }

  window.briefing.register('slices', function () {
    return function (root) { root.querySelectorAll('.bf-slicecmp').forEach(setup); };
  });
})();
