"""What makes a report or notes easy to transform (#324, #312 §7).

``python -m briefing reference --source`` prints :func:`reference`, short enough for a skill to
read before outlining; the guide page "Writing a source briefing can transform" explains each
guideline at length, under the same headings (a test keeps them in step). ``python -m briefing
new my-notes --template source-notes`` writes :data:`SKELETON`'s file, ``notes.md``.
"""
from __future__ import annotations

import re
import textwrap
from importlib.resources import files

from briefing._version import __version__

#: The guidelines, in order: each a heading and what it asks of the source, in a few lines.
GUIDELINES: tuple[tuple[str, str], ...] = (
    ("Purpose first",
     "A few lines at the top: who it's for, what they should decide or know, and how long the "
     "result should be (a 10-minute talk, a one-page email)."),
    ("The conclusion first",
     "Then one heading per finding, the heading stating it: \"Revenue fell 11% in December\", "
     "not \"Revenue\"."),
    ("Numbers with their comparison, period and unit",
     "\"$6,600 in December, -11% on November\", not \"revenue went down\"."),
    ("Data as data",
     "Tables in Markdown, or a CSV next to the file; not screenshots of charts, nor numbers only "
     "inside sentences. Each with where it comes from and when it was taken (`Source: …`)."),
    ("Named parts a skill recognises",
     "`## Decision` (a key message), `## Next steps` (steps, or the closing), `## Risks` and "
     "`## Asks` (a slide or a section of their own), `## Glossary` (the appendix)."),
    ("What to leave out",
     "Raw logs, long tables nobody compares (link them instead), pictures of charts (a skill "
     "can't redraw them)."),
    ("A briefing report as the source",
     "Captions and headings that state findings, and names on the blocks, so a skill keeps the "
     "report's numbers rather than retyping them."),
)

#: What a skill checks a source for before outlining: each is listed in its reply when missing.
CHECKS: tuple[str, ...] = (
    "who it's for, what they should decide or know, and how long the result should be",
    "a number without its period, its unit or its comparison",
    "a claim without the number behind it",
    "data without where it comes from or when it was taken",
)

#: The ``source-notes`` template's file: a skeleton with every part above.
SKELETON = "notes.md"


def skeleton() -> str:
    """The ``notes.md`` that ``new --template source-notes`` writes."""
    return (files("briefing") / "sources" / SKELETON).read_text(encoding="utf-8")


def _wrap(text: str, indent: str = "   ") -> str:
    """*text* wrapped at 96 characters, a code span never split across lines."""
    keep = re.sub(r"`[^`]*`", lambda m: m.group(0).replace(" ", "\0"), text)
    return textwrap.fill(keep, 96, subsequent_indent=indent, break_on_hyphens=False).replace("\0", " ")


def reference() -> str:
    """The guidelines for a source, as ``python -m briefing reference --source`` prints them."""
    guidelines = "\n".join(_wrap(f"{i}. **{title}.** {text}") for i, (title, text) in enumerate(GUIDELINES, start=1))
    checks = "\n".join(f"- {check};" for check in CHECKS)
    return f"""\
# A source briefing can transform (briefing {__version__})

A skill can only summarise what its source says. A source (a report, notes or data) that holds
these becomes a deck, a report or an email with nothing guessed.

{guidelines}

## Check the source before outlining

List what's missing, in the reply:

{checks[:-1]}.

**Never invent a number, a comparison or a source.** What the source doesn't say stays out of
the result, or is asked for.

## A skeleton to copy

    python -m briefing new my-notes --template source-notes   # writes my-notes/{SKELETON}
"""
