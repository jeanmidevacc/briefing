# `ResponseCompare`: answers side by side

**What did each model actually answer?** Judging AI systems means reading their answers
case by case, next to each other. `ResponseCompare` lists the test cases on one side and
shows the one you pick on the other: its prompt, then each model's answer in a column, with
its scores, the sites it cites and the judge's rationale.

```{briefing-example}
:title: Two versions' answers, case by case
:height: 640

import briefing as bf

evals = bf.datasets.load("evals")
bf.save(
    bf.lab.ResponseCompare(evals.cases, evals.responses, scores=evals.scores, sources=evals.sources,
                           baseline="v1"),
    "answers.html",
    name="Answers",
)
```

## The data

Up to four frames with fixed column names, as in `bf.datasets.load("evals")`
({doc}`../datasets`); other columns are ignored:

| Frame | Columns |
| --- | --- |
| `cases` | `case`, an optional `prompt` |
| `responses` | `case`, `model`, `response` (Markdown); optional `run` and `rationale` |
| `scores` (optional) | `case`, `model`, `metric`, `value` |
| `sources` (optional) | `case`, `model`, `url`; optional `title` and `run` |

## What you see and do

- **The list** searches prompts and answers, and sorts by the largest score gap between a
  model and the baseline on a metric (the first metric, when there are scores). Click a
  case, or move through the list with the arrow keys.
- **The case** shows its prompt, then each model's answer in a column, with its scores as
  chips, the sites of the links it cites (opening in a new tab; a site cited for several
  pages names each page) and the judge's rationale, folded.
- **Runs:** with a `run` column, each case shows each model's latest run, with that run's
  links.

## Options

- `scores=` adds the chips and the sort by gap; `sources=` adds the cited sites.
- `baseline=`: the model the gaps are measured from, the first in `responses` by default.

## Linked selection

`ResponseCompare` neither sends nor receives a selection: its list is its own filter.

## Limits

- Up to 4 models, 2,000 cases and 10 runs.
- **Untrusted text:** answers are model output, so their Markdown renders with raw HTML
  escaped, images as text, and links only to `http` and `https` addresses, opening in a
  new tab.
- Every case's view is rendered in Python and travels packed; the report's size budget
  (`max_size`) counts it.

## In JSON

```json
{"type": "lab.ResponseCompare", "cases": {"ref": "cases"}, "responses": {"ref": "responses"},
 "scores": {"ref": "scores"}, "sources": {"ref": "sources"}, "baseline": "v1"}
```

## See also

- {class}`briefing.lab.ResponseCompare` in the API reference.
- {doc}`slicecompare`, to find the slices worth reading.
- The {doc}`../../gallery/model-evaluation` template.
