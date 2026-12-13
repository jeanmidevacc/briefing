# Text, numbers and callouts

## Markdown with `Text`

`bf.Text` takes CommonMark plus pipe tables. Leading indentation is removed, so a
triple-quoted string can follow your code's indentation. `bf.Text(file="notes.md")`
reads a Markdown file instead.

```{briefing-example}
:title: Text blocks

import briefing as bf

report = [
    bf.Text("""
        # Weekly pipeline review

        Ingestion ran **6 of 7 days**. The Sunday run failed on a schema change;
        see the [runbook](https://example.com/runbook) for the fix.

        | Stage | Median time |
        | --- | ---: |
        | Extract | 4 min |
        | Load | 11 min |

        > Next review: Monday.
    """),
]
bf.save(report, "text.html", name="Text")
```

Raw HTML inside the Markdown is passed through, as with `bf.HTML`.

## Prose with values

`values=` fills `{name}` fields in a `Text`, and `{name:spec}` formats them as Python's
`format` does (`{share:.1%}`, `{total:,}`). A value is shown exactly as written: Markdown
and HTML in it are escaped. Other braces, and anything inside code, stay as they are, so
`{#name}` headings and JSON need no escaping; `{{` and `}}` are literal braces.
`bf.fmt` formats values the way prose wants them: `bf.fmt.date`, `bf.fmt.span`,
`bf.fmt.percent` and `bf.fmt.number`.

A heading ending in `{#auto}` takes a link name made from its text, as `bf.slug` makes it:
`## 🍕 Food and delivery {#auto}` links as `#food-and-delivery`.

```{briefing-example}
:title: Prose with values

import briefing as bf

facts = {
    "change": bf.fmt.percent(0.253, sign=True),
    "span": bf.fmt.span("2026-11-19", "2026-11-20"),
    "searches": bf.fmt.number(12345),
    "top": "Uber *Eats*",
}
report = bf.Text("""
    ## Food and delivery {#auto}

    Searches rose **{change}** from {span}, across {searches} queries.
    The biggest mover was {top}.
""", values=facts)
bf.save(report, "prose.html", name="Prose with values")
```

## Code and formulas

`bf.Code` highlights any language Pygments knows. `bf.Formula` turns LaTeX into
MathML when the report is rendered, so the browser typesets it with no script and
no network. A formula that can't be converted shows its LaTeX source with a note,
and Python warns.

```{briefing-example}
:title: Code and formula blocks

import briefing as bf

report = [
    bf.Code(
        "SELECT region, SUM(revenue)\nFROM sales\nGROUP BY region",
        language="sql",
        caption="The query behind the table",
    ),
    bf.Formula(r"\bar{x} = \frac{1}{n}\sum_{i=1}^{n} x_i", caption="Sample mean"),
    bf.HTML("<p>Raw <abbr title='HyperText Markup Language'>HTML</abbr>, inserted as-is.</p>"),
]
bf.save(report, "code.html", name="Code and formulas")
```

`bf.HTML` is inserted as-is and is not sanitised: any `<script>` in it runs. Only
pass HTML you trust.

To make your HTML follow a slider, a number or a switch the reader sets, see
{doc}`inputs`.

## KPIs with `BigNumber`

`is_upward_change` sets the arrow and `is_positive_intent` sets the colour, so
"returns went up" can show an up arrow in red. A `change` with neither flag is
shown neutral, without an arrow.

```{briefing-example}
:title: BigNumber blocks

import briefing as bf

report = bf.Group(
    bf.BigNumber("Revenue", "$4.2M", change="+12%", is_upward_change=True),
    bf.BigNumber("Margin", "31.2 %", change="-0.8 pt", is_upward_change=False),
    bf.BigNumber("Return rate", "8.0 %", change="+0.2 pt", is_upward_change=True,
                 is_positive_intent=False),
    bf.BigNumber("Stores", 112, change="+3"),
    columns=4,
)
bf.save(report, "kpis.html", name="KPIs")
```

Give the previous value instead, and briefing works out the change, its arrow and its
colour. `format=` shows the numbers (a format string as in `DataTable(formats=)`, or a
function), `change_as=` picks `"percent"` (default), `"absolute"` or `"points"` (for
rates), `higher_is_better=False` turns a fall green, and `sparkline=` draws a small trend
from a list, Series or array of numbers:

```{briefing-example}
:title: BigNumbers with a computed change and a trend

import briefing as bf

report = bf.Group(
    bf.BigNumber("Revenue", 4_210_000, prev_value=3_810_000, format="${:,.0f}",
                 sparkline=[3.2, 3.5, 3.3, 3.6, 3.9, 4.0, 4.21]),
    bf.BigNumber("Churn", 0.031, prev_value=0.034, format="{:.1%}", change_as="points",
                 higher_is_better=False, sparkline=[0.040, 0.038, 0.036, 0.034, 0.031]),
    bf.BigNumber("Latency", 182, prev_value=150, format="{} ms", change_as="absolute",
                 higher_is_better=False),
    columns=3,
)
bf.save(report, "kpi-trends.html", name="KPI trends")
```

## Callouts with `Alert`

```{briefing-example}
:title: Alert blocks

import briefing as bf

report = [
    bf.Alert("The nightly load finished at 02:14.", level="success"),
    bf.Alert("South region margin dropped below 25 %.", level="warning", title="Watch"),
    bf.Alert("The legacy source is **gone from 1 March**: read `orders_v2`.", level="error",
             title="Breaking change"),
    bf.Alert("Figures are provisional until the month closes."),
]
bf.save(report, "alerts.html", name="Alerts")
```

## Labels with `Chips`

`Chips` shows a wrapping row of pills: tags, categories, or values that rose or fell.
Each item is text, or a {class}`~briefing.Chip` with a `tooltip` and a `color`:
`"up"`, `"down"` or `"accent"` (the theme's colours, which a dark theme sets once with
`Formatting(up_color=, down_color=)`), or any CSS colour. `BigNumber(accent=...)` takes
the same colours for a stripe on the card's edge.

```{briefing-example}
:title: Chips and an accented BigNumber
:height: 240

import briefing as bf

report = [
    bf.BigNumber("Up more than 25 %", "14 searches", accent="up"),
    bf.Chips([
        bf.Chip("Steam +41%", tooltip="Usual level 31, since the release 44", color="up"),
        bf.Chip("Twitch +28%", color="up"),
        bf.Chip("Netflix -12%", color="down"),
        "Spotify",
    ]),
]
bf.save(report, "chips.html", name="Chips")
```

## Processes and timelines with `Steps` and `Timeline`

Two drawings no chart makes well, drawn in HTML and CSS by Python, so they need no script and
work in reports, fragments and slides alike:

- {class}`~briefing.Steps` lays out a process from left to right: equal boxes joined by
  arrows, such as data → features → model → output. `current=` highlights one, the step
  you're discussing or the output. On a narrow screen, the boxes stack.
- {class}`~briefing.Timeline` spaces milestones evenly on a line, each a `(when, what)` pair.
  `now=` says where things stand on the milestones' scale: `2` marks the second milestone
  current, and `2.5` puts a "Today" marker halfway between the second and the third. What
  comes before is marked done.

Labels take inline Markdown. Emails leave both out: mail apps can't lay them out reliably.

```{briefing-example}
:title: A process and a roadmap
:height: 380

import briefing as bf

report = [
    bf.Steps(["Raw events", "Features", "Model", ("Score", "one per user, daily")], current=4),
    bf.Timeline([("Jan", "Discovery"), ("Mar", "Pilot"), ("Jun", "Rollout"), ("Sep", "Review")], now=2.5),
]
bf.save(report, "process.html", name="Process and roadmap")
```

## Inline Markdown in short fields

Captions (of charts, tables, images, code and formulas), `Alert` titles and messages,
and `BigNumber` headings take inline Markdown: `**bold**`, `*italics*`, `` `code` ``
and `[links](https://example.org)`. Block syntax such as headings and lists stays as
written, and raw HTML is shown as text rather than run, since these fields often hold
values from data; use `Text` or `HTML` for richer content. Write `\*` to keep a
character that Markdown would read.
