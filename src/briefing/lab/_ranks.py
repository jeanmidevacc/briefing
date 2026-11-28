"""RankTracker's numbers (#243): the top of a ranking at each date, and how much it changed.

The frame has fixed column names: ``date`` (or ``run``), ``item``, ``rank`` (1 first), and an
optional ``url``. At each step (a date or a run, in order) the items ranked ``top`` or better
are drawn; an item is "in" at a step when it is there.

How much the order changed from one step to the next is ``1 − RBO``, rank-biased overlap
(Webber, Moffat and Zobel, 2010, "A similarity measure for indefinite rankings"), in its
extrapolated form (their equation 32, which also handles lists of different lengths), with
``p = 0.9``: 0 when the two lists agree, 1 when they share nothing, and the top of the list
weighs most.
"""
from __future__ import annotations

import datetime as dt
import statistics
import typing as t
from collections.abc import Sequence
from dataclasses import dataclass, field

from briefing._error import BriefingError

if t.TYPE_CHECKING:
    import pandas as pd

P = 0.9
MAX_STEPS = 400
MAX_TOP = 20
#: The reshuffles flagged: this many of the largest changes.
FLAGGED = 3


def rbo(first: Sequence[str], second: Sequence[str], p: float = P) -> float:
    """Extrapolated rank-biased overlap of two rankings (best first), 0 to 1 (Webber et al., eq. 32).

    ``X_d`` is how many items the longer list's first *d* and the shorter list's first
    ``min(d, s)`` share (*s*: the shorter length, *l*: the longer):

        RBO = (1 − p) / p · (Σ_{d=1..l} X_d / d · p^d + Σ_{d=s+1..l} X_s (d − s) / (s d) · p^d)
              + ((X_l − X_s) / l + X_s / s) · p^l

    Identical lists give 1, lists with nothing in common 0. The lists are short (a top 20 at
    most), so each ``X_d`` is counted directly.
    """
    if not first and not second:
        return 1.0
    if not first or not second:
        return 0.0
    longer, shorter = (first, second) if len(first) >= len(second) else (second, first)
    big, small = len(longer), len(shorter)

    def overlap(d: int) -> int:
        return len(set(longer[:d]) & set(shorter[:min(d, small)]))

    x_small, x_big = overlap(small), overlap(big)
    total = sum(overlap(d) / d * p ** d for d in range(1, big + 1))
    total += sum(x_small * (d - small) / (small * d) * p ** d for d in range(small + 1, big + 1))
    value = (1 - p) / p * total + ((x_big - x_small) / big + x_small / small) * p ** big
    return min(1.0, max(0.0, round(value, 9)))


@dataclass
class Item:
    name: str
    url: str | None
    ranks: list[int | None]  # per step: its rank when in the top, else None
    best: int = 0
    median: float = 0.0
    worst: int = 0
    steps_in: int = 0


@dataclass
class Tracking:
    steps: list[str]  # each step's label, in order
    unit: str  # "date" or "run"
    top: int
    items: list[Item]  # every item that reaches the top, by its best rank then name
    change: list[float | None]  # between step i and i + 1: 1 − RBO of their tops
    flagged: list[int] = field(default_factory=list)  # the transitions with the largest changes


def _label(value: object, unit: str) -> str:
    if unit == "date":
        stamp = value.to_pydatetime() if hasattr(value, "to_pydatetime") else value
        if isinstance(stamp, dt.datetime):
            return stamp.strftime("%Y-%m-%d %H:%M") if stamp.hour or stamp.minute else stamp.strftime("%Y-%m-%d")
        if isinstance(stamp, dt.date):
            return stamp.isoformat()
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def track(ranks: pd.DataFrame, top: int) -> Tracking:
    """Check the frame (see the module's docstring) and follow the top *top* across its steps."""
    import pandas as pd

    from briefing.lab._evals import _ids, _missing, check_columns
    from briefing.lab._recs import key

    block = "RankTracker"
    ranks = ranks.rename(columns=str)
    unit = "date" if "date" in ranks.columns else "run"
    check_columns(ranks, block, "ranks", (unit, "item", "rank"))
    if ranks.empty:
        raise BriefingError(f"{block} 'ranks' is empty: it needs one row per step, item and rank.")
    if ranks[unit].isna().any():
        raise _missing(int(ranks[unit].isna().sum()), unit, "ranks", block)
    items = _ids(ranks["item"], "item", "ranks", block)
    rank = ranks["rank"]
    if not pd.api.types.is_numeric_dtype(rank) or pd.api.types.is_bool_dtype(rank):
        raise BriefingError(f"{block} 'ranks' column 'rank' holds numbers, 1 first; not {rank.dtype}.")
    if rank.isna().any():
        raise _missing(int(rank.isna().sum()), "rank", "ranks", block)
    values = rank.to_numpy(dtype=float)
    if (values < 1).any() or not all(v.is_integer() for v in values):
        raise BriefingError(f"{block} 'ranks' column 'rank' holds whole numbers from 1, the best.")
    try:
        order = sorted(set(ranks[unit].tolist()))
    except TypeError as exc:
        raise BriefingError(f"{block} 'ranks' column '{unit}' must hold values that sort together.") from exc
    if len(order) > MAX_STEPS:
        raise BriefingError(f"{block} draws up to {MAX_STEPS} {unit}s; 'ranks' has {len(order)}. "
                            "Keep fewer, such as one a week.")
    position = {v: i for i, v in enumerate(order)}
    urls = [key(v) for v in ranks["url"].tolist()] if "url" in ranks.columns else [None] * len(ranks)

    tops: list[list[tuple[int, str]]] = [[] for _ in order]
    link: dict[str, str] = {}
    for step, item, place, url in zip(ranks[unit].tolist(), items, values.tolist(), urls, strict=True):
        if url and item not in link:
            link[item] = url
        if place <= top:
            tops[position[step]].append((int(place), item))
    lists = [[item for _, item in sorted(entries)] for entries in tops]  # ties: by name
    for i, entries in enumerate(tops):
        names = [item for _, item in entries]
        if len(names) != len(set(names)):
            twice = next(n for n in names if names.count(n) > 1)
            raise BriefingError(f"{block} 'ranks' ranks {twice!r} twice at {_label(order[i], unit)}: "
                                "keep one row per step and item.")

    reached: dict[str, list[int | None]] = {}
    for i, entries in enumerate(tops):
        for place, item in entries:
            reached.setdefault(item, [None] * len(order))[i] = place
    out = []
    for name, places in reached.items():
        shown = [p for p in places if p is not None]
        out.append(Item(name, link.get(name), places, min(shown), float(statistics.median(shown)), max(shown),
                        len(shown)))
    out.sort(key=lambda it: (it.best, it.median, it.name))
    change: list[float | None] = [
        round(1 - rbo(lists[i], lists[i + 1]), 9) if lists[i] or lists[i + 1] else None
        for i in range(len(order) - 1)
    ]
    found = [i for i, c in enumerate(change) if c is not None and c > 0]
    flagged = sorted(sorted(found, key=lambda i: (-t.cast(float, change[i]), i))[:FLAGGED])
    return Tracking([_label(v, unit) for v in order], unit, top, out, change, flagged)


__all__ = ["MAX_STEPS", "MAX_TOP", "P", "Item", "Tracking", "rbo", "track"]
