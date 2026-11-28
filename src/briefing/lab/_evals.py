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


__all__ = ["PREDICTIONS", "check_columns", "check_predictions"]
