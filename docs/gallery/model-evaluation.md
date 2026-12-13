# Model evaluation

A new version of a model against the one in use, query by query. It shows the scores, the
slices where the new version does worse, the answers side by side, and a pass mark for the
model's own score. It runs on the `evals` sample: a library assistant's 240 test queries in
English and French, where `v2` beats `v1` overall but does worse on children's books.

```{briefing-template} model-evaluation
:height: 2600
```

## What to change

- **The data:** `load()` returns five tables, as {doc}`../guides/datasets` describes for
  `evals`. They are `cases`, `scores`, `predictions`, `responses` and `sources`; any column
  of `cases` other than `case` and `prompt` becomes a slice. Most evaluation harnesses can
  write them, one row per case, per score and per answer.
- **The versions:** `BASELINE` and `CANDIDATE` name the version in use and the one that may
  replace it.
- **The metric:** `METRIC` ranks the versions; `PASS_GRADE` is the judge's grade that passes
  an answer.
- **The words:** in `report.md`, or in the `bf.Text` blocks of the Python variant.
- **The look:** `THEME`, a theme from one brand colour ({doc}`../guides/theming`).

It uses four lab blocks: `SliceCompare`, `ResponseCompare`, `Threshold` and a `DataTable` that
a slice selects ({doc}`../guides/lab`). It needs no chart library.
