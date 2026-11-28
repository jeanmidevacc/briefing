/* briefing lab: Threshold (#240) — a slider (and arrow keys) moves the threshold; the matrix,
   the metrics, the curves' points and the histogram's line follow. Every number was formatted
   by Python for each of the 101 thresholds (script.bf-thr__data), so this only swaps text.
   A matrix cell that selects rows (selects=, #238) follows the slider too. Vanilla JS. */
(function () {
  'use strict';

  // Interface strings, kept together for a later string catalogue.
  var TEXT = {
    atLeast: '≥', below: '<', yes: 'actually yes', no: 'actually no'
  };
  // The charts' plot area, as in lab/_render_threshold.py.
  var X0 = 30, X1 = 194, Y0 = 8, Y1 = 130;
  var CELLS = [['tp', true, true], ['fn', true, false], ['fp', false, true], ['tn', false, false]];

  function x(v) { return X0 + v * (X1 - X0); }
  function y(v) { return Y1 - v * (Y1 - Y0); }

  function place(point, px, py) {
    if (!point) return;
    if (px === null || py === null) { point.setAttribute('hidden', ''); return; }
    point.removeAttribute('hidden');
    point.setAttribute('cx', x(px).toFixed(2));
    point.setAttribute('cy', y(py).toFixed(2));
  }

  // The rows of one cell at threshold i: a score range and an actual class (cell_test in Python).
  function cellTest(actual, predicted, i, labels) {
    var t = i / 100;
    var score = predicted ? { kind: 'range', column: 'score', min: t, max: 1, closed: 'both' }
                          : { kind: 'range', column: 'score', min: 0, max: t };
    return { kind: 'all', tests: [score, labels[actual ? 'yes' : 'no']] };
  }

  function setup(block) {
    var script = block.querySelector('script.bf-thr__data');
    var slider = block.querySelector('.bf-thr__slider');
    if (!script || !slider) return;
    var data;
    try { data = JSON.parse(script.textContent); } catch (e) { return; }
    var output = block.querySelector('.bf-thr__value');
    var best = block.querySelector('.bf-thr__best');
    var counts = block.querySelectorAll('.bf-thr__count'), rates = block.querySelectorAll('.bf-thr__rate');
    var metrics = block.querySelectorAll('.bf-thr__metrics dd');
    var line = block.querySelector('.bf-thr__line');
    var prPoint = block.querySelector('.bf-thr__pr .bf-thr__point');
    var rocPoint = block.querySelector('.bf-thr__roc .bf-thr__point');

    function show(i) {
      i = Math.max(0, Math.min(100, Math.round(i)));
      var texts = data.texts[i], label = (i / 100).toFixed(2), p = data.points[i];
      slider.value = String(i);
      slider.setAttribute('aria-valuetext', label);
      output.textContent = label;
      for (var k = 0; k < 4; k++) { counts[k].textContent = texts[k]; rates[k].textContent = texts[k + 4]; }
      for (var m = 0; m < metrics.length; m++) metrics[m].textContent = texts[8 + m];
      place(prPoint, p[0], p[1]);
      place(rocPoint, p[2], p[0]);
      if (line) { line.setAttribute('x1', x(i / 100).toFixed(2)); line.setAttribute('x2', x(i / 100).toFixed(2)); }
      if (data.labels) {
        CELLS.forEach(function (c) {
          var cell = block.querySelector('.bf-thr__cell--' + c[0] + '[data-bf-hit]');
          if (!cell) return;
          cell.setAttribute('data-bf-label', (c[2] ? TEXT.atLeast : TEXT.below) + ' ' + label + ', ' +
                            (c[1] ? TEXT.yes : TEXT.no));
          cell.setAttribute('data-bf-test', JSON.stringify(cellTest(c[1], c[2], i, data.labels)));
        });
        if (block.briefingSelect) block.briefingSelect.resend();  // a selected cell follows the slider
      }
      block.setAttribute('data-index', String(i));
    }

    slider.disabled = false;
    best.disabled = false;
    slider.addEventListener('input', function () { show(+slider.value); });
    best.addEventListener('click', function () { show(+best.getAttribute('data-index')); });
    block.briefingThreshold = { show: show };  // for tests
  }

  window.briefing.register('threshold', function () {
    return function (root) { root.querySelectorAll('.bf-threshold').forEach(setup); };
  });
})();
