# `DataCompare`: datasets column by column

**How do two datasets differ?** `DataCompare` puts two or more datasets side by side, such
as train and test, or this week's run and last week's. Each column gets a row: a line of
statistics per dataset, in that dataset's colour, and their distributions overlaid on one
chart. A badge marks the columns that have drifted.

```{briefing-example}
:title: Train and test compared
:height: 720

import briefing as bf

split = bf.datasets.load("train_test")
bf.save(
    bf.lab.DataCompare({"train": split.train, "test": split.test}, sort="distance"),
    "compare.html",
    name="Train and test",
)
```

## The data

Two or more dataframes, as a dict: its keys name them, and the first is the reference the
others are measured against. A list works too; its datasets are named `"1"`, `"2"`….
They needn't have the same columns or the same size. The `train_test` sample
({doc}`../datasets`) is a train and a test set where the test customers have drifted.

## What you see and do

- **Numbers and dates** are histograms on bins every dataset shares, so the bars line up.
- **Categories** are bars of their most frequent values. Above 20 distinct values, they're
  cumulative curves instead: how much of the data the top 1, 2, … values cover.
- **Badges** flag a column only some datasets have, one whose type differs, and one that
  has *drifted*: its distance from the reference is above `distance_threshold`.
- **Missing values and zeros** above `missing_threshold` and `zero_threshold` are
  highlighted.

Above the rows, the reader can:

- **sort** them again, **search** column names and show only numbers, categories or dates;
- switch the charts between **percentages** of each dataset (the default, so datasets of
  different sizes compare) and **counts**;
- put them on a **log scale**: the bars' heights for numbers, dates and categories; the
  ranks for a cumulative curve, so a long tail spreads out;
- show each dataset's **deciles** as ticks above a number's chart, its median taller.

The controls need the page's script. Printed, the rows keep their order and filters, and
the controls are left out.

## Options

- `columns=[...]`: the columns to compare, in this order. By default every column, in the
  order the datasets first have them; leave out ids, which always drift.
- `sort=`: the rows' order, `"name"` by default. `"distance"`, `"missing"`, `"zeros"` or
  `"non_uniformity"` (how far a column is from spreading its values evenly) put the columns
  that need a look first.
- `missing_threshold=0.05` and `zero_threshold=0.2`: the shares above which missing values
  and zeros are highlighted.
- `bins=20`: the histograms' bins, shared by every dataset.
- `distance=`, `distance_threshold=` and `distance_name=`: how drift is measured, below.

(lab-distance)=

### The distance

By default, the distance between a dataset and the reference is the **Jensen–Shannon
distance**. It compares the two distributions on the same bins (the shared histogram bins
for numbers and dates, the most frequent values for categories) as proportions, so
datasets of different sizes compare fairly. It's symmetric, it runs from 0 (the same
distribution) to 1 (nothing in common), and it means the same for every type of column,
so one threshold works for all of them.

`distance=` picks another measure:

| `distance=` | Range | Drifted above (default) |
|---|---|---|
| `"jensen_shannon"` (default) | 0 to 1 | 0.10 |
| `"hellinger"` | 0 to 1 | 0.10 |
| `"total_variation"` | 0 to 1 | 0.10 |
| `"psi"`, the population stability index | 0 and up | 0.20 |

Or pass a function of your own. It gets two NumPy arrays of proportions over the same
bins, the reference's first, with missing values left out, and returns a number. Without
`distance_threshold=`, no column is marked as drifted, but the distance is still shown and
sortable.

```python
import numpy as np

def largest_gap(p, q):
    """The largest difference in share in any one bin."""
    return float(np.max(np.abs(p - q)))

bf.lab.DataCompare({"train": train, "test": test}, distance=largest_gap, distance_threshold=0.05)
```

## Linked selection

`DataCompare` sends, as `DataProfile` does: with `selects=`, a click on a bar selects its
rows in a `DataDive` or a `DataTable`. The receiver holds one frame, so a bar selects its
range or its value there, whichever dataset the bar came from ({doc}`linked-selection`).

## Limits

- Every statistic is computed in Python. The report carries them, not the rows, so
  comparing ten million rows makes as small a file as comparing a thousand.
- Histograms have at most `DataCompare.MAX_BINS` (200) bins.

## In JSON

```json
{"type": "lab.DataCompare", "datasets": {"train": {"ref": "train"}, "test": {"ref": "test"}},
 "sort": "distance", "distance": "psi"}
```

`distance` is one of the names; a function travels by reference (`{"ref": "..."}`), like
any other Python object ({doc}`../json`).

## See also

- {class}`briefing.lab.DataCompare` in the API reference.
- {doc}`dataprofile`, for one dataset.
- The {doc}`../../gallery/dataset-card` template, which compares train and test.
