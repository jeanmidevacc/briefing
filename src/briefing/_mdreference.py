"""The Markdown format's reference and the three skills built on it (#321).

``python -m briefing reference --markdown --as deck|report|email`` prints :func:`reference`: the
format alone, as one output makes it (its front matter, structure, directives, charts and rules)
and one complete example. Its lists come from the code (``DECK_KEYS``, ``DIRECTIVES``, the chart
``KINDS`` and ``KEYS``, ``CODES``), so it matches the version installed.

``python -m briefing skill --markdown`` writes :func:`skill` for each output: an Agent Skills
``SKILL.md`` (agentskills.io/specification) with the workflow, which reads that reference rather
than copying it. The skills name no agent and no tool: every step is a ``python -m briefing``
command or plain work on files.
"""
from __future__ import annotations

import textwrap

from briefing._mdchart import KEYS as CHART_KEYS
from briefing._mdchart import KINDS as CHART_KINDS
from briefing._mdfile import DECK_KEYS, DIRECTIVES, INSTALL_CHARTS, OUTPUTS
from briefing._version import __version__
from briefing.spec._diagnostic import CODES

#: The front-matter keys each output reads; the others are accepted and do nothing there.
KEYS_FOR: dict[str, tuple[str, ...]] = {
    "deck": ("title", "subtitle", "by", "date", "logo", "footer", "source", "accent", "theme", "output"),
    "report": ("title", "subtitle", "by", "date", "logo", "footer", "source", "accent", "theme", "output", "pages"),
    "email": ("title", "subtitle", "by", "date", "footer", "source", "accent", "theme", "output", "link"),
}

#: What a front-matter key means in a report or an email, where ``DECK_KEYS`` speaks of slides.
_KEY_AS: dict[str, dict[str, str]] = {
    "report": {
        "title": "the report's title, at the top of its header and in the browser's tab",
        "subtitle": "a line under the title",
        "by": "who wrote it, in the header",
        "date": "when: an ISO date (2026-12-12) is the report's as-of date; other text follows 'by'",
        "logo": "a logo in the header: an image file next to the Markdown file",
        "footer": "the line at the foot of the report",
        "source": "the caption of every chart and table whose section gives no 'Source: …' line",
    },
    "email": {
        "title": "the subject, and the email's first heading",
        "subtitle": "a line under the first heading",
        "by": "who sends it, under the first heading",
        "date": "when, after 'by'",
        "footer": "the line at the foot of the email",
        "source": "the caption of every chart and table with no 'Source: …' line before it",
    },
}

#: The warnings ``validate`` gives a file made as each output: its rules.
RULES: dict[str, tuple[str, ...]] = {
    "deck": ("long-slide", "long-title", "long-table", "missing-source"),
    "report": ("answer-first", "label-heading", "missing-source", "long-table", "left-out"),
    "email": ("long-email", "long-subject", "missing-link", "long-table", "left-out"),
}

#: The errors a Markdown file can meet, whatever it makes.
ERRORS: tuple[str, ...] = ("invalid-markdown", "unknown-directive", "unknown-key", "missing-file",
                           "missing-library", "invalid-value", "unknown-ref", "unknown-token",
                           "invalid-color", "low-contrast")

#: What each output is for, in a line: the skill's description and the reference's opening.
PURPOSE: dict[str, str] = {
    "deck": "a slide deck for a talk: one self-contained HTML file, and its PDF",
    "report": "a report to read: one self-contained HTML page, and its PDF",
    "email": "an email to send: an HTML preview and a message (.eml) that mail apps show as they are",
}

_STRUCTURE: dict[str, str] = {
    "deck": """\
| Markdown | Makes |
| --- | --- |
| The front matter's `title` | The title slide (with `subtitle`, `by`, `date`, `logo`) |
| `# Heading` | A section slide, numbered |
| `## Heading` | A slide with that title: state the finding, not the topic |
| `---` on its own line | A new slide that keeps the title |
| `Source: …` alone on a line | That slide's source, in place of the front matter's |""",
    "report": """\
| Markdown | Makes |
| --- | --- |
| The front matter | The report's header: `title`, `subtitle`, `by`, `date`, `logo` |
| `# Heading` | A top-level section (a tab of its own with `pages: true`) |
| `## Heading` | A heading and the blocks under it: state the finding, not the topic |
| `---` on its own line | A rule across the text |
| `Source: …` alone on a line | The caption of that section's charts and tables |""",
    "email": """\
| Markdown | Makes |
| --- | --- |
| The front matter's `title` | The subject and the first heading (`subtitle`, `by`, `date` under it) |
| `# Heading`, `## Heading` | A heading |
| `---` on its own line | A rule across the text |
| `Source: …` alone on a line | The caption of the charts and tables that follow |
| `link:` in the front matter | The "Open the full report" button |""",
}

#: How each directive comes out where it doesn't make what DIRECTIVES says (a deck's slide).
_DIRECTIVE_AS: dict[str, dict[str, str]] = {
    "report": {
        "message": "a callout: its sentence in bold, then its line",
        "agenda": "left out (a deck's slide), with a left-out warning",
        "closing": "left out (a deck's slide), with a left-out warning",
    },
    "email": {
        "message": "a short paragraph, its sentence in bold",
        "agenda": "left out (a deck's slide), with a left-out warning",
        "closing": "left out (a deck's slide), with a left-out warning",
        "takeaway": "its card's text after the chart or table, not beside it",
        "columns": "its parts one after another",
        "compare": "its two parts one after another",
        "steps": "left out (mail apps can't draw it), with a left-out warning",
        "timeline": "left out (mail apps can't draw it), with a left-out warning",
    },
}

_NUMBERS = """\
```markdown
::: kpis
Revenue   | $6,600 | -11.4%
Customers | 95     | +4
Churn     | 3.1%   | -0.4 pt (lower is better)
Orders    | 130    |
:::

::: number
Conversion
12.4% | +1.2 pt
Treatment against control, 4 weeks.
:::
```

Write values and changes as the source gives them. The arrow comes from the change's sign; a
rise is good news unless `(lower is better)` follows it. When the source gives no change, leave
it empty in `kpis` (`Orders | 130 |`) and write the value alone in `number` (`3.2 hours`)."""

_LAYOUTS = """\
```markdown
| Region | December |
|--------|---------:|
| South  | $1,950   |

::: takeaway What it means
- South drove the fall
:::

::: columns
First column's Markdown
+++
Second column's Markdown
:::

::: compare
### Build
- Six months
### Buy
- Six weeks
:::
```"""

_DIAGRAMS = """\
```markdown
::: steps
- Pilot | 5% of traffic
- Two regions *
- Everywhere
:::

::: timeline
Sep: Kick-off
Jan: Pilot
now: Jan
:::
```"""

_CHART = """\
````markdown
```chart bar
month, revenue
Oct, 5020
Nov, 7380
Dec, 6600
highlight: Nov
```
````"""

_EXAMPLES: dict[str, str] = {
    "deck": """\
---
title: Q4 review
subtitle: Revenue and what's next
by: Data team · 12 Dec 2026
footer: Sales analytics · Internal
source: Sales ledger, Oct–Dec 2026
output: deck
---

# Where we are

## Revenue fell 11% in December

::: kpis
Revenue   | $6,600 | -11.4%
Orders    | 130    | -10.3%
Customers | 95     | -13.6%
:::

## November was the year's best month

```chart bar
month, revenue
Oct, 5020
Nov, 7380
Dec, 6600
highlight: Nov
```

::: takeaway
- Every region fell in December
- January usually recovers
:::

# What's next

::: message
Hold the January budget until the first two weeks are in.
:::

## The plan

::: steps
- Read January's first two weeks *
- Decide the budget
- Report back in February
:::

::: closing
Questions?
team@example.com
:::
""",
    "report": """\
---
title: Q4 review
subtitle: Revenue and what's next
by: Data team
date: 2026-12-12
footer: Sales analytics · Internal
source: Sales ledger, Oct–Dec 2026
output: report
---

## Revenue fell 11% in December, as it does every year

::: kpis
Revenue   | $6,600 | -11.4%
Orders    | 130    | -10.3%
Customers | 95     | -13.6%
:::

## November was the year's best month

```chart bar
month, revenue
Oct, 5020
Nov, 7380
Dec, 6600
highlight: Nov
```

::: takeaway
- Every region fell in December
- January usually recovers
:::

## South fell more than any other region

| Region | November | December |
|--------|---------:|---------:|
| South  | $2,430   | $1,950   |
| East   | $1,416   | $1,220   |
| West   | $1,300   | $1,250   |

::: message
Hold the January budget until the first two weeks are in.
:::
""",
    "email": """\
---
title: December revenue fell 11%, as every year
footer: Sales analytics · Internal
source: Sales ledger, Oct–Dec 2026
link: https://reports.example.com/q4
output: email
---

::: kpis
Revenue   | $6,600 | -11.4%
Orders    | 130    | -10.3%
Customers | 95     | -13.6%
:::

## November was the year's best month

```chart bar
month, revenue
Oct, 5020
Nov, 7380
Dec, 6600
highlight: Nov
```

Every region fell in December; January usually recovers.

::: message
We hold the January budget until the first two weeks are in.
:::
""",
}


def _check(output: str) -> None:
    if output not in OUTPUTS:
        raise ValueError(f"no output {output!r}: one of {', '.join(OUTPUTS)}.")


def example(output: str) -> str:
    """The complete example file the reference for *output* ends with."""
    _check(output)
    return _EXAMPLES[output]


def _directives(output: str) -> str:
    shown = _DIRECTIVE_AS.get(output, {})
    lines = []
    for name, (_handler, meaning) in DIRECTIVES.items():
        if name == "block":
            continue  # a slot filled from Python: not for a file made with no Python
        lines.append(f"- `::: {name}`: {meaning}" + (f"; in {_an(output)}: {shown[name]}." if name in shown else "."))
    return "\n".join(lines)


def _an(output: str) -> str:
    return "an email" if output == "email" else f"a {output}"


def reference(output: str = "deck") -> str:
    """The Markdown format's reference for one output, as ``reference --markdown --as <output>`` prints it.

    Args:
        output: What the file makes: ``"deck"``, ``"report"`` or ``"email"``.
    """
    _check(output)
    meaning = {**DECK_KEYS, **_KEY_AS.get(output, {})}
    keys = "\n".join(f"- `{key}`: {meaning[key]}" for key in KEYS_FOR[output])
    kinds = "\n".join(f"- `{kind}`: {meaning}" for kind, meaning in CHART_KINDS.items())
    chart_keys = "\n".join(f"- `{key}:` {meaning}" for key, meaning in CHART_KEYS.items())
    rules = "\n".join(f"- `{code}`: {CODES[code][1]}" for code in RULES[output])
    errors = "\n".join(f"- `{code}`: {CODES[code][1]}" for code in ERRORS)
    library = "Matplotlib draws it as a picture" if output == "email" else "Plotly draws it"
    made = {"deck": "FILE.html; then `python -m briefing pdf FILE.html` for the PDF",
            "report": "FILE.html; then `python -m briefing pdf FILE.html` for the PDF",
            "email": "FILE.html (the preview) and FILE.eml (the message to send)"}[output]
    pictures = ("left out: mail apps block pictures, so put the point in words."
                if output == "email" else "a picture from a file next to the Markdown file.")
    diagrams = "" if output == "email" else f"\n### Steps and timelines\n\n{_DIAGRAMS}\n"
    return f"""\
# {_an(output).capitalize()} in one Markdown file (briefing {__version__})

One Markdown file, with no Python, makes {PURPOSE[output]}. The same file can make a deck, a
report or an email: `output: {output}` in the front matter, or `--as {output}`, picks this one.

    python -m briefing validate FILE.md --as {output}   # problems, each at its line
    python -m briefing render FILE.md --as {output}     # writes {made}

Charts need `{INSTALL_CHARTS}`. Fix every error; fix every warning, or say why it stays.

## Front matter

`key: value` lines between two `---` lines at the top. No YAML: only these keys, and an unknown
one is an error.

{keys}

## Structure

{_STRUCTURE[output]}

Text, lists, quotes, links and **bold** are Markdown as everywhere. A pipe table is a table
(`--:` aligns a column right). `![alt](file.png "caption")` alone on its line is {pictures}

## Directives

A directive opens with `::: name` on its own line and closes with `:::`.

{_directives(output)}

### Numbers

{_NUMBERS}

### Layouts

A takeaway goes right after a chart or a table. A column, a side of a comparison and a
takeaway hold Markdown of their own.

{_LAYOUTS}
{diagrams}
## Charts

A `chart <kind>` fence holds CSV rows, the header first, then optional `key: value` lines.
Numbers may be written as people write them (`5,020`, `"$2,430"`, `12%`). {library}.

{_CHART}

{kinds}

{chart_keys}

## Rules for {_an(output)}: warnings

{rules}

## Errors

{errors}

## A complete example

````markdown
{example(output)}````
"""


#: The steps each skill gives for outlining, by output.
#: What each output is, in the skill's description: no ": ", which YAML front matter can't hold
#: unquoted (the standard's checker, skills-ref, rejects it).
_DESCRIBE: dict[str, str] = {
    "deck": "a slide deck for a talk, as one self-contained HTML file and its PDF",
    "report": "a report to read, as one self-contained HTML page and its PDF",
    "email": "an email to send, as an HTML preview and a message (.eml) that mail apps show as they are",
}

#: Where each agent reads a project's skills (#325, #312 §8): ``skill --install --agent X``.
AGENT_FOLDERS: dict[str, str] = {
    "claude": ".claude/skills",
    "codex": ".codex/skills",
    "gemini": ".gemini/skills",
    "copilot": ".github/skills",
}

_OUTLINE: dict[str, str] = {
    "deck": """\
   - one finding per slide, its `##` title stating it ("Revenue fell 11% in December", not "Revenue");
   - a `#` section for each part of the talk;
   - `::: message` for the one point to remember, `::: kpis` or `::: number` for the numbers;
   - about one slide a minute; the details the talk doesn't need stay out.""",
    "report": """\
   - the answer first: the first section opens with what was found, `::: kpis` or `::: message`;
   - one `##` heading per finding, stating it ("South fell more than any other region", not "Regions");
   - each chart and table with its source (`Source: …`, or `source:` in the front matter);
   - `#` sections for the parts, `pages: true` when they are better read apart.""",
    "email": """\
   - the subject (`title:`) says the news in under 60 characters;
   - the answer and its numbers first, in about 200 words in all;
   - `link:` to the full report, which holds the rest;
   - only what mail apps show: text, numbers, a chart or two, a short table.""",
}

_WHEN: dict[str, str] = {
    "deck": "Use when asked for a deck, slides or a presentation, for a talk or a meeting.",
    "report": "Use when asked for a report, a write-up or a page to read and share.",
    "email": "Use when asked for an email, a digest or an update to send.",
}


_FINAL: dict[str, str] = {
    "deck": "Render it with `python -m briefing render FILE.md`, and export the PDF with\n"
            "   `python -m briefing pdf FILE.html`.",
    "report": "Render it with `python -m briefing render FILE.md`, and export the PDF with\n"
              "   `python -m briefing pdf FILE.html` when one is wanted.",
    "email": "Render it with `python -m briefing render FILE.md`: FILE.html is the preview to\n"
             "   look at, FILE.eml the message to send.",
}


def skill_name(output: str) -> str:
    """The skill's name, which is also its folder's: ``briefing-deck``, ``briefing-report``, ``briefing-email``."""
    _check(output)
    return f"briefing-{output}"


COMPATIBILITY = 'Requires Python 3.11+ and briefing ("pip install briefing[charts]")'


def skill(output: str) -> str:
    """The ``SKILL.md`` of the skill that makes *output* from a report, notes or data."""
    _check(output)
    description = (f"Turn a report, notes or data into {_DESCRIBE[output]}. Writes one Markdown file that "
                   f"briefing checks and renders. {_WHEN[output]}")
    intro = textwrap.fill(f"From a source (a report, notes or data), make {PURPOSE[output]}. It is written as "
                          "one Markdown file that briefing checks and renders. The format and its rules are "
                          "briefing's, not this file's: read them from the version installed, every time.", 96)
    return f"""\
---
name: {skill_name(output)}
description: {description}
compatibility: {COMPATIBILITY}
---

# {skill_name(output)}

{intro}

## Workflow

1. Install once, if `python -m briefing --version` fails: `pip install "briefing[charts]"`.
2. Read the reference for {_an(output)}: `python -m briefing reference --markdown --as {output}`.
3. Read the whole source, and check it against `python -m briefing reference --source`. Note
   every number with its period, unit and comparison, and where it comes from.
   List what's missing: the purpose, audience or length; a number without its period; a claim
   without its number; data without a source.
   **Never invent a number, a comparison or a source**: what the source doesn't say stays out,
   or is asked for.
4. Outline before writing:
{_OUTLINE[output]}
5. Write the Markdown file, with `output: {output}` and `source:` in its front matter. Copy
   numbers from the source as they are written there.
6. Check it with `python -m briefing validate FILE.md`. Fix every error and every warning, or
   say why a warning stays.
7. {_FINAL[output]}
8. Give the file, the outline in a few lines, and the list of what was missing from the source.
"""


def agents_md() -> str:
    """A section for ``AGENTS.md``, for an agent that reads instructions files but not skills."""
    lines = "\n".join(f"- {_an(output).capitalize()}: `python -m briefing reference --markdown --as {output}`."
                      for output in OUTPUTS)
    return f"""\
## Decks, reports and emails with briefing

This project makes slide decks, reports and emails with briefing, each from one Markdown file
(Python 3.11+, `pip install "briefing[charts]"`). Before writing one, read the format and its
rules for the output asked for, from the version installed:

{lines}

Read the source and check it against `python -m briefing reference --source`; list what's
missing. **Never invent a number, a comparison or a source.** Then write the file, check it
with `python -m briefing validate FILE.md`, fix every error and warning (or say why a warning
stays), and render it with `python -m briefing render FILE.md`.
"""
