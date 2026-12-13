# Model release note

A model's new version, as an email: what it scores against the one in use, where it does
better and worse, and a button to the evaluation. It runs on the `evals` sample, a library
assistant's 240 test queries. The {doc}`model-evaluation` template is the evaluation to link
to, and {doc}`model-review` the same review as slides.

```{briefing-template} release-note
:height: 760
```

The preview is the email as a mail app shows it. `python build_email.py` writes it as
`reports/index.html`, and the message beside it as `reports/index.eml`, to open in a mail app.

## What to change

- **The data:** `load()` returns the tables `cases`, `scores` and `sources`, as
  {doc}`../guides/datasets` describes for `evals`.
- **The versions and the metric:** `BASELINE`, `CANDIDATE`, `METRIC` and `PASS_GRADE`.
- **The words:** in `email.md`, or in the `bf.Text` blocks of the Python variant. Add what
  changed beyond the numbers: a new data source, a new prompt.
- **The button:** `LINK`, the evaluation's address.
- **The look:** `THEME`, a theme from one brand colour ({doc}`../guides/theming`).
