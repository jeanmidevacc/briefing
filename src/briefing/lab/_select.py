"""Linked selection (#21, #238): a lab block's bar or cell selects rows in a DataDive or a DataTable.

``selects="dive"`` names a DataDive or a DataTable in the sender's page. At render time:

- :func:`sender_attrs` puts the target's link id (resolved like a link, #24, and checked
  once every name is claimed, see :meth:`IdGen.target`) and a made-up id for the sender
  on its outer element;
- :func:`chart_attrs` says, on each chart, which column it counts and how a bar's rows are
  told apart: on bins (the bar's index, computed in the browser exactly as Python binned
  the values: same minimum, maximum, scale and number of bins) or on values (the text the
  DataDive shows);
- :func:`hits` draws an invisible target over each bar, which ``lab/static/select.js``
  makes clickable. A column the receiver doesn't have (or holds as another kind) gets none,
  and its chart says why.

A selection travels as a ``bf:select`` event on the report's root, with one test per bar or
cell picked; a row matches when any of them holds. Each test stands alone, so a receiver
needs nothing from the sender but the columns it names (``renderers/columns.py``):

- ``{"kind": "bin", "column", "min", "max", "scale", "bins", "unit", "bin"}``: the value falls
  in that bin, found exactly as Python binned it;
- ``{"kind": "value", "column", "value"}``: a category, by its text on the page;
- ``{"kind": "range", "column", "min", "max", "closed"}``: ``min <= v < max``, or
  ``min <= v <= max`` when ``closed`` is ``"both"`` (dates in epoch milliseconds);
- ``{"kind": "parts", "column", "parts", "tz", "offset"}``: the date's wall-clock hour,
  weekday (0 is Monday), day, ISO week, month, quarter or year equal ``parts``, read in the
  time zone ``tz`` (an IANA name) or at ``offset`` minutes from UTC (a TimeHeatmap's cell);
- ``{"kind": "all", "tests": [...]}``: every test holds (a cell of two columns).

The DataDive (``lab.js``) and the DataTable (``select.js``) add the selection as a chip;
nothing crosses into another report on the same page.
"""
from __future__ import annotations

import html as _html
import json
import typing as t
from collections.abc import Sequence

from briefing._error import BriefingError
from briefing.blocks.base import _NAME_RE, Block

if t.TYPE_CHECKING:
    from briefing.renderers.registry import IdGen


def check_selects(selects: object, block: str) -> tuple[str, ...]:
    """The names *selects* gives (one or a list), each a valid block name."""
    if selects is None:
        return ()
    names = [selects] if isinstance(selects, str) else selects
    if not isinstance(names, Sequence) or isinstance(names, str) or not names:
        raise BriefingError(
            f"{block} 'selects' is the name of a DataDive or a DataTable, or a list of names; not {selects!r}."
        )
    for name in names:
        if not isinstance(name, str) or not _NAME_RE.match(name):
            raise BriefingError(
                f"{block} 'selects' names a DataDive or a DataTable by its name= (letters, digits, '_' and '-'), "
                f"not {name!r}."
            )
    return tuple(dict.fromkeys(names))


class Targets:
    """The DataDives and DataTables a sender selects rows in, and the kind of each of their columns."""

    def __init__(self, sender: Block, names: tuple[str, ...], idgen: IdGen) -> None:
        from briefing.blocks.asset import DataTable
        from briefing.lab._blocks import DataDive
        from briefing.renderers.columns import col_kind

        self.links = [idgen.target(sender, name, (DataDive, DataTable)) for name in names]
        self.source = idgen.next("sel")
        self.known = True
        self.kinds: dict[str, str] = {}
        nouns: list[str] = []
        for link in self.links:
            receiver = idgen.named(link)
            if not isinstance(receiver, DataDive | DataTable):
                self.known = False  # drawn alone (validate): checked when the report renders
                continue
            nouns.append(type(receiver).__name__)
            skip = receiver.thumbnails if isinstance(receiver, DataDive) else None
            for column in receiver.df.columns:
                if str(column) != skip:
                    self.kinds.setdefault(str(column), col_kind(receiver.df[column]))
        self.noun = " or ".join(dict.fromkeys(nouns)) or "DataDive"
        self.names = names

    def why_not(self, column: str, kind: str) -> str | None:
        """Why *column*'s bars select nothing, or ``None`` when they can."""
        if not self.known:
            return None
        have = self.kinds.get(column)
        if have == kind:
            return None
        receivers = " or ".join(repr(n) for n in self.names)
        if have is None:
            return f"The {self.noun} {receivers} has no column {column!r}."
        return f"In the {self.noun} {receivers}, {column!r} holds {_KINDS[have]}, not {_KINDS[kind]}."


_KINDS = {"numeric": "numbers", "datetime": "dates", "categorical": "categories"}


def sender_attrs(targets: Targets | None, noun: str, block: Block) -> str:
    """The attributes of a sender's outer element: where its selections go, and who sends them."""
    if targets is None:
        return ""
    source = block.name or noun
    return (
        f' data-bf-selects="{_html.escape(json.dumps(targets.links))}" data-bf-source="{targets.source}"'
        f' data-bf-from="{_html.escape(source)}"'
    )


def bins_test(low: float, high: float, scale: float, bins: int, unit: float = 1) -> dict[str, t.Any]:
    """How the browser finds a value's bar, exactly as Python binned it; *unit* turns the dive's values into these."""
    return {"kind": "bins", "min": low, "max": high, "scale": scale, "bins": bins, "unit": unit}


def chart_attrs(targets: Targets | None, column: str, kind: str, test: dict[str, t.Any]) -> tuple[str, bool]:
    """The attributes of one chart, and whether its bars select rows."""
    if targets is None:
        return "", False
    why = targets.why_not(column, kind)
    if why is not None:
        return f' title="{_html.escape(why)}" data-bf-unselectable', False
    return (
        f' data-bf-column="{_html.escape(column)}" data-bf-test="{_html.escape(json.dumps(test, allow_nan=False))}"',
        True,
    )


def hits(column: str, boxes: Sequence[tuple[float, float, float, float, str, str]], dive: str) -> str:
    """An invisible, focusable target over each bar: ``(x, y, width, height, pick, label)``."""
    out = "".join(
        f'<rect class="bf-sel__hit" x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" '
        f'data-bf-pick="{_html.escape(pick)}" data-bf-label="{_html.escape(label)}" tabindex="0" role="button" '
        f'aria-pressed="false" aria-label="{_html.escape(f"Select {column} {label} in {dive}")}"/>'
        for x, y, w, h, pick, label in boxes
    )
    return f'<g class="bf-sel__hits">{out}</g>'


def cell_attrs(pick: str, label: str, test: dict[str, t.Any]) -> str:
    """The attributes that make a heatmap's own cell a target (#238), with its test; the cell keeps its look."""
    return (
        f' data-bf-hit data-bf-pick="{_html.escape(pick)}" data-bf-label="{_html.escape(label)}"'
        f' data-bf-test="{_html.escape(json.dumps(test, allow_nan=False))}" aria-pressed="false"'
    )


def with_group(test: dict[str, t.Any], column: str, value: object, kind: str) -> dict[str, t.Any]:
    """*test*, and the row's *column* equal to *value* (a heatmap's group), as one ``all`` test."""
    from briefing.renderers.columns import text

    if kind == "numeric":
        number = float(t.cast(float, value))
        same: dict[str, t.Any] = {"kind": "range", "column": column, "min": number, "max": number, "closed": "both"}
    else:
        same = {"kind": "value", "column": column, "value": text(value)}
    return {"kind": "all", "tests": [test, same]}


def zone(stamps: t.Any) -> dict[str, t.Any] | None:
    """How the browser reads *stamps*' wall clock: ``{"tz": name}``, ``{"offset": minutes}``, or None
    when their time zone has no name a browser knows."""
    import datetime as dt

    tz = getattr(stamps.dt, "tz", None)
    if tz is None:
        return {"offset": 0}  # naive: taken as UTC on both sides (renderers/columns.py)
    name = getattr(tz, "key", None) or getattr(tz, "zone", None)
    if isinstance(name, str):
        return {"tz": name}
    if isinstance(tz, dt.timezone):
        offset = tz.utcoffset(None)
        return {"offset": int(offset.total_seconds() // 60)}
    return None


def group_why(targets: Targets, frame: t.Any, group: str | None) -> tuple[str | None, str]:
    """Why a heatmap's group column selects nothing there (or None), and its kind."""
    from briefing.renderers.columns import col_kind

    if group is None:
        return None, "categorical"
    kind = col_kind(frame[group])
    if kind == "datetime":
        return f"A group of dates can't be selected in {' or '.join(repr(n) for n in targets.names)}.", kind
    return targets.why_not(group, kind), kind


__all__ = ["Targets", "bins_test", "cell_attrs", "chart_attrs", "check_selects", "group_why", "hits",
           "sender_attrs", "with_group", "zone"]
