/* briefing inputs (#259): the values of bf.inputs, for the report's own HTML. Vanilla JS, no deps.

   It sits in the <head> of a report or deck that uses inputs: a script in an HTML block runs
   while the page loads, and finds briefing.inputs there. Its part ('inputs') then reads each
   root's fields when the report starts, and after every change:
   - writes each value into the elements with data-bf-value="name" (data-bf-part picks a
     Range's end, data-bf-format overrides the input's format, data-bf-on / data-bf-off name
     a Switch's states), as briefing/renderers/inputs.py fills them in Python;
   - sets --name on the root (--name-min / --name-max for a Range, 0 or 1 for a Switch);
   - calls the functions given to briefing.inputs.watch(element, fn): fn(values, changed).
   A root's inputs reach every element in it: a whole report or deck, or one fragment.

   briefing.inputs.format(spec, x) shows x as Python's format() does, for the formats
   briefing/_inputs_format.py accepts: {} or text{:[+][,][.N][f|%]}text. */
(function () {
  'use strict';

  var briefing = window.briefing = window.briefing || {};
  if (briefing.inputs) return;  // inlined again, by another output on the page

  // ── Formats, as Python shows them ─────────────────────────────────────────────

  var SPEC = /^([^{}]*)\{(?::(\+)?(,)?(?:\.(\d{1,2}))?([f%])?)?\}([^{}]*)$/;

  function zeros(n) { return new Array(n + 1).join('0'); }

  // a (>= 0) with p decimals. toFixed rounds an exact half up; Python rounds it to even, so
  // look at the exact digits (toFixed is exact) and round such a half down when that is even.
  function fixed(a, p) {
    var exact = a.toFixed(Math.min(100, 2 * p + 20));
    var at = exact.indexOf('.') + p + 1;
    if (exact.charAt(at) === '5' && /^0*$/.test(exact.slice(at + 1))) {
      var down = exact.slice(0, p ? at : at - 1);
      if (Number(down.charAt(down.length - 1)) % 2 === 0) return down;
    }
    return a.toFixed(p);
  }

  // a (>= 0) as Python's format(x, '') shows a float the browser holds: a whole number below
  // 1e16 as an integer, any other as repr() does (shortest digits, an exponent from 1e16 and
  // below 1e-4).
  function plain(a) {
    if (a === Math.floor(a) && a < 1e16) return a.toFixed(0);
    var e = a.toExponential(), at = e.indexOf('e');
    var digits = e.slice(0, at).replace('.', ''), exp = Number(e.slice(at + 1));
    if (exp < -4 || exp >= 16) {
      var power = Math.abs(exp);
      return (digits.length > 1 ? digits.charAt(0) + '.' + digits.slice(1) : digits) +
        'e' + (exp < 0 ? '-' : '+') + (power < 10 ? '0' : '') + power;
    }
    if (exp < 0) return '0.' + zeros(-exp - 1) + digits;
    return digits.slice(0, exp + 1) + '.' + digits.slice(exp + 1);
  }

  function group(s) {
    return s.replace(/^\d+/, function (whole) { return whole.replace(/\B(?=(\d{3})+$)/g, ','); });
  }

  function format(spec, x) {
    var m = SPEC.exec(spec === null || spec === undefined || spec === '' ? '{}' : String(spec)) || SPEC.exec('{}');
    if (x === null || x === undefined) return '';
    if (typeof x !== 'number') return m[1] + String(x) + m[6];
    var negative = x < 0 || (x === 0 && 1 / x < 0 && !!m[5]);  // -0.0 keeps its sign in Python's f and %
    var a = Math.abs(x), s;
    if (x !== x) s = 'nan';
    else if (a === Infinity) s = 'inf';
    else if (m[5]) s = fixed(m[5] === '%' ? a * 100 : a, m[4] === undefined ? 6 : Number(m[4]));
    else s = plain(a);
    if (m[3]) s = group(s);
    return m[1] + (negative ? '-' : m[2] ? '+' : '') + s + (m[5] === '%' ? '%' : '') + m[6];
  }

  // ── Reading the fields ────────────────────────────────────────────────────────

  // A Number's value: kept within its min and max; null while the field is empty or invalid.
  function numberOf(field) {
    if (field.value === '' || isNaN(Number(field.value))) return null;
    var value = Number(field.value);
    if (field.min !== '') value = Math.max(Number(field.min), value);
    if (field.max !== '') value = Math.min(Number(field.max), value);
    return value;
  }

  function boxes(scope) {
    return Array.prototype.filter.call(scope.root.querySelectorAll('[data-bf-input]'), function (box) {
      return scopeOf(box) === scope;  // not the inputs of a fragment nested in this root
    });
  }

  function read(scope) {
    var values = {};
    boxes(scope).forEach(function (box) {
      var name = box.getAttribute('data-bf-input'), kind = box.getAttribute('data-bf-kind');
      var fields = box.querySelectorAll('input, select');
      if (kind === 'range') values[name] = [Number(fields[0].value), Number(fields[1].value)];
      else if (kind === 'switch') values[name] = fields[0].checked;
      else if (kind === 'text' || kind === 'choice') values[name] = fields[0].value;
      else if (kind === 'number') values[name] = numberOf(fields[0]);
      else values[name] = Number(fields[0].value);
    });
    return values;
  }

  // ── Showing the values ────────────────────────────────────────────────────────

  function bindingText(target, value, spec) {
    if (typeof value === 'boolean') {
      return target.getAttribute(value ? 'data-bf-on' : 'data-bf-off') || (value ? 'on' : 'off');
    }
    spec = target.getAttribute('data-bf-format') || spec;
    if (Array.isArray(value)) {
      var part = target.getAttribute('data-bf-part');
      if (part === 'min' || part === 'max') return format(spec, value[part === 'min' ? 0 : 1]);
      return format(spec, value[0]) + '–' + format(spec, value[1]);
    }
    return format(spec, value);
  }

  function paint(scope, values) {
    var root = scope.root, style = (root.documentElement || root).style, specs = {};
    boxes(scope).forEach(function (box) {
      var name = box.getAttribute('data-bf-input'), value = values[name];
      specs[name] = box.getAttribute('data-bf-format');
      if (Array.isArray(value)) {
        style.setProperty('--' + name + '-min', String(value[0]));
        style.setProperty('--' + name + '-max', String(value[1]));
        var track = box.querySelector('.bf-input__range'), field = box.querySelector('input');
        var low = Number(field.min), span = (Number(field.max) - low) || 1;
        track.style.setProperty('--bf-low', ((value[0] - low) / span * 100) + '%');
        track.style.setProperty('--bf-high', ((value[1] - low) / span * 100) + '%');
      } else if (typeof value === 'boolean') {
        style.setProperty('--' + name, value ? '1' : '0');
      } else if (typeof value === 'number') {
        style.setProperty('--' + name, String(value));
      } else if (value === null) {
        style.removeProperty('--' + name);
      }
    });
    Array.prototype.forEach.call(root.querySelectorAll('[data-bf-value]'), function (target) {
      var name = target.getAttribute('data-bf-value');
      if (!Object.prototype.hasOwnProperty.call(values, name) || scopeOf(target) !== scope) return;
      var text = bindingText(target, values[name], specs[name]);
      if (target.textContent !== text) target.textContent = text;
    });
  }

  // ── Watchers ──────────────────────────────────────────────────────────────────

  var scopes = [], waiting = [];

  // The innermost started root that holds element.
  function scopeOf(element) {
    var found = null;
    scopes.forEach(function (scope) {
      if (scope.root.contains(element) && (!found || found.root.contains(scope.root))) found = scope;
    });
    return found;
  }

  function call(watcher, values, changed) {
    if (!watcher.on) return;
    try {
      watcher.fn(values, changed);
    } catch (error) {
      setTimeout(function () { throw error; });  // reported, without stopping the other watchers
    }
  }

  function copy(values) {
    var out = {};
    Object.keys(values).forEach(function (name) {
      out[name] = Array.isArray(values[name]) ? values[name].slice() : values[name];
    });
    return out;
  }

  function update(scope, changed) {
    var values = read(scope);
    paint(scope, values);
    scope.watchers.slice().forEach(function (watcher) { call(watcher, copy(values), changed); });
  }

  function attach(watcher, scope) {
    scope.watchers.push(watcher);
    call(watcher, copy(read(scope)), null);
  }

  briefing.inputs = {
    // fn(values, changed) now (or when the report starts), then after each change of the
    // inputs that reach element. Returns a function that stops it.
    watch: function (element, fn) {
      var watcher = { element: element, fn: fn, on: true };
      var scope = element ? scopeOf(element) : scopes[0];
      if (scope) attach(watcher, scope);
      else waiting.push(watcher);
      return function () { watcher.on = false; };
    },
    // The values of the inputs that reach element, now.
    get: function (element) {
      var scope = element ? scopeOf(element) : scopes[0];
      return scope ? copy(read(scope)) : {};
    },
    format: format
  };

  // ── The part: start each root ─────────────────────────────────────────────────

  function start(root, runtime) {
    var scope = { root: root, watchers: [] };
    scopes.push(scope);
    runtime.on(root, 'input', function (event) {
      var field = event.target, box = field.closest ? field.closest('[data-bf-input]') : null;
      if (!box || scopeOf(box) !== scope) return;
      if (box.getAttribute('data-bf-kind') === 'range') {  // the two thumbs never cross
        var pair = box.querySelectorAll('input');
        if (Number(pair[0].value) > Number(pair[1].value)) {
          if (field === pair[0]) pair[0].value = pair[1].value; else pair[1].value = pair[0].value;
        }
      }
      update(scope, box.getAttribute('data-bf-input'));
    });
    paint(scope, read(scope));
    waiting = waiting.filter(function (watcher) {
      if (watcher.element && !root.contains(watcher.element)) return true;
      attach(watcher, scope);
      return false;
    });
  }

  function make(runtime) {
    return function (root) { start(root, runtime); };
  }

  // report.js comes after this in a report's <body>: it registers the parts queued before it.
  if (briefing.register) window.briefing.register('inputs', make);
  else (briefing.queued = briefing.queued || []).push(['inputs', make]);
})();
