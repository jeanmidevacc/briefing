# `Threshold`: choose a classifier's threshold

**Where should a yes-or-no model draw the line?** A model for churn, fraud, moderation or
an LLM judge's pass mark gives each example a score, and a threshold turns scores into
decisions. `Threshold` shows what each threshold costs in false alarms and misses.

```{briefing-example}
:title: A judge's pass mark, threshold by threshold
:height: 760

import briefing as bf

predictions = bf.datasets.load("evals").predictions   # score, label, and case, model, language
bf.save(
    bf.Briefing(
        "Click a cell of the matrix: the table keeps its answers, and follows the slider.",
        bf.lab.Threshold(predictions, selects="answers"),
        bf.DataTable(predictions, name="answers"),
    ),
    "threshold.html",
    name="Pass mark",
)
```

## The data

One frame, one row per example, with fixed column names; other columns are ignored:

| Column | |
| --- | --- |
| `score` | a number from 0 to 1, such as `model.predict_proba(X)[:, 1]` |
| `label` | what actually happened: `True` or `False`, or 1 and 0 |

An example is predicted yes when its score is at least the threshold. The `predictions`
table of the `evals` sample ({doc}`../datasets`) has both, for two models: filter it to one
to judge that model alone.

## What you see and do

- **A slider** moves the threshold from 0 to 1, by mouse or arrow keys, and a button jumps
  to the threshold with the best F1.
- **The confusion matrix** at the threshold: each count with its share of its actual class.
- **Precision, recall, F1 and accuracy** at the threshold.
- **The precision–recall and ROC curves**, with the current point, and the ROC AUC above.
- **The scores' histograms** by label, with the threshold's line.

## Options

`Threshold` has no option that changes what it shows: the frame decides it. `selects=`
names the blocks a cell of the matrix selects rows in.

## Linked selection

`Threshold` sends. With `selects=`, a click on a cell of the confusion matrix (the true
positives, say) selects its rows in a `DataDive` or a `DataTable`, by their `score` and
`label` columns, and the selection follows the slider ({doc}`linked-selection`). The
example above keeps the cell's answers in the table.

## Limits

- Every metric is computed in Python at 101 thresholds, 0.00 to 1.00, so the report stays
  a few KB however many examples there are.
- The slider moves in steps of 0.01.

## In JSON

```json
{"type": "lab.Threshold", "predictions": {"ref": "predictions"}, "selects": "answers"}
```

## See also

- {class}`briefing.lab.Threshold` in the API reference.
- {doc}`slicecompare`, for where a model does worse.
- The {doc}`../../gallery/model-evaluation` template, which picks a pass mark with it.
