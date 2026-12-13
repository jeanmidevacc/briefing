# Experiment decision

An A/B test's decision, as an email: what to do, in a coloured box; the lift with its
interval; the guardrails; and a button to the full readout. It runs on the `experiment`
sample, a four-week test of a new checkout. The {doc}`experiment-readout` template is the
readout to link to, and {doc}`experiment-results` the same test as slides.

```{briefing-template} experiment-decision
:height: 620
```

The preview is the email as a mail app shows it. `python build_email.py` writes it as
`reports/index.html`, and the message beside it as `reports/index.eml`, to open in a mail app.

## What to change

- **The data:** `load()` returns one row per user: `variant`, `assigned_at`, `converted`,
  `platform`, `latency_ms` and `refunded`.
- **The decision:** written from the numbers in `build()`: don't ship when a guardrail got
  worse, ship when the whole interval is above 0, and keep testing otherwise.
- **The button:** `LINK`, the full readout's address.
- **The look:** `THEME`, a theme from one brand colour ({doc}`../guides/theming`).

It has no chart, so it needs no chart library.
