"""``briefing.lab`` blocks: DataProfile, DataDive.

DataProfile  — per-column statistics with inline SVG mini-charts.
DataDive     — interactive dot explorer drawn with hand-rolled SVG + vanilla JS.

These live in ``briefing.lab`` (``pip install briefing[lab]``) to keep the core
grammar small. The classes here define the public API surface; rendering logic
lives in ``briefing/lab/_render_profile.py`` and ``briefing/lab/_render_datadive.py``.
"""
from __future__ import annotations

import datetime as dt
import functools
import math
import re
import typing as t
import warnings
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from briefing._colors import CSS_COLOR
from briefing._error import BriefingError
from briefing._frames import to_pandas
from briefing.blocks.base import Block, BlockId
from briefing.scale import Scale

if t.TYPE_CHECKING:
    import pandas as pd


class DataProfile(Block):
    """Per-column statistical profiling block.

    For each column in the DataFrame, renders:

    - dtype, row count, missing % (highlighted in red when > 20 %)
    - **Numeric columns**: mean, std, min / quartiles / max + inline SVG histogram
    - **Categorical columns**: n_unique, top values + inline SVG bar chart
    - **Datetime columns**: range, gap detection

    Mini-charts are pure SVG — no plotting dependency.

    Args:
        df: The data, as any dataframe briefing accepts.
        missing_threshold: Share of missing values (0–1) above which a column's
            missing count is highlighted in red.
        max_categories: Most frequent values shown for categorical columns.
        selects: The ``name`` of a :class:`DataDive` in the same page (or a list of names):
            clicking a bar then highlights its rows there (Shift+click adds a bar of the
            same column; click it again, or press Esc, to clear). The DataDive matches the
            bar on the column of the same name.
        name: Stable block id (letters, digits, ``_`` and ``-``), its link in the report (``#page/name``).
        label: Tab or dropdown label when the block is inside a ``Select``.

    Example::

        bf.lab.DataProfile(df)
        bf.lab.DataProfile(df, missing_threshold=0.10)  # red at >10% missing
        bf.lab.DataProfile(df, selects="dive")  # its bars select rows in bf.lab.DataDive(df, name="dive")
    """

    embed_noun: t.ClassVar[str | None] = "profile"

    def __init__(
        self,
        df: pd.DataFrame | t.Any,
        missing_threshold: float = 0.20,
        max_categories: int = 20,
        selects: str | list[str] | None = None,
        name: BlockId | None = None,
        label: str | None = None,
    ) -> None:
        from briefing.lab._select import check_selects

        if not 0.0 <= missing_threshold <= 1.0:
            raise BriefingError("'missing_threshold' must be between 0.0 and 1.0.")
        check_selects(selects, "DataProfile")
        super().__init__(name=name, label=label)
        self.selects = selects
        self.df = to_pandas(df, block="DataProfile")
        self.missing_threshold = missing_threshold
        self.max_categories = max_categories


class DataCompare(Block):
    """Datasets compared column by column, such as train and test, or this run and the last.

    One row per column, as in Facets Overview: a line of statistics for each dataset, in
    that dataset's colour, and their distributions overlaid on one chart. Badges flag a
    column that only some datasets have, one whose type differs, and one that has
    **drifted**: its distance from the reference (the first dataset) is above
    ``distance_threshold``. Missing values and zeros above their thresholds are highlighted.

    Numbers and dates are drawn as histograms on bins every dataset shares; categories as
    bars of their most frequent values, or, above 20 distinct values, as a cumulative curve
    (how much of the data the top values cover). Every statistic is computed in Python:
    the report carries them, not the rows, so its size doesn't grow with the data.

    The distance is the **Jensen–Shannon distance** by default: symmetric, from 0 (the same
    distribution) to 1 (nothing in common), and the same for numbers, dates and categories.
    ``distance=`` names another measure, ``"hellinger"``, ``"total_variation"`` or
    ``"psi"`` (the population stability index), or takes a function of your own.

    Args:
        datasets: Two or more datasets, as ``{"train": df_a, "test": df_b}`` (any dataframe
            briefing accepts), or a list, named ``"1"``, ``"2"``…. The first is the reference
            the others are measured against.
        columns: The columns to compare, in this order. By default every column, in the
            order the datasets first have them.
        sort: The order of the rows: ``"name"``, or the largest ``"missing"`` share,
            ``"zeros"`` share, ``"non_uniformity"`` or ``"distance"`` first.
        missing_threshold: A share of missing values (0–1) above this is highlighted.
        zero_threshold: A share of zeros (0–1) above this is highlighted.
        distance: The measure of how far a dataset is from the reference: a name, or a
            function ``fn(p, q) -> float`` that gets the two distributions as NumPy arrays of
            proportions over the same bins (the reference's first, missing values left out).
        distance_threshold: A distance above this marks the column as drifted. By default
            0.10 for the named measures, 0.20 for ``"psi"``, and no badge for a function.
        distance_name: What the report calls the measure; by default its name, or the
            function's name.
        bins: Bins of the histograms of numbers and dates, shared by every dataset.
        selects: The ``name`` of a :class:`DataDive` in the same page (or a list of names):
            clicking a bar then highlights its rows there, as for :class:`DataProfile`. The
            DataDive holds one frame, so a bar selects its range or value in it, whichever
            dataset the bar came from.
        name: Stable block id (letters, digits, ``_`` and ``-``), its link in the report (``#page/name``).
        label: Tab or dropdown label when the block is inside a ``Select``.

    Example::

        data = bf.datasets.load("train_test")
        bf.lab.DataCompare({"train": data.train, "test": data.test})
        bf.lab.DataCompare({"last week": before, "this week": after}, sort="distance", distance="psi")
    """

    embed_noun: t.ClassVar[str | None] = "comparison"

    SORTS: t.ClassVar[tuple[str, ...]] = ("name", "missing", "zeros", "non_uniformity", "distance")
    MEASURES: t.ClassVar[tuple[str, ...]] = ("jensen_shannon", "hellinger", "total_variation", "psi")
    MAX_BINS: t.ClassVar[int] = 200

    def __init__(
        self,
        datasets: Mapping[str, pd.DataFrame | t.Any] | Sequence[pd.DataFrame | t.Any],
        columns: list[str] | None = None,
        sort: str = "name",
        missing_threshold: float = 0.05,
        zero_threshold: float = 0.20,
        distance: str | Callable[[t.Any, t.Any], float] = "jensen_shannon",
        distance_threshold: float | None = None,
        distance_name: str | None = None,
        bins: int = 20,
        selects: str | list[str] | None = None,
        name: BlockId | None = None,
        label: str | None = None,
    ) -> None:
        from briefing.lab import _compare
        from briefing.lab._select import check_selects

        check_selects(selects, "DataCompare")

        if isinstance(datasets, Mapping):
            named = {str(k): v for k, v in datasets.items()}
            if len(named) != len(datasets):
                raise BriefingError("DataCompare 'datasets' names must stay distinct as text.")
        elif isinstance(datasets, Sequence) and not isinstance(datasets, str):
            named = {str(k + 1): v for k, v in enumerate(datasets)}
        else:
            raise BriefingError(
                "DataCompare takes its datasets as a dict such as {'train': train, 'test': test}, "
                f"or a list; not {type(datasets).__name__}."
            )
        if len(named) < 2:
            raise BriefingError("DataCompare needs two or more datasets; for one, use bf.lab.DataProfile(df).")
        if any(not k.strip() for k in named):
            raise BriefingError("DataCompare 'datasets' names must not be empty.")
        for key, threshold in (("missing_threshold", missing_threshold), ("zero_threshold", zero_threshold)):
            if not isinstance(threshold, int | float) or isinstance(threshold, bool) or not 0 <= threshold <= 1:
                raise BriefingError(f"DataCompare '{key}' must be a share between 0 and 1, not {threshold!r}.")
        if sort not in self.SORTS:
            raise BriefingError(f"DataCompare 'sort' is one of {', '.join(map(repr, self.SORTS))}, not {sort!r}.")
        if isinstance(bins, bool) or not isinstance(bins, int) or not 2 <= bins <= self.MAX_BINS:
            raise BriefingError(f"DataCompare 'bins' must be a whole number from 2 to {self.MAX_BINS}, not {bins!r}.")
        if isinstance(distance, str):
            if distance not in _compare.MEASURES:
                raise BriefingError(
                    f"DataCompare 'distance' is one of {', '.join(map(repr, self.MEASURES))}, "
                    f"or a function fn(p, q) -> float; not {distance!r}."
                )
            measure, default_threshold = _compare.MEASURES[distance]
            title = _compare.MEASURE_TITLES[distance]
        elif callable(distance):
            measure, default_threshold = distance, None
            title = getattr(distance, "__name__", "custom distance")
        else:
            raise BriefingError(f"DataCompare 'distance' is a measure's name or a function, not {distance!r}.")
        if distance_threshold is not None and (
            isinstance(distance_threshold, bool) or not isinstance(distance_threshold, int | float)
            or not math.isfinite(distance_threshold) or distance_threshold < 0
        ):
            raise BriefingError(
                f"DataCompare 'distance_threshold' must be a number of 0 or more, not {distance_threshold!r}."
            )

        super().__init__(name=name, label=label)
        self.datasets = {k: to_pandas(v, block="DataCompare") for k, v in named.items()}
        frames = list(self.datasets.values())
        seen = list(dict.fromkeys(str(c) for frame in frames for c in frame.columns))
        if columns is not None:
            if isinstance(columns, str) or not isinstance(columns, Sequence):
                raise BriefingError(f"DataCompare 'columns' is a list of column names, not {columns!r}.")
            unknown = [c for c in columns if c not in seen]
            if unknown:
                raise BriefingError(f"DataCompare 'columns': no dataset has {', '.join(map(repr, unknown))}.")
            columns = list(dict.fromkeys(columns))
        self.columns = columns
        self.sort = sort
        self.missing_threshold = missing_threshold
        self.zero_threshold = zero_threshold
        self.distance = distance
        self.distance_threshold = distance_threshold
        self.distance_name = distance_name
        self.bins = bins
        self.selects = selects
        #: The measure's name on the page, and the threshold in force (None: no "drifted" badge).
        self.measure_title = distance_name or title
        self.threshold = distance_threshold if distance_threshold is not None else default_threshold
        # Column names as text: a frame's own labels may be numbers.
        texts = [frame.rename(columns=str) for frame in frames]
        self.compared = [_compare.compare_column(c, texts, bins) for c in (columns or seen)]
        for column in self.compared:
            _compare.measure_distances(column, measure, self.measure_title)


class RecInspector(Block):
    """Recommendations next to what each user did, one column per model.

    A summary first, one line per model over every user: how many recommendations users had
    already seen, how many items the model recommends (its coverage), how popular they are
    next to what users interact with, and how much of its lists each other model shares.
    Then one user at a time, picked from a list: their history, most recent first, and each
    model's list by rank. A recommended item is marked **seen** when it is already in the
    user's history, and **shared** when another model recommends it to them too.

    The frames have fixed column names, so a pipeline that feeds the inspector can't drift
    from it; other columns are ignored. Rename yours first when they differ:

    - ``history``: ``user``, ``item``, ``timestamp``, one row per interaction;
    - ``recs``: ``user``, ``item``, ``rank`` (1 first), ``model``, one row per recommendation;
    - ``items`` (optional): ``item``, ``title``. With it, items show their title, and the
      reader can switch back to their ids.

    The models and the users are the ones ``recs`` holds, in order: up to 4 models and 100
    users; sample users where you extract the data. Each list holds every row ``recs`` gives,
    so cut it to the top *k* there too. Popularity is an item's number of interactions in
    ``history``, which may hold more users than ``recs``.

    Args:
        history: What users did: any dataframe briefing accepts, with ``user``, ``item`` and
            ``timestamp`` (dates, times or numbers; a missing one sorts last).
        recs: What each model recommends: ``user``, ``item``, ``rank`` (a number, 1 first) and
            ``model``.
        items: The catalogue, optional: ``item`` and ``title``. Items without a title show
            their id.
        name: Stable block id (letters, digits, ``_`` and ``-``), its link in the report (``#page/name``).
        label: Tab or dropdown label when the block is inside a ``Select``.

    Example::

        bf.lab.RecInspector(history=interactions, recs=recommendations)
        bf.lab.RecInspector(history=interactions, recs=recommendations, items=catalog)
    """

    embed_noun: t.ClassVar[str | None] = "inspector"

    MAX_USERS: t.ClassVar[int] = 100
    MAX_MODELS: t.ClassVar[int] = 4

    def __init__(
        self,
        history: pd.DataFrame | t.Any,
        recs: pd.DataFrame | t.Any,
        items: pd.DataFrame | t.Any | None = None,
        name: BlockId | None = None,
        label: str | None = None,
    ) -> None:
        from briefing.lab import _recs

        super().__init__(name=name, label=label)
        self.history = to_pandas(history, block="RecInspector")
        self.recs = to_pandas(recs, block="RecInspector")
        self.items = None if items is None else to_pandas(items, block="RecInspector")
        self.inspection = _recs.inspect(self.history, self.recs, self.items)


class Threshold(Block):
    """Choose a yes-or-no model's threshold: what each threshold costs in false alarms and misses.

    A slider moves the threshold from 0 to 1 (arrow keys too); at each, the confusion matrix
    (counts, and each count's share of its actual class), precision, recall, F1 and accuracy.
    The precision–recall and ROC curves mark the current point, and the scores' histograms,
    by label, show the threshold's line. A button jumps to the threshold with the best F1.
    Every metric is computed in Python at 101 thresholds: the report carries a few KB,
    whatever the number of rows.

    The frame has fixed column names; other columns are ignored:

    - ``score``: a number from 0 to 1, such as ``model.predict_proba(X)[:, 1]``;
    - ``label``: what actually happened, ``True`` or ``False`` (or 1 and 0).

    An example is predicted positive when its score is at least the threshold.

    Args:
        predictions: One row per example: any dataframe briefing accepts, with ``score`` and
            ``label``.
        selects: The ``name`` of a :class:`DataDive` or a :class:`~briefing.DataTable` in the
            same page (or a list of names): clicking a cell of the confusion matrix then
            selects its rows there, by their ``score`` and ``label`` columns, and the
            selection follows the slider.
        name: Stable block id (letters, digits, ``_`` and ``-``), its link in the report (``#page/name``).
        label: Tab or dropdown label when the block is inside a ``Select``.

    Example::

        bf.lab.Threshold(predictions)
        bf.lab.Threshold(test.assign(score=model.predict_proba(X)[:, 1], label=y), selects="examples")
    """

    embed_noun: t.ClassVar[str | None] = "threshold"

    def __init__(
        self,
        predictions: pd.DataFrame | t.Any,
        selects: str | list[str] | None = None,
        name: BlockId | None = None,
        label: str | None = None,
    ) -> None:
        from briefing.lab import _evals, _threshold
        from briefing.lab._select import check_selects

        check_selects(selects, "Threshold")
        super().__init__(name=name, label=label)
        self.predictions = to_pandas(predictions, block="Threshold")
        self.selects = selects
        scores, labels = _evals.check_predictions(self.predictions)
        self.metrics = _threshold.compute(scores, labels)


class SliceCompare(Block):
    """Where a model does worse: its mean on each slice of the test cases, next to the others'.

    A slice is one value of one column of ``cases``: ``language = fr``, ``words = 12``. Numbers
    and dates are cut into 8 equal bins (whole numbers with few values, one slice each), and
    categories keep their 20 most common values, the rest as "other". Each row shows a slice's
    size and each model's mean, a dot with its 95 % interval (a seeded bootstrap: the same on
    every run), next to a dashed line at the model's overall mean. Sort by the lowest mean, the
    largest drop from the baseline, the furthest from the overall mean, or size; search the
    slices, raise the minimum size, switch the metric and the models shown. Every number is
    computed in Python: the report carries the slices, not the cases.

    The frames have fixed column names (``bf.datasets.load("evals")`` has both):

    - ``cases``: ``case``, an optional ``prompt``, and any other column is a slice column;
    - ``scores``: ``case``, ``model``, ``metric`` and ``value``, one row per case, model and metric.

    Up to 4 models, 8 metrics and 100,000 cases.

    Args:
        cases: One row per test case: any dataframe briefing accepts.
        scores: One row per case, model and metric.
        baseline: The model the others are compared with; by default the first in ``scores``.
        min_size: Slices with fewer cases are left out: their means would be noise.
        selects: The ``name`` of a :class:`DataDive` or a :class:`~briefing.DataTable` in the
            same page (or a list of names): clicking a slice's name then selects its cases
            there, by the slice's column.
        name: Stable block id (letters, digits, ``_`` and ``-``), its link in the report (``#page/name``).
        label: Tab or dropdown label when the block is inside a ``Select``.

    Example::

        evals = bf.datasets.load("evals")
        bf.lab.SliceCompare(evals.cases, evals.scores, baseline="v1")
    """

    embed_noun: t.ClassVar[str | None] = "slices"

    def __init__(
        self,
        cases: pd.DataFrame | t.Any,
        scores: pd.DataFrame | t.Any,
        baseline: str | None = None,
        min_size: int = 30,
        selects: str | list[str] | None = None,
        name: BlockId | None = None,
        label: str | None = None,
    ) -> None:
        from briefing.lab import _evals, _slices
        from briefing.lab._select import check_selects

        check_selects(selects, "SliceCompare")
        if isinstance(min_size, bool) or not isinstance(min_size, int) or min_size < 1:
            raise BriefingError(f"SliceCompare 'min_size' is a whole number of cases, 1 or more; not {min_size!r}.")
        if baseline is not None and not isinstance(baseline, str):
            raise BriefingError(f"SliceCompare 'baseline' is a model's name, not {baseline!r}.")
        super().__init__(name=name, label=label)
        self.cases = to_pandas(cases, block="SliceCompare")
        self.scores = to_pandas(scores, block="SliceCompare")
        self.baseline, self.min_size, self.selects = baseline, min_size, selects
        ids, frame = _evals.check_cases(self.cases, "SliceCompare")
        checked = _evals.check_scores(self.scores, ids, "SliceCompare")
        self.result = _slices.compute(ids, frame, checked, baseline, min_size)


class ResponseCompare(Block):
    """Answers side by side: each test case's prompt, then every model's answer, scores and sources.

    A list of the cases on one side, searchable (prompts and answers) and sorted by the largest
    score gap between a model and the baseline; the case picked on the other: its prompt, then
    up to 4 answers in columns, each with its metric chips, the links it cites (their sites,
    opening in a new tab) and the judge's rationale, folded. Arrow keys move through the list.

    Answers are model output, so they are untrusted: their Markdown renders with raw HTML
    escaped, images as text, and links only to ``http`` and ``https`` addresses. Every case's
    view is rendered in Python and travels packed; the size budget (``max_size``) counts it.

    The frames have fixed column names (``bf.datasets.load("evals")`` has all four):

    - ``cases``: ``case``, and an optional ``prompt``;
    - ``responses``: ``case``, ``model``, ``response``; optional ``run`` and ``rationale``.
      With runs, each case shows each model's latest;
    - ``scores`` (optional): ``case``, ``model``, ``metric``, ``value``;
    - ``sources`` (optional): ``case``, ``model``, ``url``; optional ``title`` and ``run``.

    Up to 4 models, 2,000 cases and 10 runs.

    Args:
        cases: One row per test case: any dataframe briefing accepts.
        responses: One row per case, model (and run): the answer, in Markdown.
        scores: One row per case, model and metric, for the chips and the sort by gap.
        sources: One row per link an answer cites.
        baseline: The model the others are compared with; by default the first in ``responses``.
        name: Stable block id (letters, digits, ``_`` and ``-``), its link in the report (``#page/name``).
        label: Tab or dropdown label when the block is inside a ``Select``.

    Example::

        evals = bf.datasets.load("evals")
        bf.lab.ResponseCompare(evals.cases, evals.responses, scores=evals.scores, sources=evals.sources)
    """

    embed_noun: t.ClassVar[str | None] = "answers"
    packs_data: t.ClassVar[bool] = True

    def __init__(
        self,
        cases: pd.DataFrame | t.Any,
        responses: pd.DataFrame | t.Any,
        scores: pd.DataFrame | t.Any | None = None,
        sources: pd.DataFrame | t.Any | None = None,
        baseline: str | None = None,
        name: BlockId | None = None,
        label: str | None = None,
    ) -> None:
        from briefing.lab import _responses

        if baseline is not None and not isinstance(baseline, str):
            raise BriefingError(f"ResponseCompare 'baseline' is a model's name, not {baseline!r}.")
        super().__init__(name=name, label=label)
        self.cases = to_pandas(cases, block="ResponseCompare")
        self.responses = to_pandas(responses, block="ResponseCompare")
        self.scores = None if scores is None else to_pandas(scores, block="ResponseCompare")
        self.sources = None if sources is None else to_pandas(sources, block="ResponseCompare")
        self.baseline = baseline
        self.comparison = _responses.compare(self.cases, self.responses, self.scores, self.sources, baseline)


class RankTracker(Block):
    """Rankings over time: a bump chart of the top positions, and how much the order changed.

    One line per item through the top positions, date by date (or run by run): entering the
    top is marked ○ and leaving it ×. Above, how much the order changed from one step to the
    next, ``1 − RBO`` (rank-biased overlap, Webber, Moffat and Zobel 2010, extrapolated, with
    ``p = 0.9``: the top weighs most); the three largest reshuffles are flagged. Hover or
    focus an item to follow its line; its card gives its best, median and worst rank, how
    many steps it spent in the top, and its ``url``. Computed in Python: only the items
    that reach the top are drawn.

    The frame has fixed column names: ``date`` (or ``run``), ``item``, ``rank`` (1 first),
    and an optional ``url``; other columns are ignored. Up to 400 steps and a top 20.

    Args:
        ranks: One row per step and item: any dataframe briefing accepts.
        top: The positions drawn, 1 to 20.
        selects: The ``name`` of a :class:`DataDive` or a :class:`~briefing.DataTable` in the
            same page (or a list of names): clicking an item then selects its rows there, by
            their ``item`` column.
        name: Stable block id (letters, digits, ``_`` and ``-``), its link in the report (``#page/name``).
        label: Tab or dropdown label when the block is inside a ``Select``.

    Example::

        bf.lab.RankTracker(search_results, top=10)   # date, item, rank, url
    """

    embed_noun: t.ClassVar[str | None] = "rankings"

    def __init__(
        self,
        ranks: pd.DataFrame | t.Any,
        top: int = 10,
        selects: str | list[str] | None = None,
        name: BlockId | None = None,
        label: str | None = None,
    ) -> None:
        from briefing.lab import _ranks
        from briefing.lab._select import check_selects

        check_selects(selects, "RankTracker")
        if isinstance(top, bool) or not isinstance(top, int) or not 1 <= top <= _ranks.MAX_TOP:
            raise BriefingError(f"RankTracker 'top' is a whole number from 1 to {_ranks.MAX_TOP}, not {top!r}.")
        super().__init__(name=name, label=label)
        self.ranks = to_pandas(ranks, block="RankTracker")
        self.top, self.selects = top, selects
        self.tracking = _ranks.track(self.ranks, top)


class DataDive(Block):
    """Interactive dot explorer — similar to Google's Facets Dive.

    Each row in the DataFrame becomes a dot in a 2-D space. Dropdowns let the
    viewer dynamically reassign which columns drive X position, Y position and
    colour. The legend under them filters: a click hides or shows a category's
    dots, and Alt+click shows that category alone. Clicking a dot opens a card
    with its whole row; **Pin** keeps it, so two rows can be compared side by side.

    ``facet_row`` and ``facet_col`` split the dots into small multiples, one panel
    per value, on shared scales; the viewer can change or remove them too.

    Fully self-contained: the dots are drawn on a canvas with vanilla JS (no Vega,
    D3, or CDN), from the data embedded in the page, packed by column.

    Args:
        df: The data, as any dataframe briefing accepts.
        x: Column on the X axis at first (the viewer can change it).
        y: Column on the Y axis at first.
        color: Column that colours the dots at first.
        facet_row: Column that splits the dots into rows of panels at first.
        facet_col: Column that splits the dots into columns of panels at first.
        buckets: How many groups a column makes when it splits the dots (a facet, or a
            ``"tile"`` axis): a number is cut into that many bins with round edges, and
            categories keep their most frequent values plus an "other". One number for
            every column, or ``{"age": 4}`` per column (the others keep 5).
        layout: ``"scatter"`` (two axes) or ``"tile"`` (packed dots per cell).
        colors: A :class:`~briefing.Scale` for the dots' colours, so they match the other
            blocks of the report. A categorical scale colours the categories it names
            (others take the theme's palette); a numeric one colours numbers and dates.
            Without it, categories take the theme's palette and numbers a ramp to its accent.
        title: Column that names each dot: the heading of its tooltip and of the card that
            opens when the dot is clicked. Without it, a card is headed by its row number.
        thumbnails: Column of pictures, one per row: data URIs (``data:image/png;base64,…``),
            paths to PNG, JPEG, GIF, WebP or SVG files, or their bytes. In the ``"tile"``
            layout, dots become their pictures when the cells have room; the tooltip and
            the card show them too. Each distinct picture is embedded once. Web addresses
            are refused: the report must work offline.
        max_rows: Larger frames are sampled down to this many rows, with a warning.
        name: Stable block id (letters, digits, ``_`` and ``-``), its link in the report (``#page/name``).
        label: Tab or dropdown label when the block is inside a ``Select``.

    Example::

        bf.lab.DataDive(df)
        bf.lab.DataDive(df, x="revenue", y="units", color="region", max_rows=5_000)
        bf.lab.DataDive(df, color="region", colors=bf.Scale(["#d71920", "#1a4782"], domain=["East", "West"]))
    """

    embed_noun: t.ClassVar[str | None] = "chart"
    packs_data: t.ClassVar[bool] = True

    #: DataFrames larger than this are sampled with a warning: the canvas stays responsive up to it (#16).
    MAX_ROWS: t.ClassVar[int] = 100_000

    def __init__(
        self,
        df: pd.DataFrame | t.Any,
        x: str | None = None,
        y: str | None = None,
        color: str | None = None,
        facet_row: str | None = None,
        facet_col: str | None = None,
        buckets: int | Mapping[str, int] = 5,
        layout: str = "scatter",
        colors: Scale | Mapping[str, t.Any] | None = None,
        title: str | None = None,
        thumbnails: str | None = None,
        max_rows: int = MAX_ROWS,
        name: BlockId | None = None,
        label: str | None = None,
    ) -> None:
        if layout not in ("scatter", "tile"):
            raise BriefingError(f"DataDive: 'layout' must be 'scatter' or 'tile', got {layout!r}.")

        super().__init__(name=name, label=label)
        df = to_pandas(df, block="DataDive")

        if len(df) > max_rows:
            warnings.warn(
                f"DataDive: DataFrame has {len(df):,} rows — sampling to {max_rows:,}. "
                "Increase 'max_rows' to include more points.",
                stacklevel=2,
            )
            df = df.sample(max_rows, random_state=42)

        # Validate that explicitly requested columns exist.
        for col_name, col_val in [
            ("x", x), ("y", y), ("color", color),
            ("facet_row", facet_row), ("facet_col", facet_col), ("title", title), ("thumbnails", thumbnails),
        ]:
            if col_val is not None and col_val not in df.columns:
                raise BriefingError(
                    f"DataDive: column {col_val!r} (passed as '{col_name}') "
                    f"not found in DataFrame. Available: {list(df.columns)}"
                )

        self.buckets = _check_buckets(buckets, df.columns)

        self.df = df
        self.x = x
        self.y = y
        self.color = color
        self.facet_row = facet_row
        self.facet_col = facet_col
        self.layout = layout
        self.colors = Scale.of(colors) if isinstance(colors, Mapping) else colors
        if self.colors is not None and not isinstance(self.colors, Scale):
            raise BriefingError(f"DataDive: colors must be a bf.Scale, not {colors!r}.")
        self.title = title
        self.thumbnails = thumbnails
        #: The distinct pictures, as data URIs, and each row's index into them (-1: none).
        self.pictures: tuple[list[str], list[int]] | None = (
            _pictures(df[thumbnails]) if thumbnails is not None else None)
        self.max_rows = max_rows


_DATA_URI = re.compile(r"^data:image/(?:png|jpeg|gif|webp|svg\+xml)(?:;[\w=.+-]+)*,", re.IGNORECASE)


def _picture(value: t.Any) -> str | None:
    """One thumbnail as a data URI: a data URI as it is, a file or bytes read and encoded, missing as None."""
    import base64

    import pandas as pd

    from briefing.blocks.banner import _image_type

    if value is None or (not isinstance(value, str | bytes | Path) and pd.isna(value)):
        return None
    if isinstance(value, str) and _DATA_URI.match(value):
        return value
    if isinstance(value, str) and re.match(r"^[a-z][a-z0-9+.-]*://", value, re.IGNORECASE):
        raise BriefingError(f"DataDive: thumbnails must be in the report, not at an address such as {value[:60]!r}: "
                            "pass the files' paths, their bytes, or data URIs.")
    if isinstance(value, bytes):
        data = value
    elif isinstance(value, str | Path):
        path = Path(value).expanduser()
        if not path.is_file():
            raise BriefingError(f"DataDive: thumbnail file not found: {path}")
        data = path.read_bytes()
    else:
        raise BriefingError(f"DataDive: a thumbnail is a file path, bytes or a data URI, not {value!r}.")
    mime = _image_type(data)
    if mime is None:
        raise BriefingError("DataDive: thumbnails must be PNG, JPEG, GIF, WebP or SVG pictures.")
    return f"data:{mime};base64,{base64.b64encode(data).decode('ascii')}"


def _pictures(column: t.Any) -> tuple[list[str], list[int]]:
    """The distinct pictures of a thumbnails column, each once, and every row's index into them (-1: none)."""
    pictures: list[str] = []
    index: dict[str, int] = {}
    codes: list[int] = []
    for value in column.tolist():
        uri = _picture(value)
        if uri is None:
            codes.append(-1)
            continue
        if uri not in index:
            index[uri] = len(pictures)
            pictures.append(uri)
        codes.append(index[uri])
    return pictures, codes


def _check_buckets(buckets: t.Any, columns: t.Any) -> int | dict[str, int]:
    """``buckets=`` as a whole number of 1 or more, or such a number per column name."""
    def whole(value: t.Any, where: str) -> int:
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise BriefingError(f"DataDive: {where} must be a whole number of groups, 1 or more; got {value!r}.")
        return value

    if isinstance(buckets, Mapping):
        unknown = [str(k) for k in buckets if k not in columns]
        if unknown:
            raise BriefingError(f"DataDive: buckets names {unknown[0]!r}, which isn't a column. "
                                f"Available: {list(columns)}")
        return {str(k): whole(v, f"buckets[{k!r}]") for k, v in buckets.items()}
    return whole(buckets, "buckets")


#: The hour view, deprecated in 0.2.2, was removed in 0.5.0 (#111).
HOURS_VIEW_REMOVED = (
    "CalendarHeatmap: the hour view (views=('hours',) or ('days', 'hours')) was removed in briefing 0.5.0. "
    "Use bf.lab.TimeHeatmap(df, date=..., rows='weekday', columns='hour') for the weekday-by-hour grid, "
    "next to the calendar in a bf.Select or bf.Group if you want both; the calendar is the day view alone."
)


#: The heatmaps' center= gave way to bf.Scale(center=) (#175), and was removed in 0.8.0 (#196).
CENTER_REMOVED = (
    "{block}: center= was removed in briefing 0.8.0 (deprecated since 0.6.0). Pass "
    "colors=bf.Scale([below, at, above], center=...) instead: the same diverging scale, mixed in OKLab, "
    "and one you can share between blocks."
)

_P = t.ParamSpec("_P")


def _without_center(init: t.Callable[_P, None]) -> t.Callable[_P, None]:
    """Reject the removed center= with what to pass instead, rather than a bare TypeError (#196)."""

    @functools.wraps(init)
    def checked(*args: _P.args, **kwargs: _P.kwargs) -> None:
        if "center" in kwargs:
            raise BriefingError(CENTER_REMOVED.format(block=type(args[0]).__name__))
        init(*args, **kwargs)

    return checked


class CalendarHeatmap(Block):
    """GitHub-style calendar heatmap: one cell per day, weeks as columns.

    Counts the rows per day, or aggregates a value column, and colours each day.
    Days without data look different from days with a zero; the grid runs
    continuously across a year boundary, with month labels and a year marker.
    The calendar fits the width available (the report or a ``Group`` column),
    between 0.6x and 2x its natural size; below that it scrolls sideways.
    Hovering a cell shows its date and exact value.

    Args:
        df: The data, as any dataframe briefing accepts (pandas, polars, pyarrow…).
        date: Column holding the date or timestamp of each row.
        value: Column to aggregate per day; ``None`` counts the rows.
        agg: How to aggregate ``value``: ``"sum"``, ``"mean"``, ``"median"``,
            ``"min"``, ``"max"`` or ``"count"``.
        group: Column to split by: one calendar per group, stacked, on one shared colour scale.
        views: Only ``("days",)``; the hour view was removed in 0.5.0 (use :class:`TimeHeatmap`).
        tz: A time zone such as ``"America/Montreal"``. Converts timezone-aware
            timestamps only; naive timestamps and plain dates are taken as already local.
        colors: ``"github"``, a list of CSS colours (low to high, spread over the data), or a
            :class:`~briefing.Scale` (the same colours for the same values everywhere).
        week_start: ``"monday"`` or ``"sunday"``: the first row of the grid.
        expected: A target per day, flagged when a day is below it (days with no
            data count as below): a number, a Series indexed by date, or a
            DataFrame with the ``date`` column, an ``expected`` column and, with
            ``group``, the group column.
        events: Dates to mark: a list of dates, or a DataFrame with ``start`` and optional
            ``end``, ``label`` and ``color`` (a CSS colour; the accent by default) columns.
            A day is outlined and dotted, a span drawn as a band.
        on_click: ``"rows"`` lists the rows behind a day in a panel
            when it is clicked (up to ``ROWS_PER_CELL`` per cell); ``None`` for none.
        start: The first day shown (``"2026-05-19"`` or a date), whatever the data
            covers; ``None`` starts at the first day with data or an event. Rows
            before it are left out, with a warning.
        end: The last day shown; ``None`` ends at the last day with data or an
            event. Rows after it are left out, with a warning. Calendars with the
            same ``start`` and ``end`` line up week for week.
        group_order: Group names to draw first, in this order (e.g.
            ``["Worldwide", "United States"]``); other groups follow by name.
            Needs ``group``; a name that isn't a group is an error.
        legend: ``False`` hides this block's legend (show one :class:`~briefing.Legend` instead).
        selects: The ``name`` of a :class:`DataDive` or a :class:`~briefing.DataTable` in the
            same page (or a list of names): clicking a day then selects its rows there, by
            the ``date`` column of the same name (and its group's, with ``group``).
            Shift+click adds a day; click it again, or press Esc, to clear.
        name: Stable block id (letters, digits, ``_`` and ``-``), its link in the report (``#page/name``).
        label: Tab or dropdown label when the block is inside a ``Select``.

    Example::

        bf.lab.CalendarHeatmap(runs, date="run_at", value="rows", expected=1000)
        bf.lab.CalendarHeatmap(searches, date="day", value="interest",
                               start="2026-05-19", end="2026-12-31")
        bf.lab.CalendarHeatmap(ledger, date="day", value="balance",
                               colors=bf.Scale(["#dc2626", "#f3f4f6", "#16a34a"], center=0))
    """

    embed_noun: t.ClassVar[str | None] = "calendar"

    AGGS: t.ClassVar[tuple[str, ...]] = ("sum", "mean", "median", "min", "max", "count")
    #: Rows embedded per day or hour for on_click="rows"; the panel says when there are more.
    ROWS_PER_CELL: t.ClassVar[int] = 50

    @_without_center
    def __init__(
        self,
        df: pd.DataFrame | t.Any,
        date: str,
        value: str | None = None,
        agg: str = "sum",
        group: str | None = None,
        views: tuple[str, ...] | list[str] = ("days",),
        tz: str | None = None,
        colors: str | list[str] | Scale | Mapping[str, t.Any] = "github",
        week_start: str = "monday",
        expected: float | pd.Series | pd.DataFrame | None = None,
        events: t.Any = None,
        on_click: str | None = None,
        start: str | dt.date | None = None,
        end: str | dt.date | None = None,
        group_order: list[str] | None = None,
        legend: bool = True,
        selects: str | list[str] | None = None,
        name: BlockId | None = None,
        label: str | None = None,
    ) -> None:
        from briefing.lab._select import check_selects

        check_selects(selects, "CalendarHeatmap")
        super().__init__(name=name, label=label)
        self.selects = selects
        frame = to_pandas(df, block="CalendarHeatmap")
        for role, column in (("date", date), ("value", value), ("group", group)):
            if column is not None and column not in frame.columns:
                raise BriefingError(
                    f"CalendarHeatmap: column {column!r} (passed as {role}=) not found. "
                    f"Available: {list(frame.columns)}"
                )
        if agg not in self.AGGS:
            raise BriefingError(f"CalendarHeatmap: agg must be one of {', '.join(self.AGGS)}, not {agg!r}.")
        if on_click not in (None, "rows"):
            raise BriefingError(f"CalendarHeatmap: on_click must be 'rows' or None, not {on_click!r}.")
        views = tuple(views)
        if "hours" in views:
            raise BriefingError(HOURS_VIEW_REMOVED)
        if views != ("days",):
            raise BriefingError(f"CalendarHeatmap: views is ('days',), the day calendar, not {views!r}.")
        if tz is not None:
            _check_tz(tz)
        if week_start not in ("monday", "sunday"):
            raise BriefingError(f"CalendarHeatmap: week_start must be 'monday' or 'sunday', not {week_start!r}.")
        self.colors = _check_colors(colors)
        self.df = frame
        self.date, self.value, self.agg, self.group = date, value, agg, group
        self.week_start = week_start
        self.views, self.tz = views, tz
        self.on_click = on_click
        self.expected = _check_expected(expected, date, group)
        self.events = _check_events(events)
        self.group_order = _check_group_order(frame, group, group_order, "CalendarHeatmap")
        self.legend = _check_flag(legend, "CalendarHeatmap: legend")
        self.start, self.end = _check_day(start, "start"), _check_day(end, "end")
        if self.start and self.end and self.start > self.end:
            raise BriefingError(f"CalendarHeatmap: start ({self.start}) is after end ({self.end}).")
        if self.start or self.end:
            self.df = _within_span(self)


class TimeHeatmap(Block):
    """When something usually happens: a grid that crosses two units of one date column.

    Where :class:`CalendarHeatmap` shows what happened on which date, this shows a time
    pattern: weekday by hour (when do runs happen?), weekday by month (seasonality), day
    of the month by month (month-end effects), month by year (year over year). Counts and
    sums are averaged per occurrence of their cell in the data's date range ("Monday
    09:00" occurs once per Monday), so a weekday that appears five times in a month
    doesn't outweigh one that appears four times; means, medians, minimums and maximums
    aggregate the cell's rows directly. Cells that can't exist (31 February), cells with
    no data and zeros look different. Hovering a cell shows its value, its total and how
    many times it occurs.

    Args:
        df: The data, as any dataframe briefing accepts (pandas, polars, pyarrow…).
        date: Column holding the date or timestamp of each row.
        rows: The unit down the side: ``"hour"`` (0–23), ``"weekday"``, ``"day"`` (of the
            month), ``"week"`` (ISO week), ``"month"``, ``"quarter"`` or ``"year"``.
        columns: The unit across the top, one of the same, and not the same as ``rows``.
        value: Column to aggregate per cell; ``None`` counts the rows.
        agg: How to aggregate ``value``: ``"sum"``, ``"mean"``, ``"median"``, ``"min"``,
            ``"max"`` or ``"count"``. Sums and counts are averaged per occurrence.
        group: Column to split by: one grid per group, stacked, on one shared colour scale.
        tz: A time zone such as ``"America/Montreal"``. Converts timezone-aware
            timestamps only; naive timestamps and plain dates are taken as already local.
        colors: ``"github"``, a list of CSS colours (low to high, spread over the data), or a
            :class:`~briefing.Scale` (the same colours for the same values everywhere).
        week_start: ``"monday"`` or ``"sunday"``: the first weekday of a ``weekday`` axis.
        on_click: ``"rows"`` lists the rows behind a cell in a panel when it is clicked
            (up to ``ROWS_PER_CELL`` per cell); ``None`` for none.
        group_order: Group names to draw first, in this order (e.g.
            ``["Worldwide", "United States"]``); other groups follow by name.
            Needs ``group``; a name that isn't a group is an error.
        legend: ``False`` hides this block's legend (show one :class:`~briefing.Legend` instead).
        selects: The ``name`` of a :class:`DataDive` or a :class:`~briefing.DataTable` in the
            same page (or a list of names): clicking a cell then selects its rows there (every
            Monday at 09:00, say), by the ``date`` column of the same name.
        name: Stable block id (letters, digits, ``_`` and ``-``), its link in the report (``#page/name``).
        label: Tab or dropdown label when the block is inside a ``Select``.

    Example::

        bf.lab.TimeHeatmap(runs, date="run_at", rows="weekday", columns="hour")
        bf.lab.TimeHeatmap(sales, date="day", rows="month", columns="year", value="revenue")
    """

    embed_noun: t.ClassVar[str | None] = "heatmap"

    UNITS: t.ClassVar[tuple[str, ...]] = ("hour", "weekday", "day", "week", "month", "quarter", "year")
    AGGS: t.ClassVar[tuple[str, ...]] = CalendarHeatmap.AGGS
    #: Rows embedded per cell for on_click="rows"; the panel says when there are more.
    ROWS_PER_CELL: t.ClassVar[int] = 50

    @_without_center
    def __init__(
        self,
        df: pd.DataFrame | t.Any,
        date: str,
        rows: str,
        columns: str,
        value: str | None = None,
        agg: str = "sum",
        group: str | None = None,
        tz: str | None = None,
        colors: str | list[str] | Scale | Mapping[str, t.Any] = "github",
        week_start: str = "monday",
        on_click: str | None = None,
        group_order: list[str] | None = None,
        legend: bool = True,
        selects: str | list[str] | None = None,
        name: BlockId | None = None,
        label: str | None = None,
    ) -> None:
        from briefing.lab._select import check_selects

        check_selects(selects, "TimeHeatmap")
        super().__init__(name=name, label=label)
        self.selects = selects
        frame = to_pandas(df, block="TimeHeatmap")
        for role, column in (("date", date), ("value", value), ("group", group)):
            if column is not None and column not in frame.columns:
                raise BriefingError(
                    f"TimeHeatmap: column {column!r} (passed as {role}=) not found. Available: {list(frame.columns)}"
                )
        for role, unit in (("rows", rows), ("columns", columns)):
            if unit not in self.UNITS:
                raise BriefingError(f"TimeHeatmap: {role} must be one of {', '.join(self.UNITS)}, not {unit!r}.")
        if rows == columns:
            raise BriefingError(f"TimeHeatmap: rows and columns must be two different units, not both {rows!r}.")
        if agg not in self.AGGS:
            raise BriefingError(f"TimeHeatmap: agg must be one of {', '.join(self.AGGS)}, not {agg!r}.")
        if on_click not in (None, "rows"):
            raise BriefingError(f"TimeHeatmap: on_click must be 'rows' or None, not {on_click!r}.")
        if week_start not in ("monday", "sunday"):
            raise BriefingError(f"TimeHeatmap: week_start must be 'monday' or 'sunday', not {week_start!r}.")
        if tz is not None:
            _check_tz(tz, "TimeHeatmap")
        if "hour" in (rows, columns) and not _has_times(frame[date]):
            raise BriefingError(
                f"TimeHeatmap: an hour axis needs a time of day, but {date!r} holds dates only. "
                "Pass timestamps, or other units."
            )
        self.colors = _check_colors(colors, "TimeHeatmap")
        self.df = frame
        self.date, self.rows, self.columns = date, rows, columns
        self.value, self.agg, self.group = value, agg, group
        self.tz, self.week_start, self.on_click = tz, week_start, on_click
        self.group_order = _check_group_order(frame, group, group_order, "TimeHeatmap")
        self.legend = _check_flag(legend, "TimeHeatmap: legend")




def _check_tz(tz: str, block: str = "CalendarHeatmap") -> None:
    import zoneinfo

    try:
        zoneinfo.ZoneInfo(tz)
    except (zoneinfo.ZoneInfoNotFoundError, ValueError) as exc:
        raise BriefingError(
            f"{block}: unknown time zone {tz!r}; use an IANA name such as 'Europe/Paris'."
        ) from exc


def _has_times(column: t.Any) -> bool:
    """Whether a column holds timestamps with a time of day (not dates only)."""
    import pandas as pd

    if not (pd.api.types.is_datetime64_any_dtype(column) or pd.api.types.is_string_dtype(column)):
        return False
    stamps = pd.to_datetime(column, errors="coerce").dropna()
    return bool(len(stamps)) and bool((stamps.dt.normalize() != stamps).any())


def _check_colors(colors: t.Any, block: str = "CalendarHeatmap") -> str | list[str] | Scale:
    if isinstance(colors, Mapping):
        colors = Scale.of(colors)
    if isinstance(colors, Scale):
        if colors.categorical:
            raise BriefingError(f"{block}: a categorical Scale colours categories; a heatmap needs one over numbers, "
                                "with domain=(low, high) or none.")
        return colors
    if colors == "github":
        return "github"
    if isinstance(colors, str) or not isinstance(colors, list | tuple) or len(colors) < 2:
        raise BriefingError(
            f"{block}: colors must be 'github', a list of at least two colours or a bf.Scale, not {colors!r}."
        )
    return [str(c) for c in colors]


def _check_expected(expected: t.Any, date: str, group: str | None) -> t.Any:
    import pandas as pd

    if expected is None or isinstance(expected, int | float | pd.Series):
        return expected
    if isinstance(expected, pd.DataFrame):
        needed = [date, "expected", *([group] if group else [])]
        missing = [c for c in needed if c not in expected.columns]
        if missing:
            raise BriefingError(
                f"CalendarHeatmap: the expected DataFrame needs the columns {needed}; missing {missing}."
            )
        return expected
    raise BriefingError(
        "CalendarHeatmap: expected must be a number, a Series indexed by date, or a DataFrame "
        f"with the date column and an 'expected' column; got {type(expected).__name__}."
    )


def _check_group_order(frame: pd.DataFrame, group: str | None, order: t.Any, block: str) -> list[str] | None:
    """``group_order=``: distinct names of existing groups (#154)."""
    if order is None:
        return None
    if isinstance(order, str) or not all(isinstance(name, str) for name in order):
        raise BriefingError(f"{block}: group_order must be a list of group names, not {order!r}.")
    if group is None:
        raise BriefingError(f"{block}: group_order needs group=, the column to split by.")
    names = sorted({str(x) for x in frame[group].dropna().unique()})
    unknown = [name for name in order if name not in names]
    if unknown:
        raise BriefingError(f"{block}: group_order lists {unknown!r}, which aren't values of {group!r}. "
                            f"Pass names from {names!r}.")
    if len(set(order)) != len(order):
        raise BriefingError(f"{block}: group_order names a group twice: {list(order)!r}.")
    return list(order)


def _check_day(day: t.Any, role: str) -> str | None:
    """A day for ``start=`` or ``end=``, as an ISO string (so the JSON form is plain text)."""
    import pandas as pd

    if day is None:
        return None
    try:
        stamp = pd.Timestamp(day)
    except (TypeError, ValueError) as exc:
        raise BriefingError(f"CalendarHeatmap: {role} must be a date such as '2026-05-19', not {day!r}.") from exc
    if pd.isna(stamp):
        raise BriefingError(f"CalendarHeatmap: {role} must be a date such as '2026-05-19', not {day!r}.")
    return str(stamp.date().isoformat())  # pandas-stubs 3.1.2 types it as Any


def _within_span(block: CalendarHeatmap) -> pd.DataFrame:
    """The block's rows whose local day is within ``start``…``end`` (rows without a date stay), warning if any go."""
    import pandas as pd

    stamps = pd.to_datetime(block.df[block.date])  # as the renderer reads them: aware ones in tz
    if block.tz is not None and getattr(stamps.dt, "tz", None) is not None:
        stamps = stamps.dt.tz_convert(block.tz)
    days = stamps.dt.strftime("%Y-%m-%d")  # ISO strings compare in date order; NaT stays NaN
    outside = days.notna() & (((days < block.start) if block.start else False) |
                              ((days > block.end) if block.end else False))
    count = int(outside.sum())
    if count:
        span = f"{block.start or '…'} to {block.end or '…'}"
        warnings.warn(f"CalendarHeatmap: {count} row{'s' if count != 1 else ''} outside {span} left out.",
                      stacklevel=3)
    return block.df[~outside]


def _check_events(events: t.Any) -> t.Any:
    import pandas as pd

    if events is None:
        return None
    if isinstance(events, pd.DataFrame):
        if "start" not in events.columns:
            raise BriefingError(
                "CalendarHeatmap: an events DataFrame needs a 'start' column (and optional 'end', 'label', 'color')."
            )
        if "color" in events.columns:
            for color in events["color"].dropna():
                if not isinstance(color, str) or not CSS_COLOR.match(color.strip()):
                    raise BriefingError(f"CalendarHeatmap: event colours are CSS colours such as '#2dd4bf', "
                                        f"'teal' or 'rgb(45, 212, 191)', not {color!r}.")
        return events
    try:
        starts = pd.to_datetime(list(events))
    except (TypeError, ValueError) as exc:
        raise BriefingError("CalendarHeatmap: events must be a list of dates or a DataFrame with 'start'.") from exc
    return pd.DataFrame({"start": starts})


def _check_flag(value: object, where: str) -> bool:
    if not isinstance(value, bool):
        raise BriefingError(f"{where} is True or False, not {value!r}.")
    return value


class Legend(Block):
    """One legend for the blocks that share a :class:`~briefing.Scale`, such as a page of calendars.

    It shows the scale as the heatmaps do (a gradient, or its classes), a "no data" swatch
    and any events; give the blocks themselves ``legend=False``.

    Args:
        scale: A :class:`~briefing.Scale` with a ``domain``: the values its colours stand for,
            or the categories of a named palette (one swatch each).
        title: A short line above the legend, with inline Markdown as in captions.
        events: Dates to list, as ``CalendarHeatmap(events=)`` takes them, with their colours.
        name: Stable block id (letters, digits, ``_`` and ``-``), its link in the report (``#page/name``).
        label: Tab or dropdown label when the block is inside a ``Select``.

    Example::

        interest = bf.Scale(["#1b2c80", "#f5479a", "#ffc46b"], domain=(0, 100))
        bf.Legend(interest, title="Interest, 0 to 100", events=releases)
        bf.lab.CalendarHeatmap(df, date="day", value="interest", colors=interest, legend=False)
    """

    def __init__(
        self,
        scale: Scale | Mapping[str, t.Any],
        title: str | None = None,
        events: t.Any = None,
        name: BlockId | None = None,
        label: str | None = None,
    ) -> None:
        super().__init__(name=name, label=label)
        if isinstance(scale, Mapping):
            scale = Scale.of(scale)
        if not isinstance(scale, Scale):
            raise BriefingError(f"Legend: scale is a bf.Scale(...), not {scale!r}.")
        if scale.domain is None:
            raise BriefingError("Legend: the scale needs a domain=(low, high): without one its colours mean "
                                "different values in each block, and there is nothing fixed to show.")
        if title is not None and not isinstance(title, str):
            raise BriefingError(f"Legend: title is text, not {title!r}.")
        self.scale = scale
        self.colors = scale  # read by the heatmaps' legend code
        self.title = title.strip() or None if title else None
        self.events = _check_events(events)


# ── public re-exports ─────────────────────────────────────────────────────────

__all__: list[str] = ["CalendarHeatmap", "DataCompare", "DataDive", "DataProfile", "Legend", "TimeHeatmap"]
