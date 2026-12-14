/* Grow each live example's iframe to the height of the report inside it.
   The report is served from the same site, so its document is readable. */
(function () {
  'use strict';
  function fit(frame) {
    var doc;
    try { doc = frame.contentDocument; } catch (e) { return; }
    if (!doc || !doc.body) return;  // e.g. a file:// build, where frames are cross-origin
    if (doc.querySelector('[data-bf-deck]')) {  // a slide deck fills its frame: give it a slide's shape
      frame.style.height = 'auto';
      frame.style.aspectRatio = '16 / 9';
      return;
    }
    // No scrollbar inside a preview: the frame is sized to its content anyway, and a scrollbar that
    // comes and goes changes the content's width, which re-fits a calendar to a new height, which
    // resizes the frame: a loop that made the whole docs page shake in some browsers.
    doc.documentElement.style.overflow = 'hidden';
    function resize() {
      var style = doc.defaultView.getComputedStyle(doc.body);
      var height = doc.body.offsetHeight + parseFloat(style.marginTop) + parseFloat(style.marginBottom);
      frame.style.height = Math.ceil(height) + 'px';
    }
    resize();
    if (window.ResizeObserver) new ResizeObserver(resize).observe(doc.body);
  }
  function init() {
    var frames = document.querySelectorAll('iframe.bf-example__frame');
    for (var i = 0; i < frames.length; i++) {
      (function (frame) {
        frame.addEventListener('load', function () { fit(frame); });
        if (frame.contentDocument && frame.contentDocument.readyState === 'complete') fit(frame);
      })(frames[i]);
    }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();

/* A template's variants as tabs (#278), and the Designs page's looks (#320): the reader's
   choice stays from page to page. A box's data-bf-key names what it remembers, and the boxes
   that share it switch together. */
(function () {
  'use strict';
  var DEFAULT_KEY = 'bf-template-variant';
  function keyOf(box) { return box.getAttribute('data-bf-key') || DEFAULT_KEY; }
  function remembered(key) {
    try { return window.localStorage.getItem(key); } catch (e) { return null; }
  }
  function remember(key, variant) {
    try { window.localStorage.setItem(key, variant); } catch (e) { /* private browsing */ }
  }
  function show(box, variant) {
    var tabs = box.querySelectorAll('.bf-template__tab');
    var found = false;
    for (var i = 0; i < tabs.length; i++) if (tabs[i].getAttribute('data-variant') === variant) found = true;
    if (!found) return;
    for (var j = 0; j < tabs.length; j++) {
      var on = tabs[j].getAttribute('data-variant') === variant;
      tabs[j].setAttribute('aria-selected', String(on));
      tabs[j].tabIndex = on ? 0 : -1;
    }
    var panels = box.querySelectorAll('.bf-template__panel');
    for (var k = 0; k < panels.length; k++) panels[k].hidden = panels[k].getAttribute('data-variant') !== variant;
  }
  function init() {
    var boxes = document.querySelectorAll('.bf-template');
    for (var i = 0; i < boxes.length; i++) {
      (function (box) {
        var key = keyOf(box);
        var chosen = remembered(key);
        if (chosen) show(box, chosen);
        var tabs = box.querySelectorAll('.bf-template__tab');
        for (var j = 0; j < tabs.length; j++) {
          tabs[j].addEventListener('click', function (event) {
            var variant = event.currentTarget.getAttribute('data-variant');
            remember(key, variant);
            var all = document.querySelectorAll('.bf-template');
            for (var k = 0; k < all.length; k++) if (keyOf(all[k]) === key) show(all[k], variant);
          });
          tabs[j].addEventListener('keydown', function (event) {
            if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
            var list = Array.prototype.slice.call(box.querySelectorAll('.bf-template__tab'));
            var next = list[(list.indexOf(event.currentTarget) + (event.key === 'ArrowRight' ? 1 : list.length - 1))
              % list.length];
            next.focus();
            next.click();
            event.preventDefault();
          });
        }
      })(boxes[i]);
    }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();

/* The theming page's filter (#350): all looks, the light ones or the dark ones. */
(function () {
  'use strict';
  function init() {
    var boxes = document.querySelectorAll('.bf-looks');
    for (var i = 0; i < boxes.length; i++) {
      (function (box) {
        var buttons = box.querySelectorAll('.bf-looks__filter button');
        var cards = box.querySelectorAll('.bf-look');
        for (var j = 0; j < buttons.length; j++) {
          buttons[j].addEventListener('click', function (event) {
            var ground = event.currentTarget.getAttribute('data-ground');
            for (var k = 0; k < buttons.length; k++) {
              buttons[k].setAttribute('aria-pressed', String(buttons[k] === event.currentTarget));
            }
            for (var m = 0; m < cards.length; m++) {
              cards[m].hidden = ground !== 'all' && cards[m].getAttribute('data-ground') !== ground;
            }
          });
        }
      })(boxes[i]);
    }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
