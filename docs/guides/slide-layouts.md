# Slide layouts

A deck needs about 18 layouts: a cover, an agenda and dividers, a few kinds of content slide,
the data slides, and a closing. Here is each one in briefing: what it's for, its code, and how
to design it. The deck below has them all. It is the {doc}`../gallery/slide-layouts`
template, so you can copy it whole:

```bash
python -m briefing new my-deck --template slide-layouts
```

```{briefing-template} slide-layouts
:preview:
:height: 560
```

Press `O` in the deck to see every slide. In Markdown ({doc}`decks`, "Write it in Markdown"),
a `# Heading` makes a section divider, a `## Heading` a content slide, and each special slide
comes in through a `::: block` slot.

## Rules for every layout

- **Grid and margins:** every slide has the same margins and the title in the same place, so
  nothing shifts from one slide to the next. briefing does it for you.
- **Footer:** the slide number, `Deck(footer=)` for a note such as "Internal", and
  `source=` for where the data comes from. Data audiences expect a source.
- **Type:** a title, body text, captions, and an extra-large size for a big number. No more.
- **Colour:** one accent colour for what matters, grey for context. `bf.Formatting.from_accent`
  makes the theme from it ({doc}`theming`).
- **Placeholders:** each layout is a constructor or a block, and its arguments are what goes
  on it. Content lines up because you never place it by hand.

## Opening and navigation

### 1. Cover

Opens the deck and sets its look: the title, a subtitle, who and when, a logo.

```python
bf.deck.Cover("Q4 review", subtitle="Revenue and what's next", by="Sales analytics",
              date="December 2026", logo="logo.png")
```

The most on-brand slide: the accent colour, or a full-bleed picture with `image=`. The title
stays left-aligned in large type. Keep it uncluttered.

### 2. Agenda

Shows how the talk is built: the deck's sections, numbered.

```python
bf.deck.Agenda()            # after the cover
bf.deck.Agenda(current=2)   # between sections: the second one is marked
```

It lists the deck's `Section` slides for you, each a link to its slide. Keep section names
short. Place it again between sections, with `current=`, to show how far the talk has come.

### 3. Section divider

Starts a part of the talk: its number and title, and an optional line.

```python
bf.deck.Section("Where we are", note="Revenue through Q3")
```

Sections are numbered 1, 2, 3… in turn, as the agenda numbers them; `number=` sets one by hand
and `number=False` leaves the block empty.

A block of the accent colour and very little text: the change of colour tells people a new
part is starting.

## Core content

### 4. Title + content

The default slide: a title and one body, such as bullets, a paragraph or a picture.

```python
bf.deck.Slide(bf.Text("""
    - One title, one body.
    - Three to five bullets at most.
"""), title="Title + content")
```

Short content grows to fill the slide; long content shrinks, then shows "Doesn't fit"
({doc}`decks`, "Size and fit").

### 5. Two columns

Two related things side by side: words beside a chart, or a chart beside a picture.

```python
bf.deck.Slide(bf.Group(bf.Text(points), bf.Plot(fig), columns=2), title="Two columns")
```

Keep both columns the same width, and their tops aligned.

### 6. Comparison

Two options or states, side by side: A against B, before and after, baseline and model.

```python
bf.deck.Slide(bf.Group(bf.Card(before, title="Q3 2025"), bf.Card(after, title="Q4 2025"), columns=2),
              title="Q3 against Q4")
```

Each side has its own heading, the card's title. Keep the two sides balanced: the same
things, in the same order.

### 7. Key message

The one point to remember, in a sentence.

```python
bf.deck.KeyMessage("Churn drops 30% after the onboarding redesign", note="12 weeks, 48,000 users")
```

Large type, centred, with space around it: no bullets and no pictures. `note=` is one line of
evidence.

## Data slides

### 8. Big number

A single headline metric.

```python
bf.deck.Slide(bf.BigNumber("Revenue", 19_076, prev_value=10_159, format="${:,.0f}"),
              "Against Q3 2025, from the order lines.", title="Revenue grew 88%")
```

A `BigNumber` alone on a slide, or with one line of text, takes an extra-large size in the
accent colour. Always give the context: the comparison, the period, the source.

### 9. KPI row

A snapshot of three or four metrics.

```python
bf.deck.Slide(bf.Group(revenue, orders, average_order, customers, columns=4), title="Q4 at a glance")
```

Tiles of the same size, with the same number format. Each change has an arrow as well as a
colour, so it doesn't rely on colour alone.

### 10. Chart + takeaway

The main slide for a result: a chart on two thirds, and two or three short points beside it.

```python
bf.deck.Slide(bf.Group(bf.Plot(fig), bf.Card(points, title="What it shows"), columns=2, widths=[2, 1]),
              title="Q4 was the year's strongest quarter")
```

The title states the conclusion ("Churn drops 30% after the redesign"), not the topic
("Churn chart"). Colour the series that matters and grey the rest. The card stretches to the
chart's height.

### 11. Full-width chart

A dense or detailed chart: a time series, a distribution, feature importance.

```python
bf.deck.Slide(bf.Plot(fig), title="Revenue, day by day", source="Order lines, 2025")
```

A chart alone on a slide grows to fill it. Label lines directly rather than with a legend,
and drop gridlines you don't need.

### 12. Table

Exact values that people need to compare.

```python
bf.deck.Slide(bf.Table(top_products, caption="The seven products that brought in the most."),
              title="Headphones brought in the most")
```

About seven rows: put longer tables in the appendix. Give numbers the same decimals, and
highlight the row that matters, with a pandas `Styler` ({doc}`tables`).

### 13. Process

How something works or was made, as three to five steps.

```python
bf.Steps(["Data", "Features", "Model", ("Output", "a score per user")], current=4)
```

Equal boxes joined by arrows; `current=` highlights the step you are talking about
({doc}`text`, "Processes and timelines").

### 14. Timeline

Phases, milestones or next steps over time.

```python
bf.Timeline([("Jan", "Q4 close"), ("Feb", "Pricing test"), ("Apr", "South warehouse")], now=1.5)
```

Milestones are evenly spaced. `now=` marks those done and puts "Today" between two of them.

### 15. Title only

A title, and the rest of the slide for what no block draws: a custom diagram, a screenshot.

```python
bf.deck.Slide(bf.Image("dashboard.png"), title="The new dashboard")
bf.deck.Slide(bf.HTML(matrix), title="Where to start")   # HTML of your own
```

Keep the same margins as the other slides. A slide with only a title and nothing else is a
section slide, so give it its content.

## Closing

### 16. Closing

Ends the talk: "Questions?", the next step, a contact.

```python
bf.deck.Closing("Questions?", note="Next step: a pilot in January", contact="data-team@example.com")
```

It has the cover's look, so the deck feels finished.

## More layouts

### Blank

A slide without a title, for content that needs all the room.

```python
bf.deck.Slide(bf.Plot(fig))
```

The footer and the slide number stay, so it still belongs to the deck.

### Appendix divider

Separates backup material from the talk: methods, extra charts, definitions.

```python
bf.deck.Section("Appendix", quiet=True)
```

The section divider in neutral colours. The agenda leaves it out.
