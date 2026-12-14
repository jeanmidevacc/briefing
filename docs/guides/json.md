# Reports as JSON

Python and JSON are two ways of writing the same report. A coding agent, a script in
another language or a person can write the JSON, check it with {func}`briefing.validate`,
fix what it reports, and render it with {func}`briefing.from_spec`. A report written in
Python turns into JSON with {func}`briefing.to_spec`. Either way, it is the same report.

```python
import briefing as bf

spec = {
    "briefing": 1,
    "blocks": [
        {"type": "Text", "text": "# Weekly sales"},
        {"type": "Group", "columns": 2, "blocks": [
            {"type": "BigNumber", "heading": "Revenue", "value": "$1.2M", "change": "+4%", "is_upward_change": True},
            {"type": "BigNumber", "heading": "Orders", "value": 8421},
        ]},
        {"type": "DataTable", "df": {"ref": "orders"}},
    ],
}
problems = bf.validate(spec, data={"orders": orders})   # [] : nothing to fix
bf.save(bf.from_spec(spec, data={"orders": orders}), "sales.html")
```

## The format

- **`"briefing": 1`** says which format the JSON is in. It is not briefing's version: it
  changes only when JSON written for an older format would stop working. A newer briefing
  still reads format 1; an older one says to upgrade.
- **`"type"`** names each block by its class: `"Text"`, `"Group"`, `"DataTable"`, and
  `"lab.DataDive"` for the {doc}`lab` blocks.
- **Every other key is the constructor's parameter**, with its value as in Python:
  `"columns": 2`, `"valign": "center"`, `"widths": [2, 1]`, `"focus": [20, 80]`. Options
  left at their default can be left out. The one exception is a `Select`'s `type`, which
  is `"select_type"` (`"tabs"` or `"dropdown"`), because `"type"` already names the block.
- **Children go in `"blocks"`**, a list, in containers (`Group`, `Select`, `Toggle`,
  `Page`). The report's own options, `"export"` and `"footer"`, sit at the top, next to
  its `"blocks"`.

```json
{
  "briefing": 1,
  "footer": "Analytics team",
  "export": ["png"],
  "blocks": [
    {"type": "Page", "title": "Summary", "name": "summary", "blocks": [
      {"type": "Text", "text": "# Q1\n\nRevenue grew."},
      {"type": "Plot", "figure": {"ref": "trend"}, "caption": "Weekly revenue"}
    ]},
    {"type": "Page", "title": "Detail", "name": "detail", "blocks": [
      {"type": "DataTable", "df": {"ref": "sales"}},
      {"type": "lab.DataProfile", "df": {"columns": ["n"], "dtypes": ["int64"], "rows": [[1], [2]]}}
    ]}
  ]
}
```

## Tables, charts and images

Data goes into the JSON in one of two ways.

**By reference.** `{"ref": "sales"}` names an object passed alongside the JSON:
`bf.from_spec(spec, data={"sales": df})`. Anything works this way: a dataframe of a
million rows, a Matplotlib figure, a styled table. An agent can't paste a big table into
its JSON; it names it. Any option can be a reference.

**Inline.** Small data can be written into the JSON itself:

| What | JSON |
| --- | --- |
| A table (`df=`, `data=`) | `{"columns": ["region", "sales"], "dtypes": ["object", "int64"], "rows": [["North", 3], ["South", 4]]}`. `"dtypes"` (pandas dtype names) is optional; missing values are `null`, dates ISO strings, infinities `"Infinity"` and `"-Infinity"`. |
| A Plotly chart (`figure=`) | `{"plotly": {"data": [...], "layout": {...}}}`, a figure's own JSON |
| An Altair chart (`figure=`) | `{"vega-lite": {...}}`, a Vega-Lite specification |
| A `Banner` image (`image=`) | a file path, as in Python, or a `data:` URI (`"data:image/png;base64,..."`) |

Matplotlib and Bokeh figures and styled tables have no JSON form: they only go by
reference.

## Checking a report

{func}`briefing.validate` returns every problem it finds as a list of
{class}`briefing.Diagnostic`, and never raises. Each has a severity, a code, a message, a
hint, and a **path**: a JSON Pointer to the block or option at fault.

```python
for problem in bf.validate(spec, data):
    print(problem)
# error unknown-option at /blocks/1/colums: Group has no option "colums". Did you mean "columns"?
# error wrong-type at /blocks/2/level: Alert "level" must be one of "info", "success", "warning", "error", not "warn". ...
# warning missing-label at /blocks/3/blocks/1: This panel has no label, so its tab shows "Tab 2". Add "label": "...".
```

An **error** means the report can't be built or rendered; a **warning** means it renders
but is worth a look. When there is no error, the report renders: `validate` builds it and
renders its blocks to be sure.

| Code | Severity | What |
| --- | --- | --- |
| `invalid-json`, `unreadable-file`, `not-a-spec` | error | The JSON can't be read, or isn't a report object |
| `missing-version`, `unsupported-version` | error | `"briefing"` is missing, or a format this briefing doesn't read |
| `unknown-type`, `missing-type`, `not-a-block` | error | A block whose type is unknown or missing, or that isn't an object |
| `unknown-option`, `missing-option`, `wrong-type` | error | An option that doesn't exist, is required, or has the wrong type |
| `unknown-ref` | error | A reference to an object not passed in `data` |
| `invalid-data` | error | An inline table, chart or image that can't be read |
| `invalid-value` | error | A value the block itself rejects (`widths` that don't match `columns`, a column that isn't in the table…) |
| `mixed-pages`, `misplaced-page` | error | `Page` blocks mixed with others at the top, or nested |
| `empty-container` | error | A report, `Page` or `Toggle` without blocks |
| `duplicate-name`, `name-clash` | error | A name used twice in a page, or that matches an id briefing makes up |
| `unknown-target` | error | `selects=` names no `DataDive` in the block's page |
| `unknown-input` | error | An `HTML` block's `data-bf-value` names no input of the report (`bf.inputs`) |
| `render-error` | error | A block that fails to render, or a `Plot` that can't draw its figure |
| `too-deep`, `internal-error` | error | Blocks nested too deeply to check, or a bug in briefing itself (please report it) |
| `too-few-panels`, `missing-label` | warning | A `Select` with fewer than two panels, or a panel or page without a label |
| `deprecated` | warning | An option that will go away |
| `online-map` | warning | A `Plot` whose map loads its tiles from the internet, so it stays blank offline |
| `block-warning`, `placeholder` | warning | What a block warns about (rows dropped, a sample drawn…), or a block with nothing to draw |
| `too-big` | warning | The rendered report is bigger than `max_size` (10 MB by default); the message names its largest parts |
| `invalid-markdown`, `unknown-directive`, `unknown-key` | error | In a deck's Markdown file: a line that can't be read (a directive never closed, a `kpis` line without its three parts…), a `::: directive` or a front-matter key that doesn't exist |
| `missing-file` | error | A file a Markdown file names (a logo, a picture, a CSV) isn't next to it |
| `missing-library` | error | A Markdown file has a chart, and the library that draws it isn't installed; the hint gives the install line |
| `long-slide` | warning | A slide with more than about 120 words of text: shorten it, or split it over two |
| `missing-source` | warning | A slide with a chart, a table or numbers, or a report's chart or table, with no source from its slide or section, or from the front matter |
| `long-table` | warning | A table of more than 7 rows on a slide (keep the rows that make the point, the whole table in the appendix), or of more than 20 in a report (give it as a `DataTable`) |
| `long-title` | warning | A slide title of more than 12 words: say the point in fewer, the rest on the slide |
| `answer-first` | warning | A report from a Markdown file opens with something other than its answer: open with a heading that states what was found, or a number or a message |
| `label-heading` | warning | A report's heading names a topic ("Overview", "Revenue") rather than saying what was found |
| `left-out` | warning | A Markdown file holds something its output doesn't show (a deck's agenda or closing slide in a report or an email; a picture, steps or a timeline in an email); it is left out |
| `long-email` | warning | An email from a Markdown file holds more than about 200 words: keep the answer and the numbers, and link to the full report for the rest |
| `missing-link` | warning | An email from a Markdown file has no `link:` to the full report |
| `long-subject` | warning | An email's subject (its title) is longer than 60 characters, where mail apps cut it |
| `unknown-token` | error | A theme names a key that isn't one of `bf.Formatting`'s tokens (or `preset`, `accent`, `logo`); the hint lists them. Themes take tokens only, never CSS |
| `invalid-color` | error | A theme's colour that briefing can't read: write it as hex, such as `#0f766e` |
| `low-contrast` | error | A theme's text, muted text or text on the accent has less than 4.5:1 contrast with what it sits on |
| `palette-too-close` | warning | Two colours of a theme's `palette` are hard to tell apart |
| `palette-colour-blind` | warning | Two colours of a theme's `palette` look alike to colour-blind readers |
| `palette-low-contrast` | warning | A colour of a theme's `palette` has less than 3:1 contrast with the background |

Without `data`, references aren't checked, and neither is rendering: `validate(spec)`
checks the JSON alone. A Python report works too: `bf.validate(report)` checks it through
its JSON form, so the paths point into `bf.to_spec(report)`.

{func}`briefing.from_spec` raises a {class}`~briefing.BriefingError` listing the same
errors when the JSON can't be built.

## From Python to JSON

```python
spec, data = bf.to_spec(report)               # dataframes and figures by reference
spec, data = bf.to_spec(report, inline=True)  # into the JSON, when they come back the same
json.dumps(spec)
```

`to_spec` writes each option that isn't at its default, and puts dataframes, figures and
images into `data`, named after their block (`"sales"` for `DataTable(df, name="sales")`,
else `"datatable-1"`). With `inline=True`, tables, Plotly and Altair charts and images go
into the JSON instead, each only when reading it back gives exactly the same object; the
rest stay references. Either way, `bf.from_spec(spec, data)` renders the same report, byte
for byte (Plotly and Altair may order the keys of an inline chart differently).

## The schema

{func}`briefing.schema` returns the format's [JSON Schema](https://json-schema.org), which
also ships as `briefing/schema/v1.json`. It is generated from the block classes, so each
block and option carries its description and default from this documentation. Hand it
to an agent as the reference for what it can write, or check JSON with any JSON Schema
validator:

```python
import jsonschema

jsonschema.validate(spec, bf.schema())
```

`bf.validate` checks more than the schema can say (names, references, each block's own
checks, rendering), so prefer it when Python is at hand.

The schema's root accepts a report (`"blocks"`) or a slide deck (`"slides"`, see
{mod}`briefing.deck`); each is a definition of its own, `$defs/report` and `$defs/deck`.

## For agents

Coding agents write this JSON, check it and render it from the command line: see
{doc}`agents`.
