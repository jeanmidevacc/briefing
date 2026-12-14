# Where it runs

The three skills are plain files that follow the [Agent Skills](https://agentskills.io/specification)
standard: a folder per skill, its `SKILL.md` with a `name`, a `description` and a
`compatibility` line. They name no agent and no tool; every step is a `python -m briefing`
command. So they run wherever an agent reads skills and has a shell with briefing installed.

## What each needs installed

Where the agent runs its commands:

- Python 3.11 or later, and `pip install "briefing[charts]"`: briefing, with Plotly to draw a
  deck's or a report's charts and Matplotlib an email's. A file with no chart needs only
  `pip install briefing`.
- For a PDF, Chromium once: `pip install "briefing[image]"`, then `playwright install chromium`
  ({doc}`../guides/export`).

Each skill's first step checks it: `python -m briefing --version`, and the install line if that
fails.

## In each agent

`--agent` writes the three skills where that agent reads them, in the project (`--dir`, by
default the current folder):

| Agent | Command | Folder |
| --- | --- | --- |
| Claude Code | `python -m briefing skill --markdown --install` | `.claude/skills/` |
| Codex | `python -m briefing skill --markdown --install --agent codex` | `.codex/skills/` |
| Gemini CLI | `python -m briefing skill --markdown --install --agent gemini` | `.gemini/skills/` |
| GitHub Copilot | `python -m briefing skill --markdown --install --agent copilot` | `.github/skills/` |
| Any other | `python -m briefing skill --markdown --install --to path/to/skills` | `path/to/skills/` |

An agent that reads an instructions file rather than skills gets the same workflow as a section
to paste into its `AGENTS.md`:

```bash
python -m briefing skill --agents-md >> AGENTS.md
```

Install again after upgrading briefing: the skills point at the reference of the version
installed. `--install` stops at a skill that differs from the version's, rather than overwrite
your changes; `--force` replaces it.

## Uploaded to an app

An app that takes skills as uploads (Claude's apps, for one) takes each skill's folder as a zip.
Write them somewhere, then zip each folder:

```bash
python -m briefing skill --markdown --install --to skills
cd skills && for s in briefing-*; do zip -r "$s.zip" "$s"; done
```

The skill runs its commands in the app's own sandbox, which needs briefing installed, and the
network to install it, as its first step does.

## In CI: `validate` on a pull request

`validate` exits with status 1 when a file has an error, so a Markdown deck, report or email
kept in a repository can be checked on every pull request. A GitHub Actions job:

```yaml
name: briefing
on: pull_request
jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install "briefing[charts]"
      - run: for f in decks/*.md; do python -m briefing validate "$f" || exit 1; done
```

Warnings don't fail it: they are the output's rules, for a person or a skill to weigh. To fail
on them too, read `--json` ({ref}`a-warning-that-stays`).

## Which agents it is tested with

CI checks the files and the commands, not an agent: every skill passes the standard's own
checker (`skills-ref`), names no agent and no tool, and every command in it runs. By hand, the
skills have been tried with **Claude Code**: `briefing-deck`, installed in an empty project,
turned a page of notes with three gaps into a deck, listed the gaps rather than filling them,
and fixed the one error `validate` found ({doc}`the worked example <index>`). Tried them with
another agent? [Open an issue](https://github.com/jeanmidevacc/briefing/issues) and say how it
went.
