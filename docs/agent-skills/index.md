# Quick start

An agent that reads skills can write a deck, a report or an email with briefing: it writes one
Markdown file, `validate` checks it against that output's rules, and `render` draws it. briefing
ships the three skills that say how, `briefing-deck`, `briefing-report` and `briefing-email`.
They follow the [Agent Skills](https://agentskills.io/specification) standard and name no
agent, so the same files work in Claude Code, Codex, Gemini CLI, GitHub Copilot or any agent
that reads skills and has a shell ({doc}`where-it-runs`).

## Three steps

```bash
pip install "briefing[charts]"
python -m briefing skill --markdown --install   # the three skills, in .claude/skills/
```

`--agent codex`, `gemini` or `copilot` writes them where that agent reads them instead. Then
ask the agent for what you need, from a source it can read:

```text
Turn notes.md into a deck for a 5-minute talk.
```

The agent picks the skill from the request (a talk is a deck, something to read a report,
something to send an email), reads briefing's reference for that output, checks the source,
writes the Markdown, validates it, fixes what `validate` finds, and renders it. It ends with
the file, its outline, and **the list of what was missing from the source**: a skill never
invents a number, a comparison or a source.

## A worked example

What follows is one real run, kept as it came out: `briefing-deck`, installed with the command
above in an empty project, followed by Claude Code, on a page of notes with three gaps left in
on purpose. Nothing was edited afterwards; the `validate` output and the deck are rebuilt from
the same files by `nox -s docs-assets`, and a test checks they still match.

### The notes

They say who the talk is for, what to decide and how long it is, and give most numbers with
their period and source ({doc}`../guides/sources`). Three things are missing: the CSAT figure
has no period and no comparison, "weekend tickets wait much longer" has no number, and the
table of channels has no source.

```{literalinclude} worked-example/notes.md
:language: markdown
```

### The first draft

The decision first, one finding a slide, the numbers copied as the notes write them. The three
gaps are left out rather than filled.

```{literalinclude} worked-example/draft-1.md
:language: markdown
```

### What `validate` said

```{literalinclude} worked-example/validate-1.txt
:language: text
```

A number with no change is written without the `|`. The fix is one line:

```{literalinclude} worked-example/deck.md
:language: markdown
:lines: 30-34
:lineno-match:
```

```{literalinclude} worked-example/validate-2.txt
:language: text
```

### The deck

`python -m briefing render deck.md` drew it; `python -m briefing pdf deck.html` printed
{download}`its PDF <worked-example/deck.pdf>`.

```{briefing-markdown} worked-example/deck.md
:height: 420
```

### The reply

The outline, the one error and its fix, and the three gaps, each with what would fill it:

```{literalinclude} worked-example/reply.md
:language: markdown
```

## Next

- {doc}`../guides/markdown-deck`: everything the Markdown file can hold, as a deck, a report or
  an email.
- {doc}`skills`: the three skills, their steps, and every rule `validate` checks, with its fix.
- {doc}`../guides/build-a-skill`: a skill of your own on top, for your sources and your audience.
- {doc}`where-it-runs`: each agent, uploading skills, and `validate` in CI.
- {doc}`troubleshooting`: a missing chart library, a slide that doesn't fit, a warning that stays.
- {doc}`../guides/sources`: what makes notes or a report easy to turn into the rest.
