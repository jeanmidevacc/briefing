# `TimeHeatmap`: when does it usually happen?

**When do runs, orders or visits usually happen?** Where the calendar shows what happened on
which date, `TimeHeatmap` shows a time pattern: it crosses two units of one date column,
`rows` down the side and `columns` across. Weekday by hour shows when runs happen; weekday
by month, seasonality; day of the month by month, month-end effects; month by year, year
over year.

```{briefing-example}
:title: A TimeHeatmap
:height: 300

import numpy as np
import pandas as pd
import briefing as bf

rng = np.random.default_rng(111)
# Four weeks of pipeline runs, busier on weekday mornings.
starts = pd.date_range("2026-01-05", periods=28 * 24, freq="h")
weight = np.where((starts.day_of_week < 5) & (starts.hour >= 7) & (starts.hour < 12), 6, 1)
runs = pd.DataFrame({"run_at": starts.repeat(rng.poisson(weight))})

bf.save(bf.lab.TimeHeatmap(runs, date="run_at", rows="weekday", columns="hour"), "time-heatmap.html",
        name="When do runs happen?")
```

## The data

One dataframe, one row per event, with a `date` column of timestamps (or dates, for units
of a day or more). `value=` names a column to aggregate; without it, the grid counts rows.
The units are `hour`, `weekday`, `day` (of the month), `week` (ISO), `month`, `quarter` and
`year`; `rows` and `columns` are two different ones. The `collection_log` and `sales`
samples ({doc}`../datasets`) both fit it.

## What you see and do

- **Counts and sums are averaged per occurrence** of their cell in the data's date range:
  "Monday 09:00" occurs once per Monday, so a weekday that appears five times in a month
  doesn't outweigh one that appears four times. Means, medians, minimums and maximums
  aggregate the cell's rows directly.
- **Hover a cell** to see its average, its total and how many times it occurs.
- Cells that can't exist, such as 31 February, are left blank; cells with no data have a
  dashed outline; zeros are grey.
- **With `on_click="rows"`**, a click lists the rows behind a cell.

## Options

It takes the calendar's options ({doc}`calendarheatmap`):

- `value=` and `agg=`: what each cell shows, `"sum"` by default (averaged per occurrence).
- `colors=`: `"github"`, a list of colours, or a `bf.Scale`; `legend=False` hides the legend.
- `tz=` converts timezone-aware timestamps first.
- `week_start=`: the first weekday of a `weekday` axis.
- `group=` draws one grid per group, on one colour scale, with `group_order=`.
- `on_click="rows"`.

```python
bf.lab.TimeHeatmap(sales, date="ordered_at", rows="weekday", columns="month", value="revenue")
```

## Linked selection

`TimeHeatmap` sends. With `selects=`, a cell selects the rows that share its parts, every
Monday at 09:00 for instance, in a `DataDive` or a `DataTable`, by the `date` column of the
same name; with `group=`, by its group's column too ({doc}`linked-selection`).

## Limits

- The cells are aggregated in Python: the report carries one value per cell, plus the rows
  of each cell for `on_click="rows"`, up to `TimeHeatmap.ROWS_PER_CELL` (50) per cell.

## In JSON

```json
{"type": "lab.TimeHeatmap", "df": {"ref": "runs"}, "date": "run_at", "rows": "weekday", "columns": "hour"}
```

## See also

- {class}`briefing.lab.TimeHeatmap` in the API reference.
- {doc}`calendarheatmap`, for what happened on which day.
