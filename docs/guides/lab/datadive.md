# `DataDive`: every row a dot

**What's in these rows, and where do they cluster?** `DataDive` draws each row as a dot. The
reader picks which columns drive the X axis, the Y axis, the colour and the facets, filters,
searches and opens any row, like Facets Dive. It suits a few hundred to a hundred thousand
rows: customers, products, an embedding map.

```{briefing-example}
:title: A DataDive
:height: 620

import numpy as np
import pandas as pd
import briefing as bf

rng = np.random.default_rng(2)
n = 300
stores = pd.DataFrame({
    "revenue": rng.gamma(5, 40_000, n).round(),
    "margin_pct": rng.normal(30, 5, n).round(1),
    "region": rng.choice(["North", "South", "East", "West"], n),
    "format": rng.choice(["mall", "street", "outlet"], n),
})
bf.save(bf.lab.DataDive(stores, x="revenue", y="margin_pct", color="region"), "dive.html", name="Stores")
```

## The data

One dataframe, in any form briefing accepts. Every column can drive an axis, the colour or a
facet: numbers and dates as they are, categories as groups. The `train_test`, `sales`,
`recsys` (films with pictures) and `embeddings` samples ({doc}`../datasets`) all suit it.

## What you see and do

- **The controls** pick the columns for X, Y, the colour, the facet rows and the facet
  columns. Changing one moves the dots to their new places (up to 30,000 dots, and not when
  the reader's system asks for less motion).
- **The legend** under the controls filters: a click hides or shows a category's dots, and
  Alt+click shows that category alone. A number or a date column colours along a ramp.
- **Clicking a dot** opens a card with its whole row, under the chart; web addresses in it
  are links. **Pin** keeps a card, so the next click opens another beside it: two pinned
  rows compare side by side. × or Esc closes them.
- **The search box** finds rows by any text in them: the first matches are listed under it,
  and Enter or a click opens a match's card. **+ Filter** adds a filter on a column: tick a
  category's values, or give a number or a date a range. **Highlight** dims the rows that
  don't match; **Filter** hides them.
- **Zoom:** Ctrl or ⌘ + scroll (a trackpad's pinch) zooms in around the pointer, dragging
  pans, and a double-click or **Reset** shows everything again; a plain scroll still
  scrolls the page. Zoom is shared by every panel, and close up the dots carry their
  `title=`.

All of it happens in the page, with no server.

## Options

- `x=`, `y=`, `color=`: the columns the reader sees first; they can change them.
- `title=`: the column that heads each card and tooltip, such as a product's or an
  article's name; without it, a card is headed by its row number.
- `max_rows=100_000`: a larger frame is sampled down to this many rows, with a warning.

### Facets

`facet_row=` and `facet_col=` split the dots into small multiples, one panel per value, on
scales shared by every panel; the reader can change or remove them in the controls. A
number splits into `buckets=` bins with round edges (5 by default), and a category keeps
its most frequent values plus an "other"; `buckets={"age": 4}` sets it per column. Here,
customers by plan and region:

```{briefing-example}
:title: A DataDive in facets
:height: 760

import briefing as bf

customers = bf.datasets.load("train_test").train
bf.save(
    bf.lab.DataDive(customers, x="age", y="income_k", color="churned", facet_row="plan", facet_col="region"),
    "facets.html",
    name="Customers",
)
```

### Tiles and pictures

`layout="tile"` packs the dots into a grid of cells instead of plotting them on axes;
`buckets=` also sets the cells. `thumbnails=` names a column of pictures (data URIs, file
paths or bytes): in the tile layout, dots become their pictures when the cells have room,
framed in their colour, and the tooltip and the card show them too. Each distinct picture
is embedded once.

```{briefing-example}
:title: Films as thumbnails
:height: 720

import briefing as bf

films = bf.datasets.load("recsys").catalog
bf.save(
    bf.lab.DataDive(films, x="genre", y="year", color="genre", layout="tile", title="title",
                    thumbnails="thumbnail", buckets={"genre": 6, "year": 3}),
    "films.html",
    name="Films",
)
```

### Colours

`colors=` takes a {class}`~briefing.Scale`, so the dots match the report's other charts. A
categorical scale colours the categories it names; a numeric one colours numbers and dates.
Without it, categories take the theme's palette and numbers a ramp to its accent. An
embedding map is a DataDive of precomputed coordinates, coloured by cluster:

```{briefing-example}
:title: An embedding map, coloured with a bf.Scale
:height: 620

import briefing as bf

points = bf.datasets.load("embeddings")
topics = bf.Scale(["#2563eb", "#16a34a", "#9333ea", "#ea580c", "#dc2626", "#0891b2"],
                  domain=["sports", "finance", "science", "travel", "food", "music"])
bf.save(bf.lab.DataDive(points, x="x", y="y", color="cluster", colors=topics, title="title"), "map.html",
        name="Articles")
```

## Linked selection

`DataDive` receives. Name it (`name="orders"`) and give that name to a sender's `selects=`:
a bar of a `DataProfile` or a `DataCompare`, a day of a `CalendarHeatmap`, a slice of a
`SliceCompare`, a cell of a `Threshold`'s matrix or an item of a `RankTracker` then
highlights its rows. The Highlight and Filter buttons apply to the selection as to the
DataDive's own filters ({doc}`linked-selection`).

## Limits

- The dots are drawn on a canvas, so a DataDive stays quick up to `DataDive.MAX_ROWS`
  (100,000) rows; a larger frame is sampled down to `max_rows=`, with a warning.
- The rows travel in the report, packed by column, so the file grows with the rows and
  the columns: pass only the columns the reader needs.
- Printed or saved with `save_pdf`, up to 5,000 dots stay vector; more print as a picture,
  with their axes and labels still text.
- Pictures must be in the report: web addresses in `thumbnails=` are refused, so the report
  works offline.

## In JSON

```json
{"type": "lab.DataDive", "df": {"ref": "stores"}, "x": "revenue", "y": "margin_pct", "color": "region"}
```

## See also

- {class}`briefing.lab.DataDive` in the API reference.
- {doc}`linked-selection`, for the blocks that select its rows.
- The {doc}`../../gallery/dataset-card` template, which ends with a DataDive.
