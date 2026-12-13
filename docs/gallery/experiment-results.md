# Experiment results

An A/B test told as slides: the question and how the test ran, the result as one big number,
conversion day by day, the segments where the change loses, the guardrails, and the decision
as a key message. It runs on the `experiment` sample, a four-week test of a new checkout on
20,000 users. The {doc}`experiment-readout` template is the same analysis as a report.

```{briefing-template} experiment-results
:height: 560
```

Press `O` in the preview to see every slide, and the arrow keys to move between them.

## What to change

- **The data:** `load()` returns one row per user: `variant` (`"control"` or `"treatment"`),
  `assigned_at`, `converted`, the segment columns and the guardrails `latency_ms` and
  `refunded`. Most experiment platforms export it.
- **The arms and segments:** `ARMS` names the two arms; `SEGMENTS` lists the columns to split
  by, and a name for each value.
- **The decision:** written from the numbers in `build()`. Each interval is the normal
  approximation of a 95% confidence interval.
- **The words:** in `deck.md`, or in the `bf.Text` blocks and titles of the Python variant.
- **The look:** `THEME`, a theme from one brand colour ({doc}`../guides/theming`).
