"""``briefing.lab`` — custom-visualisation blocks.

These are richer, more opinionated visualisations kept out of the core grammar
so it stays small and dependency-free:

* :class:`DataProfile` — per-column statistics with inline SVG mini-charts.
* :class:`DataCompare` — datasets compared column by column (train and test…).
* :class:`DataDive` — Facets Dive-style interactive dot explorer.
* :class:`RecInspector` — recommendations next to each user's history, one column per model.
* :class:`RankTracker` — rankings over time: a bump chart of the top, and how much the order changed.
* :class:`ResponseCompare` — answers side by side, with their scores and sources.
* :class:`SliceCompare` — where a model does worse: its mean on each slice of the test cases.
* :class:`Threshold` — choose a yes-or-no model's threshold: its confusion matrix, metrics and curves.
* :class:`CalendarHeatmap` — GitHub-style calendar of daily activity.
* :class:`TimeHeatmap` — when something usually happens: weekday by hour, month by year…

Install with ``pip install briefing[lab]``. Importing this module registers the
blocks with the renderer, so ``briefing.stringify``/``briefing.save`` can render
them once it has been imported (``briefing`` imports it automatically when it is
importable).

Usage::

    import briefing as bf

    bf.save(
        bf.Briefing(
            bf.lab.DataProfile(df),
            bf.lab.DataDive(df, x="revenue", y="margin", color="region"),
        ),
        "report.html",
    )
"""
from __future__ import annotations

from importlib.resources import files

from briefing.lab._blocks import (
    CalendarHeatmap,
    DataCompare,
    DataDive,
    DataProfile,
    Legend,
    RankTracker,
    RecInspector,
    ResponseCompare,
    SliceCompare,
    Threshold,
    TimeHeatmap,
)
from briefing.lab._render_calendar import render_calendar, render_legend
from briefing.lab._render_compare import render_compare
from briefing.lab._render_datadive import render_datadive
from briefing.lab._render_profile import render_profile
from briefing.lab._render_ranks import render_ranks
from briefing.lab._render_recs import render_recs
from briefing.lab._render_responses import render_responses
from briefing.lab._render_slices import render_slices
from briefing.lab._render_threshold import render_threshold
from briefing.lab._render_timeheatmap import render_timeheatmap
from briefing.renderers.registry import IdGen, register_assets, register_renderer

_LAB_JS = (files("briefing.lab") / "static" / "lab.js").read_text(encoding="utf-8")


def _render_profile_block(block: DataProfile, idgen: IdGen) -> str:
    return render_profile(block, idgen)


def _render_datadive_block(block: DataDive, _: IdGen) -> str:
    return render_datadive(block)


register_renderer(DataProfile, _render_profile_block)


def _render_compare_block(block: DataCompare, idgen: IdGen) -> str:
    return render_compare(block, idgen)


_COMPARE_CSS = (files("briefing.lab") / "static" / "compare.css").read_text(encoding="utf-8")
_COMPARE_JS = (files("briefing.lab") / "static" / "compare.js").read_text(encoding="utf-8")
register_renderer(DataCompare, _render_compare_block, js_asset=_COMPARE_JS, css_asset=_COMPARE_CSS)
register_renderer(DataDive, _render_datadive_block, js_asset=_LAB_JS)


def _render_recs_block(block: RecInspector, _: IdGen) -> str:
    return render_recs(block)


_RECS_CSS = (files("briefing.lab") / "static" / "recs.css").read_text(encoding="utf-8")
_RECS_JS = (files("briefing.lab") / "static" / "recs.js").read_text(encoding="utf-8")
register_renderer(RecInspector, _render_recs_block, js_asset=_RECS_JS, css_asset=_RECS_CSS)


def _render_threshold_block(block: Threshold, idgen: IdGen) -> str:
    return render_threshold(block, idgen)


_THRESHOLD_CSS = (files("briefing.lab") / "static" / "threshold.css").read_text(encoding="utf-8")
_THRESHOLD_JS = (files("briefing.lab") / "static" / "threshold.js").read_text(encoding="utf-8")
register_renderer(Threshold, _render_threshold_block, js_asset=_THRESHOLD_JS, css_asset=_THRESHOLD_CSS)


def _render_slices_block(block: SliceCompare, idgen: IdGen) -> str:
    return render_slices(block, idgen)


_SLICES_CSS = (files("briefing.lab") / "static" / "slices.css").read_text(encoding="utf-8")
_SLICES_JS = (files("briefing.lab") / "static" / "slices.js").read_text(encoding="utf-8")
register_renderer(SliceCompare, _render_slices_block, js_asset=_SLICES_JS, css_asset=_SLICES_CSS)


def _render_responses_block(block: ResponseCompare, _: IdGen) -> str:
    return render_responses(block)


_RESPONSES_CSS = (files("briefing.lab") / "static" / "responses.css").read_text(encoding="utf-8")
_RESPONSES_JS = (files("briefing.lab") / "static" / "responses.js").read_text(encoding="utf-8")
register_renderer(ResponseCompare, _render_responses_block, js_asset=_RESPONSES_JS, css_asset=_RESPONSES_CSS)


def _render_ranks_block(block: RankTracker, idgen: IdGen) -> str:
    return render_ranks(block, idgen)


_RANKS_CSS = (files("briefing.lab") / "static" / "ranks.css").read_text(encoding="utf-8")
_RANKS_JS = (files("briefing.lab") / "static" / "ranks.js").read_text(encoding="utf-8")
register_renderer(RankTracker, _render_ranks_block, js_asset=_RANKS_JS, css_asset=_RANKS_CSS)


# Linked selection (#21): a profile's or a comparison's bars select rows in a DataDive. Their
# script and styles ship only with a block that sets selects=.
_SELECT_JS = (files("briefing.lab") / "static" / "select.js").read_text(encoding="utf-8")
_SELECT_CSS = (files("briefing.lab") / "static" / "select.css").read_text(encoding="utf-8")
for _sender in (DataProfile, DataCompare, CalendarHeatmap, TimeHeatmap, Threshold, SliceCompare, RankTracker):
    register_assets(_sender, lambda block: bool(block.selects), js=_SELECT_JS, css=_SELECT_CSS)


def _render_calendar_block(block: CalendarHeatmap, idgen: IdGen) -> str:
    return render_calendar(block, idgen)


_CALENDAR_JS = (files("briefing.lab") / "static" / "calendar.js").read_text(encoding="utf-8")
register_renderer(CalendarHeatmap, _render_calendar_block, js_asset=_CALENDAR_JS)


def _render_timeheatmap_block(block: TimeHeatmap, idgen: IdGen) -> str:
    return render_timeheatmap(block, idgen)


# The time-pattern grid shares the calendar's script: sizing, tooltips, the rows panel (#111).
register_renderer(TimeHeatmap, _render_timeheatmap_block, js_asset=_CALENDAR_JS)

def _render_legend_block(block: Legend, _: IdGen) -> str:
    return render_legend(block)


register_renderer(Legend, _render_legend_block)  # no script: a legend is static (#177)

__all__ = ["CalendarHeatmap", "DataCompare", "DataDive", "DataProfile", "Legend", "RankTracker", "RecInspector",
           "ResponseCompare", "SliceCompare", "Threshold", "TimeHeatmap"]
