"""Threshold's numbers (#240): every metric at 101 thresholds, computed once in Python.

An example is predicted positive when its ``score`` is at least the threshold ``i / 100``.
The page carries, for each threshold, the counts and the text it shows (formatted here, so
the browser only swaps text and never rounds differently), and a few points for the curves:
a few KB, whatever the number of rows.
"""
from __future__ import annotations

import typing as t
from dataclasses import dataclass

if t.TYPE_CHECKING:
    import numpy as np

STEPS = 101  # thresholds 0.00, 0.01 … 1.00
BINS = 20  # the score histograms' bins, 0.05 wide
DEFAULT = 50  # the threshold shown first: 0.50


def ratio(top: int, bottom: int) -> float | None:
    return top / bottom if bottom else None


def three(value: float | None) -> str:
    return "—" if value is None else f"{value:.3f}"


def percent(value: float | None) -> str:
    return "—" if value is None else f"{value * 100:.1f}%"


@dataclass(frozen=True)
class At:
    """The confusion matrix at one threshold, and what follows from it."""

    tp: int
    fp: int
    fn: int
    tn: int

    @property
    def precision(self) -> float | None:
        return ratio(self.tp, self.tp + self.fp)

    @property
    def recall(self) -> float | None:
        return ratio(self.tp, self.tp + self.fn)

    @property
    def fpr(self) -> float | None:
        return ratio(self.fp, self.fp + self.tn)

    @property
    def f1(self) -> float | None:
        return ratio(2 * self.tp, 2 * self.tp + self.fp + self.fn)

    @property
    def accuracy(self) -> float | None:
        return ratio(self.tp + self.tn, self.tp + self.fp + self.fn + self.tn)

    def texts(self) -> list[str]:
        """What the page shows: the four counts, their share of their actual class, then the metrics."""
        positives, negatives = self.tp + self.fn, self.fp + self.tn
        return [
            f"{self.tp:,}", f"{self.fn:,}", f"{self.fp:,}", f"{self.tn:,}",
            percent(ratio(self.tp, positives)), percent(ratio(self.fn, positives)),
            percent(ratio(self.fp, negatives)), percent(ratio(self.tn, negatives)),
            three(self.precision), three(self.recall), three(self.f1), three(self.accuracy),
        ]


@dataclass(frozen=True)
class Metrics:
    """Everything Threshold shows, at every threshold."""

    at: list[At]
    positives: int
    negatives: int
    best: int  # the threshold with the best F1 (the lowest of equals)
    auc: float | None
    histogram: tuple[list[int], list[int]]  # per bin: positives, negatives


def compute(scores: np.ndarray, labels: np.ndarray) -> Metrics:
    """The metrics of *scores* (0…1) against *labels* (booleans)."""
    import numpy as np
    import pandas as pd

    positives, negatives = np.sort(scores[labels]), np.sort(scores[~labels])
    p, n = len(positives), len(negatives)
    at = []
    for i in range(STEPS):
        threshold = i / 100
        tp = p - int(np.searchsorted(positives, threshold, side="left"))  # scores >= threshold
        fp = n - int(np.searchsorted(negatives, threshold, side="left"))
        at.append(At(tp=tp, fp=fp, fn=p - tp, tn=n - fp))
    f1 = [m.f1 if m.f1 is not None else -1.0 for m in at]
    best = int(np.argmax(f1))
    auc = None
    if p and n:  # the chance a positive scores above a negative, ties counting half (Mann–Whitney)
        ranks = pd.Series(scores).rank(method="average").to_numpy()
        auc = float((ranks[labels].sum() - p * (p + 1) / 2) / (p * n))
    bins = np.minimum(np.floor(scores * BINS).astype(int), BINS - 1)
    histogram = (np.bincount(bins[labels], minlength=BINS).tolist(),
                 np.bincount(bins[~labels], minlength=BINS).tolist())
    return Metrics(at=at, positives=p, negatives=n, best=best, auc=auc, histogram=histogram)


__all__ = ["BINS", "DEFAULT", "STEPS", "At", "Metrics", "compute"]
