# Experiment readout

An A/B test's result, with the decision first. Then the lift with its interval, conversion
day by day, the segments where the change loses, and the guardrails. It runs on the
`experiment` sample: a four-week test of a new checkout on 20,000 users, where the new
checkout wins overall but loses on Android.

```{briefing-template} experiment-readout
:height: 2300
```

## What to change

- **The data:** `load()` returns one row per user, with `variant` (`"control"` or
  `"treatment"`), `assigned_at`, `converted`, `revenue`, the segment columns and the
  guardrails. Most experiment platforms can export this table; rename its columns to match,
  or change the names in `build()`.
- **The segments:** `SEGMENTS` names each column to split by and what to call its values.
  Each segment gets its own lift and interval, so add the ones your team asks about.
- **The guardrails:** `guards` in `build()` holds what the change must not make worse, each
  with how to show it. A guardrail is worse when its whole interval is above 0.
- **The decision:** the first heading is worked out from the intervals: "Ship the new
  checkout", "…except on Android", "Keep the old checkout", or "No clear winner yet". Change
  the words in `build()`; the rule stays the same.
- **The words:** in `report.md`, or in the `bf.Text` blocks of the Python variant. The
  arms' names are in `ARMS`.
- **The look:** `THEME`, a theme from one brand colour ({doc}`../guides/theming`).

The intervals use the normal approximation, which suits rates and means on thousands of
users. With a few hundred users, or a metric with a long tail such as revenue, use a
bootstrap instead. `lift()` is the only function to change.
