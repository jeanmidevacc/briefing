# Daily metrics digest

Yesterday against the day before, as an email: a line that says what moved, three numbers,
revenue over the last 30 days in a small chart, and a button to the full report. It runs on
the `sales` sample, a shop's order lines over 2025.

```{briefing-template} daily-digest
:height: 760
```

The preview is the email as a mail app shows it. `python build_email.py` writes it as
`reports/index.html`, and the message beside it as `reports/index.eml`, to open in a mail app.

## What to change

- **The data:** `load()` returns one row per order line, with `ordered_at`, `order_id`,
  `units` and `revenue`. Read yesterday's export, or a query.
- **The words:** in `email.md`, or in the `bf.Text` blocks of the Python variant.
- **The button:** `LINK`, the full report's address.
- **The look:** `THEME`, a theme from one brand colour ({doc}`../guides/theming`). The chart is
  drawn with Matplotlib, so it needs neither kaleido nor a browser.
- **Sending it:** `bf.email.to_message(digest, subject=TITLE, to=...)`, then your mail server
  ({doc}`../guides/email`).
