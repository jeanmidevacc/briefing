# Pipeline health

How a daily data pipeline ran: today's status, rows per day, failures week by week, the
failed runs, and every run to search. It runs on the `collection_log` sample, a pipeline's
runs over 120 days. `python -m briefing new` writes this template when it isn't given one.

```{briefing-template} pipeline-health
:height: 2100
```

## What to change

- **The data:** `load()` returns one row per run, with `run_at` (when it started), `status`
  (`"ok"` or `"failed"`), `rows` and `duration_s`. Read your pipeline's own log and rename
  its columns to match, or change the names in `build()`.
- **The words:** in `report.md`, or in the `bf.Text` blocks of the Python variant. The
  headline is today's status: "The last run failed", "25 days without a failure" or "No
  failure in 120 days".
- **The look:** `THEME`, a theme from one brand colour ({doc}`../guides/theming`), and
  `ROWS`, the calendar's colour scale: the same colour means the same number of rows in
  every report that uses it ({doc}`../guides/colours`).
- **The title:** `TITLE`, or `--title` when `new` writes the files.

Clicking a day in the calendar picks out its runs in the table at the end
({doc}`../guides/lab`). Every block fits in the JSON form, so a daily job can keep each run's
JSON and compare: `python build_report.py --spec --diff reports/yesterday.json`
({doc}`../guides/diff`).
