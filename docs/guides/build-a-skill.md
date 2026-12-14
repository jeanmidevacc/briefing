# Build a skill on briefing

A skill tells an agent how to do one job. briefing ships three, one per output, that turn a
source (a report, notes or data) into one Markdown file, check it and render it:

| Skill | Makes | Its rules |
| --- | --- | --- |
| `briefing-deck` | A slide deck for a talk, and its PDF | About 120 words a slide, titles that state findings, a source on data slides, tables of 7 rows |
| `briefing-report` | A report to read, and its PDF | The answer first, headings that state findings, a source for each chart and table |
| `briefing-email` | An email to send: a preview and a `.eml` | About 200 words, a subject under 60 characters, a link to the full report |

They follow the [Agent Skills](https://agentskills.io/specification) standard (a `SKILL.md`
with a `name`, a `description` and a `compatibility` line) and name no agent: every step is a
`python -m briefing` command, so any agent that reads skills and has a shell can follow them.
Quality comes from `validate`, not from the model, so every agent meets the same rules.

## Install them

```bash
pip install "briefing[charts]"
python -m briefing skill --markdown --install            # the three, in .claude/skills/
python -m briefing skill --markdown --as deck --install  # only briefing-deck
python -m briefing skill --markdown --as deck            # print it
```

Each skill holds the workflow and nothing else. The format and its rules live in briefing
itself, and each skill reads them from the version installed, every time:

```bash
python -m briefing reference --markdown --as deck     # or report, or email
```

That reference is the format alone, as that output makes it: the front matter, the structure,
every directive, the charts, that output's rules as `validate` gives them, and a complete
example. The format itself is in {doc}`markdown-deck`.

## The skills

Every skill has the same eight steps; the outline and the end change with the output. Step 3
is the one that matters most: **a skill never invents a number, a comparison or a source.**
What the source doesn't say stays out, and the skill ends by listing what was missing.

`briefing-deck`, as `python -m briefing skill --markdown --as deck` writes it:

```{briefing-skill} deck
```

`briefing-report` and `briefing-email` differ in their description, their outline and their
last step:

```{briefing-skill} report
```

```{briefing-skill} email
```

A source that says who the result is for, states its findings and gives each number with its
comparison makes a better result: {doc}`sources` says what to put in one.

## Your own skill on top

A skill of your own says what the briefing skill can't know: which source to read, who the
audience is, how long the result should be, and where the file goes. It leaves the format, the
checks and the rendering to the briefing skill it names. Put it next to the briefing skills
(`.claude/skills/notes-to-deck/SKILL.md`, the folder named as the skill).

A skill that serves several outputs chooses one from the context: a talk is a deck, something
to read is a report, something to send is an email. Then it follows that output's skill.

### notes-to-deck: notes into a talk

The week's notes into the Monday deck: the source, the audience and the length, and nothing
about the format.

```{literalinclude} ../skills/notes-to-deck/SKILL.md
:language: markdown
```

### weekly-email: the same notes, an email's rules

The same notes into the Friday email. The source is the same; the output, and so the rules,
change: a subject, about 150 words, a link to the full report.

```{literalinclude} ../skills/weekly-email/SKILL.md
:language: markdown
```

### report-to-deck: a report's numbers, kept

A briefing report into a deck. The report's JSON (`bf.to_spec`) holds every number, so the
skill copies them rather than retyping them, and keeps the report's findings and sources.

```{literalinclude} ../skills/report-to-deck/SKILL.md
:language: markdown
```
