"""SliceCompare rendering (#241): one row per slice, each model's mean as a dot with its interval.

The numbers come from ``lab/_slices.py``. Python writes the rows of every metric, each
sorted as the page opens (by the largest drop from the baseline, or the lowest mean with one
model), with their sort keys as ``data-*`` attributes and every text already formatted:
``lab/static/slices.js`` only shows a metric, reorders, filters and hides models. Without
it, the first metric's rows show and print as sorted.

Model *k* is drawn in ``var(--bf-slc-k)`` (slices.css): the theme's accent, then hues apart from it.
"""
from __future__ import annotations

import html as _html
import json
import typing as t

from briefing.lab._slices import RESAMPLES, Result, Slice, Stat

if t.TYPE_CHECKING:
    from briefing.lab._blocks import SliceCompare
    from briefing.lab._select import Targets
    from briefing.renderers.registry import IdGen

_W, _H = 300, 20  # a row's plot
_PAD = 5

SORTS = (("drop", "Largest drop from the baseline"), ("lowest", "Lowest mean"),
         ("far", "Furthest from the overall mean"), ("size", "Size"))


def _e(text: object) -> str:
    return _html.escape(str(text))


def _num(value: float | None, signed: bool = False) -> str:
    if value is None:
        return "—"
    return f"{value:+.3f}" if signed else f"{value:.3f}"


def _key(value: float | None) -> str:
    return "" if value is None else repr(value)


def _gap(stats: list[Stat], k: int) -> float | None:
    mine, base = stats[k].mean, stats[0].mean
    if k == 0 or mine is None or base is None:
        return None
    return round(mine - base, 9)


def _dev(stats: list[Stat], overall: list[Stat], k: int) -> float | None:
    mine, everyone = stats[k].mean, overall[k].mean
    if mine is None or everyone is None:
        return None
    return round(abs(mine - everyone), 9)


def _span(result: Result, metric: str) -> tuple[float, float]:
    """The axis of one metric: every mean and interval end, the overall means too."""
    values = [v for stats in [result.overall[metric], *(s.stats[metric] for s in result.slices)]
              for stat in stats for v in (stat.mean, stat.low, stat.high) if v is not None]
    low, high = (min(values), max(values)) if values else (0.0, 1.0)
    return (low - 0.5, high + 0.5) if low == high else (low, high)


def _plot(stats: list[Stat], overall: list[Stat], models: list[str], span: tuple[float, float], name: str) -> str:
    low, high = span

    def x(v: float) -> float:
        return round(_PAD + (v - low) / (high - low) * (_W - 2 * _PAD), 2)

    # The plot stretches to the row's width, so a dot is a zero-length line with a round, unscaled cap.
    out = ""
    for k, stat in enumerate(overall):
        if stat.mean is not None:
            out += (f'<line class="bf-slc__overall bf-slc__m" data-k="{k}" x1="{x(stat.mean)}" y1="0" '
                    f'x2="{x(stat.mean)}" y2="{_H}"/>')
    rows = len(stats)
    for k, stat in enumerate(stats):
        if stat.mean is None:
            continue
        y = round(_H / 2 + (k - (rows - 1) / 2) * 4, 2)
        tip = f"{models[k]}: {_num(stat.mean)} ({_num(stat.low)}–{_num(stat.high)}), {stat.n:,} cases"
        whisker = (f'<line class="bf-slc__interval" x1="{x(stat.low)}" y1="{y}" x2="{x(stat.high)}" y2="{y}"/>'
                   if stat.low is not None and stat.high is not None else "")
        out += (f'<g class="bf-slc__m" data-k="{k}"><title>{_e(tip)}</title>{whisker}'
                f'<line class="bf-slc__dot" x1="{x(stat.mean)}" y1="{y}" x2="{x(stat.mean)}" y2="{y}"/></g>')
    return (f'<svg class="bf-slc__plot" viewBox="0 0 {_W} {_H}" preserveAspectRatio="none" role="img" '
            f'aria-label="{_e(name)}: each model\'s mean and interval">{out}</svg>')


def _gap_cell(stats: list[Stat], focus: int) -> str:
    texts = " ".join(f'data-gap-text-{k}="{_num(_gap(stats, k), signed=True)}"' for k in range(len(stats)))
    return f'<span class="bf-slc__gap" {texts}>{_num(_gap(stats, focus), signed=True)}</span>'


def _hit(piece: Slice, targets: Targets | None, kind: str) -> tuple[str, str]:
    """A row's attributes and its name's, when its slice selects cases (#238)."""
    from briefing.lab._select import cell_attrs

    if targets is None:
        return "", ""
    why = targets.why_not(piece.column, kind)
    if why is not None or piece.test is None:
        title = why or "“other” stands for many values: it selects nothing."
        return f' title="{_e(title)}" data-bf-unselectable', ""
    row = f' data-bf-column="{_e(piece.column)}" data-bf-test="{_e(json.dumps({"kind": "cells"}))}"'
    name = ' role="button" tabindex="0"' + cell_attrs(piece.value, piece.value, piece.test)
    return row, name


def _row(i: int, piece: Slice, metric: str, result: Result, span: tuple[float, float], focus: int,
         targets: Targets | None, kinds: dict[str, str]) -> str:
    stats, overall = piece.stats[metric], result.overall[metric]
    keys = " ".join(
        f'data-mean-{k}="{_key(stats[k].mean)}" data-gap-{k}="{_key(_gap(stats, k))}" '
        f'data-dev-{k}="{_key(_dev(stats, overall, k))}"' for k in range(len(result.models))
    )
    name = f"{piece.column} = {piece.value}"
    row_attrs, name_attrs = _hit(piece, targets, kinds[piece.column])
    return (
        f'<div class="bf-slc__row" data-i="{i}" data-name="{_e(name)}" data-size="{piece.size}" {keys}{row_attrs}>'
        f'<span class="bf-slc__name"{name_attrs}><span class="bf-slc__col">{_e(piece.column)}</span> = '
        f"{_e(piece.value)}</span>"
        f'<span class="bf-slc__size">{piece.size:,}</span>'
        f"{_plot(stats, overall, result.models, span, name)}{_gap_cell(stats, focus)}</div>"
    )


def order(result: Result, metric: str, sort: str, focus: int) -> list[int]:
    """The slices' order: by *sort* for the model *focus*, missing values last, then as listed.

    slices.js sorts the same way, on the same keys, so a reader who changes the sort and comes
    back finds the order the page opened with.
    """
    def key(i: int) -> tuple[bool, float, int]:
        stats = result.slices[i].stats[metric]
        if sort == "size":
            return False, -float(result.slices[i].size), i
        value = {"drop": _gap(stats, focus), "lowest": stats[focus].mean,
                 "far": _dev(stats, result.overall[metric], focus)}[sort]
        if value is None:
            return True, 0.0, i
        return False, (-value if sort == "far" else value), i

    return sorted(range(len(result.slices)), key=key)


def _table(result: Result, m: int, focus: int, sort: str, targets: Targets | None, kinds: dict[str, str]) -> str:
    metric = result.metrics[m]
    span = _span(result, metric)
    overall = result.overall[metric]
    all_row = (
        '<div class="bf-slc__row bf-slc__row--all"><span class="bf-slc__name">all cases</span>'
        f'<span class="bf-slc__size">{max((s.n for s in overall), default=0):,}</span>'
        f'{_plot(overall, overall, result.models, span, "all cases")}{_gap_cell(overall, focus)}</div>'
    )
    rows = "".join(_row(i, result.slices[i], metric, result, span, focus, targets, kinds)
                   for i in order(result, metric, sort, focus))
    head = (f'<div class="bf-slc__axis"><span>slice</span><span>cases</span>'
            f'<span class="bf-slc__ticks"><span>{_num(span[0])}</span><span>{_e(metric)}</span>'
            f'<span>{_num(span[1])}</span></span><span>gap</span></div>')
    hidden = " hidden" if m else ""
    return (f'<section class="bf-slc__table" data-metric="{m}"{hidden}>{head}{all_row}'
            f'<div class="bf-slc__rows">{rows}</div></section>')


def _controls(result: Result, block: SliceCompare, focus: int, sort: str) -> str:
    def options(items: list[tuple[str, str]], chosen: str) -> str:
        return "".join(f'<option value="{_e(v)}"{" selected" if v == chosen else ""}>{_e(text)}</option>'
                       for v, text in items)

    sorts = [(v, text) for v, text in SORTS if v != "drop" or len(result.models) > 1]
    metric = options([(str(k), m) for k, m in enumerate(result.metrics)], "0")
    models = options([(str(k), m) for k, m in enumerate(result.models)], str(focus))
    boxes = "".join(
        f'<label class="bf-slc__check"><input type="checkbox" class="bf-slc__model" value="{k}" checked> '
        f'<span class="bf-slc__swatch" data-k="{k}"></span>{_e(m)}</label>' for k, m in enumerate(result.models)
    )
    return (
        '<div class="bf-slc__controls" hidden>'
        f'<label class="bf-slc__ctrl">Metric <select class="bf-slc__metric">{metric}</select></label>'
        f'<label class="bf-slc__ctrl">Sort by <select class="bf-slc__sort">{options(sorts, sort)}</select></label>'
        f'<label class="bf-slc__ctrl">for <select class="bf-slc__focus">{models}</select></label>'
        '<input type="search" class="bf-slc__search" placeholder="Search slices" aria-label="Search slices">'
        f'<label class="bf-slc__ctrl">Min. cases <input type="number" class="bf-slc__min" min="{block.min_size}" '
        f'value="{block.min_size}" step="1"></label>'
        f'<span class="bf-slc__group" role="group" aria-label="Models shown">{boxes}</span>'
        '<span class="bf-slc__shown" aria-live="polite"></span></div>'
    )


def render_slices(block: SliceCompare, idgen: IdGen | None = None) -> str:
    """Render a :class:`~briefing.lab.SliceCompare`: a legend, the controls, then a table per metric."""
    from briefing.lab._select import Targets, check_selects, sender_attrs
    from briefing.renderers.columns import col_kind

    result = block.result
    selects = check_selects(block.selects, "SliceCompare")
    targets = Targets(block, selects, idgen) if selects and idgen is not None else None
    kinds = {c: col_kind(block.cases[c]) for c in {s.column for s in result.slices}}
    focus = 1 if len(result.models) > 1 else 0
    sort = "drop" if len(result.models) > 1 else "lowest"
    legend = "".join(
        f'<span class="bf-slc__model-name"><span class="bf-slc__swatch" data-k="{k}"></span>{_e(m)}'
        f'{" <small>baseline</small>" if k == 0 and len(result.models) > 1 else ""}</span>'
        for k, m in enumerate(result.models)
    )
    note = (f'<span class="bf-slc__note">Dots: means; bars: 95 % intervals ({RESAMPLES} bootstrap resamples); '
            "dashed: each model's overall mean.</span>")
    tables = "".join(_table(result, m, focus, sort, targets, kinds) for m in range(len(result.metrics)))
    if not result.slices:
        tables += f'<p class="bf-slc__empty">No slice has {block.min_size} cases or more.</p>'
    left = (f'<p class="bf-slc__left">{result.left_out} slice{"s" if result.left_out != 1 else ""} with fewer '
            f"than {block.min_size} cases left out.</p>" if result.left_out else "")
    return (
        f'<div class="bf-block bf-slicecmp" data-focus="{focus}"{sender_attrs(targets, "slices", block)}>'
        f'<div class="bf-slc__legend">{legend}{note}</div>{_controls(result, block, focus, sort)}'
        f"{tables}{left}</div>"
    )


__all__ = ["SORTS", "order", "render_slices"]
