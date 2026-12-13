# Slide decks

A deck puts briefing's blocks on slides, for a meeting or to send round: one
self-contained HTML file in the report's theme, or a PDF with one slide per page. A deck
runs in the browser like a report, so every block keeps what it does there: charts stay
interactive, tables sort and search, tabs switch.

```{briefing-example}
:title: A deck of four slides

import numpy as np
import pandas as pd
import plotly.express as px
import briefing as bf

months = pd.date_range("2026-01-01", periods=9, freq="MS")
revenue = pd.DataFrame({"month": months, "revenue": 3.6 + np.arange(9) * 0.08 + np.sin(np.arange(9)) * 0.05})
regions = pd.DataFrame({"region": ["North", "South", "East", "West"], "revenue": [1.42, 0.96, 1.21, 0.61]})
theme = bf.Formatting.from_accent("#0f766e")
chart = px.line(revenue, x="month", y="revenue", markers=True, labels={"revenue": "Revenue ($M)", "month": ""},
                template=theme.plotly_template())
chart.update_layout(margin=dict(l=10, r=10, t=10, b=10))  # the chart fills its slide

deck = bf.deck.Deck(
    bf.deck.Slide(title="Q3 review: sales and operations"),
    bf.deck.Slide(
        bf.Text("Revenue grew in **every** region; the West is still the smallest."),
        bf.Group(
            bf.BigNumber("Revenue", 4.2e6, prev_value=3.9e6, format="${:,.0f}"),
            bf.BigNumber("Orders", 8421, prev_value=8180, format="{:,}"),
            bf.BigNumber("Margin", 0.31, prev_value=0.33, format="{:.0%}"),
            columns=3,
        ),
        title="Summary",
        name="summary",
    ),
    bf.deck.Slide(bf.Plot(chart), title="Revenue by month"),
    bf.deck.Slide(bf.DataTable(regions, formats={"revenue": "${:.2f}M"}), title="By region"),
    footer="Sales analytics",
)
bf.deck.save(deck, "q3-review.html", name="Q3 review", formatting=theme)
```

Click the deck, then use the arrow keys. `O` shows every slide; `F` goes full screen. The
theme is a report's (see the theming guide), and `theme.plotly_template()` puts the chart in it.

{doc}`slide-layouts` shows every layout a deck needs, from the cover to the appendix, with its
code. To start from a whole deck, the {doc}`../gallery/index` has six deck templates: a
quarterly review, a project status update, experiment results, a model review, five
findings, and every layout.

## Slides

A {class}`~briefing.deck.Deck` holds {class}`~briefing.deck.Slide` objects, in order. A
slide holds any block but a `Page`, stacked top to bottom as in a report, under an
optional `title` (inline Markdown, as in captions). Strings become `Text` and dataframes
`DataTable`, as in a report.

- **Layout** uses the blocks that already do it: `Group` for columns, `Select` for tabs,
  `Card` for framed boxes. A slide's one layout option is `align` (see below).
- **A section slide** has a title and no blocks: the title shows large, alone.
- **A title slide** holds only a `Banner`: the banner fills the slide.
- **The footer** (`Deck(footer=...)`) goes on every slide, before "Made with briefing" and
  the slide's number.
- **A source line** starts the footer with "Source: …": `Slide(..., source="Sales sample,
  2025")` for one slide, `Deck(..., source=...)` for every slide that holds blocks. Data
  audiences expect one on every chart. It takes inline Markdown, so it can be a link. It is
  drawn in the text colour, the rest of the footer muted; a long one wraps to two lines, then
  ends with "…", its whole text in a tooltip.

## Special slides

Some slides aren't a title over blocks. Each has a constructor in `bf.deck` whose arguments
are what goes on it, and a deck takes it wherever it takes a `Slide`:

| Slide | What it's for | Looks |
| --- | --- | --- |
| {class}`~briefing.deck.Cover` | opens the deck: title, subtitle, who and when, a logo | the accent colour, or a full-bleed `image=` |
| {class}`~briefing.deck.Agenda` | how the talk is built: the deck's sections, numbered | each a link to its slide; `current=` marks one |
| {class}`~briefing.deck.Section` | starts a part of the talk: its number, title and a line | a block of the accent colour beside the title |
| `Section(..., quiet=True)` | the appendix divider | the same in neutral colours |
| {class}`~briefing.deck.KeyMessage` | the one point to remember, with its evidence | one sentence, large and centred |
| {class}`~briefing.deck.Closing` | ends the talk: "Questions?", the next step, a contact | the cover's look |

```{briefing-example}
:title: A deck's special slides

import briefing as bf

conversion = bf.BigNumber("Conversion", 0.124, prev_value=0.112, format="{:.1%}", change_as="points")
deck = bf.deck.Deck(
    bf.deck.Cover("Q4 review: revenue and what's next", subtitle="Sales analytics",
                  by="A. Martin, Data team", date="12 Dec 2026"),
    bf.deck.Agenda(),
    bf.deck.Section("Where we are", note="Revenue through Q3"),
    bf.deck.KeyMessage("Churn drops 30% after the onboarding redesign", note="12 weeks, 48,000 users"),
    bf.deck.Agenda(current=2),
    bf.deck.Section("What's next", note="The checkout, everywhere"),
    bf.deck.Slide(conversion, "Treatment against control, Q3 A/B test.", title="The new checkout converts better"),
    bf.deck.Section("Appendix", quiet=True),
    bf.deck.Closing("Questions?", note="Next step: a pilot in January", contact="data-team@example.com"),
    footer="Sales analytics",
)
bf.deck.save(deck, "special-slides.html", name="Special slides")
```

- **On the accent colour,** text is white or dark, whichever contrasts more with the theme's
  `accent_color`, so it reads at 4.5:1 or more. On a picture, the picture is darkened under
  white text, which reads over any picture.
- **A big number:** a `BigNumber` alone on a slide, or with one line of text, takes an
  extra-large size in the accent colour, its comparison as the line of context. With more
  around it, it keeps its tile.
- **Sections are numbered** 1, 2, 3… in turn, and **the agenda** lists them, but the quiet ones
  (the appendix), with the same numbers. `number=` sets a section's number by hand, and
  `number=False` leaves its block empty. Place the agenda by hand: after the cover, and again
  between sections with `current=` to show how far the talk has come.
- A plain `Slide` with a title and no blocks is still a section slide, and one holding only
  a `Banner` a title slide.

## Size and fit

Every slide is drawn at 1280 × 720 pixels (16:9) and scaled to the window, so a chart
gets the same space on a laptop and on a projector. Text is larger than in a report, to
read from the back of a room.

Python can't measure rendered text, so the deck fits what each slide holds in the
browser, so that the content fills the room under the title:

1. **Short content grows,** up to 1.5 times its size, until it fills about 85% of the room,
   and the room left is split above and below it. A row of `BigNumber`s grows no further
   than lets every value keep its size on one line.
2. **A chart alone on a slide takes the room left** (a Plotly chart: other charts grow
   with the text), its caption still under it. Text or a `Card` beside it in a `Group`
   grows as short text does, in its own column, and the chart is as tall as the row.
3. **Content too tall for its slide shrinks,** keeping the slide's width, down to 70%.
4. Below that, the slide scrolls and shows a "Doesn't fit" mark, so nothing is cut
   without anyone noticing. Split the slide in two.

On a slide, a Plotly chart's text is drawn at slide sizes: ticks and legend at 14 px, axis
titles at 16 px, where the figure (or its template) sets no size of its own.

`Slide(..., align="top")` keeps a slide's content at its size and at the top, for a slide
meant to be read from the top down, such as a long list or a table to scan. Printing, the
PDF and the images show each slide as the browser fits it.

In Python, a slide with more than about 120 words of text warns, naming the slide. A
`DataTable` on a slide shows 10 rows a page.

## Moving around

| Key | Does |
| --- | --- |
| → ↓ Space Page Down | Next slide |
| ← ↑ Shift+Space Page Up | Previous slide |
| Home, End | First, last slide |
| O | Every slide; click one (or Enter) to go there, Esc to leave |
| F | Full screen |

The buttons at the bottom do the same and fade out while the mouse rests; on a touch
screen, swipe. Keys typed into a search box or a tab list stay theirs.

The address bar holds the slide's number (`q3-review.html#3`), so a link opens a slide.
A slide's `name` is its link too (`#summary`), and it scopes names as a page does: a block
named `margin` in that slide links as `#summary/margin`. See {doc}`links`.

## Printing and PDF

Printing a deck gives one slide per page, each 13.33 × 7.5 inches (the usual 16:9 slide
size), so the browser's "Save as PDF" writes a PDF deck. Each slide prints as it shows: its
chosen tab, its table's page. The same, without a browser at hand
(`pip install "briefing[image]"`, then once `playwright install chromium`):

```python
bf.deck.save_pdf(deck, "q3-review.pdf")                  # every slide
bf.deck.save_image(deck, "q3.png")                       # q3_01.png, q3_02.png, ...
bf.deck.save_image("q3-review.html", "cover.webp", slide=1)
```

```bash
python -m briefing pdf q3-review.html
python -m briefing image q3-review.html --slide summary -o summary.png
```

A deck isn't exported to PowerPoint: that would need another library and lose everything
interactive.

## Write it in Markdown

A whole deck can be one Markdown file, numbers and tables included, rendered with
`python -m briefing render q4.md`: see {doc}`markdown-deck`. That file can also leave slots for
blocks made in Python.

{func}`~briefing.deck.from_markdown` then writes a deck as an outline: the words in Markdown, Python
supplying the numbers and the blocks. It reads the Markdown as {doc}`bf.from_markdown <markdown>`
reads a report, then its headings make the slides.

| In the Markdown | On the slides |
| --- | --- |
| `# Heading` | A {class}`~briefing.deck.Section` slide |
| `## Heading` | Starts a slide with that title; `{#name}` or `{#auto}` names it |
| `---` on its own line | Starts a slide that keeps the title |
| `{name}`, `{name:spec}` | Filled from `values=`, as `Text(values=)` fills them |
| `::: block <name>` … `:::` | `blocks[name]`: a block, a list of them, or a whole slide |
| A slot holding a slide (`Cover`, `KeyMessage`…) | That slide; the prose after it keeps the title |
| A `Banner` in the first slot | The title slide |

```{briefing-example}
:title: A deck written in Markdown
:height: 420

import briefing as bf

outline = """
::: block cover
:::

# Where we are {#where}

## Revenue grew {growth:.0%} {#revenue}

::: block revenue
[Revenue against last quarter]
:::

All four regions grew; the **West** most.

---

The West opened two stores in August, and {stores} more open in Q4.

## What's next {#next}

::: block plan
[The rollout, step by step]
:::
"""
deck = bf.deck.from_markdown(
    outline,
    values={"growth": 0.12, "stores": 3},
    blocks={
        "cover": bf.deck.Cover("Q3 review", subtitle="Sales analytics", date="Oct 2026"),
        "revenue": bf.BigNumber("Revenue", 4_200_000, prev_value=3_750_000, format="${:,.0f}"),
        "plan": bf.Steps(["Pilot", "Two regions", "Everywhere"], current=1),
    },
    footer="Sales analytics",
)
bf.deck.save(deck, "markdown-deck.html", name="Q3 review")
```

Errors give the line: `deck.md:12: no value for {stores}`, `deck.md:9: no block for the slot
'revenue'`, and a block given but never placed is an error too. The result is an ordinary
`Deck`, to reorder or extend before saving. Headings and `---` lines inside code stay code.

## As JSON

A deck has a JSON form, as a report does: `"slides"` in place of `"blocks"`, each slide
with its own `"title"`, `"name"` and `"blocks"`.

```json
{"briefing": 1, "footer": "Sales analytics", "source": "Sales sample, 2025", "slides": [
  {"title": "Q3 review"},
  {"title": "Summary", "name": "summary", "blocks": [
    {"type": "Text", "text": "Revenue grew in **every** region."}
  ]}
]}
```

`bf.to_spec(deck)` writes it, {func}`briefing.deck.from_spec` reads it, and `bf.validate`
checks it. From the command line, `python -m briefing validate deck.json` checks it and
`python -m briefing render deck.json -o deck.html` builds it.

## From a report (experimental)

```{admonition} Experimental
:class: warning

`bf.deck.from_report` is experimental: what it returns may change in any release, without a
deprecation period. It warns `bf.ExperimentalWarning` once per session; silence it with
`warnings.filterwarnings("ignore", category=bf.ExperimentalWarning)`.
```

`bf.deck.from_report(report)` turns a report into a first draft of a deck: an ordinary
`Deck`, to adjust before saving.

```python
deck = bf.deck.from_report(report, title="Q3 review")   # title=: an opening section slide
del deck.slides[4]                                      # drop, reorder or retitle slides
deck.slides[2].title = "What changed"
bf.deck.save(deck, "q3-deck.html")
```

| In the report | On the slides |
| --- | --- |
| A `Banner` that opens the report | The title slide |
| Each `Page` | Starts a slide titled and named after the page |
| `# Heading` in a `Text` | A section slide |
| `## Heading` in a `Text` | Starts a slide with that title; its `{#name}` names the slide |
| `---` on its own line | Starts a slide that keeps the title |
| Every other block | Stays whole, in order: groups, tabs, tables, charts, lab blocks |

Headings inside code stay code. A slide that holds too much shows it: the deck shrinks it,
then marks it "Doesn't fit", and a slide with more than about 120 words warns. Split it
with a `##` heading or a `---` line in the report, or adjust the deck.

From a build script, `python build_report.py --deck` writes `reports/index-deck.html` next
to the report (see the project guide), and `python -m briefing render report.json --deck
deck.html` does the same from JSON.
