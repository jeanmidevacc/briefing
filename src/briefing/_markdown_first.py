"""Markdown-first reports (#191): the prose in a ``.md`` file, Python supplying values and blocks.

A slot is a MyST-style colon fence, ``::: block <name>`` … ``:::``; what it holds is a note for
the author, not shown. With ``pages=True`` each ``# Heading`` starts a page.
"""
from __future__ import annotations

import re
import typing as t
from collections.abc import Mapping
from pathlib import Path

from briefing._error import BriefingError
from briefing._prose import fill, slug
from briefing.blocks.base import Block, wrap_block
from briefing.blocks.layout import Briefing
from briefing.blocks.text import Text

_SLOT = re.compile(r"^:::[ \t]*block[ \t]+([A-Za-z][A-Za-z0-9_-]*)[ \t]*$")
_CLOSE = re.compile(r"^:::[ \t]*$")
_FENCE = re.compile(r"^[ ]{0,3}(`{3,}|~{3,})")
_PAGE = re.compile(r"^#[ \t]+(.*?)(?:[ \t]+\{#([A-Za-z][A-Za-z0-9_-]*)\})?[ \t]*$")
_MISSING = re.compile(r"no value for \{(\w+)\}")


def _source(markdown: str | Path, who: str) -> tuple[str, str]:
    """The Markdown and the name its errors use: a file's name, or ``<markdown>``."""
    if isinstance(markdown, Path) or (isinstance(markdown, str) and "\n" not in markdown
                                       and markdown.strip().endswith((".md", ".markdown"))):
        path = Path(markdown).expanduser()
        if not path.is_file():
            raise BriefingError(f"{who}: file not found: {path}")
        return path.read_text(encoding="utf-8"), path.name
    if not isinstance(markdown, str):
        raise BriefingError(f"{who} takes a .md path or Markdown text, not {type(markdown).__name__}.")
    return markdown, "<markdown>"


def _fill(text: str, first_line: int, values: Mapping[str, t.Any], where: str) -> str:
    try:
        return fill(text, values)
    except BriefingError as exc:
        found = _MISSING.search(str(exc))
        line = first_line
        if found:
            hit = next((i for i, row in enumerate(text.splitlines()) if "{" + found.group(1) in row), 0)
            line = first_line + hit
        raise BriefingError(f"{where}:{line}: {str(exc).removeprefix('Text: ')}") from exc


def items(value: object) -> list[t.Any]:
    """What a slot holds, as a list: one item, or each item of a list or tuple."""
    return list(value) if isinstance(value, list | tuple) else [value]


def _as_blocks(value: object, name: str, where: str) -> list[Block]:
    try:
        return [wrap_block(item) for item in items(value)]
    except BriefingError as exc:
        raise BriefingError(f"{where}: the block for the slot {name!r}: {exc}") from exc


#: Turns a slot's value into what goes in its place: ``take(value, slot name, "file:line")``.
Take = t.Callable[[object, str, str], list[t.Any]]
#: A page's title and name (both None when pages=False) and what it holds, in order.
Section = tuple[str | None, str | None, list[t.Any]]


def read(markdown: str | Path, values: Mapping[str, t.Any] | None, blocks: Mapping[str, t.Any] | None, *,
         who: str, take: Take | None = None, pages: bool = False) -> tuple[list[Section], str]:
    """Markdown with slots as pieces: a filled :class:`~briefing.Text` per run of prose, and
    what ``take`` makes of each slot, in order; with ``pages=True``, one section per ``# Heading``.

    Returns the sections and the name errors use for the Markdown (``report.md``).
    """
    text, where = _source(markdown, who)
    values = dict(values or {})
    slots = dict(blocks or {})
    take = take or _as_blocks
    used: set[str] = set()

    sections: list[Section] = [(None, None, [])]
    chunk: list[str] = []
    chunk_start = 1
    fence: str | None = None
    slot: tuple[str, int] | None = None

    def flush(line: int) -> None:
        nonlocal chunk, chunk_start
        body = "\n".join(chunk).strip("\n")
        if body.strip():
            if pages and sections[-1][0] is None:
                raise BriefingError(f"{where}:{chunk_start}: with pages=True, the report starts with a "
                                    "'# Page title' heading.")
            sections[-1][2].append(Text(_fill(body, chunk_start, values, where)))
        chunk, chunk_start = [], line + 1

    for number, line in enumerate(text.splitlines(), start=1):
        if slot is not None:  # inside a slot: the author's note
            if _CLOSE.match(line):
                slot = None
                chunk_start = number + 1
            continue
        if fence is not None:  # inside a code block: as written
            chunk.append(line)
            if line.strip().startswith(fence):
                fence = None
            continue
        if (opened := _FENCE.match(line)) is not None:
            fence = opened.group(1)
            chunk.append(line)
            continue
        if (found := _SLOT.match(line)) is not None:
            flush(number - 1)
            name = found.group(1)
            if name not in slots:
                raise BriefingError(f"{where}:{number}: no block for the slot {name!r}; blocks has "
                                    f"{sorted(slots)!r}.")
            if pages and sections[-1][0] is None:
                raise BriefingError(f"{where}:{number}: with pages=True, the report starts with a "
                                    "'# Page title' heading.")
            sections[-1][2].extend(take(slots[name], name, f"{where}:{number}"))
            used.add(name)
            slot = (name, number)
            continue
        if line.startswith(":::"):
            raise BriefingError(f"{where}:{number}: the only fence here is a slot, '::: block <name>' closed "
                                f"by ':::'; not {line.strip()!r}.")
        if pages and (heading := _PAGE.match(line)) is not None:
            flush(number - 1)
            title = _fill(heading.group(1), number, values, where).replace("\\", "")
            name = heading.group(2)
            if name == "auto":
                name = slug(title)
            sections.append((title, name, []))
            chunk_start = number + 1
            continue
        chunk.append(line)
    if slot is not None:
        raise BriefingError(f"{where}:{slot[1]}: the slot {slot[0]!r} isn't closed: end it with a ':::' line.")
    flush(len(text.splitlines()))

    unused = sorted(set(slots) - used)
    if unused:
        raise BriefingError(f"{who}: blocks {unused!r} have no slot in {where}: add "
                            f"'::: block {unused[0]}' where they go, or drop them.")
    return sections, where


def from_markdown(
    markdown: str | Path,
    values: Mapping[str, t.Any] | None = None,
    blocks: Mapping[str, t.Any] | None = None,
    pages: bool | None = None,
    *,
    data: Mapping[str, t.Any] | None = None,
    formatting: t.Any = None,
    **options: t.Any,
) -> Briefing:
    """A report written in Markdown, with no Python needed (#318), or with Python supplying
    values and blocks.

    The file is the one a deck is written in (:func:`briefing.deck.from_markdown`, the guide
    "The Markdown format"), mapped onto a report; ``python -m briefing render file.md --as
    report`` (or ``output: report`` in its front matter) makes the same report:

    - the front matter's ``title`` is the report's title, ``subtitle``, ``by``, ``date`` and
      ``logo`` make its header, ``footer`` its footer, ``theme`` or ``accent`` its theme, and
      ``source`` captions every chart and table that has no source of its own;
    - prose is Markdown, as in :class:`~briefing.Text`, filled from ``values``; a ``#`` or
      ``##`` heading is a heading (``{#name}`` or ``{#auto}`` names it) and a ``---`` line a
      rule; with ``pages: true`` each ``#`` heading starts a page;
    - a pipe table is a ``Table``, a picture alone on its line an ``Image``, a ``chart`` fence a
      Plotly chart (``pip install "briefing[charts]"``), and a ``Source: ...`` line captions the
      charts and tables of its section;
    - ``::: kpis``, ``::: number``, ``::: takeaway``, ``::: columns``, ``::: compare``,
      ``::: steps`` and ``::: timeline`` make what they make on a slide, ``::: message`` a
      callout; ``::: agenda`` and ``::: closing`` are left out;
    - a slot, a ``::: block <name>`` line closed by ``:::``, takes ``blocks[name]``; what the
      fence holds is a note for the author, not shown.

    Args:
        markdown: The path of a ``.md`` file, or the Markdown itself.
        values: Fills ``{name}`` and ``{name:spec}`` in the prose; each value shows as written.
        blocks: What each slot holds: a block, a list of blocks, a string (``Text``) or a
            dataframe (``DataTable``).
        pages: Start a ``Page`` at each ``# Heading``; ``{#name}`` or ``{#auto}`` names it.
            The front matter's ``pages:`` by default.
        data: The tables a chart's ``data: <name>`` names, as ``{name: dataframe}``; a name
            not given here is read as a file next to the Markdown file.
        formatting: The theme, which wins over the front matter's ``theme:`` and ``accent:``:
            a :class:`~briefing.Formatting`, a preset's name, a theme file or its keys.
        **options: The report's options, as :class:`~briefing.Briefing` takes them
            (``export``, ``footer``, ``header``, ``tabs``, ``title``); they win over the front
            matter's.

    Raises:
        BriefingError: With the file and line, for an unknown directive or front-matter key,
            a line a directive can't read, a missing value or slot, or a block never used.

    Example::

        report = bf.from_markdown("report.md", values={"searches": 241},
                                  blocks={"families": cards, "calendars": calendars})
        bf.save(report, "report.html", name="GTA VI and the internet")
    """
    from briefing._mdfile import DECK_KEYS
    from briefing._mdfile import read as read_file
    from briefing._mdreport import build_report

    document = read_file(markdown, DECK_KEYS, who="bf.from_markdown")
    return build_report(document, values, blocks, pages=pages, data=data, theme=formatting,
                        options=options).report


__all__ = ["from_markdown", "items", "read"]
