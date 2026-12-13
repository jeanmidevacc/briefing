# Weekly KPI summary

The last full week, Monday to Sunday, against the week before, as an email: its numbers,
revenue day by day beside the week before, and each region. It runs on the `sales` sample.

```{briefing-template} weekly-summary
:height: 820
```

The preview is the email as a mail app shows it. `python build_email.py` writes it as
`reports/index.html`, and the message beside it as `reports/index.eml`, to open in a mail app.

## What to change

- **The data:** `load()` returns one row per order line, with `ordered_at`, `order_id`,
  `customer_id`, `region` and `revenue`.
- **The week:** weeks end on Sundays; change `end` in `build()` for another week.
- **The words:** in `email.md`, or in the `bf.Text` blocks of the Python variant.
- **The button:** `LINK`, the full report's address.
- **The look:** `THEME`, a theme from one brand colour ({doc}`../guides/theming`).
