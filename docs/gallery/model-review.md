# Model review

A new version of a model against the one in use, as slides: the headline scores, the slices
of the test set to click through, the answers side by side where the two versions differ
most, and the decision. It runs on the `evals` sample, a library assistant's 240 test queries
in English and French. The {doc}`model-evaluation` template is the same review as a report.

```{briefing-template} model-review
:height: 560
```

Press `O` in the preview to see every slide, and the arrow keys to move between them. The
slices and the answers stay live on their slides: click a slice, or an answer in the list.

## What to change

- **The data:** `load()` returns four tables, as {doc}`../guides/datasets` describes for
  `evals`: `cases`, `scores`, `responses` and `sources`.
- **The versions and the metric:** `BASELINE`, `CANDIDATE`, `METRIC` and `PASS_GRADE`.
- **How many answers:** `SIDE_BY_SIDE`, the queries the deck shows side by side. A slide
  holds about eight.
- **The words:** in `deck.md`, or in the `bf.Text` blocks of the Python variant.
- **The look:** `THEME`, a theme from one brand colour ({doc}`../guides/theming`).

It uses two lab blocks, `SliceCompare` and `ResponseCompare` ({doc}`../guides/lab`), and
needs no chart library.
