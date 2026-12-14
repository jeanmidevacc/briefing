# Build your own skill

briefing's three skills ({doc}`../agent-skills/skills`) know the format, the rules and the
commands. They can't know your work: which source to read, who reads the result, how long it
should be, where the file goes. A skill of your own says that, and leaves the rest to the
briefing skill it names, so it stays a few lines long and follows briefing as it changes.

## Point it at the right briefing skill

- **Name it in the workflow:** "Follow the briefing-deck skill" for a talk, `briefing-report`
  for something to read, `briefing-email` for something to send. A skill that serves several
  outputs chooses one from the context, then follows that output's skill.
- **Say what only you know:** the source and where it lives, the audience, the length (a
  10-minute talk, about 150 words), the theme, and where to save the result.
- **Leave the rest out:** the format, the rules and the commands live in briefing; a skill that
  repeats them goes stale when briefing changes.
- **Keep the rule:** never ask it to fill a gap. What the source doesn't hold stays out, and the
  briefing skill lists it.

Put it next to the briefing skills, in a folder named as the skill
(`.claude/skills/notes-to-deck/SKILL.md`, or the agent's own folder: {doc}`../agent-skills/where-it-runs`),
with a `name` and a `description` that says when to use it, as the
[Agent Skills](https://agentskills.io/specification) standard asks. The three below are ready to copy.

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
