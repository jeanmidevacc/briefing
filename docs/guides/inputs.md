# Inputs

Inputs are fields, such as a slider, a number box or a switch, that you declare in Python and
that your own HTML reads in the browser. Move a slider and a sentence, a gauge or a chart
you wrote follows it, in the saved file and offline. No server, no Python in the browser.

```{admonition} Experimental
:class: warning

`bf.inputs` is experimental: what it renders may change in any release, without a
deprecation period. It warns `bf.ExperimentalWarning` once per session; silence it with
`warnings.filterwarnings("ignore", category=bf.ExperimentalWarning)`.
```

```{briefing-example}
:title: A slider and a sentence that follows it
:height: 200

import briefing as bf

bf.save(
    [
        bf.inputs.Slider("price", 19, 99, value=49, format="${:,.0f}", label="Price per seat"),
        bf.HTML('<p>At <b data-bf-value="price"></b> a seat, we break even in month 7.</p>'),
    ],
    "slider.html",
    name="A first input",
)
```

**briefing computes nothing.** It draws the fields, keeps their values and hands them to
your HTML; what changes, and how, is up to the HTML you write in a `bf.HTML` block. There is
no formula language, and briefing doesn't draw versions of a section in advance. Use inputs
for a what-if section (a price, a growth rate, a scenario), a threshold to try, or a view to
pick. To filter a table or switch between whole sections, the other blocks already do it:
`bf.Select` for tabs, `selects=` for {doc}`linked selection <lab>`.

## The inputs

| Input | Its value in the browser |
| --- | --- |
| `bf.inputs.Slider(name, min, max, step=1, value=None, format=None)` | A number; `value` defaults to `min` |
| `bf.inputs.Range(name, min, max, step=1, value=None, format=None)` | `[low, high]`, two thumbs that can't cross; `value` defaults to `(min, max)` |
| `bf.inputs.Number(name, value=0, min=None, max=None, step=None, format=None)` | A number typed in, kept within `min` and `max`; `null` while the box is empty |
| `bf.inputs.Text(name, value="", placeholder=None)` | A string |
| `bf.inputs.Switch(name, value=False)` | `true` or `false` |
| `bf.inputs.Choice(name, options, value=None)` | One of `options`, a list of strings; `value` defaults to the first |
| `bf.inputs.Bar(*inputs, sticky=False)` | Not an input: it lays inputs out in one row that wraps; `sticky=True` keeps it at the top while the page scrolls |

Every input also takes `label=`, the text next to the field; it defaults to the name.

```{briefing-example}
:title: Every input, in a Bar
:height: 330

import briefing as bf

bf.save(
    [
        bf.inputs.Bar(
            bf.inputs.Slider("price", 19, 99, value=49, format="${:,.0f}", label="Price per seat"),
            bf.inputs.Range("band", 0, 100, step=5, value=(35, 65), format="{}%", label="Target band"),
            bf.inputs.Number("seats", value=1200, min=0, step=50, format="{:,.0f}", label="Seats"),
            bf.inputs.Text("scenario", value="Base case", placeholder="Name this scenario", label="Scenario"),
            bf.inputs.Choice("region", ["EMEA", "Americas", "APAC"], label="Region"),
            bf.inputs.Switch("annual", label="Annual billing"),
        ),
        bf.HTML(
            '<p><b data-bf-value="scenario"></b>: <b data-bf-value="seats"></b> seats in '
            '<b data-bf-value="region"></b> at <b data-bf-value="price"></b>, billed '
            '<b data-bf-value="annual" data-bf-on="yearly" data-bf-off="monthly"></b>, '
            'aiming between <b data-bf-value="band"></b>.</p>'
        ),
    ],
    "inputs.html",
    name="Every input",
)
```

**`name` is required**, and it is how your HTML finds the input. It starts with a letter, then
letters, digits, `_` and `-`, and can't start with `bf-` (briefing's own CSS variables are
`--bf-*`). It must be **unique across the whole report or deck**, not just its page,
because every HTML block sees every input. It is also the input's link, as for any named
block ({doc}`links`).

Each input checks what it is given and says what to pass instead: `min` below `max`, a
`step` above 0, a `value` within `min` and `max` and on a step, a Range's low end no higher
than its high end, a Choice's `value` among its `options`, a Bar that holds only inputs.

## Using the values

Your HTML can use an input's value in three ways, from the simplest:

| Way | Write | For |
| --- | --- | --- |
| Show it | `<b data-bf-value="price"></b>` | A value in a sentence, a label, a table cell |
| Style with it | `style="width: calc(var(--share) * 1%)"` | Bars, gauges, positions, colours: anything CSS can size or move |
| Script it | `briefing.inputs.watch(element, function (values) {...})` | Anything to compute: totals, a chart, several values at once |

The first two need no script of your own.

### Show a value

Any element with `data-bf-value="name"` shows that input's value, formatted with the
input's `format`. Leave the element empty: briefing writes the starting value in when it
renders, so the file reads right before any script runs (and in a PDF), and the browser
keeps it up to date.

| Attribute | What it does |
| --- | --- |
| `data-bf-value="price"` | Shows the value of the input named `price` |
| `data-bf-format="{:.0f}"` | Formats this one binding its own way, instead of with the input's `format` |
| `data-bf-part="min"` or `"max"` | Shows one end of a Range (without it, a Range shows `low–high`) |
| `data-bf-on="yearly"`, `data-bf-off="monthly"` | What a Switch shows (`on` and `off` without them) |

```{briefing-example}
:title: Bindings
:height: 250

import briefing as bf

bf.save(
    [
        bf.inputs.Bar(
            bf.inputs.Range("band", 0, 1, step=0.05, value=(0.25, 0.6), format="{:.0%}", label="Margin band"),
            bf.inputs.Switch("annual", value=True, label="Annual billing"),
        ),
        bf.HTML(
            '<p>Margin between <b data-bf-value="band" data-bf-part="min"></b> and '
            '<b data-bf-value="band" data-bf-part="max"></b> '
            '(<span data-bf-value="band" data-bf-part="min" data-bf-format="{:.2f}"></span> to '
            '<span data-bf-value="band" data-bf-part="max" data-bf-format="{:.2f}"></span> as a share), '
            'billed <b data-bf-value="annual" data-bf-on="once a year" data-bf-off="every month"></b>.</p>'
        ),
    ],
    "bindings.html",
    name="Bindings",
)
```

An element that already holds text keeps it until the browser replaces it: Python fills in
only empty elements. A `data-bf-value` that names no input is an error when the report is
rendered, with the closest name as a suggestion; `bf.validate` reports it as `unknown-input`.

### Style with a value

briefing sets a CSS variable for each number on the report's root, so any style in the
report can use it:

| Input | CSS variables | Example |
| --- | --- | --- |
| Slider, Number | `--price` | `calc(var(--price) * 1%)` |
| Range | `--band-min`, `--band-max` | `calc((var(--band-max) - var(--band-min)) * 1%)` |
| Switch | `--annual`: `0` or `1` | `opacity: calc(0.3 + 0.7 * var(--annual))` |
| Text, Choice | none | |

The variables hold plain numbers: multiply by a unit (`* 1%`, `* 1px`) to size something.
While a Number's box is empty its variable is unset. The script sets them when the report
opens; write a fallback, as in `var(--share, 40)`, for anything that must look right
without it, such as a page printed straight from Python.

```{briefing-example}
:title: A gauge drawn with CSS
:height: 260

import briefing as bf

bf.save(
    [
        bf.inputs.Slider("share", 0, 100, value=40, format="{}%", label="Share of budget"),
        bf.HTML("""
<div style="max-width: 28rem">
  <div style="height: 1rem; border-radius: 0.5rem; background: var(--bf-border); overflow: hidden">
    <div style="height: 100%; width: calc(var(--share, 40) * 1%); background: var(--bf-accent)"></div>
  </div>
  <p style="margin: 0.5rem 0 0; color: var(--bf-muted)">
    <b data-bf-value="share" style="color: var(--bf-text)"></b> of the budget goes to marketing.
  </p>
</div>
"""),
    ],
    "gauge.html",
    name="A CSS gauge",
)
```

The theme's own variables (`--bf-accent`, `--bf-text`, `--bf-muted`, `--bf-border`,
`--bf-surface`, `--bf-bg`) keep your HTML in the report's colours, in every theme.

### Script it

For anything to compute, a `<script>` in your `bf.HTML` asks to be told the values:

```js
briefing.inputs.watch(document.currentScript, function (values, changed) {
  // values.price, values.seats... ; changed: the name that changed, null the first time
});
```

- `watch` calls the function once when the report opens, then after every change. It
  returns a function that stops watching.
- `values` holds every input by name: a Slider's or a Number's value is a number (a
  Number's is `null` while its box is empty), a Range's `[low, high]`, a Switch's `true` or
  `false`, a Text's or a Choice's a string.
- `briefing.inputs.get(element)` gives the values now, and
  `briefing.inputs.format("${:,.0f}", x)` formats a number exactly as Python's
  `format()` does (see [Formats](#formats)).
- The first argument is any element of the report, usually `document.currentScript`: it
  tells briefing which report the script is in, when a page holds several (see
  [How far an input reaches](#how-far-an-input-reaches)).
- The script can sit in any `bf.HTML` block, above or below the inputs: a report that uses
  inputs loads `briefing.inputs` first.

```{briefing-example}
:title: A total computed by a script
:height: 270

import briefing as bf

bf.save(
    [
        bf.inputs.Bar(
            bf.inputs.Slider("price", 19, 99, value=49, format="${:,.0f}", label="Price per seat"),
            bf.inputs.Number("seats", value=1200, min=0, step=50, format="{:,.0f}", label="Seats"),
        ),
        bf.HTML("""
<p>Monthly revenue: <b class="mrr"></b></p>
<script>
(function () {
  var mrr = document.currentScript.parentNode.querySelector('.mrr');
  briefing.inputs.watch(document.currentScript, function (v) {
    mrr.textContent = v.seats === null ? '—' : briefing.inputs.format('${:,.0f}', v.price * v.seats);
  });
})();
</script>
"""),
    ],
    "script.html",
    name="A script",
)
```

Put values in the page with `textContent` or `setAttribute`, **never `innerHTML`**: a Text
input holds whatever the reader typed. Keep each script inside a function, as above, so its
variables don't meet another block's. An error in your function shows in the browser's
console and doesn't stop the other scripts.

## Formats

`format` takes the part of Python's format specification that the browser can repeat
exactly, so Python and the browser always show the same text for a value: `{}`, or text
around `{:[+][,][.N][f|%]}`.

| `format` | 1234.5 | 0.125 | 2.5 | -3 |
| --- | --- | --- | --- | --- |
| `{}` | 1234.5 | 0.125 | 2.5 | -3 |
| `{:,}` | 1,234.5 | 0.125 | 2.5 | -3 |
| `{:.2f}` | 1234.50 | 0.12 | 2.50 | -3.00 |
| `${:,.0f}` | $1,234 | $0 | $2 | $-3 |
| `{:+.1f} pt` | +1234.5 pt | +0.1 pt | +2.5 pt | -3.0 pt |
| `{:.1%}` | 123450.0% | 12.5% | 250.0% | -300.0% |
| `{}%` | 1234.5% | 0.125% | 2.5% | -3% |

- `+` shows the sign of positive numbers too, `,` groups thousands, `.N` keeps N decimals
  (20 at most), `f` writes a fixed-point number and `%` multiplies by 100 first.
- Halves round to the even digit, as Python does: `2.5` shows as `2` with `{:.0f}`.
- Anything else, such as `{:.2}`, `{:e}` or `{:>8}`, raises a `BriefingError` that lists
  what to pass instead. So does a binding's `data-bf-format`.
- An input's `min`, `max` and `value` stay below 10¹⁵ in size, where the browser counts as
  exactly as Python.

Without a `format`, a value shows as `{}` does.

## How far an input reaches

| Output | An input reaches |
| --- | --- |
| A report | The whole report: an input on one page can drive HTML on any other |
| A slide deck | The whole deck: an input on slide 1 can drive a chart on slide 4 |
| An embedded fragment (`full_html=False`) | That fragment only: two fragments on one page don't share their inputs |

In a fragment, the CSS variables are set on the fragment's own `<div>`, so they reach only
its blocks. See {doc}`embed`.

## In a slide deck

Inputs work in a deck as in a report: put them on a slide, alone or in a `Bar`, and use
their values on that slide or any other. The arrow keys move a focused slider, not the
slides; press `Tab` or click outside the field to move through the deck again. See
{doc}`decks`.

```python
deck = bf.deck.Deck(
    bf.deck.Slide(bf.inputs.Slider("growth", 0, 20, value=5, format="{}%"), title="Pick a growth rate"),
    bf.deck.Slide(bf.HTML('<p>At <b data-bf-value="growth"></b> a year…</p>'), title="What it means"),
)
```

## Printing, PDF, email and copying

- **Print, PDF and images** (`bf.save_pdf`, `bf.deck.save_pdf`, `bf.save_image`,
  `export="snapshot"`) show the page as it is: a file printed straight after rendering
  shows the starting values, as Python wrote them. A sticky `Bar` doesn't stick on paper.
- **Email digests** take neither inputs nor `bf.HTML`, since mail apps run no script.
  `bf.email.from_report` leaves them out, with a warning. See {doc}`email`.
- **Copying a block** (`export=("embed",)`): inputs get no copy button, and a copied
  section whose HTML uses inputs from outside the section shows only its starting values.

## Accessibility

Each input is a native form field (a range, a number box, a text box, a checkbox with
`role="switch"`, a drop-down), labelled with its `label`, so a keyboard and a screen reader
can use it as any form field. A Range is two sliders labelled "…, from" and "…, to". Use the
inputs' values in text too, not only in colour or position: a gauge with its value written
next to it, as above, reads for everyone.

## Limits

- **Your HTML runs as written.** `bf.HTML` is inserted as-is and not sanitised; only pass
  HTML you trust. briefing escapes what it writes into a binding.
- **No Python in the browser.** What a script computes, it computes in JavaScript. Values
  the browser needs from your data go into the HTML, for example as JSON in a
  `<script type="application/json">`.
- **Values aren't kept.** Reopening the file, or the link, starts from the values set in
  Python.
- **Only `bf.HTML` reads inputs** for now. Other blocks reading them (a `DataTable`
  filtered by a Range, a `BigNumber` showing an input) may come later.

## Recipe: a pricing what-if

A sticky Bar of four inputs. A sentence and a CSS gauge follow them without a script, and a
script draws the next twelve months of revenue as an SVG chart.

```{briefing-example}
:title: A pricing what-if
:height: 560

import briefing as bf

controls = bf.inputs.Bar(
    bf.inputs.Slider("price", 19, 99, value=49, format="${:,.0f}", label="Price per seat"),
    bf.inputs.Number("seats", value=1200, min=0, step=50, format="{:,.0f}", label="Seats today"),
    bf.inputs.Slider("churn", 0, 10, step=0.5, value=3, format="{:.1f}%", label="Monthly churn"),
    bf.inputs.Switch("annual", label="Annual billing, 15% off"),
    sticky=True,
)

# Where the price sits among competitors' prices: CSS only, on the --price variable.
market = bf.HTML("""
<p>At <b data-bf-value="price"></b> a seat, billed
<b data-bf-value="annual" data-bf-on="yearly" data-bf-off="monthly"></b>,
with <b data-bf-value="churn"></b> of seats leaving each month:</p>
<div style="position: relative; max-width: 32rem; height: 0.75rem; margin: 1.5rem 0 0.5rem;
            border-radius: 0.375rem; background: linear-gradient(90deg, var(--bf-border), var(--bf-accent))">
  <div style="position: absolute; top: -0.5rem; width: 0.25rem; height: 1.75rem; margin-left: -0.125rem;
              border-radius: 0.125rem; background: var(--bf-text); left: calc((var(--price, 49) - 19) / 80 * 100%)"></div>
</div>
<div style="display: flex; justify-content: space-between; max-width: 32rem; color: var(--bf-muted); font-size: 0.85rem">
  <span>$19, the cheapest rival</span><span>$99, the dearest</span>
</div>
""")

# Twelve months of revenue: a script redraws the line and its labels on each change.
chart = bf.HTML("""
<figure style="margin: 1.5rem 0 0; max-width: 32rem">
  <svg viewBox="0 0 320 120" role="img" aria-label="Monthly revenue over the next twelve months"
       style="width: 100%; height: auto; overflow: visible">
    <line x1="0" y1="10" x2="320" y2="10" stroke="var(--bf-border)" stroke-dasharray="3 3"/>
    <text class="top" x="0" y="6" fill="var(--bf-muted)" font-size="8"></text>
    <line x1="0" y1="110" x2="320" y2="110" stroke="var(--bf-border)"/>
    <polyline class="line" fill="none" stroke="var(--bf-accent)" stroke-width="3"
              stroke-linejoin="round" stroke-linecap="round"/>
  </svg>
  <figcaption style="display: flex; justify-content: space-between; color: var(--bf-muted); font-size: 0.85rem">
    <span>Now: <b class="first" style="color: var(--bf-text)"></b> a month</span>
    <span>In a year: <b class="last" style="color: var(--bf-text)"></b> a month</span>
  </figcaption>
</figure>
<script>
(function () {
  var box = document.currentScript.parentNode;
  var line = box.querySelector('.line'), top = box.querySelector('.top');
  var first = box.querySelector('.first'), last = box.querySelector('.last');
  briefing.inputs.watch(document.currentScript, function (v) {
    var seats = v.seats || 0, price = v.price * (v.annual ? 0.85 : 1), most = 99 * seats || 1;
    var points = [], revenue = [];
    for (var month = 0; month <= 12; month += 1) {
      revenue.push(price * seats * Math.pow(1 - v.churn / 100, month));
      points.push((month * 320 / 12) + ',' + (110 - revenue[month] / most * 100).toFixed(1));
    }
    line.setAttribute('points', points.join(' '));
    top.textContent = seats ? briefing.inputs.format('${:,.0f} a month: every seat at $99', most) : '';
    first.textContent = briefing.inputs.format('${:,.0f}', revenue[0]);
    last.textContent = briefing.inputs.format('${:,.0f}', revenue[12]);
  });
})();
</script>
""")

bf.save([bf.Text("## What if we changed the price?"), controls, market, chart], "what-if.html", name="Pricing what-if")
```

The chart's scale is fixed (every seat at the highest price, the dashed line), so the line
rises and falls with the price instead of always filling the box.

## In JSON

Inputs have a JSON form like every block: their `type` is `inputs.Slider`,
`inputs.Range`, and so on, with the same options. `bf.validate` reports two inputs with one
name (`duplicate-name`), a value an input refuses (`invalid-value`), and a binding that names
no input (`unknown-input`). The reference for agents (`python -m briefing reference`)
describes the HTML side too, so an agent writing the HTML knows the attributes, the
variables and `watch`. See {doc}`json`.

```json
{"briefing": 1, "blocks": [
  {"type": "inputs.Slider", "name": "price", "min": 19, "max": 99, "value": 49, "format": "${:,.0f}"},
  {"type": "HTML", "html": "<p>At <b data-bf-value=\"price\"></b> a seat.</p>"}
]}
```

See the {doc}`API reference <../api/inputs>` for every option.
