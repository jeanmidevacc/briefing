# `CalendarHeatmap`: one cell per day

**What happened on which day?** A GitHub-style calendar: weeks as columns, one cell per day,
coloured by the rows counted that day or a value aggregated. Days without data look
different from days with a zero, so a pipeline that didn't run shows at a glance. Click a
day in the example to see its runs:

```{briefing-example}
:title: A CalendarHeatmap
:height: 520

import numpy as np
import pandas as pd
import briefing as bf

rng = np.random.default_rng(4)
days = pd.date_range("2023-10-01", "2024-03-31", freq="D")
days = days[rng.random(len(days)) > 0.06]           # a few days with no run at all
runs = pd.DataFrame({
    "run_at": days + pd.to_timedelta(rng.integers(0, 24 * 60, len(days)), unit="min"),
    "rows": rng.normal(1_200, 250, len(days)).round().clip(0),
    "status": rng.choice(["ok", "ok", "ok", "slow"], len(days)),
})

report = bf.lab.CalendarHeatmap(
    runs,
    date="run_at",
    value="rows",
    expected=900,
    events=pd.DataFrame({
        "start": ["2023-12-22", "2024-02-14"],
        "end": ["2024-01-02", None],
        "label": ["Freeze", "Schema change"],
        "color": ["#0891b2", "#9333ea"],
    }),
    on_click="rows",
)
bf.save(report, "calendar.html", name="Pipeline runs")
```

## The data

One dataframe, one row per event (a run, an order, a visit), with a `date` column of dates
or timestamps. `value=` names a column to aggregate per day; without it, the calendar counts
rows. The `collection_log` sample ({doc}`../datasets`), a daily pipeline's runs, fits it.

## What you see and do

- **One cell per day**, weeks as columns, coloured on the legend's scale. The grid runs on
  across a year boundary, with month labels and a year marker.
- **Hover a day** to see its date and exact value.
- **Days below `expected=`** are flagged, and days with no data count as below.
- **Events** mark dates: a single day is outlined and dotted, a span draws as a band and
  leaves its days' colours in view.
- **With `on_click="rows"`**, a click lists the rows behind a day in a panel.
- The calendar fits the width available (the report or a `Group` column), between 0.6x and
  2x its natural size; below that it scrolls sideways.

## Options

- `value=` and `agg=`: what each day shows, `"sum"` by default; also `"mean"`, `"median"`,
  `"min"`, `"max"` or `"count"`.
- `expected=` flags days below a target: a number, a Series indexed by date, or a DataFrame
  with `date` and `expected` columns.
- `events=` marks dates, or spans with a `start`, `end` and `label`. An optional `color`
  column (any CSS colour) colours an event's marks and legend entry; without it they take
  the theme's accent.
- `tz=` converts timezone-aware timestamps before they are placed on a day.
- `start=` and `end=` fix the first and last day shown, whatever the data covers, so
  calendars side by side line up week for week. Rows outside the span are left out, with a
  warning.
- `group=` draws one calendar per group, stacked on one colour scale, sorted by name;
  `group_order=["Worldwide", "United States"]` puts those first, in that order.
- `week_start=`: `"monday"` (the default) or `"sunday"`, the grid's first row.
- `on_click="rows"` lists the rows behind a day when it is clicked.
- `colors=` takes `"github"`, a list of colours, or a `bf.Scale` (below); `legend=False`
  hides the block's legend.

:::{note}
The weekday-by-hour grid, `views=("days", "hours")`, was **removed in 0.5.0** (deprecated
since 0.2.2). Use {doc}`timeheatmap` with `rows="weekday"` and `columns="hour"`, which draws
other time patterns too; put it next to the calendar in a `Select` or `Group` to show both.
:::

(lab-colour-scales)=

### Colour scales

A list of colours is spread over each block's own data, so the same colour can mean
different values in two calendars side by side. A {class}`~briefing.Scale` fixes that: its
`domain` says which values its colours stand for, in every block that uses it, and its
colours are mixed in OKLab, so equal steps in value look like equal steps in colour.
`steps=5` turns it into five classes, and calling a scale with a value gives its colour, for
chips or anything else. {mod}`briefing.color` has the OKLab helpers (`ramp`, `mix`).

When several calendars share a scale, show its legend once with {class}`~briefing.Legend`
and give the calendars `legend=False`:

```{briefing-example}
:title: Calendars on one scale, with one legend
:height: 480

import numpy as np
import pandas as pd
import briefing as bf

rng = np.random.default_rng(2)
days = pd.date_range("2026-05-19", "2026-08-31", freq="D")
interest = bf.Scale(["#1b2c80", "#9a3fc4", "#f5479a", "#ffc46b"], domain=(0, 100))
events = pd.DataFrame({"start": ["2026-06-05"], "label": ["Trailer"], "color": ["#2dd4bf"]})

report = [bf.Legend(interest, title="Search interest, 0 to 100", events=events)]
for place, level in [("Worldwide", 55), ("United States", 35)]:
    df = pd.DataFrame({"day": days, "interest": rng.normal(level, 15, len(days)).clip(0, 100).round()})
    report.append(bf.Text(f"#### {place}"))
    report.append(bf.lab.CalendarHeatmap(df, date="day", value="interest", colors=interest,
                                         events=events, legend=False))
bf.save(report, "one-legend.html", name="One legend")
```

For values that go negative, such as a daily balance, `bf.Scale(..., center=0)` makes the
scale diverging, with an odd number of colours: the middle one sits at the centre.

```{briefing-example}
:title: A diverging CalendarHeatmap

import numpy as np
import pandas as pd
import briefing as bf

rng = np.random.default_rng(9)
ledger = pd.DataFrame({"day": pd.date_range("2024-01-01", "2024-06-30", freq="D")})
ledger["balance"] = rng.normal(0, 400, len(ledger)).cumsum().round()

bf.save(
    bf.lab.CalendarHeatmap(
        ledger, date="day", value="balance",
        colors=bf.Scale(["#dc2626", "#f3f4f6", "#16a34a"], center=0),
    ),
    "balance.html",
    name="Daily balance",
)
```

## Linked selection

`CalendarHeatmap` sends. With `selects=`, each day with data selects its rows in a
`DataDive` or a `DataTable`, midnight to midnight in the calendar's time zone, by the
`date` column of the same name; with `group=`, by its group's column too. Shift+click adds
a day. `on_click="rows"` still opens the day's rows as well ({doc}`linked-selection`).

```{briefing-example}
:title: A calendar day keeps its runs in a table
:height: 760

import briefing as bf

runs = bf.datasets.load("collection_log")
bf.save(
    bf.Briefing(
        "Click a day: the table keeps that day's runs. Shift+click adds days.",
        bf.lab.CalendarHeatmap(runs, date="run_at", value="rows", selects="runs"),
        bf.DataTable(runs, name="runs"),
    ),
    "calendar-select.html",
    name="Runs",
)
```

## Limits

- The days are aggregated in Python: the report carries one value per day, plus the rows
  of each day for `on_click="rows"`, up to `CalendarHeatmap.ROWS_PER_CELL` (50) per day.
- A long span makes a wide calendar: past what the page can fit, it scrolls sideways.

## In JSON

```json
{"type": "lab.CalendarHeatmap", "df": {"ref": "runs"}, "date": "run_at", "value": "rows", "expected": 900}
```

A `bf.Scale` in `colors` is written as JSON too ({doc}`../json`).

## See also

- {class}`briefing.lab.CalendarHeatmap` in the API reference.
- {doc}`timeheatmap`, for patterns by weekday, hour or month.
- {doc}`../colours`, for scales and legends.
- The {doc}`../../gallery/pipeline-health` template, whose calendar selects runs.
