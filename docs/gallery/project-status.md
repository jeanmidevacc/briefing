# Project status update

Where a project stands, as slides: each workstream's status as chips and a table, the
milestones on a timeline with "Today" between the last one reached and the next, the risks
in cards, and what the team needs. Its rows are written in `load()`, to edit each week.

```{briefing-template} project-status
:height: 560
```

Press `O` in the preview to see every slide, and the arrow keys to move between them.

## What to change

- **The data:** `load()` returns three tables, written row by row: `workstreams`,
  `milestones` and `risks`. Edit them each week, or read them from a spreadsheet or your
  tracker's export.
- **The day:** `UPDATED` is the day of the update. It decides which milestones are done and
  where "Today" sits.
- **The statuses:** `STATUS` names each status and its chip's colour.
- **The words:** the asks are in `deck.md`, or in the last `bf.Text` of the Python variant.
- **The look:** `THEME`, a theme from one brand colour ({doc}`../guides/theming`).

It needs no chart library: `bf.Timeline` and the cards are drawn in HTML.
