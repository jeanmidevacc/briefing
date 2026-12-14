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
python -m briefing skill --markdown --install            # the three, in .claude/skills/ (--agent: elsewhere)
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

## Where it runs

The same three skills work in every agent that reads the Agent Skills standard; only the folder
it reads them from differs. `--agent` writes them there, in the project (`--dir`, by default
the current folder):

| Agent | Command | Folder |
| --- | --- | --- |
| Claude Code | `python -m briefing skill --markdown --install` | `.claude/skills/` |
| Codex | `python -m briefing skill --markdown --install --agent codex` | `.codex/skills/` |
| Gemini CLI | `python -m briefing skill --markdown --install --agent gemini` | `.gemini/skills/` |
| GitHub Copilot | `python -m briefing skill --markdown --install --agent copilot` | `.github/skills/` |
| Any other | `python -m briefing skill --markdown --install --to path/to/skills` | `path/to/skills/` |

An agent that reads instructions files rather than skills gets the same workflow as a section
to paste into its `AGENTS.md`:

```bash
python -m briefing skill --agents-md >> AGENTS.md
```

What each needs installed: Python 3.11 or later, and `pip install "briefing[charts]"` where it
runs; the PDF also needs Chromium once (`playwright install chromium`, see {doc}`export`).

**What is tested, and how.** CI checks the files and the commands, not an agent: every skill
passes the standard's own checker (`skills-ref`), names no agent and no tool, and every command
in it runs. By hand, the skills have been tried with **Claude Code**: `briefing-deck`, installed
in a fresh project, turned a page of notes with three gaps into a deck, listed the gaps rather
than filling them, and fixed the one error `validate` found. Tried them with another agent?
[Open an issue](https://github.com/jeanmidevacc/briefing/issues) and say how it went.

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
