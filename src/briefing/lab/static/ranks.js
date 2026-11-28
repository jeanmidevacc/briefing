/* briefing lab: RankTracker (#243) — hover or focus an item to follow its line (the others
   fade) and read its card. The cards were formatted by Python (script.bf-rt__data). An item
   that selects rows (selects=, #238) does so through select.js. Vanilla JS. */
(function () {
  'use strict';

  function setup(block) {
    var script = block.querySelector('script.bf-rt__data'), card = block.querySelector('.bf-rt__card');
    if (!script || !card) return;
    var data;
    try { data = JSON.parse(script.textContent); } catch (e) { return; }
    var items = block.querySelectorAll('.bf-rt__item');

    function follow(item) {
      items.forEach(function (other) { other.classList.toggle('is-on', other === item); });
      block.classList.add('is-following');
      var i = +item.getAttribute('data-i');
      if (data.cards[i] !== undefined) card.innerHTML = data.cards[i];  // formatted and escaped by Python
      block.setAttribute('data-following', String(i));
    }

    function release() {
      block.classList.remove('is-following');
      items.forEach(function (item) { item.classList.remove('is-on'); });
      block.removeAttribute('data-following');
    }

    items.forEach(function (item) {
      item.addEventListener('mouseenter', function () { follow(item); });
      item.addEventListener('focus', function () { follow(item); });
      item.addEventListener('mouseleave', release);
      item.addEventListener('blur', release);
    });
    block.briefingRanks = { follow: function (i) { follow(items[i]); } };  // for tests
  }

  window.briefing.register('ranks', function () {
    return function (root) { root.querySelectorAll('.bf-ranktracker').forEach(setup); };
  });
})();
