---
name: report-to-deck
description: Turn a briefing report, saved as its JSON, into a deck that presents it, keeping the report's numbers exactly. Use when asked to present a report, or for slides from a report.
compatibility: Requires Python 3.11+ and briefing ("pip install briefing[charts]")
---

# report-to-deck

Follow the briefing-deck skill: it holds the format, the checks and the rendering. The source
here is a briefing report's JSON, `report.json`: the file an agent wrote for
`python -m briefing render report.json`, or what `bf.to_spec(report)` gives in Python.

- **Check the source first:** `python -m briefing validate report.json`. A report that has
  errors isn't one to present.
- **Keep its numbers:** copy each number from the JSON as it is written there: a `BigNumber`'s
  `value` and `change`, a table's cells, a chart's rows. Never retype or round them.
- **Keep its findings:** its headings and captions state them; they make the slide titles.
- **Keep its sources:** each caption's source becomes the slide's `Source: …` line.
- **The length:** one slide per finding, the report's conclusion first.

Never invent a number, a comparison or a source: what the report doesn't hold stays out of the
deck, and goes in the list of what's missing.
