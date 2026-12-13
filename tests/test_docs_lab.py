"""The lab guide is an overview with a page per block (#282).

``guides/lab.md`` used to hold every lab block on one page. It keeps each old section's
heading, so links to ``guides/lab.html#<section>`` still land, and the blocks' pages under
``guides/lab/`` share one outline.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

LAB = Path(__file__).resolve().parents[1] / "docs" / "guides" / "lab"
OVERVIEW = LAB.parent / "lab.md"

#: The section anchors of ``guides/lab.html`` before it became an overview (0.15.1).
OLD_ANCHORS = [
    "dataprofile-a-card-per-column",
    "datacompare-datasets-column-by-column",
    "the-distance",
    "datadive-every-row-a-dot",
    "linked-selection-a-bar-selects-rows-in-a-datadive-or-a-datatable",
    "recinspector-recommendations-next-to-each-user-s-history",
    "threshold-choose-a-classifier-s-threshold",
    "slicecompare-where-a-model-does-worse",
    "responsecompare-answers-side-by-side",
    "ranktracker-rankings-over-time",
    "calendarheatmap-one-cell-per-day",
    "colour-scales",
    "timeheatmap-when-does-it-usually-happen",
]

#: The examples of the old page, which live on the block pages now.
OLD_EXAMPLES = [
    "A DataProfile",
    "Train and test compared",
    "A DataDive",
    "A DataDive in facets",
    "An embedding map, coloured with a bf.Scale",
    "Films as thumbnails",
    "A profile that selects rows in a DataDive and a table",
    "Two models' recommendations, user by user",
    "A judge's pass mark, threshold by threshold",
    "Two versions, slice by slice",
    "Two versions' answers, case by case",
    "A search's top 10 over a month",
    "A CalendarHeatmap",
    "A diverging CalendarHeatmap",
    "Calendars on one scale, with one legend",
    "A calendar day keeps its runs in a table",
    "A TimeHeatmap",
]

BLOCK_PAGES = [
    "dataprofile",
    "datacompare",
    "datadive",
    "threshold",
    "slicecompare",
    "responsecompare",
    "recinspector",
    "calendarheatmap",
    "timeheatmap",
    "ranktracker",
]

OUTLINE = [
    "The data",
    "What you see and do",
    "Options",
    "Linked selection",
    "Limits",
    "In JSON",
    "See also",
]

_HEADING = re.compile(r"^(#+) (.+)$", re.MULTILINE)
_FENCE = re.compile(r"^```.*?^```", re.MULTILINE | re.DOTALL)


def _headings(text: str, level: int | None = None) -> list[str]:
    """The page's headings, outside code fences, as plain text."""
    text = _FENCE.sub("", text)
    return [
        title.replace("`", "")
        for hashes, title in _HEADING.findall(text)
        if level is None or len(hashes) == level
    ]


def _anchor(title: str) -> str:
    """The id Sphinx gives a section of that title (docutils' ``make_id``, for ASCII)."""
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def test_old_section_anchors_still_land() -> None:
    anchors = {_anchor(title) for title in _headings(OVERVIEW.read_text(encoding="utf-8"))}
    assert [anchor for anchor in OLD_ANCHORS if anchor not in anchors] == []


@pytest.mark.parametrize("page", BLOCK_PAGES)
def test_block_page_follows_the_outline(page: str) -> None:
    text = (LAB / f"{page}.md").read_text(encoding="utf-8")
    assert _headings(text, level=2) == OUTLINE
    assert "{briefing-example}" in text.split("\n## ")[0], "a live example comes first"


def test_every_old_example_survives() -> None:
    titles = {
        line.removeprefix(":title:").strip()
        for page in LAB.glob("*.md")
        for line in page.read_text(encoding="utf-8").splitlines()
        if line.startswith(":title:")
    }
    assert [title for title in OLD_EXAMPLES if title not in titles] == []


def test_every_block_page_is_in_the_docs() -> None:
    linked = "".join(page.read_text(encoding="utf-8") for page in LAB.glob("*.md"))
    for page in BLOCK_PAGES:
        assert f"\n{page}\n" in linked, f"{page} is missing from a group page's toctree"
