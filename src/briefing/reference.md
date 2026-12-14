# briefing: reference for agents

briefing (`pip install briefing`, `import briefing as bf`) turns analysis into one
self-contained HTML report: text, numbers, charts, tables and layout, in a single file that
works offline. It is newer than your training data and its API changes between versions:
trust this file, which ships with the installed version, over what you remember.

## How to work

1. Write the report as JSON (the format is below), for instance in `report.json`.
2. Check it: `python -m briefing validate report.json`. Each problem comes with the JSON
   Pointer of where it is and, often, a hint. Fix them and check again until there is no
   error (exit status 0).
3. Render it: `python -m briefing render report.json -o report.html --name "Q1 sales"`.

Tables an agent can't paste into the JSON go by reference: `{"ref": "sales"}` in the JSON,
and `--data sales=sales.csv` (CSV or Parquet) for `validate` and `render`.

From Python, the same steps:

```python
import json
import pandas as pd
import briefing as bf

sales = pd.DataFrame({"region": ["North", "South"], "revenue": [412000, 287500]})
spec = {"briefing": 1, "blocks": [
    {"type": "Text", "text": "# Q1 sales"},
    {"type": "DataTable", "df": {"ref": "sales"}},
]}
problems = bf.validate(spec, data={"sales": sales})  # a list of bf.Diagnostic; [] when all is well
assert not [p for p in problems if p.severity == "error"], problems
report = bf.from_spec(spec, data={"sales": sales})
bf.save(report, "q1.html", name="Q1 sales")
spec_again, data = bf.to_spec(report)  # any report as JSON, and the objects it names
```

Python reports can be written directly too: each JSON block is the class of the same name
with the same keyword arguments (`{"type": "Group", "columns": 2, "blocks": [...]}` is
`bf.Group(..., columns=2)`; `lab.X` is `bf.lab.X`, `inputs.X` is `bf.inputs.X`), and `bf.validate(report)`
checks them.

## The format

- The top-level object holds `"briefing": 1` (the format version, not briefing's),
  `"blocks"` (the report's blocks, in order) and the report's options below.
- Each block is an object whose `"type"` is its class name. Its other keys are the class's
  parameters, with JSON values: text, numbers, `true`/`false`, `null`, lists. Leave out
  options you don't need; they take their default.
- Containers (Group, Select, Toggle, Page) hold their children in `"blocks"`.
- Pages: either every top-level block is a `Page` (one tab each) or none is; pages never nest.
- A Select's display, `"tabs"` or `"dropdown"`, is `"select_type"`: `"type"` names the block.
- Every block takes `name` (letters, digits, `_`, `-`, starting with a letter): its link in
  the report (`#page/name`), unique within its page. Every block but Page takes `label`: its
  tab or option title inside a Select. A Text heading can take a name too: `## Notes {#notes}`.

## Data: references and inline

- Any option's value can be a reference, `{"ref": "<name>"}`, to an object passed with the
  JSON (`data={"<name>": obj}` in Python, `--data <name>=file.csv` on the command line).
- A table can also be written inline: `{"columns": ["region", "revenue"], "dtypes": ["object",
  "int64"], "rows": [["North", 412000], ["South", 287500]]}`. `dtypes` (pandas dtype names) is
  optional; missing values are `null`, dates ISO strings, infinities `"Infinity"`/`"-Infinity"`.
- A chart (`Plot` `figure`) inline: `{"plotly": <a Plotly figure's JSON>}`, or
  `{"vega-lite": <a Vega-Lite specification>}`. Matplotlib and Bokeh figures go by reference.
- A Banner `image`: a file path, or a `data:` URI (`"data:image/png;base64,..."`).

## The report's options

- `export`: one of "png", "embed", "snapshot" or a list of values from "png", "embed", "snapshot". Opt-in export menu in the report header: `"png"` adds "Save as PNG" (the open page with a margin around it, drawn in the reader's browser at 2×). Reports without it contain no export code. "Save as PNG" is best effort: charts drawn in iframes (Bokeh) and WebGL Plotly traces come out blank, and fonts are whatever the reader's machine has. For exact, reproducible files use save_image / save_pdf. To print, use the browser's own print (Ctrl+P or ⌘P): it gets the same print layout. `"embed"` puts a `</>` button on each page, labelled group, row of blocks side by side, chart, table, text, number, alert and banner: it copies that part as an embed fragment, as stringify makes with `full_html=False`, to paste into another page. `"snapshot"` puts a camera button on the same blocks: it copies that block, as it is on screen, as a PNG image at 2× to the clipboard, ready to paste into a slide or a message, and downloads it when the clipboard is refused. On a text that starts with a heading, the camera takes the whole section: the blocks after it up to the next heading of its level. It has the same limits as "Save as PNG". `"pdf"` (the "Print" button) was removed in 0.4.0: print with Ctrl+P, or save a file with save_pdf.
- `footer`: text. Text to put before the report's footer line, such as a team name. Every report ends with "Made with briefing" and its version; that line can't be turned off.
- `tabs`: a tab style {"layout": "stretch", "sticky": true, ...}. How the page tabs look, for a report made of Page blocks: a TabStyle such as `bf.TabStyle(layout="stretch", sticky=True)`.
- `header`: a header {"subtitle": "...", "author": "...", "as_of": "2026-11-20", ...}. What the header shows besides the name and render time: a Header with a subtitle, author, logo, "data as of" date and time zone.
- `formatting`: a theme block. The report's theme, used when save is given none: a Formatting, a preset's name (`"dark"`, `"corporate"`, `"minimal"`, `"ocean"`, `"warm"`), the path of a theme file (`"theme.json"`) or its keys as a dict, such as `{"preset": "corporate", "accent_color": "#0f766e"}`.
- `title`: text. The report's title, in its header and the browser tab when save is given no `name=`. A Markdown file's front matter sets it.

## Blocks

### Text

Markdown text block (CommonMark plus pipe tables).
Needs `text` or `file`.

- `text`: text. Markdown; common leading indentation is removed.
- `file`: text. Path to a `.md` file to read instead of `text`.
- `values`: an object {"<column>": text or a number or true or false or null}. Fills `{name}` and `{name:spec}` (such as `{share:.1%}`) in the text. Each value shows exactly as written: Markdown and HTML in it are escaped. Other braces, and anything inside code, stay as they are; `{{` and `}}` are braces.

### Group

Grid layout container.
Holds `"blocks"`, a list of blocks (it may be empty).

- `columns`: a whole number, default `1`. Number of grid columns, a whole number of 1 or more.
- `widths`: a list of numbers. Relative column widths, positive numbers, one per column (e.g. `[2, 1]`).
- `valign`: one of "top", "center", "bottom", default `"top"`. Vertical alignment of the cells: `"top"`, `"center"` or `"bottom"`.
- `min_width`: text or a whole number. The narrowest a cell may be, such as `"16rem"` (or a number of pixels): as many cells per row as fit, up to `columns` when it is above 1. Not with `widths`.

### Card

A framed box with a title, around blocks stacked in one column.
Holds `"blocks"`, a list of blocks (at least one).

- `title`: text. The card's heading, with inline Markdown as in captions.
- `icon`: text. A short mark before the title, such as an emoji (up to 8 characters).
- `tags`: a list of texts or a chip {"texts": "...", "tooltip": "...", "color": "up"}. Pills at the bottom of the card: texts or Chip.
- `link`: text. A block or heading link such as `"page/name"` (see the links guide): the whole card leads there. Needs a `title`, which is the link's text.

### Select

Tab or dropdown selector — shows one child block at a time.
Holds `"blocks"`, a list of blocks (at least two: one per tab or option).

- `select_type`: one of "tabs", "dropdown", default `"tabs"`. `"tabs"` (default) or `"dropdown"` (or a SelectType).
- `style`: a tab style {"layout": "stretch", "sticky": true, ...}. How the tabs look: a TabStyle (layout, size, variant…). Tabs only.

### Toggle

Collapsible container — hidden by default, expanded on click.
Holds `"blocks"`, a list of blocks (at least one).

### Page

Top-level page tab.
Holds `"blocks"`, a list of blocks (at least one).

- `title`: text. The page's tab title.

### BigNumber

KPI display block — shows a headline metric with optional change indicator.

- `heading` (required): text. The metric's name.
- `value` (required): text or a number. The headline value.
- `change`: text. Optional change to show under the value, e.g. `"+3%"`.
- `is_upward_change`: true or false. The arrow: `True` shows ▲, `False` shows ▼, `None` shows no arrow.
- `is_positive_intent`: true or false. The colour: `True` is green (good news), `False` is red (bad news). Leave it `None` and the colour follows the arrow (▲ green, ▼ red); with neither flag the change is shown neutral, in the theme's muted colour.
- `prev_value`: a number. The value to compare with: briefing computes the change, its arrow and its colour (instead of `change`, `is_upward_change` and `is_positive_intent`). Needs a numeric `value`.
- `change_as`: one of "percent", "absolute", "points", default `"percent"`. How a computed change is shown: `"percent"` (`+10.5%`), `"absolute"` (the difference, in `format`) or `"points"` (the difference of two rates in percentage points, `-0.3 pt`).
- `higher_is_better`: true or false, default `true`. With `prev_value`: `True` shows a rise in the theme's `up_color` (green by default), `False` a fall (churn, cost, latency).
- `format`: text. How `value` is shown: a format string such as `"{:,.0f}"`, `"$ {:.1f}M"` or `"{:.1%}"`, or a function.
- `sparkline`: a list of numbers or null. A short series of numbers drawn as a trend line under the value (a list, a Series or an array); missing values leave gaps.
- `accent`: text. A colour stripe on the card's left edge: `"up"`, `"down"` or `"accent"` (the theme's colours) or a CSS colour.

### Alert

Styled callout / alert block.

- `message` (required): text. The alert's text.
- `level`: one of "info", "success", "warning", "error", default `"info"`. `"info"`, `"success"`, `"warning"` or `"error"` (or an AlertLevel).
- `title`: text. Optional bold title above the message.

### Chips

A wrapping row of pills: labels, tags, or values that rose or fell.

- `items` (required): a list of texts or a chip {"texts": "...", "tooltip": "...", "color": "up"}. The pills: text, or Chip for a tooltip or a colour.

### Steps

A process from left to right: equal boxes joined by arrows, one of them highlighted.

- `steps` (required): a list of texts or a list of 2 textss. The steps, in order: each a text, or a `(text, note)` pair for a line under it. Inline Markdown, as in captions. Three to five read best; at most eight.
- `current`: a whole number. Which step to highlight, from 1: the step you're discussing, or the output.

### Timeline

Milestones along a line, evenly spaced, with where things stand now.

- `milestones` (required): a list of a list of 2 textss. The milestones, in order: each a `(when, what)` pair of texts, such as `("Mar", "Pilot")`. Inline Markdown, as in captions. Three to six read best; at most ten.
- `now`: a number. Where things stand, on the milestones' scale from 1: `2` is the second milestone (marked current), and `2.5` halfway between the second and the third, where a "Today" marker shows. Leave it out to mark nothing.
- `now_label`: text, default `"Today"`. The text on the marker between milestones.

### Legend

One legend for the blocks that share a Scale, such as a page of calendars.

- `scale` (required): a scale {"colors": ["#...", "#..."], "domain": [0, 100]}. A Scale with a `domain`: the values its colours stand for, or the categories of a named palette (one swatch each).
- `title`: text. A short line above the legend, with inline Markdown as in captions.
- `events`: a list of texts or a table {"columns": [...], "rows": [[...]]}. Dates to list, as `CalendarHeatmap(events=)` takes them, with their colours.

### Banner

Markdown text over a background image: a report cover, a section opener or a social card.

- `text` (required): text. Markdown, rendered exactly like Text.
- `image` (required): an image file path or a data: URI. A file path, or the image bytes (PNG, JPEG, GIF, WebP or SVG).
- `text_position`: a number, default `50`. 0–100: where the text column begins (`side="right"`) or ends (`side="left"`), in percent of the banner's width.
- `opacity`: a number, default `80`. 0–100: how much the veil covers the image under the text: 100 is a plain text panel, around 80 leaves the image faintly visible. No readability warning is given at any value; that is your call.
- `side`: one of "left", "right", default `"right"`. `"right"` (text on the right, image clear on the left) or `"left"`. Ignored when `fade=False`.
- `fade`: true or false, default `true`. `True` fades the veil in over 20 % of the width before the text; `False` covers the whole image with one veil at `opacity`.
- `height`: text or a whole number, default `"16rem"`. CSS height such as `"16rem"` (default) or a number of pixels.
- `focus`: a list of 2 numbers, default `[50, 50]`. `(x, y)` in percent: the point of the image kept in view when it is cropped.
- `alt`: text. A description of the image; by default it is decorative.
- `kicker`: text. One short line of plain text above `text`, smaller and in the theme's muted colour, such as `"Data through Nov 20, 2026"`. Escaped, never Markdown.
- `max_width`: a whole number. Scale the image down to this many pixels wide, if it is wider (needs `pip install "briefing[pillow]"`).
- `format`: one of "webp", "jpeg", "png". Re-encode the image as `"webp"`, `"jpeg"` or `"png"` (Pillow too).
- `quality`: a whole number, default `80`. 1 to 100, for WebP and JPEG.

### Image

A picture: a PNG, JPEG, GIF, WebP or SVG file, embedded in the report.

- `image` (required): an image file path or a data: URI. A file path, or the image's bytes (PNG, JPEG, GIF, WebP or SVG).
- `caption`: text. Optional caption below the image.
- `alt`: text. What the image shows, for readers who can't see it; by default the caption. With neither, the image is decorative.
- `width`: text or a whole number. A CSS width such as `"60%"` or `"20rem"`, or a number of pixels.
- `max_width`: a whole number. Scale the image down to this many pixels wide, if it is wider (needs `pip install "briefing[pillow]"`).
- `format`: one of "webp", "jpeg", "png". Re-encode the image as `"webp"`, `"jpeg"` or `"png"` (Pillow too).
- `quality`: a whole number, default `80`. 1 to 100, for WebP and JPEG.

### Attachment

A file readers download from the report: any file, some bytes, or a dataframe as CSV.

- `file` (required): a file path or a data: URI or a table {"columns": [...], "rows": [[...]]}. A file path (any type), bytes (then `filename` is needed), or a dataframe, which downloads as CSV in the format of `DataTable`'s CSV button: raw values, UTF-8 with a byte-order mark.
- `filename`: text. The name the file downloads as; by default the file's own name, or for a dataframe the block's `name` (else `data`) with `.csv`.

### Plot

Chart / figure block — library agnostic.

- `figure` (required): a chart {"plotly": {...}} or {"vega-lite": {...}}. A Plotly, Altair, Matplotlib (or Seaborn / Plotnine) or Bokeh figure.
- `caption`: text. Optional caption shown below the chart.
- `responsive`: true or false, default `true`. Let the chart fill the width of its container. Size the figure in its plotting library, e.g. Matplotlib's `figsize=(w, h)`.

### Table

Static HTML table rendered from a dataframe or a pandas Styler.

- `data` (required): a table {"columns": [...], "rows": [[...]]}. A dataframe (as for DataTable) or a pandas `Styler`, kept as-is.
- `caption`: text. Optional caption below the table.

### DataTable

Interactive, sortable and searchable table rendered from a pandas DataFrame.

- `df` (required): a table {"columns": [...], "rows": [[...]]}. The data: pandas, polars, pyarrow, anything with the dataframe interchange protocol, or a dict of columns.
- `caption`: text. Optional caption below the table.
- `max_rows`: a whole number, default `10000`. Rows beyond this are dropped with a warning.
- `formats`: an object {"<column>": text}. How to show a column's values: `{"revenue": "€ {:,.0f}", "share": "{:.1%}", "day": "{:%d %b %Y}"}`, Python format strings (as in pandas' `Styler.format`) or functions. Cells still sort by their raw value; missing values stay empty.
- `links`: an object {"<column>": text}. Columns whose cells link somewhere: `{"doi": "https://doi.org/{}", "title": "{url}"}`, a URL template where `{}` is the cell's value and `{url}` the value of the column `url` in the same row. Only `http(s)://` and `mailto:` URLs make links (anything else stays text, with a warning); they open in a new tab.
- `wrap`: true or false or a list of texts, default `false`. Columns whose text wraps onto several lines, instead of making the table scroll sideways: a list of column names, or `True` for every column.
- `download`: true or false, default `false`. Put a "CSV" button above the table: it downloads the rows matching the reader's search, in their order, with their raw values (not the formatted text), as a file named after the table's `name` or caption.

### Code

Syntax-highlighted code block.

- `code` (required): text. The source code.
- `language`: text, default `"python"`. Language for syntax highlighting (any Pygments lexer name, e.g. `"python"`, `"sql"`); an unknown language is shown as plain text.
- `caption`: text. Optional caption below the block.

### Formula

LaTeX formula block, converted to MathML when the report is rendered.

- `formula` (required): text. A LaTeX expression, without `$` or `\(` delimiters.
- `caption`: text. Optional caption below the formula.

### HTML

Raw HTML fragment block.

- `html` (required): text. The HTML fragment, inserted as-is.

### inputs.Bar

A row of inputs: they wrap onto more lines when the page is narrow.
Holds `"blocks"`, a list of blocks (at least one).

- `sticky`: true or false, default `false`. Keep the bar at the top of the window while the page scrolls under it.

### inputs.Slider

A slider: a number between `min` and `max`, in steps.

- `name` (required): a name (a letter, then letters, digits, _ or -). The input's key, which HTML uses (`data-bf-value="price"`, `var(--price)`). Unique in the report; it can't start with `bf-`.
- `min` (required): a number. The smallest value.
- `max` (required): a number. The largest value.
- `step`: a number, default `1`. How far one move goes: the value is always `min` plus a whole number of steps.
- `value`: a number. Where it starts: `min` when left out.
- `format`: text. How the value shows: `"{}"`, or text around `{:[+][,][.N][f|%]}` such as `"${:,.0f}"`, `"{:.1%}"` or `"{:+.1f} pt"`. The browser shows it exactly as Python does.
- `label`: text. The text next to the field; the name when left out.

### inputs.Range

Two sliders on one track: a low and a high value between `min` and `max`.

- `name` (required): a name (a letter, then letters, digits, _ or -). The input's key, which HTML uses (`data-bf-value="band"`, `var(--band-min)`). Unique in the report; it can't start with `bf-`.
- `min` (required): a number. The smallest value.
- `max` (required): a number. The largest value.
- `step`: a number, default `1`. How far one move goes: each end is always `min` plus a whole number of steps.
- `value`: a list of 2 numbers. Where the ends start, `(low, high)`: `(min, max)` when left out.
- `format`: text. How the ends show: `"{}"`, or text around `{:[+][,][.N][f|%]}` such as `"${:,.0f}"`. The browser shows them exactly as Python does.
- `label`: text. The text next to the field; the name when left out.

### inputs.Number

A field to type a number in.

- `name` (required): a name (a letter, then letters, digits, _ or -). The input's key, which HTML uses (`data-bf-value="seats"`, `var(--seats)`). Unique in the report; it can't start with `bf-`.
- `value`: a number, default `0`. The number it starts with.
- `min`: a number. The smallest value it takes, if any.
- `max`: a number. The largest value it takes, if any.
- `step`: a number. How far its arrows move it; any number can be typed when left out.
- `format`: text. How the value shows in text: `"{}"`, or text around `{:[+][,][.N][f|%]}` such as `"{:,.0f}"`. The browser shows it exactly as Python does.
- `label`: text. The text next to the field; the name when left out.

### inputs.Text

A field to type text in.

- `name` (required): a name (a letter, then letters, digits, _ or -). The input's key, which HTML uses (`data-bf-value="scenario"`). Unique in the report; it can't start with `bf-`.
- `value`: text, default `""`. The text it starts with.
- `placeholder`: text. A hint shown while the field is empty.
- `label`: text. The text next to the field; the name when left out.

### inputs.Switch

An on/off switch.

- `name` (required): a name (a letter, then letters, digits, _ or -). The input's key, which HTML uses (`data-bf-value="annual"`, `var(--annual)`). Unique in the report; it can't start with `bf-`.
- `value`: true or false, default `false`. Whether it starts on.
- `label`: text. The text next to the switch; the name when left out.

### inputs.Choice

A dropdown: one of a few options.

- `name` (required): a name (a letter, then letters, digits, _ or -). The input's key, which HTML uses (`data-bf-value="region"`). Unique in the report; it can't start with `bf-`.
- `options` (required): a list of texts. The options, as the dropdown lists them: texts, each once.
- `value`: text. The option it starts on: the first when left out.
- `label`: text. The text next to the dropdown; the name when left out.

### lab.DataProfile

Per-column statistical profiling block.

- `df` (required): a table {"columns": [...], "rows": [[...]]}. The data, as any dataframe briefing accepts.
- `missing_threshold`: a number, default `0.2`. Share of missing values (0–1) above which a column's missing count is highlighted in red.
- `max_categories`: a whole number, default `20`. Most frequent values shown for categorical columns.
- `selects`: text or a list of texts. The `name` of a DataDive in the same page (or a list of names): clicking a bar then highlights its rows there (Shift+click adds a bar of the same column; click it again, or press Esc, to clear). The DataDive matches the bar on the column of the same name.

### lab.DataCompare

Datasets compared column by column, such as train and test, or this run and the last.

- `datasets` (required): an object {"<dataset>": a table {"columns": [...], "rows": [[...]]}}. Two or more datasets, as `{"train": df_a, "test": df_b}` (any dataframe briefing accepts), or a list, named `"1"`, `"2"`…. The first is the reference the others are measured against.
- `columns`: a list of texts. The columns to compare, in this order. By default every column, in the order the datasets first have them.
- `sort`: one of "name", "missing", "zeros", "non_uniformity", "distance", default `"name"`. The order of the rows: `"name"`, or the largest `"missing"` share, `"zeros"` share, `"non_uniformity"` or `"distance"` first.
- `missing_threshold`: a number, default `0.05`. A share of missing values (0–1) above this is highlighted.
- `zero_threshold`: a number, default `0.2`. A share of zeros (0–1) above this is highlighted.
- `distance`: one of "jensen_shannon", "hellinger", "total_variation", "psi", default `"jensen_shannon"`. The measure of how far a dataset is from the reference: a name, or a function `fn(p, q) -> float` that gets the two distributions as NumPy arrays of proportions over the same bins (the reference's first, missing values left out).
- `distance_threshold`: a number. A distance above this marks the column as drifted. By default 0.10 for the named measures, 0.20 for `"psi"`, and no badge for a function.
- `distance_name`: text. What the report calls the measure; by default its name, or the function's name.
- `bins`: a whole number, default `20`. Bins of the histograms of numbers and dates, shared by every dataset.
- `selects`: text or a list of texts. The `name` of a DataDive in the same page (or a list of names): clicking a bar then highlights its rows there, as for DataProfile. The DataDive holds one frame, so a bar selects its range or value in it, whichever dataset the bar came from.

### lab.DataDive

Interactive dot explorer — similar to Google's Facets Dive.

- `df` (required): a table {"columns": [...], "rows": [[...]]}. The data, as any dataframe briefing accepts.
- `x`: text. Column on the X axis at first (the viewer can change it).
- `y`: text. Column on the Y axis at first.
- `color`: text. Column that colours the dots at first.
- `facet_row`: text. Column that splits the dots into rows of panels at first.
- `facet_col`: text. Column that splits the dots into columns of panels at first.
- `buckets`: a whole number or an object {"<column>": a whole number}, default `5`. How many groups a column makes when it splits the dots (a facet, or a `"tile"` axis): a number is cut into that many bins with round edges, and categories keep their most frequent values plus an "other". One number for every column, or `{"age": 4}` per column (the others keep 5).
- `layout`: one of "scatter", "tile", default `"scatter"`. `"scatter"` (two axes) or `"tile"` (packed dots per cell).
- `colors`: a scale {"colors": ["#...", "#..."], "domain": [0, 100]}. A Scale for the dots' colours, so they match the other blocks of the report. A categorical scale colours the categories it names (others take the theme's palette); a numeric one colours numbers and dates. Without it, categories take the theme's palette and numbers a ramp to its accent.
- `title`: text. Column that names each dot: the heading of its tooltip and of the card that opens when the dot is clicked. Without it, a card is headed by its row number.
- `thumbnails`: text. Column of pictures, one per row: data URIs (`data:image/png;base64,…`), paths to PNG, JPEG, GIF, WebP or SVG files, or their bytes. In the `"tile"` layout, dots become their pictures when the cells have room; the tooltip and the card show them too. Each distinct picture is embedded once. Web addresses are refused: the report must work offline.
- `max_rows`: a whole number, default `100000`. Larger frames are sampled down to this many rows, with a warning.

### lab.RecInspector

Recommendations next to what each user did, one column per model.

- `history` (required): a table {"columns": [...], "rows": [[...]]}. What users did: any dataframe briefing accepts, with `user`, `item` and `timestamp` (dates, times or numbers; a missing one sorts last).
- `recs` (required): a table {"columns": [...], "rows": [[...]]}. What each model recommends: `user`, `item`, `rank` (a number, 1 first) and `model`.
- `items`: a table {"columns": [...], "rows": [[...]]}. The catalogue, optional: `item` and `title`. Items without a title show their id.

### lab.Threshold

Choose a yes-or-no model's threshold: what each threshold costs in false alarms and misses.

- `predictions` (required): a table {"columns": [...], "rows": [[...]]}. One row per example: any dataframe briefing accepts, with `score` and `label`.
- `selects`: text or a list of texts. The `name` of a DataDive or a DataTable in the same page (or a list of names): clicking a cell of the confusion matrix then selects its rows there, by their `score` and `label` columns, and the selection follows the slider.

### lab.SliceCompare

Where a model does worse: its mean on each slice of the test cases, next to the others'.

- `cases` (required): a table {"columns": [...], "rows": [[...]]}. One row per test case: any dataframe briefing accepts.
- `scores` (required): a table {"columns": [...], "rows": [[...]]}. One row per case, model and metric.
- `baseline`: text. The model the others are compared with; by default the first in `scores`.
- `min_size`: a whole number, default `30`. Slices with fewer cases are left out: their means would be noise.
- `selects`: text or a list of texts. The `name` of a DataDive or a DataTable in the same page (or a list of names): clicking a slice's name then selects its cases there, by the slice's column.

### lab.ResponseCompare

Answers side by side: each test case's prompt, then every model's answer, scores and sources.

- `cases` (required): a table {"columns": [...], "rows": [[...]]}. One row per test case: any dataframe briefing accepts.
- `responses` (required): a table {"columns": [...], "rows": [[...]]}. One row per case, model (and run): the answer, in Markdown.
- `scores`: a table {"columns": [...], "rows": [[...]]}. One row per case, model and metric, for the chips and the sort by gap.
- `sources`: a table {"columns": [...], "rows": [[...]]}. One row per link an answer cites.
- `baseline`: text. The model the others are compared with; by default the first in `responses`.

### lab.RankTracker

Rankings over time: a bump chart of the top positions, and how much the order changed.

- `ranks` (required): a table {"columns": [...], "rows": [[...]]}. One row per step and item: any dataframe briefing accepts.
- `top`: a whole number, default `10`. The positions drawn, 1 to 20.
- `selects`: text or a list of texts. The `name` of a DataDive or a DataTable in the same page (or a list of names): clicking an item then selects its rows there, by their `item` column.

### lab.CalendarHeatmap

GitHub-style calendar heatmap: one cell per day, weeks as columns.

- `df` (required): a table {"columns": [...], "rows": [[...]]}. The data, as any dataframe briefing accepts (pandas, polars, pyarrow…).
- `date` (required): text. Column holding the date or timestamp of each row.
- `value`: text. Column to aggregate per day; `None` counts the rows.
- `agg`: one of "sum", "mean", "median", "min", "max", "count", default `"sum"`. How to aggregate `value`: `"sum"`, `"mean"`, `"median"`, `"min"`, `"max"` or `"count"`.
- `group`: text. Column to split by: one calendar per group, stacked, on one shared colour scale.
- `views`: a list of values from "days", default `["days"]`. Only `("days",)`; the hour view was removed in 0.5.0 (use TimeHeatmap).
- `tz`: text. A time zone such as `"America/Montreal"`. Converts timezone-aware timestamps only; naive timestamps and plain dates are taken as already local.
- `colors`: text or a list of texts or a scale {"colors": ["#...", "#..."], "domain": [0, 100]}, default `"github"`. `"github"`, a list of CSS colours (low to high, spread over the data), or a Scale (the same colours for the same values everywhere).
- `week_start`: one of "monday", "sunday", default `"monday"`. `"monday"` or `"sunday"`: the first row of the grid.
- `expected`: a number or a table {"columns": [...], "rows": [[...]]}. A target per day, flagged when a day is below it (days with no data count as below): a number, a Series indexed by date, or a DataFrame with the `date` column, an `expected` column and, with `group`, the group column.
- `events`: a list of texts or a table {"columns": [...], "rows": [[...]]}. Dates to mark: a list of dates, or a DataFrame with `start` and optional `end`, `label` and `color` (a CSS colour; the accent by default) columns. A day is outlined and dotted, a span drawn as a band.
- `on_click`: one of "rows". `"rows"` lists the rows behind a day in a panel when it is clicked (up to `ROWS_PER_CELL` per cell); `None` for none.
- `start`: text. The first day shown (`"2026-05-19"` or a date), whatever the data covers; `None` starts at the first day with data or an event. Rows before it are left out, with a warning.
- `end`: text. The last day shown; `None` ends at the last day with data or an event. Rows after it are left out, with a warning. Calendars with the same `start` and `end` line up week for week.
- `group_order`: a list of texts. Group names to draw first, in this order (e.g. `["Worldwide", "United States"]`); other groups follow by name. Needs `group`; a name that isn't a group is an error.
- `legend`: true or false, default `true`. `False` hides this block's legend (show one Legend instead).
- `selects`: text or a list of texts. The `name` of a DataDive or a DataTable in the same page (or a list of names): clicking a day then selects its rows there, by the `date` column of the same name (and its group's, with `group`). Shift+click adds a day; click it again, or press Esc, to clear.

### lab.TimeHeatmap

When something usually happens: a grid that crosses two units of one date column.

- `df` (required): a table {"columns": [...], "rows": [[...]]}. The data, as any dataframe briefing accepts (pandas, polars, pyarrow…).
- `date` (required): text. Column holding the date or timestamp of each row.
- `rows` (required): one of "hour", "weekday", "day", "week", "month", "quarter", "year". The unit down the side: `"hour"` (0–23), `"weekday"`, `"day"` (of the month), `"week"` (ISO week), `"month"`, `"quarter"` or `"year"`.
- `columns` (required): one of "hour", "weekday", "day", "week", "month", "quarter", "year". The unit across the top, one of the same, and not the same as `rows`.
- `value`: text. Column to aggregate per cell; `None` counts the rows.
- `agg`: one of "sum", "mean", "median", "min", "max", "count", default `"sum"`. How to aggregate `value`: `"sum"`, `"mean"`, `"median"`, `"min"`, `"max"` or `"count"`. Sums and counts are averaged per occurrence.
- `group`: text. Column to split by: one grid per group, stacked, on one shared colour scale.
- `tz`: text. A time zone such as `"America/Montreal"`. Converts timezone-aware timestamps only; naive timestamps and plain dates are taken as already local.
- `colors`: text or a list of texts or a scale {"colors": ["#...", "#..."], "domain": [0, 100]}, default `"github"`. `"github"`, a list of CSS colours (low to high, spread over the data), or a Scale (the same colours for the same values everywhere).
- `week_start`: one of "monday", "sunday", default `"monday"`. `"monday"` or `"sunday"`: the first weekday of a `weekday` axis.
- `on_click`: one of "rows". `"rows"` lists the rows behind a cell in a panel when it is clicked (up to `ROWS_PER_CELL` per cell); `None` for none.
- `group_order`: a list of texts. Group names to draw first, in this order (e.g. `["Worldwide", "United States"]`); other groups follow by name. Needs `group`; a name that isn't a group is an error.
- `legend`: true or false, default `true`. `False` hides this block's legend (show one Legend instead).
- `selects`: text or a list of texts. The `name` of a DataDive or a DataTable in the same page (or a list of names): clicking a cell then selects its rows there (every Monday at 09:00, say), by the `date` column of the same name.

## Decks

A deck (`bf.deck.Deck` in Python) puts the same blocks on slides. Its JSON has `"slides"` in
place of `"blocks"`; each slide is an object with its own `"blocks"`, written as in a report:

```json
{"briefing": 1, "footer": "Sales analytics", "source": "Sales sample, 2025", "slides": [
  {"title": "Q3 review"},
  {"title": "Summary", "name": "summary", "blocks": [
    {"type": "Text", "text": "Revenue grew in **every** region."},
    {"type": "Group", "columns": 2, "blocks": [
      {"type": "BigNumber", "heading": "Revenue", "value": 4200000, "prev_value": 3900000, "format": "${:,.0f}"},
      {"type": "BigNumber", "heading": "Margin", "value": 0.31, "format": "{:.0%}"}
    ]}
  ]}
]}
```

- A slide needs `"blocks"`, a `"title"`, or both; a slide with only a title is a section slide.
- Slides hold any block but a Page. Lay them out with Group (columns), Select (tabs) or Card.
- A slide's `name` is its link (`#summary`) and scopes names as a page does: a block named
  `margin` in that slide links as `#summary/margin`, unique within its slide.
- Check a deck as a report: `python -m briefing validate deck.json`, or `bf.validate(spec, data)`.
- Render it: `python -m briefing render deck.json -o deck.html` (`bf.deck.from_spec(spec, data)`,
  then `bf.deck.save(deck, "deck.html")`). `python -m briefing pdf deck.html` prints one slide
  per page. `bf.to_spec(deck)` writes a deck's JSON.
- Slides are 1280 x 720: keep a slide to a few blocks and under about 120 words of text.
- In Python, a deck can be written in Markdown: `bf.deck.from_markdown(md, values, blocks)` makes a
  `# Heading` a Section slide, a `## Heading` a slide (`{#name}` names it), a `---` line a slide that
  keeps the title, and fills each `::: block <name>` slot from `blocks`; a slot may hold a whole slide.
  `bf.email.from_markdown` writes an email digest the same way, its slots holding only Text,
  BigNumber, Alert, Group, Plot and a Table of up to 30 rows.
- Experimental: `python -m briefing render report.json --deck deck.html` also writes a first draft of
  a deck from a report (`bf.deck.from_report` in Python; `bf.email.from_report` drafts an email digest).

The deck's options:

- `footer`: text. Text before the "Made with briefing" line at the foot of every slide, such as a team name.
- `source`: text. The default source line of the slides that hold blocks (`Slide(source=...)` sets one slide's): `"Source: …"` at the start of their footer. Covers, section slides and the other special slides go without.
- `title`: text. The deck's title, shown in the browser tab when save is given no `name=`. A Markdown file's front matter sets it.
- `formatting`: a theme block. The deck's theme, used when save is given none: a Formatting, a preset's name, the path of a theme file or its keys as a dict, as Briefing takes it. A Markdown file's `theme:` or `accent:` sets it.

A slide's options:

- `title`: text. The slide's heading, with inline Markdown as in captions.
- `name`: a name (a letter, then letters, digits, _ or -). Stable slide id (letters, digits, `_` and `-`): its link in the deck (`#name`).
- `align`: one of "center", "top", default `"center"`. `"center"` (the default) fills the slide: short content grows and sits in the middle, and a chart alone takes the room left. `"top"` keeps the content at its size and at the top, for a slide meant to be read from the top down.
- `source`: text. Where the slide's data comes from, at the start of its footer: `"Source: …"`. Inline Markdown, so it may be a link. Deck's `source` is the default.

A special slide has its own `"type"` and its options in place of `"blocks"`:
`{"type": "Cover", "title": "Q4 review", "subtitle": "Sales analytics"}`. Their options:

### Cover

The deck's first slide: its title, large and left-aligned, on the theme's accent colour.

- `title` (required): text. The deck's title, with inline Markdown as in captions.
- `subtitle`: text. A line under the title.
- `by`: text. Who presents it, such as `"A. Martin, Data team"`.
- `date`: text. When, as text: `"12 Dec 2026"`.
- `logo`: an image file path or a data: URI. A logo shown above the title: an image file's path, or its bytes.
- `image`: an image file path or a data: URI. A full-bleed background picture: an image file's path, or its bytes.
- `name`: a name (a letter, then letters, digits, _ or -). Stable slide id (letters, digits, `_` and `-`): its link in the deck (`#name`).

### Closing

The deck's last slide: the cover's look, with the main takeaway or next step and a contact.

- `title`: text, default `"Questions?"`. What it says, large: `"Questions?"` by default.
- `note`: text. The takeaway or the next step, a line under the title.
- `contact`: text. How to reach the presenter, such as an address or a channel.
- `logo`: an image file path or a data: URI. A logo shown above the title: an image file's path, or its bytes.
- `image`: an image file path or a data: URI. A full-bleed background picture: an image file's path, or its bytes.
- `name`: a name (a letter, then letters, digits, _ or -). Stable slide id (letters, digits, `_` and `-`): its link in the deck (`#name`).

### Section

A section divider: the section's number and title on a block of the accent colour.

- `title` (required): text. The section's title, with inline Markdown as in captions.
- `number`: a whole number or true or false. Its number, shown large. Left out, it is the section's place among the deck's numbered sections, the number the Agenda gives it; `False` leaves the block empty. A quiet section has no number unless one is given.
- `note`: text. A line under the title, such as what the section covers.
- `quiet`: true or false, default `false`. Draw it in a neutral colour, as for the appendix.
- `name`: a name (a letter, then letters, digits, _ or -). Stable slide id (letters, digits, `_` and `-`): its link in the deck (`#name`).

### KeyMessage

One finding, in one sentence: large and centred, with an optional supporting line.

- `message` (required): text. The sentence, with inline Markdown as in captions.
- `note`: text. A supporting line under it, such as the evidence.
- `name`: a name (a letter, then letters, digits, _ or -). Stable slide id (letters, digits, `_` and `-`): its link in the deck (`#name`).

### Agenda

The talk's structure: the deck's sections, numbered in the accent colour, each a link to its slide.

- `current`: a whole number. Which section to highlight, by its place in the list (1 for the first); the others are muted. Leave it out to show them all alike.
- `title`: text, default `"Agenda"`. The slide's heading.
- `name`: a name (a letter, then letters, digits, _ or -). Stable slide id (letters, digits, `_` and `-`): its link in the deck (`#name`).

## Inputs (experimental)

`inputs.Slider`, `inputs.Range`, `inputs.Number`, `inputs.Text`, `inputs.Switch` and `inputs.Choice`
are fields the reader changes; `inputs.Bar` puts a few in a row. briefing computes nothing from
them: an `HTML` block anywhere in the report uses their values, by the input's `name`, which
must be unique in the whole report or deck.

- Text: `<b data-bf-value="price"></b>` shows the value in the input's `format`. Leave the
  element empty: briefing writes the default value in, and the script keeps it up to date.
  `data-bf-part="min"` or `"max"` picks a Range's end (without it: `low–high`);
  `data-bf-format="{:.0f}"` overrides the format; `data-bf-on` / `data-bf-off` name a Switch's
  states (`on` / `off` by default). A `data-bf-value` that names no input is `unknown-input`.
- CSS: `var(--price)` (Slider, Number), `var(--band-min)` and `var(--band-max)` (Range),
  `var(--annual)`, `0` or `1` (Switch), set on the report's root. `var(--price, 49)` gives a
  value when no script runs.
- A script: `briefing.inputs.watch(document.currentScript, function (values, changed) {...})`
  calls the function now and after every change. `values.price` is a number (`null` while a
  Number is empty), a Range `[low, high]`, a Switch `true` / `false`, a Text or Choice a string;
  `changed` is the name that changed (`null` the first time). `briefing.inputs.get(element)`
  gives the values now; `briefing.inputs.format("${:,.0f}", x)` formats as Python does. Put
  values in the page with `textContent`, never `innerHTML`.
- `format` is `{}`, or text around `{:[+][,][.N][f|%]}`: `"${:,.0f}"`, `"{:.1%}"`, `"{:+.1f} pt"`.

```json
{"briefing": 1, "blocks": [
  {"type": "inputs.Bar", "blocks": [
    {"type": "inputs.Slider", "name": "price", "min": 19, "max": 99, "value": 49, "format": "${:,.0f}"},
    {"type": "inputs.Number", "name": "seats", "value": 1200, "step": 50, "format": "{:,.0f}"}
  ]},
  {"type": "HTML", "html": "<p>At <b data-bf-value=\"price\"></b> a seat, <b data-bf-value=\"seats\"></b> seats bring <b class=\"mrr\"></b> a month.</p><script>(function () { var mrr = document.currentScript.previousElementSibling.querySelector('.mrr'); briefing.inputs.watch(document.currentScript, function (v) { mrr.textContent = briefing.inputs.format('${:,.0f}', v.price * (v.seats || 0)); }); })();</script>"}
]}
```

## Themes

A theme sets the look with `bf.Formatting`'s tokens and nothing else: no CSS. It is a preset's
name (`dark`, `corporate`, `minimal`, `ocean`, `warm`, `afterglow`, `afterglow-night`, `dungeon-ledger`, `neon-arcade`, `orbital-hud`, `pixel-meadow`, `frostbound`, `ink-and-vermilion`, `pit-lane`, `handheld`, `close-quarters`; `python -m briefing theme --list` gives each one's mood), or an
object of tokens: a report's or deck's `"formatting"`, or a theme file (`theme.json`) holding
the same object, plus a `"logo"`:

```json
{"briefing": 1, "formatting": {"preset": "corporate", "accent_color": "#0f766e", "radius": "0.25rem"},
 "blocks": [{"type": "Text", "text": "# Q4 review"}]}
```

| Token | CSS variable | What it sets |
| --- | --- | --- |
| `accent_color` | `--bf-accent` | Tab underlines, active borders, links and focus rings. |
| `bg_color` | `--bf-bg` | Page background (hex or `rgb()`; banner veils use it). |
| `text_color` | `--bf-text` | Body and heading text. |
| `muted_color` | `--bf-muted` | Labels, captions, axis text and icons. |
| `border_color` | `--bf-border` | Table, card and divider borders. |
| `surface_color` | `--bf-surface` | Card, table-header and code-block backgrounds. |
| `up_color` | `--bf-up` | Things that went up: a BigNumber's ▲, and `"up"` chips and accents. |
| `down_color` | `--bf-down` | Things that went down: a BigNumber's ▼, and `"down"` chips and accents. |
| `font` | `--bf-font` | CSS `font-family` stack. |
| `radius` | `--bf-radius` | Corner radius of cards, badges and buttons. |
| `width` | `--bf-max-width` | Content width: a Width (`NARROW`, `MEDIUM`, `FULL`) or a CSS value. |
| `text_alignment` | `--bf-text-align` | Paragraph alignment in `Text` blocks (a TextAlignment). |
| `palette` | – | The colours charts draw their series in, in order (hex): what plotly_template, mpl_style and a Markdown file's charts use. Without it, categorical derives them from the accent. |
| `cover` | – | A deck's cover, closing and section slides: `"accent"` fills them with the accent colour; `"quiet"` keeps the page's background, the title in the text colour under an accent rule and the section's number in the accent. |
| `preset` | – | Starts from a preset (python -m briefing theme --list lists them); the other keys override it |
| `accent` | – | Makes the whole theme from one colour (Formatting.from_accent); the other keys override it |
| `logo` | – | A picture next to the theme file, on a deck's cover or a report's header when the file names none |

- Where a theme comes from, the first one found winning: `render file --theme brand.json` (or
  `--theme corporate`); then the file's own: `theme:` in a Markdown file's front matter (a preset,
  a theme file next to it, or inline keys such as `theme: {"accent": "#0f766e"}`) or `accent:`,
  and `"formatting"` in a report's or deck's JSON (a preset or the keys, without `logo`); then the
  default theme.
- `python -m briefing theme --accent "#0f766e" > theme.json` writes a starting file;
  `python -m briefing theme --preset warm` prints a preset to edit. Check one with
  `python -m briefing validate file --theme theme.json`.
- `validate` reports a key that isn't a token (`unknown-token`), a colour it can't read
  (`invalid-color`) and text, muted text or the text on the accent under 4.5:1 contrast
  with what it sits on (`low-contrast`). They are errors: the file isn't rendered. A `palette`
  whose colours readers can't tell apart, colour-blind readers too, or that fades into the
  background, is a warning (`palette-too-close`, `palette-colour-blind`, `palette-low-contrast`).
- `palette` is a list of colours, the series charts draw in order; without it, they are derived
  from the accent. `cover: "quiet"` keeps a deck's cover, closing and section slides on the
  page's background, as the dark presets do; `"accent"` (the default) fills them with the accent.
- Reports embed no web fonts: `font` names a stack of installed fonts, ending in a generic family,
  such as `"Seravek, 'Gill Sans Nova', Ubuntu, Calibri, 'DejaVu Sans', sans-serif"`.
- `logo` names a picture next to the theme file: a deck's cover, or a report's header, shows it
  when the file names none.
- A design that needs more than the tokens is a request for a new token, not a stylesheet.

## Diagnostics

`validate` lists every problem with a severity, a code, a path (a JSON Pointer such as
`/blocks/1/columns`), a message and often a hint. An error means the report can't be built
or rendered; a warning means it renders but is worth a look.

- `invalid-json` (error): The text isn't valid JSON.
- `unreadable-file` (error): The file can't be read.
- `not-a-spec` (error): The JSON isn't a report object {"briefing": 1, "blocks": [...]}.
- `missing-version` (error): There is no "briefing": 1.
- `unsupported-version` (error): A format this briefing doesn't read: upgrade briefing.
- `unknown-type` (error): No block has this type; the hint suggests the closest.
- `missing-type` (error): A block without "type".
- `not-a-block` (error): Something in a blocks list that isn't an object.
- `unknown-option` (error): The block has no such option; the hint suggests the closest.
- `missing-option` (error): A required option is missing.
- `wrong-type` (error): An option's value has the wrong type; the message says what it takes.
- `unknown-ref` (error): A reference to an object not passed in data.
- `invalid-data` (error): An inline table, chart or image can't be read.
- `invalid-value` (error): The block itself rejects a value (widths that don't match columns, a column missing from the table...).
- `mixed-pages` (error): Page blocks mixed with other blocks at the top level.
- `misplaced-page` (error): A Page inside another block: pages only go at the top.
- `empty-container` (error): A report, Page or Toggle without blocks.
- `duplicate-name` (error): A name (or a heading's {#name}) used twice in one page.
- `name-clash` (error): A name that matches an id briefing makes up, such as sel-1.
- `unknown-target` (error): selects= names no DataDive in the block's page.
- `unknown-input` (error): An HTML block's data-bf-value names no input of the report (bf.inputs).
- `render-error` (error): A block fails to render, or a Plot can't draw its figure.
- `too-deep` (error): Blocks nested too deeply to check.
- `internal-error` (error): A bug in briefing itself; please report it.
- `too-few-panels` (warning): A Select with fewer than two panels.
- `missing-label` (warning): A Select panel without a label, or a Page without a title.
- `deprecated` (warning): An option that will go away; the message says what to use.
- `block-warning` (warning): What a block warns about: rows dropped, a sample drawn, LaTeX it can't convert...
- `placeholder` (warning): A block with nothing to draw shows a warning box instead.
- `online-map` (warning): A Plot whose map loads its tiles from the internet (scatter_map, *_mapbox, a Bokeh tile source): blank offline. Outline maps (scatter_geo, choropleth) work offline.
- `invalid-markdown` (error): A Markdown file's line can't be read: a directive never closed, a kpis line without its three parts, front matter that isn't 'key: value'...
- `unknown-directive` (error): A Markdown file names a '::: directive' briefing doesn't have; the hint suggests the closest.
- `unknown-key` (error): A Markdown file's front matter has a key briefing doesn't read; the hint lists them.
- `missing-file` (error): A file a Markdown file names (a logo, a picture, a CSV) isn't next to it.
- `missing-library` (error): A Markdown file has a chart, and the library that draws it isn't installed; the hint gives the install line.
- `long-slide` (warning): A slide with more than about 120 words of text: shorten it, or split it over two.
- `missing-source` (warning): A slide with a chart, a table or numbers, or a report's chart or table, with no source from its slide or section, or from the front matter.
- `long-table` (warning): A table of more than 7 rows on a slide (keep the rows that make the point, the whole table in the appendix), or of more than 20 in a report (give it as a DataTable).
- `long-title` (warning): A slide title of more than 12 words: say the point in fewer, the rest on the slide.
- `answer-first` (warning): A report from a Markdown file opens with something other than its answer: open with a heading that states what was found, or a number or a message.
- `label-heading` (warning): A report's heading names a topic ('Overview', 'Revenue') rather than saying what was found.
- `left-out` (warning): A Markdown file holds something its output doesn't show (a deck's agenda or closing slide in a report or an email; a picture, steps or a timeline in an email); it is left out.
- `long-email` (warning): An email from a Markdown file holds more than about 200 words: keep the answer and the numbers, and link to the full report for the rest.
- `missing-link` (warning): An email from a Markdown file has no 'link:' to the full report.
- `long-subject` (warning): An email's subject (its title) is longer than 60 characters, where mail apps cut it.
- `unknown-token` (error): A theme names a key that isn't one of bf.Formatting's tokens (or preset, accent, logo); the hint lists them. Themes take tokens only, never CSS.
- `invalid-color` (error): A theme's colour that briefing can't read: write it as hex, such as #0f766e.
- `low-contrast` (error): A theme's text, muted text or text on the accent has less than 4.5:1 contrast with what it sits on.
- `palette-too-close` (warning): Two colours of a theme's palette are hard to tell apart: move them apart, in hue or lightness.
- `palette-colour-blind` (warning): Two colours of a theme's palette look alike to colour-blind readers (protanopia or deuteranopia): move them apart in lightness.
- `palette-low-contrast` (warning): A colour of a theme's palette has less than 3:1 contrast with the background, so its marks fade into the page.
- `too-big` (warning): The rendered report is bigger than max_size (10 MB by default); the message names its largest parts.

## A complete example

```json
{
  "briefing": 1,
  "footer": "Analytics team",
  "blocks": [
    {"type": "Page", "title": "Summary", "name": "summary", "blocks": [
      {"type": "Text", "text": "# Q1 sales\n\nRevenue grew in every region but **South**."},
      {"type": "Group", "columns": 3, "blocks": [
        {"type": "BigNumber", "heading": "Revenue", "value": "$1.05M", "change": "+8%", "is_upward_change": true},
        {"type": "BigNumber", "heading": "Orders", "value": 8421},
        {"type": "Alert", "message": "South is 12% below plan.", "level": "warning", "title": "Watch"}
      ]},
      {"type": "Plot", "caption": "Revenue by region", "figure": {"plotly": {
        "data": [{"type": "bar", "x": ["North", "South", "East"], "y": [412000, 287500, 351200]}]
      }}}
    ]},
    {"type": "Page", "title": "Detail", "name": "detail", "blocks": [
      {"type": "Select", "blocks": [
        {"type": "DataTable", "label": "Regions", "df": {"columns": ["region", "revenue"],
          "rows": [["North", 412000], ["South", 287500], ["East", 351200]]}},
        {"type": "Toggle", "label": "Method", "blocks": [
          {"type": "Text", "text": "Revenue is net of returns, in USD."}
        ]}
      ]}
    ]}
  ]
}
```
