# Dataset card

What a dataset holds, to share with whoever builds on it. It has a glossary of the columns,
how complete they are, a profile, how the test set differs from train, and every row to
explore. It runs on the `train_test` sample: 1,600 customers to train on and 400 to test,
where the test customers have drifted.

```{briefing-template} dataset-card
:height: 3000
```

## What to change

- **The data:** `load()` returns the two sets, `train` and `test`, with the same columns.
  For a single table, split it the way your model will be, or compare this month's data
  with last month's instead.
- **The glossary:** `GLOSSARY` says what each column means. It is the one part a person has
  to write: a column missing from it shows "—".
- **The names:** `ID` is the column that names a row, left out of the profile and the
  comparison; `TARGET` is what a model would predict.
- **The words:** in `report.md`, or in the `bf.Text` blocks of the Python variant. The
  headings state what the data shows: the columns with missing values, the most skewed one,
  a value test holds that train never saw.
- **The look:** `THEME`, a theme from one brand colour ({doc}`../guides/theming`).

It uses three lab blocks, `DataProfile`, `DataCompare` and `DataDive` ({doc}`../guides/lab`),
and needs no chart library.
