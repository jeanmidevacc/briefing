# Models and evals

Four blocks for judging models: a classifier's threshold, the slices where a model does
worse, the answers of AI systems side by side, and a recommender's suggestions per user.

| Block | The question it answers |
| --- | --- |
| {doc}`threshold` | Where should a yes-or-no model draw the line? |
| {doc}`slicecompare` | Is the new version better for everyone? |
| {doc}`responsecompare` | What did each model actually answer? |
| {doc}`recinspector` | Do a recommender's suggestions make sense for this user? |

The `evals` and `recsys` {doc}`sample datasets <../datasets>` fit them, and the
{doc}`model evaluation template <../../gallery/model-evaluation>` puts the first three in
one report.

```{toctree}
:hidden:

threshold
slicecompare
responsecompare
recinspector
```
