# One Markdown file

A deck can be one Markdown file and nothing else: the words, the numbers and the tables are
all written in it, and the command line turns it into slides. No Python to write.

```bash
python -m briefing validate q4.md   # every problem, with its line
python -m briefing render q4.md     # writes q4.html
python -m briefing pdf q4.html      # prints it, as for any deck
```

`pip install briefing` is enough for a file without charts. A file with charts needs
`pip install "briefing[charts]"`, which adds Plotly to draw them; without it, `validate` and
`render` stop at the first chart with that install line (code `missing-library`), before
anything is drawn.

From Python, {func}`bf.deck.from_markdown <briefing.deck.from_markdown>` reads the same
file, a path or its text, and gives the same HTML:

````{briefing-example}
:title: A deck in one Markdown file
:height: 420

import briefing as bf

q4 = """---
title: Q4 review
subtitle: Revenue and what's next
by: Data team · 12 Dec 2026
footer: Sales analytics · Internal
source: Sales sample, 2025
---

# Where we are

## Revenue fell 11% in December

::: kpis
Revenue   | $6,600 | -11.4%
Orders    | 130    | -10.3%
Customers | 95     | -13.6%
:::

## November was the year's best month

```chart bar
month, revenue
Oct, 5020
Nov, 7380
Dec, 6600
highlight: Nov
```

::: takeaway
- Every region fell in December
- January usually recovers
:::

## South fell more than any other region

| Region | November | December |
|--------|---------:|---------:|
| South  | $2,430   | $1,950   |
| East   | $1,416   | $1,220   |

Source: CRM export, 2 Jan 2026

::: message
Churn drops 30% after the onboarding redesign
12 weeks, 48,000 users
:::

::: closing
Questions?
team@example.com
:::
"""
deck = bf.deck.from_markdown(q4)  # or bf.deck.from_markdown("q4.md")
bf.deck.save(deck, "q4.html")
````

## The front matter

Flat `key: value` lines between two `---` lines at the top of the file. Quotes around a
value are optional. No YAML is read: these keys and no other, and a key briefing doesn't
know is an error that names it and its line.

| Key | What it sets |
| --- | --- |
| `title` | The title slide's title, and the page's `<title>` |
| `subtitle`, `by`, `date` | The title slide's other lines (they need `title`) |
| `logo` | A picture for the title slide: a path next to the Markdown file |
| `footer` | Every slide's footer |
| `source` | The source line of every slide that doesn't give its own |
| `accent` | The theme colour, a hex colour such as `#0f766e`, as {meth}`~briefing.Formatting.from_accent` takes it |
| `theme` | The theme: a preset (`dark`, `corporate`, `minimal`, `ocean`, `warm`), a theme file next to the Markdown file (`theme: brand.json`), or its keys inline (`theme: {"preset": "dark", "radius": "0"}`); not with `accent` ({doc}`designs`) |
| `output` | What `render` makes: `deck` (the default), `report` or `email`; `render --as report` wins over it (see {ref}`markdown-as-report` and {ref}`markdown-as-email`) |
| `pages` | A report's `#` sections as pages, each a tab: `true` or `false` (the default) |
| `link` | An email's "Open the full report" button: the full report's address |

`footer=` and `source=` given to `from_markdown` win over the front matter, and so does
`formatting=` (`render --theme`) over `theme:` and `accent:`. A theme file's `logo` goes on the
title slide when the front matter names none.

## Slides

The same rules as {doc}`Markdown with Python <decks>`:

| In the Markdown | On the slides |
| --- | --- |
| `# Heading` | A {class}`~briefing.deck.Section` slide, numbered as the agenda numbers it |
| `## Heading` | Starts a slide with that title; `{#name}` or `{#auto}` names it |
| `---` on its own line | Starts a slide that keeps the title |
| `Source: …` alone on a line | This slide's source line, in place of the front matter's |

Headings and `---` lines inside a code fence stay code.

## Blocks

| In the Markdown | On the slide |
| --- | --- |
| Text, lists, quotes | {class}`~briefing.Text`, Markdown as everywhere |
| A pipe table | A {class}`~briefing.Table` that keeps the `:--`, `:-:` and `--:` alignment; numbers line up on the right |
| ```` ```chart bar ```` and its rows (see {ref}`charts <md-charts>`) | A {class}`~briefing.Plot`, drawn with Plotly in the deck's theme |
| `::: kpis`, one `label \| value \| change` line per number | A row of {class}`~briefing.BigNumber`s |
| `::: number`: a label, `value \| change`, then a line of context | One {class}`~briefing.BigNumber`, extra large |
| `::: message`: a sentence, then an optional line | A {class}`~briefing.deck.KeyMessage` slide |
| `::: agenda`, optionally `current: 2` | An {class}`~briefing.deck.Agenda` slide |
| `::: closing`: a title, a note, a contact | A {class}`~briefing.deck.Closing` slide |
| `::: takeaway` right after a chart or a table | A {class}`~briefing.Card` beside it, in a {class}`~briefing.Group` with `widths=[2, 1]`; `::: takeaway Title` gives the card a title |
| `::: columns`, its parts split by `+++` lines | A {class}`~briefing.Group` of two or three columns |
| `::: compare`: two parts, each starting with a `### Heading` | Two {class}`~briefing.Card`s side by side |
| `::: steps`: a list, the current step ending with ` *` | {class}`~briefing.Steps`; `- Pilot \| 5% of traffic` adds a note |
| `::: timeline`: `when: what` lines, and `now: <when>` | {class}`~briefing.Timeline`, the marker at that milestone (or at a position such as `2.5`) |
| `![alt](picture.png "caption")` alone on its line | An {class}`~briefing.Image`, the file next to the Markdown file |
| `::: block <name>` … `:::` | A block given from Python, as `blocks={name: ...}` |

**The arrow of a number** comes from its change's sign: `+4%` points up, `-11.4%` down, and a
change without a sign (or `0%`) has no arrow. A rise is good news unless `(lower is better)`
follows the change, as for churn: `Churn | 3.1% | -0.4 pt (lower is better)` is a green
arrow down. Leave the change empty when there is none: `Orders | 130 |`.

```markdown
::: number
Conversion
12.4% | +1.2 pt
Treatment against control, 4 weeks.
:::
```

(md-charts)=
## Charts

A ```` ```chart <kind> ```` fence holds CSV rows, the first being the header, then optional
`key: value` lines. Numbers may be written as people write them, `5,020`, `"$2,430"` or `12%`
(quote a cell that holds a comma); a column whose cells share a `$` or a `%` keeps it on its
axis.

````markdown
```chart line
month, revenue, orders
Oct, 5020, 120
Nov, 7380, 160
Dec, 6600, 130
y: revenue
highlight: Nov
```
````

| Kind | Draws |
| --- | --- |
| `bar` | Bars, one per row, grouped when there are several y columns |
| `line` | A line per y column |
| `area` | A filled line per y column, stacked when there are several |
| `scatter` | A dot per row, x and y both numbers |

| Line | What it does |
| --- | --- |
| `x:` | The column along the bottom: the first by default |
| `y:` | The columns to draw, split by commas: all but x by default |
| `highlight:` | The values of x (or the y columns) to draw in the accent colour, the rest in a light tint: highlight the key value, grey out the rest |
| `data:` | Instead of rows: a CSV or Parquet file next to the Markdown file, or a table passed as `python -m briefing render q4.md --data sales=sales.csv` (or `bf.deck.from_markdown(path, data={"sales": df})`) |

The chart takes the deck's theme (`accent:` in the front matter) and, on a slide, the slide's
font sizes. Plotly draws it: `pip install "briefing[charts]"`. A row with the wrong number of
values, a `y:` column of text, or a `data:` file that isn't there is an error at its line.

## Layouts

A column, a side of a comparison and a takeaway hold Markdown of their own: text, a table, a
picture, or a directive such as `::: kpis`.

```{briefing-example}
:title: Layout directives in a Markdown deck
:height: 420

import briefing as bf

slides = """---
footer: Sales analytics · Internal
source: Sales sample, 2025
---

## South fell more than any other region

| Region | November | December |
|--------|---------:|---------:|
| South  | $2,430   | $1,950   |
| East   | $1,416   | $1,220   |
| West   | $1,300   | $1,250   |

::: takeaway What it means
- South drove the fall
- West held up
:::

## Build or buy

::: compare
### Build
- Six months
- Our own data

### Buy
- Six weeks
- A licence a year
:::

## Where we stand

::: columns
**Revenue** fell 11% in December, as every year.
+++
::: kpis
Orders | 130 | -10.3%
:::
+++
January usually recovers.
:::

## The rollout

::: steps
- Pilot | 5% of traffic
- Two regions *
- Everywhere
:::

## The plan

::: timeline
Sep: Kick-off
Oct: Design
Jan: Pilot
Mar: Rollout
now: Oct
:::
"""
bf.deck.save(bf.deck.from_markdown(slides), "layouts.html", name="Layouts")
```

(markdown-as-report)=
## As a report

The same file makes a report: `output: report` in the front matter, or `--as report` on the
command line, which wins over it. From Python, {func}`bf.from_markdown <briefing.from_markdown>`
reads it as a report, as {func}`bf.deck.from_markdown <briefing.deck.from_markdown>` reads it
as a deck.

```bash
python -m briefing validate q4.md --as report   # the report's rules, below
python -m briefing render q4.md --as report     # writes q4.html, a report
```

| Markdown | In a deck | In a report |
| --- | --- | --- |
| Front matter | The title slide | The report's title and header (`subtitle`, `by`, `date`, `logo`), its footer and theme |
| `#` | A section slide | A heading; with `pages: true`, a page |
| `##` | A slide | A heading, and the blocks under it |
| `---` | A new slide, with the same title | A rule |
| `Source: …`, `source:` | The slide's source line | The caption of the section's charts and tables |
| `::: message` | A key message slide | A callout (an `Alert`) |
| `::: number`, `::: kpis` | Numbers on the slide | The same numbers |
| `::: agenda`, `::: closing` | Their slides | Left out, with a note from `validate` (`left-out`) |
| `::: takeaway`, `columns`, `compare` | Side by side | Side by side |
| `::: steps`, `::: timeline` | Drawn | Drawn |
| Charts, tables, pictures | On the slide | In the report |

````{briefing-example}
:title: The same file as a report
:height: 700

import briefing as bf

q4 = """---
title: Q4 review
subtitle: Revenue and what's next
by: Data team · 12 Dec 2026
source: Sales sample, 2025
---

## Revenue fell 11% in December

::: kpis
Revenue   | $6,600 | -11.4%
Orders    | 130    | -10.3%
Customers | 95     | -13.6%
:::

## November was the year's best month

```chart bar
month, revenue
Oct, 5020
Nov, 7380
Dec, 6600
highlight: Nov
```

::: takeaway
- Every region fell in December
- January usually recovers
:::

::: message
Churn drops 30% after the onboarding redesign
12 weeks, 48,000 users
:::
"""
bf.save(bf.from_markdown(q4), "q4-report.html")
````

A report is read, not presented, so `validate` checks it against rules of its own, as
warnings pointed at their line:

| Code | The report… | What to do |
| --- | --- | --- |
| `answer-first` | opens with something other than its answer | Open with a heading that states what was found, or with `::: kpis`, `::: number` or `::: message` |
| `label-heading` | has a `##` heading that names a topic ("Overview", "Revenue") | Say what was found: "Revenue fell 11% in December" |
| `missing-source` | shows a chart or a table with no source from its section (`Source: …`) or the front matter (`source:`) | Give its source |
| `long-table` | holds a table of more than 20 rows | Give it as a `DataTable` (sortable and paged), or keep the rows that make the point |
| `left-out` | holds `::: agenda` or `::: closing`, which only a deck shows | Leave it, for the deck; or drop it |

(markdown-as-email)=
## As an email

The same file makes an email digest too: `output: email`, or `--as email`. `render` writes a
preview to open in a browser (`q4.html`) and the message itself (`q4.eml`), to open in a mail
app and send; its subject is the front matter's `title`. From Python,
{func}`bf.email.from_markdown <briefing.email.from_markdown>` reads the file as a
{class}`~briefing.email.Digest`. A chart in an email is a picture, drawn with Matplotlib, so
`pip install "briefing[charts]"` covers it too.

```bash
python -m briefing validate q4.md --as email   # the email's rules, below
python -m briefing render q4.md --as email     # writes q4.html and q4.eml
```

| Markdown | In an email |
| --- | --- |
| Front matter | The first heading (`title`, `subtitle`, `by`, `date`) and the subject; `link` is the "Open the full report" button, `footer` the footer |
| `#`, `##` | A heading |
| `---` | A rule |
| `Source: …`, `source:` | The caption of the section's charts and tables |
| `::: message` | A short paragraph, its sentence in bold |
| `::: number`, `::: kpis` | The same numbers |
| `::: takeaway`, `columns`, `compare` | Their parts one after another |
| Charts | A Matplotlib picture, in the theme's colours |
| Tables | A table of its first 30 rows |
| Pictures, `::: steps`, `::: timeline`, `::: agenda`, `::: closing` | Left out: mail apps can't show them (`left-out`) |

A slot (`::: block <name>`) holds only what an email shows: `Text`, `BigNumber`, `Alert`,
`Group`, `Plot`, and a `Table` of up to 30 rows; anything else is an error naming the slot.
`validate` checks an email against its own rules:

| Code | The email… | What to do |
| --- | --- | --- |
| `long-email` | holds more than about 200 words | Keep the answer and the numbers; the full report has the rest |
| `missing-link` | has no `link:` to the full report | Add `link: https://…` to the front matter |
| `long-subject` | has a title (its subject) of more than 60 characters | Say the point in fewer: mail apps cut the rest |
| `long-table` | holds a table of more than 30 rows | Keep the rows that make the point; the email shows the first 30 |
| `left-out` | holds something an email can't show | Leave it, for the deck or the report; or drop it |

## Escaping

Titles, numbers, table cells and the front matter are shown as text: `<b>` in them is shown,
never run. The text of a slide is Markdown, as in {class}`~briefing.Text`, so raw HTML in it
passes through as it does there.

## Errors and `validate`

A problem in the file is an error that names its line: `q4.md:12: there is no directive
'::: kpi'. Did you mean 'kpis'?`. `python -m briefing validate q4.md` reports the same
problems without raising, each with a code a script can act on (see {doc}`json`), and then
the rules of {doc}`slide-layouts` as warnings, each pointed at the line its slide starts on:

| Code | The slide… | What to do |
| --- | --- | --- |
| `long-slide` | holds more than about 120 words of text | Shorten it, or split it over two slides |
| `missing-source` | shows a chart, a table or numbers, with no source from the slide (`Source: …`) or the front matter (`source:`) | Give its source |
| `long-table` | holds a table of more than 7 rows | Keep the rows that make the point; the whole table goes in the appendix |
| `long-title` | has a title of more than 12 words | Say the point in fewer words, the rest on the slide |

```text
error unknown-directive at q4.md:12: there is no directive '::: kpi'. Did you mean 'kpis'? …
warning long-slide at q4.md:5: Slide 2 ('Long') holds 400 words of text; …
warning missing-source at q4.md:18: Slide 4 ('Numbers') shows numbers but cites no source. …
```

`render` stops on the first error and writes nothing; it renders a deck with warnings. The
same rules apply to any deck `validate` checks, written in Python or JSON. A report has its
rules too: see {ref}`markdown-as-report`.
