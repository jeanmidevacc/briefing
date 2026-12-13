# Data

Three blocks for looking at a dataset: before you train on it, after a pipeline changes
it, or to send with it.

| Block | The question it answers |
| --- | --- |
| {doc}`dataprofile` | What does each column of my data hold? |
| {doc}`datacompare` | How do two or more datasets differ, column by column? |
| {doc}`datadive` | What's in these rows, and where do they cluster? |

A bar in a `DataProfile` or a `DataCompare` can select its rows in a `DataDive` or a
`DataTable`: see {doc}`linked-selection`.

```{toctree}
:hidden:

dataprofile
datacompare
datadive
```
