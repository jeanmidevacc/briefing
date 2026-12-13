"""Threshold rendering (#240): a slider, the confusion matrix, the metrics and three charts.

The numbers come from ``lab/_threshold.py``. Python draws the block at 0.50, which is what
prints and what a page without scripts shows; ``script.bf-thr__data`` holds the text of every
threshold and the curves' points, and ``lab/static/threshold.js`` swaps them in as the slider
moves. Chart geometry is shared with the script: a plot area from (``_X0``, ``_Y0``) to
(``_X1``, ``_Y1``) in a ``_W`` × ``_H`` viewBox.
"""
from __future__ import annotations

import html as _html
import typing as t

from briefing.lab._threshold import BINS, DEFAULT, STEPS, Metrics
from briefing.renderers.script_json import script_json

if t.TYPE_CHECKING:
    from briefing.lab._blocks import Threshold
    from briefing.lab._select import Targets
    from briefing.renderers.registry import IdGen

_W, _H = 200, 160
_X0, _X1, _Y0, _Y1 = 30, 194, 8, 130

#: The matrix's cells, in the order of At.texts(): actual class, predicted class.
CELLS = (("tp", True, True), ("fn", True, False), ("fp", False, True), ("tn", False, False))


def _e(text: object) -> str:
    return _html.escape(str(text))


def _x(v: float) -> float:
    return round(_X0 + v * (_X1 - _X0), 2)


def _y(v: float) -> float:
    return round(_Y1 - v * (_Y1 - _Y0), 2)


#: Where the axes are labelled, as a fraction of the axis and its text (#269).
_TICKS = ((0.0, "0"), (0.5, "0.5"), (1.0, "1"))


def _svg(cls: str, label: str, inner: str, x_title: str, y_title: str,
         y_ticks: t.Sequence[tuple[float, str]] = _TICKS) -> str:
    x_labels = "".join(f'<text class="bf-thr__tick" x="{_x(v)}" y="{_Y1 + 11}" text-anchor="middle">{_e(text)}</text>'
                       for v, text in _TICKS)
    y_labels = "".join(f'<text class="bf-thr__tick bf-thr__tick--y" x="{_X0 - 3}" y="{round(_y(v) + 3, 2)}" '
                       f'text-anchor="end">{_e(text)}</text>' for v, text in y_ticks)
    middle = (_Y0 + _Y1) / 2
    axes = (
        f'<line class="bf-thr__axis" x1="{_X0}" y1="{_Y1}" x2="{_X1}" y2="{_Y1}"/>'
        f'<line class="bf-thr__axis" x1="{_X0}" y1="{_Y0}" x2="{_X0}" y2="{_Y1}"/>'
        f'{x_labels}{y_labels}'
        f'<text class="bf-thr__title" x="{(_X0 + _X1) / 2}" y="{_H - 4}" text-anchor="middle">{_e(x_title)}</text>'
        f'<text class="bf-thr__title" x="7" y="{middle}" text-anchor="middle" '
        f'transform="rotate(-90 7 {middle})">{_e(y_title)}</text>'
    )
    return (f'<svg class="bf-thr__svg {cls}" viewBox="0 0 {_W} {_H}" role="img" aria-label="{_e(label)}">'
            f"{axes}{inner}</svg>")


def count_tick(top: int) -> tuple[int, str]:
    """The histogram's top tick: the largest bin's count, floored to one significant digit (#269).

    It's written short (``2k``, ``30k``, ``1M``) so it fits left of the axis.
    """
    if top < 1:
        return 1, "1"
    tick = int(str(top)[0]) * 10 ** (len(str(top)) - 1)
    for size, suffix in ((10**9, "G"), (10**6, "M"), (10**3, "k")):
        if tick >= size:
            return tick, f"{tick // size}{suffix}"
    return tick, str(tick)


def _point(x: float | None, y: float | None) -> str:
    hidden = " hidden" if x is None or y is None else ""
    cx, cy = (_x(x), _y(y)) if x is not None and y is not None else (_X0, _Y1)
    return f'<circle class="bf-thr__point" cx="{cx}" cy="{cy}" r="3.5"{hidden}/>'


def _curves(metrics: Metrics) -> str:
    current = metrics.at[DEFAULT]
    pr = " ".join(f"{_x(m.recall)},{_y(m.precision)}" for m in metrics.at
                  if m.recall is not None and m.precision is not None)
    roc = " ".join(f"{_x(m.fpr)},{_y(m.recall)}" for m in metrics.at if m.fpr is not None and m.recall is not None)
    pr_svg = _svg("bf-thr__pr", "Precision against recall, at every threshold",
                  f'<polyline class="bf-thr__curve" points="{pr}"/>{_point(current.recall, current.precision)}',
                  "recall", "precision")
    auc = f" (ROC AUC {metrics.auc:.3f})" if metrics.auc is not None else ""
    roc_svg = _svg("bf-thr__roc", f"True positive rate against false positive rate{auc}",
                   f'<line class="bf-thr__chance" x1="{_X0}" y1="{_Y1}" x2="{_X1}" y2="{_Y0}"/>'
                   f'<polyline class="bf-thr__curve" points="{roc}"/>{_point(current.fpr, current.recall)}',
                   "false positive rate", "true positive rate")
    positives, negatives = metrics.histogram
    top = max(positives + negatives) or 1
    step = (_X1 - _X0) / BINS
    bars = ""
    for k, (yes, no) in enumerate(zip(positives, negatives, strict=True)):
        x = round(_X0 + k * step, 2)
        for count, cls, offset in ((no, "bf-thr__bar--no", 0.0), (yes, "bf-thr__bar--yes", step / 2)):
            if count:
                height = round(count / top * (_Y1 - _Y0), 2)
                bars += (f'<rect class="bf-thr__bar {cls}" x="{round(x + offset, 2)}" y="{round(_Y1 - height, 2)}" '
                         f'width="{round(step / 2, 2)}" height="{height}"><title>{count:,}</title></rect>')
    line = _x(DEFAULT / 100)
    tick, tick_text = count_tick(max(positives + negatives))
    hist_svg = _svg("bf-thr__hist", "Scores by label, with the threshold",
                    f'{bars}<line class="bf-thr__line" x1="{line}" y1="{_Y0}" x2="{line}" y2="{_Y1}"/>',
                    "score", "examples", ((0.0, "0"), (tick / top, tick_text)))
    return (f'<div class="bf-thr__charts">{pr_svg}{roc_svg}<figure class="bf-thr__hist-box">{hist_svg}'
            '<figcaption class="bf-thr__legend"><span class="bf-thr__key bf-thr__key--yes"></span>actually yes '
            '<span class="bf-thr__key bf-thr__key--no"></span>actually no</figcaption></figure></div>')


# ── the matrix and the selection ──────────────────────────────────────────────


def _label_tests(block: Threshold) -> dict[str, dict[str, t.Any]]:
    """How a receiver tells an actual yes from a no, by the kind of its ``label`` column."""
    from briefing.lab._select import with_group
    from briefing.renderers.columns import col_kind

    kind = col_kind(block.predictions["label"])
    numeric = kind == "numeric"
    out = {}
    for name, value in (("yes", True), ("no", False)):
        test = with_group({"kind": "range", "column": "score", "min": 0, "max": 1, "closed": "both"}, "label",
                          int(value) if numeric else value, kind)
        out[name] = test["tests"][1]
    return out


def cell_test(cell: str, index: int, labels: dict[str, dict[str, t.Any]]) -> dict[str, t.Any]:
    """The rows of one matrix cell at threshold *index*: a score range and an actual class."""
    actual, predicted = next((a, p) for name, a, p in CELLS if name == cell)
    threshold = index / 100
    score: dict[str, t.Any] = ({"kind": "range", "column": "score", "min": threshold, "max": 1, "closed": "both"}
                               if predicted else {"kind": "range", "column": "score", "min": 0, "max": threshold})
    return {"kind": "all", "tests": [score, labels["yes" if actual else "no"]]}


def cell_label(cell: str, index: int) -> str:
    actual, predicted = next((a, p) for name, a, p in CELLS if name == cell)
    return f"{'≥' if predicted else '<'} {index / 100:.2f}, actually {'yes' if actual else 'no'}"


def _matrix(block: Threshold, targets: Targets | None, labels: dict[str, dict[str, t.Any]] | None) -> str:
    from briefing.lab._select import cell_attrs
    from briefing.renderers.columns import col_kind

    texts = block.metrics.at[DEFAULT].texts()
    why = None
    if targets is not None:
        why = targets.why_not("score", "numeric") or targets.why_not("label", col_kind(block.predictions["label"]))
    on = targets is not None and why is None and labels is not None
    attrs = ""
    if targets is not None:
        attrs = (f' title="{_e(why)}" data-bf-unselectable' if why is not None
                 else ' data-bf-column="score" data-bf-test="{&quot;kind&quot;: &quot;cells&quot;}"')

    def cell(k: int) -> str:
        name = CELLS[k][0]
        hit = ""
        if on and labels is not None:
            hit = ' role="button" tabindex="0"' + cell_attrs(name, cell_label(name, DEFAULT),
                                                             cell_test(name, DEFAULT, labels))
        return (f'<td class="bf-thr__cell bf-thr__cell--{name}" data-cell="{name}"{hit}>'
                f'<b class="bf-thr__count">{texts[k]}</b><small class="bf-thr__rate">{texts[k + 4]}</small></td>')

    return (
        f'<table class="bf-thr__matrix"{attrs}><thead><tr><td></td><th scope="col">predicted yes</th>'
        '<th scope="col">predicted no</th></tr></thead><tbody>'
        f'<tr><th scope="row">actually yes</th>{cell(0)}{cell(1)}</tr>'
        f'<tr><th scope="row">actually no</th>{cell(2)}{cell(3)}</tr></tbody></table>'
    )


def _metrics(texts: list[str]) -> str:
    names = ("precision", "recall", "F1", "accuracy")
    return '<dl class="bf-thr__metrics">' + "".join(
        f'<div><dt>{name}</dt><dd data-metric="{k}">{texts[8 + k]}</dd></div>' for k, name in enumerate(names)
    ) + "</dl>"


def _payload(metrics: Metrics, labels: dict[str, dict[str, t.Any]] | None) -> dict[str, t.Any]:
    def r(v: float | None) -> float | None:
        return None if v is None else round(v, 4)

    return {
        "texts": [m.texts() for m in metrics.at],
        "points": [[r(m.recall), r(m.precision), r(m.fpr)] for m in metrics.at],
        "best": metrics.best,
        "labels": labels,
    }


# ── public entry ──────────────────────────────────────────────────────────────


def render_threshold(block: Threshold, idgen: IdGen | None = None) -> str:
    """Render a :class:`~briefing.lab.Threshold` block: the controls, the matrix and metrics, the charts."""
    from briefing.lab._select import Targets, check_selects, sender_attrs

    metrics = block.metrics
    selects = check_selects(block.selects, "Threshold")
    targets = Targets(block, selects, idgen) if selects and idgen is not None else None
    labels = _label_tests(block) if targets is not None else None
    total = metrics.positives + metrics.negatives
    auc = f" · ROC AUC {metrics.auc:.3f}" if metrics.auc is not None else ""
    best = metrics.best
    controls = (
        '<div class="bf-thr__head"><label class="bf-thr__control">Threshold '
        f'<input type="range" class="bf-thr__slider" min="0" max="{STEPS - 1}" step="1" value="{DEFAULT}" '
        f'aria-valuetext="{DEFAULT / 100:.2f}" disabled>'
        f'<output class="bf-thr__value">{DEFAULT / 100:.2f}</output></label>'
        f'<button type="button" class="bf-thr__best" data-index="{best}" disabled>Best F1 at {best / 100:.2f}</button>'
        f'<span class="bf-thr__summary">{total:,} examples · {metrics.positives:,} actually yes{auc}</span></div>'
    )
    data = script_json(_payload(metrics, labels))
    return (
        f'<div class="bf-block bf-threshold"{sender_attrs(targets, "threshold", block)}>{controls}'
        f'<div class="bf-thr__body">{_matrix(block, targets, labels)}'
        f"{_metrics(metrics.at[DEFAULT].texts())}</div>{_curves(metrics)}"
        f'<script type="application/json" class="bf-thr__data">{data}</script></div>'
    )


__all__ = ["CELLS", "cell_label", "cell_test", "render_threshold"]
