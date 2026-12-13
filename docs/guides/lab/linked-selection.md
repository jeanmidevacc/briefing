# Linked selection: one block selects rows in another

**Which rows are behind that bar, that day, that slice?** With `selects=`, a click in one
lab block selects its rows in a `DataDive` or a `DataTable` of the same page. A bar of a
profile, a day of a calendar or a slice of an evaluation then shows the rows it stands for,
with nothing computed on a server.

```{briefing-example}
:title: A calendar day keeps its runs in a table
:height: 760

import briefing as bf

runs = bf.datasets.load("collection_log")
bf.save(
    bf.Briefing(
        "Click a day: the table keeps that day's runs. Shift+click adds days.",
        bf.lab.CalendarHeatmap(runs, date="run_at", value="rows", selects="runs"),
        bf.DataTable(runs, name="runs"),
    ),
    "calendar-select.html",
    name="Runs",
)
```

## Who sends and who receives

A sender's `selects=` names a receiver in the same page, or a list of them. The receiver
matches on its own columns, by name:

| Sender | A click on | Selects the rows | By the column |
| --- | --- | --- | --- |
| {doc}`dataprofile` | a bar | in the bar's range, or of its value | the bar's column |
| {doc}`datacompare` | a bar | in the bar's range, or of its value | the bar's column |
| {doc}`calendarheatmap` | a day | of that day, midnight to midnight in the calendar's time zone | `date` (and `group`) |
| {doc}`timeheatmap` | a cell | sharing its parts: every Monday at 09:00 | `date` (and `group`) |
| {doc}`threshold` | a cell of the matrix | of that cell, at the slider's threshold | `score` and `label` |
| {doc}`slicecompare` | a slice's name | of that slice | the slice's column |
| {doc}`ranktracker` | an item | of that item | `item` |

The receivers:

- **A {doc}`datadive`** highlights the rows; its Highlight and Filter buttons apply to the
  selection as to its own filters.
- **A `DataTable`** keeps only the rows, and shows the selection as a chip in its toolbar.
  Search, sorting, paging and the CSV button then work within the selection. Such a table
  carries its values for the selection to test, so the report grows a little.

{doc}`responsecompare` and {doc}`recinspector` neither send nor receive.

## What the reader does

- A click selects; **Shift**+click adds another bar, day or cell of the same column.
- Click it again, click × on the chip that names the selection, or press **Esc** to clear.
- Bars, days and chips work from the keyboard too: Tab, then Enter.
- Two senders add two chips, and a row must match both.

A sender's column the receiver doesn't have (or holds as another type) isn't clickable, and
the chart's tooltip says why.

```{briefing-example}
:title: A profile that selects rows in a DataDive and a table, linked
:height: 1100

import briefing as bf

sales = bf.datasets.load("sales")
bf.save(
    bf.Briefing(
        "Click a bar in the profile: its orders light up in the DataDive, and the table keeps them.",
        bf.lab.DataProfile(sales[["region", "channel", "units", "revenue"]], selects=["orders", "rows"]),
        bf.lab.DataDive(sales, x="units", y="revenue", color="region", name="orders"),
        bf.DataTable(sales[["ordered_at", "region", "channel", "product", "units", "revenue"]],
                     name="rows", download=True),
    ),
    "linked.html",
    name="Sales",
)
```

## Limits

- Each target must be a `DataDive` or a `DataTable` named in the sender's page. Otherwise
  rendering raises an error that lists the ones there, and `bf.validate` reports it as
  `unknown-target`.
- A selection stays in its report: two embeds on one page don't select rows in each other.
- Each pick travels as one small test that the receiver runs on its own rows, so selecting
  costs nothing in the report beyond the table's values.

## In JSON

`selects` is a name or a list of names, and the receiver's `name` matches it:

```json
[{"type": "lab.CalendarHeatmap", "df": {"ref": "runs"}, "date": "run_at", "selects": "runs"},
 {"type": "DataTable", "df": {"ref": "runs"}, "name": "runs"}]
```

## See also

- {doc}`../links`, for links between blocks and pages.
- The {doc}`../../gallery/pipeline-health` and {doc}`../../gallery/model-evaluation`
  templates, which both select rows in a table.
