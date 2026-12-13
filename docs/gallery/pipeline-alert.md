# Pipeline alert

A data pipeline's state, as an email: failing, recovered or healthy, and since when; the
latest run against the usual; rows per run, failed runs in red; the failed runs; and a button
to the full report. It runs on the `collection_log` sample, a daily pipeline's runs.

```{briefing-template} pipeline-alert
:height: 820
```

The preview is the email as a mail app shows it. `python build_email.py` writes it as
`reports/index.html`, and the message beside it as `reports/index.eml`, to open in a mail app.

## What to change

- **The data:** `load()` returns one row per run, with `run_at`, `status` (`"ok"` or
  `"failed"`), `rows` and `duration_s`. Most schedulers export their run history.
- **The window:** `WINDOW`, how many days the email looks back.
- **When to send it:** the email says which state the pipeline is in. Send it after every run,
  or only when it isn't healthy: `build()` knows, from `latest` and `failed`.
- **The button:** `LINK`, the full report's address; the {doc}`pipeline-health` template is
  such a report.
- **The look:** `THEME`, a theme from one brand colour ({doc}`../guides/theming`).
