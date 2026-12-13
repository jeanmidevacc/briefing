"""RankTracker rendering (#243): a bump chart of the top positions, with how much the order changed above it.

The numbers come from ``lab/_ranks.py``. One SVG, scrolling sideways when there are many steps:
the change band on top (a bar per transition, ``1 − RBO``; the largest reshuffles flagged), then
one line per item through the positions, ○ where it enters the top and × where it leaves.
Each item is a focusable group; ``lab/static/ranks.js`` fades the others while one is hovered
or focused and shows its card (formatted here, in ``script.bf-rt__data``).
"""
from __future__ import annotations

import html as _html
import json
import math
import typing as t

from briefing.lab._ranks import Item, Tracking
from briefing.renderers.script_json import script_json

if t.TYPE_CHECKING:
    from briefing.lab._blocks import RankTracker
    from briefing.lab._select import Targets
    from briefing.renderers.registry import IdGen

_STEP = 28  # between two steps
_ROW = 22  # between two positions
_LEFT = 150  # names and positions of the first step
_RIGHT = 150  # names of the last step
_BAND = 46  # the change band's height
_GAP = 18  # between the band and the first position
_AXIS = 26  # the steps' labels under the chart
COLORS = 10  # item colours in ranks.css, reused in turn
_NAME = 22  # longest name drawn, in characters


def _e(text: object) -> str:
    return _html.escape(str(text))


def _short(name: str) -> str:
    return name if len(name) <= _NAME else name[: _NAME - 1] + "…"


def _x(i: int) -> int:
    return _LEFT + i * _STEP


def _y(rank: int) -> int:
    return _BAND + _GAP + (rank - 1) * _ROW


def _number(value: float) -> str:
    return str(int(value)) if float(value).is_integer() else f"{value:g}"


def card_html(item: Item, tracking: Tracking) -> str:
    """What the card says about one item: its ranks, its time in the top, its link."""
    from briefing.lab._render_responses import _safe

    name = _e(item.name)
    if item.url and _safe(item.url):
        name = f'<a href="{_e(item.url)}" target="_blank" rel="noopener noreferrer">{name}</a>'
    steps = len(tracking.steps)
    return (
        f'<b class="bf-rt__card-name">{name}</b>'
        f'<span>best <b>{item.best}</b> · median <b>{_number(item.median)}</b> · worst <b>{item.worst}</b></span>'
        f"<span>in the top {tracking.top} for {item.steps_in:,} of {steps:,} {tracking.unit}s</span>"
    )


def _segments(ranks: list[int | None]) -> list[list[int]]:
    """Runs of consecutive steps an item spends in the top."""
    runs: list[list[int]] = []
    for i, rank in enumerate(ranks):
        if rank is None:
            continue
        if runs and runs[-1][-1] == i - 1:
            runs[-1].append(i)
        else:
            runs.append([i])
    return runs


def _item(k: int, item: Item, tracking: Tracking, hit: str) -> str:
    last = len(tracking.steps) - 1
    lines = marks = ""
    def at(i: int) -> tuple[int, int]:
        return _x(i), _y(t.cast(int, item.ranks[i]))

    for run in _segments(item.ranks):
        points = " ".join("{},{}".format(*at(i)) for i in run)
        if len(run) > 1:
            lines += (f'<polyline class="bf-rt__line" points="{points}"/>'
                      f'<polyline class="bf-rt__hit" points="{points}"/>')
        start, end = run[0], run[-1]
        if len(run) == 1:  # one step in the top: a dot, without the marks of a line
            marks += '<circle class="bf-rt__dot" cx="{}" cy="{}" r="3.5"/>'.format(*at(start))
            continue
        if start > 0:  # entered the top here
            marks += '<circle class="bf-rt__enter" cx="{}" cy="{}" r="4.5"/>'.format(*at(start))
        if end < last:  # leaves it after this step
            x, y = at(end)
            marks += f'<path class="bf-rt__leave" d="M{x + 3} {y - 4}l8 8m0 -8l-8 8"/>'
    labels = ""
    first_rank, last_rank = item.ranks[0], item.ranks[last]
    if first_rank is not None:
        labels += (f'<text class="bf-rt__name" x="{_LEFT - 30}" y="{_y(first_rank) + 4}" text-anchor="end">'
                   f"{_e(_short(item.name))}</text>")
    if last_rank is not None and last > 0:
        labels += (f'<text class="bf-rt__name" x="{_x(last) + 10}" y="{_y(last_rank) + 4}">'
                   f"{_e(_short(item.name))}</text>")
    tip = (f"{item.name}: best {item.best}, median {_number(item.median)}, worst {item.worst}; "
           f"{item.steps_in} of {len(tracking.steps)} {tracking.unit}s in the top {tracking.top}")
    return (f'<g class="bf-rt__item" data-i="{k}" data-c="{k % COLORS}" tabindex="0" role="button" '
            f'aria-label="{_e(tip)}"{hit}><title>{_e(tip)}</title>{lines}{marks}{labels}</g>')


def _band(tracking: Tracking) -> str:
    out = (f'<text class="bf-rt__band-title" x="{_LEFT - 30}" y="{_BAND - 4}" text-anchor="end">order changed'
           "</text>")
    for i, change in enumerate(tracking.change):
        if change is None:
            continue
        height = max(1.0, round(change * (_BAND - 8), 2))
        x = _x(i) + _STEP * 0.2
        flag = " bf-rt__change--flag" if i in tracking.flagged else ""
        tip = f"{tracking.steps[i]} → {tracking.steps[i + 1]}: {change:.2f} (1 − rank-biased overlap)"
        out += (f'<rect class="bf-rt__change{flag}" x="{x:.1f}" y="{_BAND - height:.2f}" width="{_STEP * 0.6:.1f}" '
                f'height="{height}"><title>{_e(tip)}</title></rect>')
    return out


def _axes(tracking: Tracking) -> str:
    out = "".join(f'<text class="bf-rt__rank" x="{_LEFT - 10}" y="{_y(r) + 4}" text-anchor="end">{r}</text>'
                  for r in range(1, tracking.top + 1))
    every = max(1, math.ceil(84 / _STEP))
    bottom = _y(tracking.top) + _AXIS - 4
    for i in _labelled(len(tracking.steps), every):
        step = tracking.steps[i]
        out += f'<text class="bf-rt__step" x="{_x(i)}" y="{bottom}" text-anchor="middle">{_e(step)}</text>'
    return out


def _labelled(steps: int, every: int) -> list[int]:
    """The steps whose date is written under the chart: every ``every``-th, and the last (#267).

    A regular label closer to the last one than ``every`` steps would overlap it, so it's dropped.
    The first step keeps its label even when the series is shorter than ``every``.
    """
    last = steps - 1
    return [i for i in range(steps) if i in (0, last) or (i % every == 0 and last - i >= every)]


def _selection(block: RankTracker, targets: Targets | None) -> tuple[str, dict[str, str]]:
    """The chart's attributes and each item's, when an item selects its rows (#238)."""
    from briefing.lab._recs import key
    from briefing.lab._select import cell_attrs, with_group
    from briefing.renderers.columns import col_kind

    if targets is None:
        return "", {}
    kind = col_kind(block.ranks["item"])
    why = targets.why_not("item", kind)
    if why is not None:
        return f' title="{_e(why)}" data-bf-unselectable', {}
    originals = {key(v): v for v in block.ranks["item"].tolist()}
    hits = {}
    for item in block.tracking.items:
        test = with_group({"kind": "range", "column": "item", "min": 0, "max": 0}, "item",
                          originals.get(item.name, item.name), kind)["tests"][1]
        hits[item.name] = cell_attrs(item.name, item.name, test)
    return f' data-bf-column="item" data-bf-test="{_e(json.dumps({"kind": "cells"}))}"', hits


def render_ranks(block: RankTracker, idgen: IdGen | None = None) -> str:
    """Render a :class:`~briefing.lab.RankTracker`: the change band and the bump chart, then the card."""
    from briefing.lab._select import Targets, check_selects, sender_attrs

    tracking = block.tracking
    selects = check_selects(block.selects, "RankTracker")
    targets = Targets(block, selects, idgen) if selects and idgen is not None else None
    chart_attrs, hits = _selection(block, targets)
    width = _LEFT + max(0, len(tracking.steps) - 1) * _STEP + _RIGHT
    height = _y(tracking.top) + _AXIS
    items = "".join(_item(k, item, tracking, hits.get(item.name, "")) for k, item in enumerate(tracking.items))
    svg = (f'<svg class="bf-rt__svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" '
           f'aria-label="Top {tracking.top} by {tracking.unit}">{_band(tracking)}{_axes(tracking)}{items}</svg>')
    flagged = " · ".join(
        f"{_e(tracking.steps[i])} → {_e(tracking.steps[i + 1])} ({t.cast(float, tracking.change[i]):.2f})"
        for i in tracking.flagged
    )
    notes = (f'<p class="bf-rt__notes">Largest reshuffles (1 − rank-biased overlap): {flagged}</p>'
             if flagged else "")
    data = script_json({"cards": [card_html(item, tracking) for item in tracking.items]})
    return (
        f'<div class="bf-block bf-ranktracker"{sender_attrs(targets, "rankings", block)}>'
        f'<div class="bf-rt__scroll"{chart_attrs}>{svg}</div>'
        '<div class="bf-rt__card" aria-live="polite">Hover or focus an item to follow it.</div>'
        f'{notes}<script type="application/json" class="bf-rt__data">{data}</script></div>'
    )


__all__ = ["card_html", "render_ranks"]
