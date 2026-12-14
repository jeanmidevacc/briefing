"""The slide-layout guide's rules (#273) as ``validate`` warnings, each with its code (#316).

A skill acts on a code: shorten the slide, split it, add the source, move a table to the
appendix, cut the title. Each rule names its slide; ``validate`` points a Markdown file's
warning at the line its slide starts on.
"""
from __future__ import annotations

import re
import typing as t

if t.TYPE_CHECKING:
    from briefing.deck._blocks import Deck, Slide

#: Above this many words of text, a slide reads badly.
MAX_WORDS = 120
#: Above this many rows, a table belongs in the appendix.
MAX_ROWS = 7
#: Above this many words, a title stops being a headline.
MAX_TITLE_WORDS = 12

_WORD = re.compile(r"[^\W_]+(?:['’-][^\W_]+)*")


def _rows(block: t.Any) -> int:
    from briefing.blocks.asset import DataTable

    data = block.df if isinstance(block, DataTable) else block.data
    frame = getattr(data, "data", data)  # a pandas Styler keeps its frame in .data
    try:
        return len(frame)
    except TypeError:
        return 0


def _named(index: int, slide: Slide) -> str:
    from briefing.renderers.inline import inline_plain

    return f"Slide {index + 1}" + (f" ({inline_plain(slide.title)!r})" if slide.title else "")


def deck_rules(deck: Deck) -> list[tuple[int, str, str]]:
    """Each slide that breaks a rule of the slide-layout guide: its index, the code and the message."""
    from briefing._prose import count_words
    from briefing.blocks.asset import DataTable, Plot, Table
    from briefing.blocks.text import BigNumber, Text
    from briefing.deck._blocks import Slide
    from briefing.renderers.inline import inline_plain
    from briefing.renderers.registry import iter_blocks

    found: list[tuple[int, str, str]] = []
    for index, slide in enumerate(deck.slides):
        named = _named(index, slide)
        blocks = list(iter_blocks(slide))
        words = sum(count_words(b.content) for b in blocks if isinstance(b, Text))
        if words > MAX_WORDS:
            found.append((index, "long-slide", f"{named} holds {words} words of text; a slide reads best with "
                                               f"fewer than about {MAX_WORDS}. Shorten it, or split it over two "
                                               "slides."))
        if type(slide) is Slide and slide.title:
            title_words = len(_WORD.findall(inline_plain(slide.title)))
            if title_words > MAX_TITLE_WORDS:
                found.append((index, "long-title", f"{named}: its title has {title_words} words; a title reads "
                                                   f"as a headline in {MAX_TITLE_WORDS} or fewer. Say the point "
                                                   "in fewer words, and put the rest on the slide."))
        tables = [b for b in blocks if isinstance(b, Table | DataTable)]
        for table in tables:
            rows = _rows(table)
            if rows > MAX_ROWS:
                found.append((index, "long-table", f"{named} holds a table of {rows} rows; a slide shows "
                                                   f"{MAX_ROWS} at most. Keep the rows that make the point, and put "
                                                   "the whole table in the appendix."))
        data: list[t.Any] = [*tables] or [b for b in blocks if isinstance(b, Plot | BigNumber)]
        if data and type(slide) is Slide and slide.source is None and deck.source is None:
            what = "a table" if tables else "a chart" if any(isinstance(b, Plot) for b in data) else "numbers"
            found.append((index, "missing-source", f"{named} shows {what} but cites no source. Give the slide "
                                                   "its source, or the whole deck one."))
    return found
