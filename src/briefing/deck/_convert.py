"""``bf.deck.from_markdown`` (#284) and ``bf.deck.from_report`` (#199, experimental).

In the Markdown, or in a report's ``Text``, a ``# Heading`` becomes a section slide, a
``## Heading`` starts a slide, and a ``---`` line starts a slide that keeps the title.
Every other block stays whole, in order. The result is an ordinary :class:`Deck`.
"""
from __future__ import annotations

import re
import typing as t
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from briefing._error import BriefingError
from briefing._experimental import experimental
from briefing._markdown_first import items
from briefing._prose import slug
from briefing.blocks.banner import Banner
from briefing.blocks.base import Block, wrap_block
from briefing.blocks.layout import Briefing, Page
from briefing.blocks.text import Text
from briefing.deck._blocks import Deck, Slide
from briefing.deck._slides import Section

_FENCE = re.compile(r"^[ ]{0,3}(`{3,}|~{3,})")
_HEADING = re.compile(r"^[ ]{0,3}(#{1,2})[ \t]+(.*?)(?:[ \t]+\{#([A-Za-z][\w-]*)\})?[ \t#]*$")
_BREAK = re.compile(r"^[ ]{0,3}(?:-[ \t]*){3,}$")


@dataclass
class _Draft:
    """A slide being filled: its title, name and blocks; *explicit* when a heading made it."""

    title: str | None = None
    name: str | None = None
    blocks: list[Block] = field(default_factory=list)
    explicit: bool = False


class _Builder:
    def __init__(self, sections: bool = False) -> None:
        self.sections = sections  # a "# Heading" makes a Section slide, not a slide of only a title
        self.slides: list[Slide] = []
        self.names: set[str] = set()
        self.draft = _Draft()
        self.page_name: str | None = None  # a page that opens with a heading lends that slide its name

    def unique(self, name: str | None) -> str | None:
        """*name*, or *name* with a number after it when another slide has it."""
        if name is None:
            return None
        found, n = name, 1
        while found in self.names:
            n += 1
            found = f"{name}-{n}"
        self.names.add(found)
        return found

    def flush(self) -> None:
        draft = self.draft
        if draft.blocks or (draft.explicit and draft.title):
            self.slides.append(Slide(*draft.blocks, title=draft.title, name=draft.name))
        elif draft.name is not None:
            self.names.discard(draft.name)  # an empty slide gives its name back
        self.draft = _Draft()

    def _name(self, name: str | None, page: str | None) -> str | None:
        """*name*, else (in a named page) the page's name and the slide's number, made unique."""
        return self.unique(name or (f"{page}-{len(self.slides) + 1}" if page else None))

    def start(self, title: str | None, name: str | None, explicit: bool, page: str | None = None) -> None:
        self.flush()
        self.draft = _Draft(title=title, name=self._name(name, page), explicit=explicit)

    def section(self, title: str, name: str | None, page: str | None = None) -> None:
        self.flush()
        kind = Section if self.sections else Slide
        self.slides.append(kind(title=title, name=self._name(name, page)))

    def slide(self, slide: Slide) -> None:
        """A whole slide, as it was given; what follows it keeps the title, as after a ``---``."""
        title = self.draft.title
        self.flush()
        if slide.name is not None:
            self.names.add(slide.name)
        self.slides.append(slide)
        self.draft = _Draft(title=title)

    def text(self, block: Text, page: str | None) -> None:
        """Split a Text at its ``#`` and ``##`` headings and ``---`` lines, outside code fences."""
        lines: list[str] = []
        named = block.name  # the Text's own link goes on its first piece
        fence: str | None = None

        def keep() -> None:
            nonlocal lines, named
            body = "\n".join(lines).strip("\n")
            if body.strip():
                self.draft.blocks.append(Text(body, name=named))
                named = None
            lines = []

        for line in block.content.splitlines():
            if fence is not None:
                lines.append(line)
                if line.strip().startswith(fence):
                    fence = None
                continue
            if (opened := _FENCE.match(line)) is not None:
                fence = opened.group(1)
                lines.append(line)
                continue
            if (heading := _HEADING.match(line)) is not None:
                keep()
                level, title, name = len(heading.group(1)), heading.group(2).strip(), heading.group(3)
                if name == "auto":
                    name = slug(title)
                name, self.page_name = name or self.page_name, None
                if level == 1:
                    self.section(title, name, page)
                    self.draft = _Draft(name=self._name(None, page))
                else:
                    self.start(title, name, explicit=True, page=page)
                continue
            if _BREAK.match(line):
                keep()
                self.start(self.draft.title, None, explicit=False, page=page)
                continue
            lines.append(line)
        keep()


def _starts_with_heading(block: Block) -> bool:
    if not isinstance(block, Text):
        return False
    first = next((line for line in block.content.splitlines() if line.strip()), "")
    return _HEADING.match(first) is not None


def from_report(report: object, title: str | None = None) -> Deck:
    """*Experimental.* A first draft of a deck from a report, to adjust before saving.

    Each ``Page`` starts a slide titled with the page's title. In a ``Text``, a ``# Heading``
    becomes a section slide, a ``## Heading`` starts a slide with that title (its ``{#name}``
    names the slide), and a ``---`` line starts a slide that keeps the title. Every other
    block stays whole, in order: groups, tabs, tables, charts and lab blocks. A ``Banner``
    that opens the report becomes the title slide. The report's footer is the deck's.

    The result is an ordinary :class:`Deck`: reorder, drop or retitle its slides before
    saving. What it returns may change in any release; it warns
    :class:`~briefing.ExperimentalWarning` once per session.

    Args:
        report: A :class:`~briefing.Briefing`, a block or a list of blocks.
        title: A first section slide with this title (a report's name isn't part of it).

    Returns:
        The deck.

    Example::

        deck = bf.deck.from_report(report, title="Q3 review")
        del deck.slides[4]
        bf.deck.save(deck, "q3-deck.html")
    """
    experimental("bf.deck.from_report")
    root = Briefing.wrap(t.cast(t.Any, report))
    pages = [b for b in root.blocks if isinstance(b, Page)] if all(isinstance(b, Page) for b in root.blocks) else []
    builder = _Builder()
    if title:
        builder.section(title, None)
    groups: list[tuple[Page | None, list[Block]]] = [(p, list(p.blocks)) for p in pages] or [(None, list(root.blocks))]
    for index, (page, blocks) in enumerate(groups):
        if index == 0 and blocks and isinstance(blocks[0], Banner):
            builder.slides.append(Slide(blocks[0]))  # the title slide
            blocks = blocks[1:]
        name = page.name if page is not None else None
        heading_first = bool(blocks) and _starts_with_heading(blocks[0])
        builder.start(None if heading_first or page is None else page.title,
                      None if heading_first else name, explicit=False)
        builder.page_name = name if heading_first else None
        for block in blocks:
            if isinstance(block, Text):
                builder.text(block, name)
            else:
                builder.draft.blocks.append(block)
        builder.flush()
    if not builder.slides:
        builder.slides.append(Slide(title=title or "Untitled"))
    return Deck(*builder.slides, footer=root.footer)


def _slot(value: object, name: str, where: str) -> list[t.Any]:
    """A slot in a deck holds blocks and whole slides (a Cover, a KeyMessage…)."""
    try:
        return [item if isinstance(item, Slide) else wrap_block(item) for item in items(value)]
    except BriefingError as exc:
        raise BriefingError(f"{where}: the block for the slot {name!r}: {exc}") from exc


def from_markdown(
    markdown: str | Path,
    values: Mapping[str, t.Any] | None = None,
    blocks: Mapping[str, t.Any] | None = None,
    *,
    footer: str | None = None,
    source: str | None = None,
    data: Mapping[str, t.Any] | None = None,
    formatting: t.Any = None,
) -> Deck:
    """A deck written in one Markdown file, with no Python needed (#313), or with Python
    supplying values and blocks.

    The file is the one ``python -m briefing render deck.md`` turns into a deck, which the
    guide "The Markdown format" describes in full:

    - front matter between ``---`` lines at the top: ``title``, ``subtitle``, ``by``,
      ``date`` and ``logo`` make the :class:`Cover`; ``footer``, ``source`` and ``theme``
      (a preset, a theme file or its keys) or ``accent`` (one colour) apply to the whole deck;
    - a ``# Heading`` makes a :class:`Section` slide, a ``## Heading`` starts a slide
      (``{#name}`` or ``{#auto}`` names it), and a ``---`` line starts a slide that keeps
      the title;
    - prose is Markdown, a pipe table a ``Table`` that keeps its ``---:`` alignment, and a
      ``Source: ...`` line the slide's source;
    - ``::: kpis``, ``::: number``, ``::: message``, ``::: agenda`` and ``::: closing``
      make numbers and special slides; ``::: takeaway``, ``::: columns``, ``::: compare``,
      ``::: steps``, ``::: timeline`` and a picture alone on its line make layouts;
    - a code fence whose first line names a chart (``chart bar``, ``line``, ``area`` or
      ``scatter``) and holds CSV rows, or ``data: sales.csv``, is a Plotly chart in the
      deck's theme, which needs ``pip install "briefing[charts]"``;
    - ``::: block <name>`` takes ``blocks[name]``: a block, a list of them, or a whole
      slide (a ``Banner`` first is the title slide).

    Args:
        markdown: The path of a ``.md`` file, or the Markdown itself.
        values: Fills ``{name}`` and ``{name:spec}`` in the text; each value shows as written.
        blocks: What each ``::: block <name>`` slot holds: a block, a slide, a list of them,
            a string (``Text``) or a dataframe (``DataTable``).
        footer: The line at the foot of each slide, as :class:`Deck` takes it; the front
            matter's ``footer:`` by default.
        source: Where the data comes from, cited at the foot of each slide that holds
            blocks; the front matter's ``source:`` by default.
        data: The tables a chart's ``data: <name>`` names, as ``{name: dataframe}``; a name
            not given here is read as a file next to the Markdown file.
        formatting: The theme, which wins over the front matter's ``theme:`` and ``accent:``:
            a :class:`~briefing.Formatting`, a preset's name, the path of a theme file
            (``theme.json``) or its keys as a dict. ``render --theme`` passes it.

    Returns:
        The deck, its ``title`` and ``formatting`` taken from the front matter.

    Raises:
        BriefingError: With the file and line, for an unknown directive or front-matter
            key, a line a directive can't read, a missing value or slot, or a block never used.

    Example::

        deck = bf.deck.from_markdown("q4.md")
        bf.deck.save(deck, "q4.html")
        deck = bf.deck.from_markdown("deck.md", values={"growth": 0.12}, blocks={"trend": bf.Plot(fig)})
    """
    from briefing._mdfile import DECK_KEYS, build_deck
    from briefing._mdfile import read as read_file

    document = read_file(markdown, DECK_KEYS, who="bf.deck.from_markdown")
    return build_deck(document, values, blocks, footer=footer, source=source, data=data, theme=formatting).deck


__all__ = ["from_markdown", "from_report"]
