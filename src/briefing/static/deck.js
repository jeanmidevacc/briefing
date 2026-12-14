/* briefing deck (#197): one slide at a time, scaled to the window. Keys, a link per slide,
   an overview of every slide and full screen. Vanilla JS, no deps. */
(function () {
  'use strict';

  // What doesn't fit a slide shrinks, down to this; below it, the slide scrolls and says so.
  var MIN_FIT = 0.7;
  // Short content grows (#273), up to MAX_GROW, until it fills about FILL of the room.
  var MAX_GROW = 1.5;
  var FILL = 0.85;

  // Charts drawn at one width need a redraw at another (Plotly); Vega follows window resizes.
  function resizePlots(el, win) {
    var plotly = win.Plotly;
    if (plotly && plotly.Plots) {
      el.querySelectorAll('.js-plotly-plot').forEach(function (plot) { plotly.Plots.resize(plot); });
    }
    if (el.querySelector('.bf-altair')) win.dispatchEvent(new Event('resize'));
  }

  function setFit(content, k) {
    if (k === 1) content.style.removeProperty('--bf-fit');
    else content.style.setProperty('--bf-fit', String(k));
  }

  // The Plotly charts the reader sees (one in a hidden tab has no height).
  function shownPlots(content) {
    return Array.prototype.filter.call(content.querySelectorAll('.js-plotly-plot'),
      function (plot) { return plot.offsetHeight > 0; });
  }

  // A chart alone on a slide takes the room left (#273). Its box has a fixed height, so the
  // height it had before growing is kept (data-bf-base) and the slide is measured without what
  // it grew: fitting again changes nothing. Returns how much taller the chart is than its base.
  function grown(plot) {
    var box = plot.parentElement;
    if (!box.hasAttribute('data-bf-base')) box.setAttribute('data-bf-base', String(plot.offsetHeight));
    return plot.offsetHeight - Number(box.getAttribute('data-bf-base'));
  }

  function setPlotHeight(plot, height, win) {
    var box = plot.parentElement;
    if (Math.abs(plot.offsetHeight - height) < 1) return;
    box.style.height = height + 'px';
    if (win.Plotly && win.Plotly.relayout) win.Plotly.relayout(plot, { height: height });
  }

  // How big each BigNumber's value and Steps label is: growing narrows the layout, and a value
  // that no longer fits its tile shrinks (#271), as does a row of steps whose longest word no
  // longer fits its box (#344). Growth stops before any of them would.
  function valueSizes(content, win) {
    return Array.prototype.map.call(content.querySelectorAll('.bf-bignumber__value, .bf-steps__text'),
      function (v) { return parseFloat(win.getComputedStyle(v).fontSize); });
  }

  function squeezed(content, sizes, win) {
    return valueSizes(content, win).some(function (size, i) { return size < sizes[i] - 0.5; });
  }

  // Text beside a chart in a Group grows as short text does (#308): the Group's other cells,
  // with zoom, so each wraps again in its own column while the chart keeps its own.
  function besideChart(chart, content) {
    var group = chart.closest('.bf-group');
    if (!group || !content.contains(group)) return [];
    return Array.prototype.filter.call(group.children, function (cell) {
      return !cell.contains(chart) && !cell.querySelector('.js-plotly-plot') && cell.offsetHeight > 0;
    });
  }

  function setZoom(cell, k) {
    if (k === 1) {
      cell.style.removeProperty('zoom');
      cell.removeAttribute('data-bf-zoom');
    } else {
      cell.style.zoom = String(k);
      cell.setAttribute('data-bf-zoom', String(k));
    }
  }

  // Grow *cells* together, up to MAX_GROW, until the tallest fills about FILL of the room,
  // stepping back while the content no longer fits or a value shrank.
  function growBeside(cells, content, room, win) {
    var tallest = Math.max.apply(null, cells.map(function (cell) { return cell.offsetHeight; }));
    var k = Math.min(MAX_GROW, FILL * room / tallest);
    if (k <= 1) return;
    var sizes = valueSizes(content, win);
    var setAll = function (z) { cells.forEach(function (cell) { setZoom(cell, z); }); };
    setAll(k);
    while (k > 1 && (content.offsetHeight > room + 1 || squeezed(content, sizes, win))) {
      k = Math.max(1, Math.round((k - 0.05) * 100) / 100);
      setAll(k);
    }
  }

  // Fit a slide's content to its body (the slide keeps its 1280 x 720 layout, whatever the
  // window's size, so this is measured once per change of content): short content grows and
  // sits in the middle, a chart alone takes the room left, and what's too tall shrinks.
  function fit(slide, win) {
    var body = slide.querySelector(':scope > .bf-slide__body');
    var content = body && body.querySelector(':scope > .bf-slide__content');
    if (!content) return;
    var before = content.style.getPropertyValue('--bf-fit') || '1';
    var room = body.clientHeight;
    var k = 1;
    setFit(content, 1);
    Array.prototype.forEach.call(content.querySelectorAll('[data-bf-zoom]'), function (cell) { setZoom(cell, 1); });
    content.style.minHeight = '0';  // measure what the blocks need, not the room they fill
    slide.classList.remove('bf-slide--overflow');
    var top = slide.classList.contains('bf-slide--top');
    var plots = shownPlots(content);
    var chart = plots.length === 1 ? plots[0] : null;
    var extra = chart ? grown(chart) : 0;
    var base = chart ? chart.offsetHeight - extra : 0;
    var natural = content.offsetHeight - extra;
    if (chart && (top || natural > room + 1)) setPlotHeight(chart, base, win);  // back to its own height
    if (natural > room + 1) {
      // Too tall: shrink, down to MIN_FIT.
      for (var i = 0; i < 4 && content.offsetHeight * k > room + 1; i++) {
        k = Math.max(MIN_FIT, k * room / (content.offsetHeight * k));
        setFit(content, k);
        if (k === MIN_FIT) break;
      }
    } else if (chart && !top) {
      // A chart alone takes the room left, its caption still under it; text beside it in a
      // Group grows first, measured with the chart at its own height.
      var beside = besideChart(chart, content);
      if (beside.length) {
        var box = chart.parentElement, shown = box.style.height;
        box.style.height = base + 'px';
        growBeside(beside, content, room, win);
        // The chart also takes what its row leaves under it, beside taller text.
        // Rects, which count each cell's zoom, in layout pixels: the slide's scale divided out.
        var cell = chart.closest('.bf-group > *');
        var own = cell.getBoundingClientRect().height;
        var tallest = Math.max.apply(null, beside.map(function (c) { return c.getBoundingClientRect().height; }));
        var under = own > 0 ? Math.max(0, tallest - own) * cell.offsetHeight / own : 0;
        natural = content.offsetHeight - under;
        box.style.height = shown;
      }
      setPlotHeight(chart, Math.max(base, Math.floor(base + room - natural - 8)), win);
    } else if (!plots.length && !top && !slide.classList.contains('bf-slide--banner')) {
      // Short: grow, up to MAX_GROW, to fill about FILL of the room. Growing narrows the
      // layout, so text wraps again: measure, and step back while it doesn't fit or a value shrank.
      var sizes = valueSizes(content, win);
      for (var j = 0; j < 4; j++) {
        var next = Math.min(MAX_GROW, FILL * room / content.offsetHeight);
        if (next <= 1 || Math.abs(next - k) < 0.01) break;
        k = next;
        setFit(content, k);
      }
      while (k > 1 && (content.offsetHeight * k > room + 1 || squeezed(content, sizes, win))) {
        k = Math.max(1, Math.round((k - 0.05) * 100) / 100);
        setFit(content, k);
      }
    }
    content.style.minHeight = '';
    if (content.offsetHeight * k > room + 1) slide.classList.add('bf-slide--overflow');
    if (String(k) !== before) resizePlots(content, win);
  }

  function linkOf(hash) {
    try { return decodeURIComponent(hash.replace(/^#/, '')); } catch (e) { return ''; }
  }

  window.briefing.register('deck', function (runtime) {
    return function (root) {
      if (root.nodeType !== 9) return;  // a deck is a whole page, never a fragment
      var deck = root.querySelector('[data-bf-deck]');
      if (!deck) return;
      var win = root.defaultView;
      var stage = deck.querySelector('.bf-deck__stage');
      var slides = Array.prototype.slice.call(stage.querySelectorAll(':scope > .bf-slide'));
      if (!slides.length) return;
      var width = Number(deck.getAttribute('data-bf-width')) || 1280;
      var height = Number(deck.getAttribute('data-bf-height')) || 720;
      var controls = deck.querySelector('.bf-deck__controls');
      var count = deck.querySelector('.bf-deck__count');
      var button = function (go) { return controls.querySelector('[data-bf-go="' + go + '"]'); };
      var prevBtn = button('prev'), nextBtn = button('next'), overviewBtn = button('overview');
      var current = -1;
      var overview = false;

      function scale() {
        deck.style.setProperty('--bf-scale', String(Math.min(win.innerWidth / width, win.innerHeight / height)));
      }

      function show(i, write) {
        i = Math.max(0, Math.min(slides.length - 1, i));
        if (current >= 0) {
          slides[current].classList.remove('bf-slide--current');
          slides[current].removeAttribute('aria-current');
        }
        current = i;
        slides[i].classList.add('bf-slide--current');
        slides[i].setAttribute('aria-current', 'step');
        fit(slides[i], win);
        count.textContent = (i + 1) + ' / ' + slides.length;
        prevBtn.disabled = i === 0;
        nextBtn.disabled = i === slides.length - 1;
        if (write) win.history.replaceState(win.history.state, '', '#' + (i + 1));
      }

      // #3 is the third slide; #name is the slide, or the block, of that name.
      function follow() {
        var link = linkOf(win.location.hash);
        if (/^\d+$/.test(link)) return show(Number(link) - 1, false);
        var target = link ? root.querySelector('[data-bf-link][id="' + link.replace(/["\\]/g, '\\$&') + '"]') : null;
        var slide = target && target.closest('.bf-slide');
        show(slide ? slides.indexOf(slide) : Math.max(current, 0), false);
      }

      function setOverview(on) {
        overview = on;
        deck.classList.toggle('bf-deck--overview', on);
        overviewBtn.setAttribute('aria-pressed', on ? 'true' : 'false');
        slides.forEach(function (slide) {
          if (on) slide.setAttribute('tabindex', '0'); else slide.removeAttribute('tabindex');
        });
        if (on) slides[current].focus();
      }

      function pick(slide) {
        setOverview(false);
        show(slides.indexOf(slide), true);
      }

      function fullscreen() {
        if (root.fullscreenElement) {
          if (root.exitFullscreen) root.exitFullscreen();
        } else if (root.documentElement.requestFullscreen) {
          root.documentElement.requestFullscreen();
        }
      }

      var actions = {
        prev: function () { show(current - 1, true); },
        next: function () { show(current + 1, true); },
        overview: function () { setOverview(!overview); },
        fullscreen: fullscreen
      };

      controls.addEventListener('click', function (e) {
        var btn = e.target.closest('[data-bf-go]');
        if (btn) actions[btn.getAttribute('data-bf-go')]();
      });

      stage.addEventListener('click', function (e) {
        var slide = e.target.closest('.bf-slide');
        if (overview && slide) return pick(slide);
        // A tab or a toggle may change what the slide holds: fit it again.
        win.setTimeout(function () { if (current >= 0) fit(slides[current], win); }, 0);
      });

      var startX = null, startY = null;
      stage.addEventListener('touchstart', function (e) {
        startX = e.touches[0].clientX;
        startY = e.touches[0].clientY;
      }, { passive: true });
      stage.addEventListener('touchend', function (e) {
        if (startX === null || overview) return;
        var dx = e.changedTouches[0].clientX - startX, dy = e.changedTouches[0].clientY - startY;
        startX = null;
        if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy)) show(current + (dx < 0 ? 1 : -1), true);
      });

      runtime.on(root, 'keydown', function (e) {
        if (e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey) return;
        var target = e.target;
        // Keys belong to what has focus when it uses them: fields, tabs, buttons and links (space).
        if (target.closest && target.closest('input, textarea, select, [contenteditable], [role="tablist"]')) return;
        if (e.key === ' ' && target.closest && target.closest('button, a')) return;
        var key = e.key;
        if (overview && (key === 'Enter' || key === 'Escape') && target.classList.contains('bf-slide')) {
          pick(target);
        } else if (overview && key === 'Escape') {
          setOverview(false);
        } else if (key === 'ArrowRight' || key === 'ArrowDown' || key === 'PageDown' || (key === ' ' && !e.shiftKey)) {
          show(current + 1, true);
          if (overview) slides[current].focus();
        } else if (key === 'ArrowLeft' || key === 'ArrowUp' || key === 'PageUp' || key === ' ') {
          show(current - 1, true);
          if (overview) slides[current].focus();
        } else if (key === 'Home') {
          show(0, true);
        } else if (key === 'End') {
          show(slides.length - 1, true);
        } else if (key === 'o' || key === 'O') {
          setOverview(!overview);
        } else if (key === 'f' || key === 'F') {
          fullscreen();
        } else {
          return;
        }
        e.preventDefault();
      });

      // The controls fade out two seconds after the mouse last moved (and stay while hovered).
      var idle = null;
      function wake() {
        controls.classList.remove('bf-deck__controls--idle');
        win.clearTimeout(idle);
        idle = win.setTimeout(function () { controls.classList.add('bf-deck__controls--idle'); }, 2000);
      }
      runtime.on(root, 'mousemove', wake);

      // Print every slide, one per page (deck.css): leave the overview while printing.
      var overviewBeforePrint = false;
      runtime.onPrint(function () {
        overviewBeforePrint = overview;
        if (overview) setOverview(false);
      }, function () {
        if (overviewBeforePrint) setOverview(true);
      });

      deck.classList.add('bf-deck--live');
      controls.hidden = false;
      wake();
      win.scrollTo(0, 0);
      scale();
      slides.forEach(function (slide) { fit(slide, win); });
      follow();
      runtime.on(win, 'resize', scale);
      runtime.on(win, 'hashchange', follow);
      // Images and charts drawn late may change what a slide holds.
      runtime.on(win, 'load', function () { slides.forEach(function (slide) { fit(slide, win); }); });
    };
  });
})();
