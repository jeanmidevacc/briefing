# `DataProfile`: a card per column

**What does each column of my data hold?** `DataProfile` gives every column a card: its
type, how many values are missing, a few statistics and a small chart. It's the first look
at a dataset you didn't make, and the page to send with one.

```{briefing-example}
:title: A DataProfile
:height: 640

import numpy as np
import pandas as pd
import briefing as bf

rng = np.random.default_rng(1)
n = 400
customers = pd.DataFrame({
    "signup": pd.Timestamp("2023-01-01") + pd.to_timedelta(rng.integers(0, 365, n), unit="D"),
    "plan": rng.choice(["free", "pro", "team"], n, p=[0.6, 0.3, 0.1]),
    "seats": rng.integers(1, 50, n),
    "monthly_spend": np.where(rng.random(n) < 0.25, np.nan, rng.gamma(2, 30, n).round(2)),
})
bf.save(bf.lab.DataProfile(customers, missing_threshold=0.2), "profile.html", name="Customers")
```

## The data

One dataframe, in any form briefing accepts: pandas, polars or pyarrow. Every column gets a
card, in the frame's order; pass `df[[...]]` to profile only some. The card depends on the
column's type:

| Type | Statistics | Chart |
| --- | --- | --- |
| Numbers | count, missing, unique, mean, std, min, median, max | a histogram |
| Categories (text, true or false) | count, missing, distinct values, the most frequent | bars of the most frequent values |
| Dates and times | count, missing, the first and last, gaps | the range |

The `train_test` sample ({doc}`../datasets`) has a column of each kind but dates; `sales`
has dates too.

## What you see and do

- **Each card** names its column and its type, then its statistics. A missing share above
  `missing_threshold` shows in red, so incomplete columns stand out in a long profile.
- **Hover a bar** to see its count and its share of the column.
- **With `selects=`**, a click on a bar selects its rows in a `DataDive` or a `DataTable`
  ([below](#linked-selection)).

The cards are drawn in Python as SVG: they need no script and print as they look.

## Options

- `missing_threshold=0.2`: the share of missing values (0 to 1) above which a column's
  missing count is red. `DataProfile(df, missing_threshold=0.05)` flags anything above 5%.
- `max_categories=20`: how many of a category's most frequent values its card lists.
- `selects=`: the name of a `DataDive` or a `DataTable` in the same page, or a list of
  names, whose rows the bars select.

## Linked selection

`DataProfile` sends. A click on a number's or a date's bar selects the rows in it, exactly
as the histogram counted them; a click on a category's bar selects its value. Shift+click
adds another bar of the same column, and Esc clears. The receiver matches on the column of
the same name ({doc}`linked-selection`).

```{briefing-example}
:title: A profile that selects rows in a DataDive and a table
:height: 1100

import briefing as bf

sales = bf.datasets.load("sales")
bf.save(
    bf.Briefing(
        "Click a bar in the profile: its orders light up in the DataDive, and the table keeps them.",
        bf.lab.DataProfile(sales[["region", "channel", "units", "revenue"]], selects=["orders", "rows"]),
        bf.lab.DataDive(sales, x="units", y="revenue", color="region", name="orders"),
        bf.DataTable(sales[["ordered_at", "region", "channel", "product", "units", "revenue"]],
                     name="rows", download=True),
    ),
    "linked.html",
    name="Sales",
)
```

## Limits

- Every statistic and chart is computed in Python. The report carries them, not the rows,
  so a profile of ten million rows is as small as one of a thousand; it grows with the
  number of columns.
- A wide frame makes a long page: profile the columns that matter, or put the profile in a
  `Toggle`.

## In JSON

```json
{"type": "lab.DataProfile", "df": {"ref": "customers"}, "missing_threshold": 0.1}
```

The frame travels by reference, as every frame does in the JSON form ({doc}`../json`).

## See also

- {class}`briefing.lab.DataProfile` in the API reference.
- {doc}`datacompare`, to profile two datasets side by side.
- The {doc}`../../gallery/dataset-card` template, which profiles a training set.
