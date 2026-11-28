"""The evaluation frames (#239), checked once for every evaluation block.

Fixed column names, as in ``RecInspector``: the code that feeds the blocks can't drift from
them, and a missing column raises an error that names it and says to rename it.

| Frame | One row per | Columns |
| --- | --- | --- |
| ``predictions`` | example | ``score`` (0 to 1), ``label`` (True or False); others can group |
| ``cases`` | test case | ``case``; optional ``prompt``; any other column is a slice column |
| ``scores`` | case, model and metric | ``case``, ``model``, ``metric``, ``value`` |

``bf.datasets.load("evals")`` gives a sample of each.
"""
from __future__ import annotations

import math
import typing as t

from briefing._error import BriefingError

if t.TYPE_CHECKING:
    import numpy as np
    import pandas as pd

PREDICTIONS = ("score", "label")
CASES = ("case",)
SCORES = ("case", "model", "metric", "value")

#: What one evaluation block holds: models side by side, metrics to switch between, cases.
MAX_MODELS, MAX_METRICS, MAX_CASES = 4, 8, 100_000


def check_columns(frame: pd.DataFrame, block: str, argument: str, needed: tuple[str, ...]) -> None:
    """Raise when *frame* lacks one of the *needed* columns, naming them and the ones it has."""
    have = [str(c) for c in frame.columns]
    missing = [c for c in needed if c not in have]
    if not missing:
        return
    has = ", ".join(have) if have else "no columns"
    raise BriefingError(
        f"{block} '{argument}' needs the columns {', '.join(needed)}; it has {has}. Rename yours first, "
        f"such as {argument}.rename(columns={{'your_{missing[0]}_column': '{missing[0]}'}})."
    )


def _missing(count: int, column: str, argument: str, block: str) -> BriefingError:
    rows = "row" if count == 1 else "rows"
    return BriefingError(
        f"{block} '{argument}' has {count:,} {rows} without a {column}; drop them first, "
        f"such as {argument}.dropna(subset=['{column}'])."
    )


def check_predictions(frame: pd.DataFrame, block: str = "Threshold") -> tuple[np.ndarray, np.ndarray]:
    """The ``score`` (floats in 0…1) and ``label`` (booleans) of a ``predictions`` frame, checked."""
    import numpy as np
    import pandas as pd

    check_columns(frame, block, "predictions", PREDICTIONS)
    frame = frame.rename(columns=str)
    if frame.empty:
        raise BriefingError(f"{block} 'predictions' is empty: it needs one row per example.")
    score, label = frame["score"], frame["label"]
    if not pd.api.types.is_numeric_dtype(score) or pd.api.types.is_bool_dtype(score):
        raise BriefingError(f"{block} 'predictions' column 'score' holds numbers from 0 to 1, not {score.dtype}.")
    if score.isna().any():
        raise _missing(int(score.isna().sum()), "score", "predictions", block)
    values = score.to_numpy(dtype=float)
    outside = int(((values < 0) | (values > 1) | ~np.isfinite(values)).sum())
    if outside:
        raise BriefingError(
            f"{block} 'predictions' has {outside:,} score{'s' if outside > 1 else ''} outside 0 to 1: "
            "a score is a probability, such as model.predict_proba(X)[:, 1]."
        )
    if label.isna().any():
        raise _missing(int(label.isna().sum()), "label", "predictions", block)
    if pd.api.types.is_bool_dtype(label):
        labels = label.to_numpy(dtype=bool)
    else:
        found = set(label.unique().tolist())
        if not found <= {True, False} or any(isinstance(v, float) and not math.isfinite(v) for v in found):
            shown = ", ".join(repr(v) for v in sorted(found, key=repr)[:4])
            raise BriefingError(
                f"{block} 'predictions' column 'label' holds True or False (or 1 and 0), not {shown}. "
                "Compare it first, such as predictions['label'] = predictions['outcome'] == 'churned'."
            )
        labels = label.to_numpy() == 1
    return values, labels


def _ids(series: pd.Series, column: str, argument: str, block: str) -> list[str]:
    """A column of ids as text (``7``, ``7.0`` and ``"7"`` alike), none missing."""
    from briefing.lab._recs import key

    out = [key(v) for v in series.tolist()]
    missing = sum(v is None for v in out)
    if missing:
        raise _missing(missing, column, argument, block)
    return t.cast(list[str], out)


def _shown(values: t.Iterable[str]) -> str:
    items = list(values)
    return ", ".join(map(repr, items[:3])) + (" …" if len(items) > 3 else "")


def check_cases(frame: pd.DataFrame, block: str) -> tuple[list[str], pd.DataFrame]:
    """The case ids of a ``cases`` frame (unique, as text), and the frame with text column names."""
    check_columns(frame, block, "cases", CASES)
    frame = frame.rename(columns=str)
    if frame.empty:
        raise BriefingError(f"{block} 'cases' is empty: it needs one row per test case.")
    if len(frame) > MAX_CASES:
        raise BriefingError(f"{block} takes up to {MAX_CASES:,} cases; 'cases' has {len(frame):,}. Sample them first.")
    ids = _ids(frame["case"], "case", "cases", block)
    seen: set[str] = set()
    twice: list[str] = []
    for case in ids:
        if case in seen:
            twice.append(case)
        seen.add(case)
    if twice:
        raise BriefingError(f"{block} 'cases' lists some cases more than once: {_shown(dict.fromkeys(twice))}.")
    return ids, frame


def check_scores(frame: pd.DataFrame, cases: list[str], block: str) -> pd.DataFrame:
    """A ``scores`` frame as text ids and float values, every case known, no (case, model, metric) twice."""
    import pandas as pd

    check_columns(frame, block, "scores", SCORES)
    frame = frame.rename(columns=str)
    if frame.empty:
        raise BriefingError(f"{block} 'scores' is empty: it needs one row per case, model and metric.")
    out = pd.DataFrame({
        "case": _ids(frame["case"], "case", "scores", block),
        "model": _ids(frame["model"], "model", "scores", block),
        "metric": _ids(frame["metric"], "metric", "scores", block),
    })
    value = frame["value"]
    if not pd.api.types.is_numeric_dtype(value) or pd.api.types.is_bool_dtype(value):
        raise BriefingError(f"{block} 'scores' column 'value' holds numbers, not {value.dtype}.")
    if value.isna().any():
        raise _missing(int(value.isna().sum()), "value", "scores", block)
    out["value"] = value.to_numpy(dtype=float)
    unknown = sorted(set(out["case"]) - set(cases))
    if unknown:
        raise BriefingError(f"{block} 'scores' has cases that 'cases' doesn't list: {_shown(unknown)}.")
    twice = out.duplicated(["case", "model", "metric"])
    if twice.any():
        first = out[twice].iloc[0]
        raise BriefingError(
            f"{block} 'scores' has {int(twice.sum()):,} rows that repeat a case, model and metric, such as "
            f"{first['case']!r}, {first['model']!r}, {first['metric']!r}: keep one value for each."
        )
    for what, limit in (("model", MAX_MODELS), ("metric", MAX_METRICS)):
        found = list(dict.fromkeys(out[what]))
        if len(found) > limit:
            raise BriefingError(
                f"{block} shows up to {limit} {what}s; 'scores' has {len(found)}: {_shown(found)}. "
                f"Keep the ones to compare, such as scores[scores.{what}.isin([...])]."
            )
    return out


__all__ = ["CASES", "MAX_CASES", "MAX_METRICS", "MAX_MODELS", "PREDICTIONS", "SCORES", "check_cases",
           "check_columns", "check_predictions", "check_scores"]
