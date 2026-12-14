---
name: weekly-email
description: Turn the week's meeting notes into the Friday update email to the whole team. Use when asked for the weekly email, the Friday update or a summary to send.
compatibility: Requires Python 3.11+ and briefing ("pip install briefing[charts]")
---

# weekly-email

Follow the briefing-email skill: it holds the format, the checks and the rendering. The source
is the same as for the Monday deck; the rules are an email's, so the result is much shorter.

- **The source:** the notes in `notes/` dated this week, and the CSV files in `notes/data/`.
- **The audience:** the whole team, reading on a phone between meetings.
- **The length:** what changed this week in about 150 words: the news in the subject (`title:`,
  under 60 characters), the numbers as `::: kpis`, one chart at most.
- **The rest:** the full report's address goes in `link:`; everything else stays there.
- **The file:** `emails/week-YYYY-WW.md`, with `output: email`.

Never invent a number, a comparison or a source: what the notes don't say stays out, and goes
in the list of what's missing.

When done, check it with `python -m briefing validate emails/week-YYYY-WW.md` and render it
with `python -m briefing render emails/week-YYYY-WW.md`: the `.html` file is the preview to
look at, the `.eml` file the message to send.
