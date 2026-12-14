"""The objects of a slide deck (#197): :class:`Deck`, a list of :class:`Slide`, each holding blocks."""
from __future__ import annotations

import typing as t
from collections.abc import Mapping, Sequence

from briefing._error import BriefingError
from briefing._theme import formatting_of
from briefing.blocks.base import _MAX_CAPTION_LEN, BlockId, BlockOrPrimitive, ContainerBlock, _truncate
from briefing.blocks.layout import Page
from briefing.renderers.formatting import Formatting

#: What to say when a slide is put where a report's blocks go.
SLIDE_IN_REPORT = ("bf.deck.Slide goes in a bf.deck.Deck, saved with bf.deck.save; in a report, use bf.Page "
                   "for a page or bf.Group to keep blocks together.")


def _one_line_text(value: object, kind: str, what: str) -> str | None:
    """*value* as one line of text, or ``None``; *kind* and *what* name it in the error."""
    if value is None:
        return None
    if not isinstance(value, str) or "\n" in value.strip():
        raise BriefingError(f"{kind} '{what}' is one line of text, such as 'Sales sample, 2025'; not {value!r}.")
    return _truncate(value.strip(), _MAX_CAPTION_LEN) or None


class Slide(ContainerBlock):
    """One slide of a deck: a title over blocks stacked top to bottom, as in a report.

    Lay blocks out with the blocks that already do it: :class:`~briefing.Group` for columns,
    :class:`~briefing.Select` for tabs, :class:`~briefing.Card` for a framed box. A slide with
    a title and no blocks is a section slide, its title shown large. A cover, a section divider,
    a key message and a closing slide have their own constructors: :class:`Cover`,
    :class:`Section`, :class:`KeyMessage` and :class:`Closing`.

    The content fills the slide (#273): content that's short grows, up to 1.5 times its size,
    and sits in the middle of the room under the title; a chart alone on a slide takes the room
    left; content that's too tall shrinks, down to 70%, and scrolls past that.

    Args:
        *arg_blocks: The slide's blocks, in order; strings become ``Text``, dataframes ``DataTable``.
        blocks: The blocks as a list, instead of positional arguments.
        title: The slide's heading, with inline Markdown as in captions.
        name: Stable slide id (letters, digits, ``_`` and ``-``): its link in the deck (``#name``).
        align: ``"center"`` (the default) fills the slide: short content grows and sits in the
            middle, and a chart alone takes the room left. ``"top"`` keeps the content at its
            size and at the top, for a slide meant to be read from the top down.
        source: Where the slide's data comes from, at the start of its footer: ``"Source: …"``.
            Inline Markdown, so it may be a link. :class:`Deck`'s ``source`` is the default.

    Example::

        bf.deck.Slide(
            bf.Text("Revenue grew in **every** region."),
            bf.Group(bf.BigNumber("Revenue", 4.2e6, prev_value=3.9e6, format="${:,.0f}"),
                     bf.BigNumber("Margin", 0.31, format="{:.0%}"), columns=2),
            title="Summary",
            name="summary",
        )
    """

    min_blocks: t.ClassVar[int] = 0
    #: What ``align`` takes.
    ALIGNS: t.ClassVar[tuple[str, ...]] = ("center", "top")

    def __init__(
        self,
        *arg_blocks: BlockOrPrimitive,
        blocks: Sequence[BlockOrPrimitive] | None = None,
        title: str | None = None,
        name: BlockId | None = None,
        align: str = "center",
        source: str | None = None,
    ) -> None:
        if title is not None and not isinstance(title, str):
            raise BriefingError(f"Slide 'title' must be text such as 'Summary', not {title!r}.")
        if align not in self.ALIGNS:
            raise BriefingError(f"Slide 'align' must be \"center\" or \"top\", not {align!r}.")
        super().__init__(*arg_blocks, blocks=blocks, name=name)
        self.title = _truncate(title.strip(), _MAX_CAPTION_LEN) if title and title.strip() else None
        self.align = align
        self.source = _one_line_text(source, "Slide", "source")
        for child in self.blocks:
            if isinstance(child, Slide):
                raise BriefingError("A Slide can't hold another Slide: put both in the Deck, one after the other.")
            if isinstance(child, Page):
                raise BriefingError("A Slide can't hold a Page: in a deck, each page is a Slide of its own.")
        if not self.blocks and self.title is None:
            raise BriefingError("This Slide is empty: give it blocks, or a title for a section slide.")

    def check_in(self, slides: Sequence[Slide]) -> None:
        """Check this slide against the deck it is in, *slides*: an Agenda needs sections to list (#273)."""

    def __repr__(self) -> str:
        title = f", title={self.title!r}" if self.title else ""
        name = f", name={self.name!r}" if self.name else ""
        align = f", align={self.align!r}" if self.align != "center" else ""
        return f"Slide({len(self.blocks)} block(s){title}{name}{align})"


class Deck:
    """A slide deck: briefing's blocks on slides, saved as one HTML file in the report's theme.

    A deck runs in the browser like a report, so every block keeps what it does there:
    charts stay interactive, tables sort. It is shared as that file, or printed to PDF.

    Args:
        *arg_slides: The deck's slides, in order: :class:`Slide` objects.
        slides: The slides as a list, instead of positional arguments.
        footer: Text before the "Made with briefing" line at the foot of every slide, such
            as a team name.
        source: The default source line of the slides that hold blocks (``Slide(source=...)``
            sets one slide's): ``"Source: …"`` at the start of their footer. Covers, section
            slides and the other special slides go without.
        title: The deck's title, shown in the browser tab when :func:`save` is given no
            ``name=``. A Markdown file's front matter sets it.
        formatting: The deck's theme, used when :func:`save` is given none: a
            :class:`~briefing.Formatting`, a preset's name, the path of a theme file or its
            keys as a dict, as :class:`~briefing.Briefing` takes it. A Markdown file's
            ``theme:`` or ``accent:`` sets it.

    Example::

        deck = bf.deck.Deck(
            bf.deck.Slide(bf.Banner("# Q3 review", image="cover.jpg")),
            bf.deck.Slide(bf.Plot(fig), title="Revenue by month"),
            footer="Sales analytics",
        )
    """

    def __init__(
        self,
        *arg_slides: Slide,
        slides: Sequence[Slide] | None = None,
        footer: str | None = None,
        source: str | None = None,
        title: str | None = None,
        formatting: Formatting | str | Mapping[str, t.Any] | None = None,
    ) -> None:
        resolved = list(slides if slides is not None else arg_slides)
        if not resolved:
            raise BriefingError("This Deck has no slides: pass at least one bf.deck.Slide(...).")
        for i, slide in enumerate(resolved):
            if not isinstance(slide, Slide):
                raise BriefingError(
                    f"A Deck holds bf.deck.Slide objects; slide {i + 1} is a {type(slide).__name__}. "
                    "Wrap it: bf.deck.Slide(block, title=...)."
                )
        if footer is not None and not isinstance(footer, str):
            raise BriefingError(f"Deck 'footer' must be text such as 'Analytics team', not {footer!r}.")
        for slide in resolved:
            slide.check_in(resolved)
        self.slides: list[Slide] = resolved
        self.footer = _truncate(footer, _MAX_CAPTION_LEN) if footer else None
        self.source = _one_line_text(source, "Deck", "source")
        self.title = _one_line_text(title, "Deck", "title")
        self.formatting = formatting_of(formatting, "Deck formatting=")

    def __iter__(self) -> t.Iterator[Slide]:
        return iter(self.slides)

    def __len__(self) -> int:
        return len(self.slides)

    def __repr__(self) -> str:
        footer = f", footer={self.footer!r}" if self.footer else ""
        source = f", source={self.source!r}" if self.source else ""
        return f"Deck({len(self.slides)} slide(s){footer}{source})"


__all__ = ["SLIDE_IN_REPORT", "Deck", "Slide"]
