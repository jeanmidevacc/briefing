# `SliceCompare`: where a model does worse

**Is the new version better for everyone?** An average hides where a model fails: a new
version can be better overall and worse for one kind of query. `SliceCompare` cuts the test
cases into slices (`language = fr`, `words = 12`) and shows each model's mean on each one,
so the slices where a model drops come first.

```{briefing-example}
:title: Two versions, slice by slice
:height: 640

import briefing as bf

evals = bf.datasets.load("evals")
bf.save(
    bf.Briefing(
        "v2 is better overall, but children's books drop. Click a slice: the table keeps its queries.",
        bf.lab.SliceCompare(evals.cases, evals.scores, baseline="v1", selects="queries"),
        bf.DataTable(evals.cases, name="queries"),
    ),
    "slices.html",
    name="Slices",
)
```

## The data

Two frames with fixed column names, as in `bf.datasets.load("evals")` ({doc}`../datasets`):

| Frame | Columns |
| --- | --- |
| `cases` | `case`, an optional `prompt`, then any other column: each is a slice column |
| `scores` | `case`, `model`, `metric`, `value`: one row per case, model and metric |

A slice column can hold numbers, dates or categories: a query's language, its length, its
topic, the day it was asked.

## What you see and do

- **Slices:** one per value of each slice column. Numbers and dates are cut into 8 bins (a
  few whole numbers, one slice each); categories keep their 20 most common values, the rest
  as "other".
- **Each row** shows a slice's size and each model's mean, a dot with its 95 % interval (a
  seeded bootstrap: the same on every run), next to a dashed line at the model's overall
  mean. The first row is every case.
- **Sort** by the largest drop from the baseline, the lowest mean, the furthest from the
  overall mean, or size, for the model you pick.
- **Search** the slices, raise the minimum size, switch the metric, hide models.

## Options

- `baseline=`: the model the others are compared with, the first in `scores` by default.
  The rows start with the largest drop from it.
- `min_size=30`: slices with fewer cases are left out, since their means would be noise;
  the page says how many. `SliceCompare(cases, scores, min_size=10)` keeps smaller ones.

## Linked selection

`SliceCompare` sends. With `selects=`, clicking a slice's name selects its cases in a
`DataDive` or a `DataTable`, by the slice's column: a table of `cases` keeps the queries
of `language = fr` ({doc}`linked-selection`).

## Limits

- Up to 4 models, 8 metrics and 100,000 cases.
- Every number is computed in Python: the report carries the slices, not the cases.

## In JSON

```json
{"type": "lab.SliceCompare", "cases": {"ref": "cases"}, "scores": {"ref": "scores"}, "baseline": "v1"}
```

## See also

- {class}`briefing.lab.SliceCompare` in the API reference.
- {doc}`responsecompare`, to read the answers of a slice.
- The {doc}`../../gallery/model-evaluation` template.
