# Troubleshooting

What goes wrong most often when an agent, or you, writes a deck, a report or an email in
Markdown, and what to do. Every code `validate` gives is in {doc}`skills`, with its fix.

(a-chart-library-missing)=
## A chart library is missing

```text
error missing-library at q4.md:8: this chart needs plotly to be drawn in a deck, and it isn't installed. Install it with: pip install "briefing[charts]"
```

A chart in a deck or a report is drawn with Plotly, in an email with Matplotlib; neither comes
with `pip install briefing`. `pip install "briefing[charts]"` installs both. `validate` and
`render` check this before drawing anything, so a file with charts fails at its first chart
rather than half-way.

If the extra is installed and the error stays, the agent is running another Python: compare
`python -m briefing --version` with the one you installed into, and install in the environment
the agent's shell uses.

## A slide doesn't fit

A slide is 16:9 and doesn't scroll. briefing shrinks a slide's numbers and step labels to fit,
but not its text, so a slide that holds too much spills out at the bottom. `validate` warns
before it gets there:

- **`long-slide`:** more than about 120 words. Cut the words the talk says aloud, or split the
  slide with a `---` line: the next slide keeps the title.
- **`long-table`:** more than 7 rows. Keep the rows that make the point (the top five, the ones
  that changed) and give the whole table in an appendix.
- **`long-title`:** more than 12 words. The title states the finding; the detail goes on the slide.

A slide with no warning can still be crowded: two charts side by side and a table, or a
`::: columns` of three long columns. Render it and look; `python -m briefing pdf deck.html`
prints every slide as it shows.

(a-warning-that-stays)=
## A warning that should stay

A warning is a rule of the output, not a mistake: `render` draws the file all the same, and
`validate` exits with status 0. Some are right to keep: the whole table in an appendix
(`long-table`), a report that opens with its context because its readers asked for it
(`answer-first`), an email that has no full report to link to (`missing-link`).

Say so where the decision is read. Each skill's step 6 says it: fix every warning, **or say why
it stays**, so the agent's reply names the warning and the reason. In a pull request, say it in
the description.

In CI, `validate` fails on errors only. To fail on warnings as well, except the ones you keep,
read `--json`, a list with each problem's `severity`, `code`, `path` (the file and line) and
`message`:

```bash
python -m briefing validate deck.md --json > problems.json
python -c "
import json, sys
kept = {'long-table'}  # the appendix table stays
found = [p for p in json.load(open('problems.json')) if p['code'] not in kept]
for p in found: print(p['severity'], p['code'], 'at', p['path'] + ':', p['message'])
sys.exit(1 if found else 0)
"
```

## The agent doesn't use the skill

- **It can't see it.** Each agent reads skills from its own folder: `.claude/skills/`,
  `.codex/skills/`, `.gemini/skills/`, `.github/skills/` ({doc}`where-it-runs`). Install with the
  `--agent` it reads, in the project folder it was started in.
- **The request doesn't match.** Each skill's description says when to use it: a deck for "a
  deck, slides or a presentation", a report for something to read, an email for something to
  send. Ask in those words, or name the skill.
- **It writes Python instead.** The skills write one Markdown file; an agent that was told to
  write Python, or reads {doc}`../guides/agents`, follows that. Ask for the Markdown file.

## The result has numbers the source doesn't

It shouldn't: each skill says never to invent a number, a comparison or a source, and to list
what's missing instead. If a number appears that isn't in the source, ask the agent where it
comes from, and give the source what it lacked: the period, the comparison, the source of each
table ({doc}`../guides/sources`). `python -m briefing new my-notes --template source-notes`
writes notes with the parts a skill looks for.
