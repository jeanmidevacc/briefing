# KPI review

The latest month against the one before: four numbers with their trends, revenue by month
and by region, and the products that brought in the most. It runs on the `sales` sample, a
shop's order lines over 2025.

```{briefing-template} kpi-review
:height: 1500
```

## What to change

- **The data:** `load()` returns one row per order line, with `ordered_at`, `order_id`,
  `customer_id`, `region`, `category`, `product`, `units` and `revenue`. Read your own (a CSV,
  a Parquet file, a query) and rename its columns to match, or change the names in `build()`.
- **The words:** in `report.md`, or in the `bf.Text` blocks of the Python variant. The numbers
  fill in the headings, so they keep stating what happened: `moved()` writes a change as
  "grew 8%", "fell 11%" or "held steady".
- **The look:** `THEME`, a theme from one brand colour ({doc}`../guides/theming`). The chart
  takes its colours from it, and so do the tables.
- **The title:** `TITLE`, or `--title` when `new` writes the files.

The tables are pandas `Styler`s, which format each column and colour the changes. The JSON
form can't hold a `Styler`, so `--spec` warns and `--diff` can't compare runs of this
report. To compare runs, give the tables as `bf.DataTable(df, formats={...})`, as the
{doc}`pipeline-health` template does.
