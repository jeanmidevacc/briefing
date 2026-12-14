# Writing a source briefing can transform

A skill can only summarise what its source says. The [briefing skills](build-a-skill.md) turn a
report, notes or data into a deck, a report or an email, and they never invent a number, a
comparison or a source: what the source doesn't hold stays out, and the skill lists it as
missing. So the source decides how good the result can be.

This page is for the people who write a source, and for the skills that read one. Skills read
the same guidelines, short, from the version installed:

```bash
python -m briefing reference --source
```

## Purpose first

Open with a few lines that say who the result is for, what they should decide or know, and how
long it should be. A skill can't guess any of these, and each changes the result: a 10-minute
talk to the leadership team isn't a one-page email to the whole team.

```markdown
**For:** the leadership team
**To decide:** whether to hold the January budget
**Length:** a 10-minute talk
```

## The conclusion first

Say the conclusion first, then give each finding a heading that states it. A skill turns
those headings into slide titles and report headings, and a heading that names a topic
("Revenue") leaves it nothing to say.

| Rather than | Write |
| --- | --- |
| `## Revenue` | `## Revenue fell 11% in December` |
| `## Regions` | `## South fell more than any other region` |

## Numbers with their comparison, period and unit

A number means something against another: last month, the target, the control group. Give it
with its period and its unit, and with what it is compared to. A skill copies it as it is
written; it won't work out a comparison the source doesn't give.

| Rather than | Write |
| --- | --- |
| Revenue went down. | $6,600 in December, -11.4% on November ($7,450). |
| Churn improved. | Churn: 3.1% in Q4, -0.4 pt on Q3. |

## Data as data

Put data in a Markdown table, or in a CSV file next to the notes, not in a screenshot of a
chart, nor only inside sentences. A skill can chart a table; it can't read a picture. Say under
each where it comes from and when it was taken:

```markdown
| Month | Revenue |
|-------|--------:|
| Nov   | $7,450  |
| Dec   | $6,600  |

Source: sales ledger, exported 2 January 2027.
```

## Named parts a skill recognises

Some parts of a source have a place in every output. Give them these headings, and a skill
knows what to do with them:

| Heading | In a deck | In a report | In an email |
| --- | --- | --- | --- |
| `## Decision` | A key message slide | A callout | A short paragraph, in bold |
| `## Next steps` | Steps, or the closing slide | Steps | A list |
| `## Risks`, `## Asks` | A slide of their own | A section of their own | A short list, or left to the full report |
| `## Glossary` | The appendix | The last section | Left to the full report |

## What to leave out

Leave out what a reader wouldn't compare or couldn't read: raw logs, long tables nobody looks
through (link to them instead), and pictures of charts, which a skill can't redraw. Give the
numbers the chart was drawn from, and it draws it again.

## A briefing report as the source

A report made with briefing is a good source already: its JSON (`bf.to_spec`) holds every
number. Make it easy to present: captions and headings that state findings, and names on the
blocks (`name="revenue"`), so a skill such as the `report-to-deck` example keeps the report's
numbers rather than retyping them.

## A skeleton to copy

`python -m briefing new my-notes --template source-notes` writes `my-notes/notes.md` with every
part above, filled with an example to replace (`--title` sets its first heading):

```{literalinclude} ../../src/briefing/sources/notes.md
:language: markdown
```

## What a skill does with it

Before outlining, each briefing skill reads the source, checks it against
`python -m briefing reference --source`, and lists in its reply what's missing:

- who it's for, what they should decide or know, and how long the result should be;
- a number without its period, its unit or its comparison;
- a claim without the number behind it;
- data without where it comes from or when it was taken.

It never invents a number, a comparison or a source to fill a gap. What isn't in the source
stays out of the result, or the skill asks for it.
