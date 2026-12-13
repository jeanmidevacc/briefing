# The lab

`briefing.lab` holds richer, more specialised blocks: for looking at data, judging models
and reading time. They plug into the same report as any other block and follow its theme,
and their JavaScript is inlined only in reports that use them. They come with briefing
(`pip install "briefing[lab]"` still works, and adds nothing today).

Each block has its own page, with a live example, the data it takes, what the reader sees
and does, its options, the rows it selects in other blocks, its limits and its JSON form.

| Block | The question it answers | It takes |
| --- | --- | --- |
| {doc}`DataProfile <lab/dataprofile>` | What is in each column? | a DataFrame |
| {doc}`DataCompare <lab/datacompare>` | How do two or more datasets differ, column by column? | DataFrames, by name |
| {doc}`DataDive <lab/datadive>` | What do the rows look like, one dot each? | a DataFrame |
| {doc}`Threshold <lab/threshold>` | Where should a classifier's threshold be? | true labels and scores |
| {doc}`SliceCompare <lab/slicecompare>` | Where does a model do worse than on average? | one row per test case and model |
| {doc}`ResponseCompare <lab/responsecompare>` | What did each model answer, case by case? | prompts, answers, scores |
| {doc}`RecInspector <lab/recinspector>` | What does each model recommend to each user? | histories and recommendations |
| {doc}`CalendarHeatmap <lab/calendarheatmap>` | What happened on which day? | a date column |
| {doc}`TimeHeatmap <lab/timeheatmap>` | When does it usually happen? | a date column |
| {doc}`RankTracker <lab/ranktracker>` | How do rankings change over time? | a rank per item and step |

{doc}`lab/linked-selection` says which blocks select rows in which.

Lab blocks work in reports, in fragments ({doc}`embed`) and on slides ({doc}`decks`).
Emails leave them out ({doc}`email`): an email can't run their JavaScript, so link to the
report instead.

## Data

{doc}`lab/data`: what is in a dataset, and how it changed.

### `DataProfile`: a card per column

Each column gets its type, row and missing counts, statistics and a small chart. Shares
of missing values above `missing_threshold` are highlighted. {doc}`More <lab/dataprofile>`.

### `DataCompare`: datasets column by column

Two or more datasets side by side, such as train and test, or this week's run and last
week's: per column, a line of statistics per dataset and their distributions overlaid.
{doc}`More <lab/datacompare>`.

#### The distance

Each column is ranked by how far each dataset is from the reference, the
Jensen–Shannon distance by default. {ref}`More <lab-distance>`.

### `DataDive`: every row a dot

Each row becomes a dot; the reader picks the columns for the axes and the colour, or
packs the dots into a grid with `layout="tile"`. {doc}`More <lab/datadive>`.

## Linked selection: a bar selects rows in a `DataDive` or a `DataTable`

`selects=` names a block in the same page. A click on a bar, a dot, a slice or a day
then selects the matching rows there. {doc}`More <lab/linked-selection>`.

## Models and evals

{doc}`lab/models`: classifiers, evaluations of AI systems and recommenders.

### `Threshold`: choose a classifier's threshold

A slider over a classifier's scores, with the confusion matrix, precision, recall and
the cost of each threshold. {doc}`More <lab/threshold>`.

### `SliceCompare`: where a model does worse

Test cases cut into slices, each model's mean on each slice with its 95 % interval, next
to the model's overall mean. {doc}`More <lab/slicecompare>`.

### `ResponseCompare`: answers side by side

The test cases on one side; on the other, the prompt you pick and each model's answer in
a column, with its scores, its sources and the judge's rationale.
{doc}`More <lab/responsecompare>`.

### `RecInspector`: recommendations next to each user's history

What recommender models suggest to each user, next to what that user did, one column per
model, after a summary over every user. {doc}`More <lab/recinspector>`.

## Time

{doc}`lab/time`: days, recurring patterns and rankings.

### `CalendarHeatmap`: one cell per day

A GitHub-style calendar: weeks as columns, one cell per day, coloured by the rows counted
or a value aggregated that day. {doc}`More <lab/calendarheatmap>`.

#### Colour scales

A {class}`~briefing.Scale` fixes which values its colours stand for, so the same colour
means the same value in every block that uses it. {ref}`More <lab-colour-scales>`.

### `TimeHeatmap`: when does it usually happen?

Two units of one date column crossed, such as weekday by hour or month by year, to show a
time pattern rather than dates. {doc}`More <lab/timeheatmap>`.

### `RankTracker`: rankings over time

The top positions as a bump chart, one line per item, with how much the order changed
from one step to the next above it. {doc}`More <lab/ranktracker>`.

```{toctree}
:hidden:

lab/data
lab/models
lab/time
lab/linked-selection
```
