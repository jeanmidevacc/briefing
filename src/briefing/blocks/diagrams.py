"""Two small drawings no other block makes (#273): a process in steps, and a timeline.

Python draws them in HTML and CSS, without a script, so they work in reports, fragments and
slides alike. Mail apps can't lay them out reliably, so emails leave them out.
"""
from __future__ import annotations

import typing as t
from collections.abc import Sequence

from briefing._error import BriefingError
from briefing.blocks.base import _MAX_CAPTION_LEN, Block, BlockId, _truncate

#: More than this and the boxes or the markers get too narrow to read.
MAX_STEPS = 8
MAX_MILESTONES = 10


def _pairs(items: object, kind: str, what: str, example: str) -> list[tuple[str, str | None]]:
    """*items* as (text, note) pairs: each a text, or a (text, note) pair of texts."""
    if isinstance(items, str | bytes) or not isinstance(items, Sequence):
        raise BriefingError(f"{kind}: {what} is a list, such as {example}; not {type(items).__name__}.")
    out: list[tuple[str, str | None]] = []
    for item in items:
        if isinstance(item, str):
            pair: tuple[object, object] = (item, None)
        elif isinstance(item, Sequence) and not isinstance(item, bytes) and len(item) == 2:
            pair = (item[0], item[1])
        else:
            raise BriefingError(f"{kind}: each of {what} is a text or a (text, note) pair, as in {example}; "
                                f"not {item!r}.")
        text, note = pair
        if not isinstance(text, str) or not text.strip():
            raise BriefingError(f"{kind}: each of {what} needs its text, as in {example}; not {text!r}.")
        if note is not None and not isinstance(note, str):
            raise BriefingError(f"{kind}: a note is text, not {note!r}.")
        out.append((_truncate(text.strip(), _MAX_CAPTION_LEN),
                    _truncate(note.strip(), _MAX_CAPTION_LEN) if note and note.strip() else None))
    return out


class Steps(Block):
    """A process from left to right: equal boxes joined by arrows, one of them highlighted.

    Good for a method or a system's architecture (data → features → model → output). On a
    narrow screen the boxes stack, with the arrows pointing down.

    Args:
        steps: The steps, in order: each a text, or a ``(text, note)`` pair for a line under
            it. Inline Markdown, as in captions. Three to five read best; at most eight.
        current: Which step to highlight, from 1: the step you're discussing, or the output.
        name: Stable block id (letters, digits, ``_`` and ``-``), its link in the report (``#page/name``).
        label: Tab or dropdown label when the block is inside a ``Select``.

    Example::

        bf.Steps(["Data", "Features", "Model", ("Output", "a score per user")], current=4)
    """

    embed_noun: t.ClassVar[str | None] = "process"

    def __init__(
        self,
        steps: Sequence[str | tuple[str, str]],
        current: int | None = None,
        name: BlockId | None = None,
        label: str | None = None,
    ) -> None:
        super().__init__(name=name, label=label)
        self.steps = _pairs(steps, "Steps", "steps", '["Data", "Model", "Output"]')
        if not 2 <= len(self.steps) <= MAX_STEPS:
            raise BriefingError(f"Steps: give 2 to {MAX_STEPS} steps, not {len(self.steps)}; "
                                "more than that won't read on one line: split the process.")
        if current is not None and (isinstance(current, bool) or not isinstance(current, int)
                                    or not 1 <= current <= len(self.steps)):
            raise BriefingError(f"Steps: current is a step's place, from 1 to {len(self.steps)}; not {current!r}.")
        self.current = current

    @property
    def steps_spec(self) -> list[str | list[str]]:
        """The steps as the JSON form writes them: a text, or a ``[text, note]`` pair."""
        return [text if note is None else [text, note] for text, note in self.steps]


class Timeline(Block):
    """Milestones along a line, evenly spaced, with where things stand now.

    Good for phases, a roadmap or next steps. The milestones before ``now`` are marked done.

    Args:
        milestones: The milestones, in order: each a ``(when, what)`` pair of texts, such as
            ``("Mar", "Pilot")``. Inline Markdown, as in captions. Three to six read best; at
            most ten.
        now: Where things stand, on the milestones' scale from 1: ``2`` is the second
            milestone (marked current), and ``2.5`` halfway between the second and the third,
            where a "Today" marker shows. Leave it out to mark nothing.
        now_label: The text on the marker between milestones.
        name: Stable block id (letters, digits, ``_`` and ``-``), its link in the report (``#page/name``).
        label: Tab or dropdown label when the block is inside a ``Select``.

    Example::

        bf.Timeline([("Jan", "Discovery"), ("Mar", "Pilot"), ("Jun", "Rollout"), ("Sep", "Review")], now=2.5)
    """

    embed_noun: t.ClassVar[str | None] = "timeline"

    def __init__(
        self,
        milestones: Sequence[tuple[str, str]],
        now: float | None = None,
        now_label: str = "Today",
        name: BlockId | None = None,
        label: str | None = None,
    ) -> None:
        super().__init__(name=name, label=label)
        pairs = _pairs(milestones, "Timeline", "milestones", '[("Jan", "Discovery"), ("Mar", "Pilot")]')
        if any(what is None for _, what in pairs):
            raise BriefingError('Timeline: each milestone is a (when, what) pair, such as ("Mar", "Pilot").')
        self.milestones: list[tuple[str, str]] = [(when, t.cast(str, what)) for when, what in pairs]
        if not 2 <= len(self.milestones) <= MAX_MILESTONES:
            raise BriefingError(f"Timeline: give 2 to {MAX_MILESTONES} milestones, not {len(self.milestones)}.")
        if now is not None and (isinstance(now, bool) or not isinstance(now, int | float)
                                or not 1 <= now <= len(self.milestones)):
            raise BriefingError(f"Timeline: now is a place on the milestones' scale, from 1 to "
                                f"{len(self.milestones)} (2.5 is halfway between the second and the third); "
                                f"not {now!r}.")
        if not isinstance(now_label, str) or not now_label.strip():
            raise BriefingError(f"Timeline: now_label is text such as 'Today', not {now_label!r}.")
        self.now = now
        self.now_label = _truncate(now_label.strip(), 40)


__all__ = ["MAX_MILESTONES", "MAX_STEPS", "Steps", "Timeline"]
