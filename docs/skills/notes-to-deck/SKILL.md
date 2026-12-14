---
name: notes-to-deck
description: Turn the week's meeting notes into the 10-minute deck for the Monday review. Use when asked for the Monday deck, or for slides from the week's notes.
compatibility: Requires Python 3.11+ and briefing ("pip install briefing[charts]")
---

# notes-to-deck

Follow the briefing-deck skill: it holds the format, the checks and the rendering. This skill
adds what briefing-deck can't know.

- **The source:** the notes in `notes/` dated this week, and the CSV files in `notes/data/`
  for the numbers. A chart reads its CSV with `data: notes/data/<file>.csv`.
- **The audience:** the leadership team. They decide; they don't need the method.
- **The length:** a 10-minute talk, about 8 slides. The decision asked for comes first, as a
  `::: message`; the numbers behind it follow, one finding per slide.
- **The file:** `decks/monday-YYYY-MM-DD.md`, with `output: deck`, `theme: corporate` and
  `footer: Weekly review · Internal` in its front matter.

Never invent a number, a comparison or a source: a number the notes don't give stays out of
the deck, and goes in the list of what's missing.

When done, check it with `python -m briefing validate decks/monday-YYYY-MM-DD.md` and render
it with `python -m briefing render decks/monday-YYYY-MM-DD.md`, as briefing-deck says.
