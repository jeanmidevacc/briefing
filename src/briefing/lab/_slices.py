"""SliceCompare's numbers (#241): slices of the cases, and each model's mean in each, with an interval.

A slice is one value of one slice column of ``cases`` (every column but ``case`` and
``prompt``): numbers and dates cut into ``BINS`` equal bins as ``DataCompare`` cuts them
(``_compare._histograms``), categories as their ``TOP`` most common values, the rest in one
"other" slice. A slice with fewer than ``min_size`` cases is left out: its gaps would be noise.

Per slice, metric and model: the mean of the values the model has there, and a 95 %
interval from a seeded bootstrap (``RESAMPLES`` resamples of the slice's cases), so the same
input gives the same intervals on every run. Means are rounded to ``DECIMALS`` places so
platforms that sum floats differently write the same report.
"""
from __future__ import annotations

import datetime as dt
import math
import typing as t
from dataclasses import dataclass, field

if t.TYPE_CHECKING:
    import numpy as np
    import pandas as pd

BINS = 8
TOP = 20
RESAMPLES = 400
DECIMALS = 9
SEED = 0
#: Values gathered at once by the bootstrap: resamples are drawn in chunks under this.
_CHUNK = 4_000_000


@dataclass
class Stat:
    """One model's numbers in one slice, for one metric (None where it has no value there)."""

    mean: float | None
    low: float | None
    high: float | None
    n: int


@dataclass
class Slice:
    column: str
    value: str  # how the slice is named: "fr", "3–5", "other"
    size: int  # cases
    test: dict[str, t.Any] | None  # how a receiver finds its rows (#238); None for "other"
    stats: dict[str, list[Stat]] = field(default_factory=dict)  # metric -> per model


@dataclass
class Result:
    models: list[str]  # the baseline first
    metrics: list[str]
    overall: dict[str, list[Stat]]  # metric -> per model, over every case
    slices: list[Slice]
    left_out: int  # slices smaller than min_size


def _round(value: float) -> float | None:
    return None if math.isnan(value) else round(value, DECIMALS)


def _number(value: float) -> str:
    from briefing.lab._render_profile import _fmt_num

    return str(_fmt_num(value))


def _date(ns: float) -> str:
    stamp = dt.datetime(1970, 1, 1) + dt.timedelta(microseconds=ns / 1000)
    return stamp.strftime("%Y-%m-%d %H:%M") if stamp.hour or stamp.minute else stamp.strftime("%Y-%m-%d")


_Cut: t.TypeAlias = "list[tuple[str, np.ndarray, dict[str, t.Any] | None]]"


def _cut(name: str, series: pd.Series) -> _Cut:
    """The slices of one column: (its name, the positions of its cases, its test)."""
    import numpy as np

    from briefing.lab._compare import _epoch_ns, _finite, _histograms, kind_of
    from briefing.lab._select import bins_test
    from briefing.renderers.columns import text

    kind = kind_of(series)
    positions = np.arange(len(series))
    if kind in ("numeric", "datetime"):
        if kind == "numeric":
            raw = series.to_numpy(dtype="float64", na_value=np.nan)
            keep = np.isfinite(raw)
            values, found = raw[keep], _finite(series)
        else:
            keep = series.notna().to_numpy()
            values = _epoch_ns(series).astype("float64")
            found = values
        distinct = np.unique(found)
        if kind == "numeric" and len(distinct) <= 2 * BINS and bool(np.all(distinct == np.round(distinct))):
            # A few whole numbers (words in a query, a rating): one slice each, not fractional bins.
            each: _Cut = [(_number(float(v)), positions[keep][values == v],
                           {"kind": "range", "column": name, "min": float(v), "max": float(v), "closed": "both"})
                          for v in distinct]
            return each
        edges, _, binning = _histograms([found], BINS)
        if binning is None:
            return []
        low, high, scale = binning
        bins = len(edges) - 1
        if low == high:
            index = np.zeros(len(values), dtype="int64")
        else:
            index = np.minimum(((values * scale - low * scale) / (high * scale - low * scale) * bins).astype("int64"),
                               bins - 1)
        show = _date if kind == "datetime" else _number
        unit = 1_000_000 if kind == "datetime" else 1  # a receiver holds dates in milliseconds
        test = bins_test(low, high, scale, bins, unit)
        out: _Cut = []
        for b in range(bins):
            label = show(edges[b]) if bins == 1 else f"{show(edges[b])}–{show(edges[b + 1])}"
            out.append((label, positions[keep][index == b], {**test, "kind": "bin", "column": name, "bin": b}))
        return out
    texts = series.map(lambda v: None if v is None or (isinstance(v, float) and math.isnan(v)) else text(v))
    present = texts.notna().to_numpy()
    counts = texts[present].value_counts()
    top = sorted(counts.index, key=lambda v: (-int(counts[v]), str(v)))[:TOP]
    levels: _Cut = [(str(v), positions[(texts == v).to_numpy() & present],
                     {"kind": "value", "column": name, "value": str(v)}) for v in top]
    rest = present & ~texts.isin(top).to_numpy()
    if rest.any():
        levels.append(("other", positions[rest], None))
    return levels


def _stats(values: np.ndarray, rows: np.ndarray, rng: np.random.Generator) -> list[Stat]:
    """Each model's mean over *rows* of *values* (cases × models, NaN where missing), with a bootstrap interval."""
    import warnings

    import numpy as np

    part = values[rows]
    k, models = part.shape
    counts = (~np.isnan(part)).sum(axis=0)
    samples = []
    chunk = max(1, min(RESAMPLES, _CHUNK // max(1, k * models)))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)  # "mean of empty slice": a model with no value there
        means = np.nanmean(part, axis=0) if k else np.full(models, np.nan)
        drawn = 0
        while drawn < RESAMPLES and k:
            size = min(chunk, RESAMPLES - drawn)
            picks = rng.integers(0, k, size=(size, k))
            samples.append(np.nanmean(part[picks], axis=1))
            drawn += size
    resampled = np.concatenate(samples) if samples else np.full((1, models), np.nan)
    out = []
    for m in range(models):
        if not counts[m]:
            out.append(Stat(None, None, None, 0))
            continue
        column = resampled[:, m]
        column = column[~np.isnan(column)]
        low, high = (np.percentile(column, [2.5, 97.5]) if column.size else (np.nan, np.nan))
        out.append(Stat(_round(float(means[m])), _round(float(low)), _round(float(high)), int(counts[m])))
    return out


def compute(case_ids: list[str], cases: pd.DataFrame, scores: pd.DataFrame, baseline: str | None,
            min_size: int) -> Result:
    """Every slice of *cases* and each model's numbers in it, from checked frames (``_evals``)."""
    import numpy as np

    from briefing._error import BriefingError

    models = list(dict.fromkeys(scores["model"]))
    if baseline is not None:
        if baseline not in models:
            raise BriefingError(f"SliceCompare 'baseline' is one of the models, {', '.join(map(repr, models))}; "
                                f"not {baseline!r}.")
        models = [baseline] + [m for m in models if m != baseline]
    metrics = list(dict.fromkeys(scores["metric"]))
    position = {case: i for i, case in enumerate(case_ids)}
    matrices: dict[str, np.ndarray] = {}
    for metric in metrics:
        grid = np.full((len(case_ids), len(models)), np.nan)
        part = scores[scores["metric"] == metric]
        rows = part["case"].map(position).to_numpy()
        cols = part["model"].map({m: k for k, m in enumerate(models)}).to_numpy()
        grid[rows, cols] = part["value"].to_numpy()
        matrices[metric] = grid
    everyone = np.arange(len(case_ids))
    rng = np.random.default_rng(SEED)
    overall = {metric: _stats(matrices[metric], everyone, rng) for metric in metrics}
    slices: list[Slice] = []
    left_out = 0
    for column in [c for c in cases.columns if c not in ("case", "prompt")]:
        for value, rows, test in _cut(column, cases[column]):
            if len(rows) < min_size:
                left_out += len(rows) > 0
                continue
            piece = Slice(column, value, len(rows), test)
            for metric in metrics:
                # Each slice its own seed, from its place: the same intervals whatever else changes.
                piece.stats[metric] = _stats(matrices[metric], rows, np.random.default_rng([SEED, len(slices)]))
            slices.append(piece)
    return Result(models, metrics, overall, slices, left_out)


__all__ = ["BINS", "RESAMPLES", "TOP", "Result", "Slice", "Stat", "compute"]
