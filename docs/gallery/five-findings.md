# Five things we learned

The slides of a short talk on an analysis: five findings, one slide each, every title a
finding and every slide its chart, with the bars that matter in the accent colour. It runs
on the `recsys` sample: what 200 users of a film service watched, rated and were
recommended.

```{briefing-template} five-findings
:height: 560
```

Press `O` in the preview to see every slide, and the arrow keys to move between them.

## What to change

- **The findings:** each is a few lines of `build()`, a chart from `bars()`, and a title and
  a line of words. Replace them with your own; keep to one finding a slide.
- **The data:** `load()` returns the tables `catalog`, `history` and `recs`, as
  {doc}`../guides/datasets` describes for `recsys`.
- **The words:** in `deck.md`, or in the titles and `bf.Text` blocks of the Python variant.
- **The look:** `THEME`, a theme from one brand colour ({doc}`../guides/theming`); `bars()`
  takes its colours from it.
