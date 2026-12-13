# `RankTracker`: rankings over time

**How did the top of a ranking move?** Search results, top-N lists, leaderboards and a
recommender's top items change position over time, and a line chart of ranks with dozens of
items is unreadable. `RankTracker` draws the top positions as a bump chart, one line per
item, with how much the order changed from one step to the next above it. Here, a search's
top 10 drifts for a month until an update reshuffles it on 18 October:

```{briefing-example}
:title: A search's top 10 over a month
:height: 520

import numpy as np
import pandas as pd
import briefing as bf

rng = np.random.default_rng(3)
sites = [f"site{i}" for i in range(16)]
strength = np.linspace(4, 0, len(sites)) + rng.normal(0, 0.2, len(sites))
rows = []
for day, date in enumerate(pd.date_range("2026-10-01", periods=30)):
    strength = strength + rng.normal(0, 0.07, len(sites))  # each site drifts a little a day
    if day == 17:
        strength = strength + rng.normal(0, 1.2, len(sites))  # an update reshuffles them on Oct 18
    rows += [{"date": date, "item": sites[i], "rank": r + 1, "url": f"https://{sites[i]}.example.org/"}
             for r, i in enumerate(np.argsort(-strength)[:15])]
bf.save(bf.lab.RankTracker(pd.DataFrame(rows), top=10), "ranks.html", name="Search ranks")
```

## The data

One frame, one row per step and item, with fixed column names; other columns are ignored:

| Column | |
| --- | --- |
| `date` (or `run`) | the step: a date, or a run number |
| `item` | what is ranked: a page, a product, a team |
| `rank` | its position, 1 first |
| `url` (optional) | a link, shown on the item's card |

Rows beyond the top drawn are fine: they tell how far an item fell.

## What you see and do

- **The bump chart:** one line per item through the top positions, ○ where it enters the
  top and × where it leaves.
- **Above it, how much the order changed** from one step to the next: `1 − RBO`, rank-biased
  overlap (Webber, Moffat and Zobel, 2010, extrapolated, with `p = 0.9`), so a swap at the
  top weighs more than one at the bottom. The three largest reshuffles are flagged and
  listed under the chart.
- **Hover or focus an item** (Tab moves through them) to follow its line while the others
  fade. Its card gives its best, median and worst rank, how long it stayed in the top, and
  its `url`.

## Options

- `top=10`: the positions drawn, 1 to 20.

## Linked selection

`RankTracker` sends. With `selects=`, clicking an item (or Enter on it) selects its rows in
a `DataDive` or a `DataTable`, by their `item` column ({doc}`linked-selection`).

## Limits

- Up to 400 steps and a top 20.
- Computed in Python: only the items that reach the top are drawn.

## In JSON

```json
{"type": "lab.RankTracker", "ranks": {"ref": "ranks"}, "top": 10}
```

## See also

- {class}`briefing.lab.RankTracker` in the API reference.
- {doc}`linked-selection`, to keep an item's rows in a table.
