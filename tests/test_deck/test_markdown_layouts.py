"""The layout directives of a Markdown deck (#314): takeaway, columns, compare, steps, timeline,
and pictures, each checked by the blocks it makes."""
from __future__ import annotations

import typing as t
from pathlib import Path

import pytest

import briefing as bf
from tests.banner_images import RED_SVG


def _blocks(markdown: str, **options: t.Any) -> list[bf.Block]:
    """The blocks of the deck's one slide."""
    deck = bf.deck.from_markdown(markdown, **options)
    [slide] = deck.slides
    return list(slide.blocks)


def _error(markdown: str, match: str, **options: t.Any) -> None:
    with pytest.raises(bf.BriefingError, match=match):
        bf.deck.from_markdown(markdown, **options)


_TABLE = "| Region | Dec |\n|---|--:|\n| South | $1,950 |\n"


# ── takeaway ─────────────────────────────────────────────────────────────────


def test_a_takeaway_after_a_chart_sits_beside_it_two_to_one() -> None:
    go = pytest.importorskip("plotly.graph_objects")
    chart = bf.Plot(go.Figure(go.Bar(x=["Oct", "Nov"], y=[5020, 7380])))
    [row] = _blocks("## Nov was best\n\n::: block trend\n:::\n\n::: takeaway\n- Every region fell\n"
                    "- January recovers\n:::", blocks={"trend": chart})
    assert isinstance(row, bf.Group) and (row.columns, row.widths) == (2, [2, 1])
    plot, card = row.blocks
    assert plot is chart and isinstance(card, bf.Card) and card.title is None
    [points] = card.blocks
    assert isinstance(points, bf.Text) and "- Every region fell" in points.content


def test_a_takeaway_after_a_table_takes_its_title_from_the_line() -> None:
    [row] = _blocks(f"## South fell\n\n{_TABLE}\n::: takeaway What it means\nSouth drove the fall.\n:::")
    assert isinstance(row, bf.Group) and row.widths == [2, 1]
    table, card = row.blocks
    assert isinstance(table, bf.Table) and isinstance(card, bf.Card) and card.title == "What it means"


@pytest.mark.parametrize(("markdown", "match"), [
    ("## A\n\nSome text.\n\n::: takeaway\nx\n:::", r"<markdown>:5: '::: takeaway' goes right after a chart or a "
                                                   r"table, to sit beside it; here it follows a Text"),
    ("## A\n\n::: takeaway\nx\n:::", r"<markdown>:3: .*here it follows nothing on this slide"),
    (f"## A\n\n{_TABLE}\n::: takeaway\n:::", r"<markdown>:7: '::: takeaway' holds the points to take away"),
])
def test_a_takeaway_elsewhere_says_where_it_goes(markdown: str, match: str) -> None:
    _error(markdown, match)


# ── columns and compare ──────────────────────────────────────────────────────


def test_columns_split_by_plus_lines_make_a_group_of_two_or_three() -> None:
    [group] = _blocks("## Where we stand\n\n::: columns\n**Revenue** fell.\n+++\n::: kpis\nOrders | 130 | -10.3%\n"
                      f":::\n+++\nJanuary recovers.\n\n{_TABLE}:::")
    assert isinstance(group, bf.Group) and group.columns == 3
    first, second, third = group.blocks
    assert isinstance(first, bf.Text) and first.content == "**Revenue** fell."
    assert isinstance(second, bf.Group) and isinstance(second.blocks[0], bf.BigNumber)  # the kpis row
    assert isinstance(third, bf.Group) and [type(b) for b in third.blocks] == [bf.Text, bf.Table]  # one under another
    [two] = _blocks("## A\n\n::: columns\nleft\n+++\nright\n:::")
    assert isinstance(two, bf.Group) and two.columns == 2


@pytest.mark.parametrize(("markdown", "match"), [
    ("## A\n\n::: columns\nonly one\n:::", r"<markdown>:3: '::: columns' holds two or three columns, split by "
                                            r"'\+\+\+' lines; this one has 1"),
    ("## A\n\n::: columns\na\n+++\nb\n+++\nc\n+++\nd\n:::", r"<markdown>:3: .*this one has 4"),
    ("## A\n\n::: columns\na\n+++\n\n:::", r"<markdown>:6: column 2 of '::: columns' is empty"),
    ("## A\n\n::: columns\n## B\n+++\nb\n:::", r"<markdown>:4: column 1 holds text, tables, pictures and directives"),
    ("## A\n\n::: columns\n::: message\nHi\n:::\n+++\nb\n:::", r"<markdown>:4: column 1 can't hold '::: message'"),
])
def test_columns_errors_name_their_line(markdown: str, match: str) -> None:
    _error(markdown, match)


def test_compare_makes_two_cards_side_by_side() -> None:
    [group] = _blocks("## Build or buy\n\n::: compare\n### Build\n- Six months\n\n### Buy\n- Six weeks\n"
                      f"\n{_TABLE}:::")
    assert isinstance(group, bf.Group) and group.columns == 2
    build, buy = group.blocks
    assert isinstance(build, bf.Card) and isinstance(buy, bf.Card)
    assert (build.title, buy.title) == ("Build", "Buy")
    assert [type(b) for b in build.blocks] == [bf.Text] and [type(b) for b in buy.blocks] == [bf.Text, bf.Table]


@pytest.mark.parametrize(("markdown", "match"), [
    ("## A\n\n::: compare\n### Build\nx\n:::", r"<markdown>:3: '::: compare' holds two sides.*this one has 1"),
    ("## A\n\n::: compare\nx\n### Build\ny\n### Buy\nz\n:::", r"<markdown>:4: '::: compare' starts each side with"),
])
def test_compare_errors_name_their_line(markdown: str, match: str) -> None:
    _error(markdown, match)


# ── steps and timeline ───────────────────────────────────────────────────────


def test_steps_are_a_list_the_current_one_marked_with_a_star() -> None:
    [steps] = _blocks("## Rollout\n\n::: steps\n- Pilot | 5% of traffic\n- Two regions *\n1. Everywhere\n:::")
    assert isinstance(steps, bf.Steps)
    assert steps.steps == [("Pilot", "5% of traffic"), ("Two regions", None), ("Everywhere", None)]
    assert steps.current == 2
    [plain] = _blocks("## R\n\n::: steps\n* Plan\n* Do\n:::")
    assert isinstance(plain, bf.Steps) and plain.steps == [("Plan", None), ("Do", None)] and plain.current is None


@pytest.mark.parametrize(("markdown", "match"), [
    ("## A\n\n::: steps\nPilot\n:::", r"<markdown>:4: '::: steps' holds a list, one '- step' line each"),
    ("## A\n\n::: steps\n- a *\n- b *\n:::", r"<markdown>:5: only one step is the current one"),
    ("## A\n\n::: steps\n- a | b | c\n:::", r"<markdown>:4: a step is 'text' or 'text \| note'"),
    ("## A\n\n::: steps\n:::", r"<markdown>:3: '::: steps' holds a list of steps"),
])
def test_steps_errors_name_their_line(markdown: str, match: str) -> None:
    _error(markdown, match)


def test_a_timeline_is_when_what_lines_and_now_names_a_milestone() -> None:
    [timeline] = _blocks("## Plan\n\n::: timeline\nSep: Kick-off\nOct: Design\nJan 12: Pilot, 5% of traffic\n"
                         "now: Oct\n:::")
    assert isinstance(timeline, bf.Timeline)
    assert timeline.milestones == [("Sep", "Kick-off"), ("Oct", "Design"), ("Jan 12", "Pilot, 5% of traffic")]
    assert timeline.now == 2.0
    [between] = _blocks("## P\n\n::: timeline\nSep: a\nOct: b\nnow: 1.5\n:::")
    assert isinstance(between, bf.Timeline) and between.now == 1.5
    [still] = _blocks("## P\n\n::: timeline\nSep: a\nOct: b\n:::")
    assert isinstance(still, bf.Timeline) and still.now is None


@pytest.mark.parametrize(("markdown", "match"), [
    ("## A\n\n::: timeline\nSep Kick-off\n:::", r"<markdown>:4: '::: timeline' holds 'when: what' lines"),
    ("## A\n\n::: timeline\nSep: a\nOct: b\nnow: Mar\n:::", r"<markdown>:6: 'now: Mar' names no milestone; they "
                                                            r"are \['Sep', 'Oct'\]"),
])
def test_timeline_errors_name_their_line(markdown: str, match: str) -> None:
    _error(markdown, match)


# ── pictures ─────────────────────────────────────────────────────────────────


def test_a_picture_alone_on_its_line_is_an_image(tmp_path: Path) -> None:
    (tmp_path / "store.svg").write_bytes(RED_SVG)
    path = tmp_path / "deck.md"
    path.write_text('## The new store\n\n![The Lyon store](store.svg "Opened in March")\n\nSee ![x](store.svg) inline.',
                    encoding="utf-8")
    picture, text = bf.deck.from_markdown(path).slides[0].blocks
    assert isinstance(picture, bf.Image) and (picture.alt, picture.caption) == ("The Lyon store", "Opened in March")
    assert isinstance(text, bf.Text)  # inside a sentence, a picture stays Markdown
    path.write_text("## A\n\n![x](gone.png)", encoding="utf-8")
    _error(str(path), r"deck.md:3: there is no picture 'gone.png' next to deck.md")


def test_validate_points_at_a_layout_directives_line(tmp_path: Path) -> None:
    path = tmp_path / "q4.md"
    path.write_text("## A\n\n::: steps\nPilot\n:::\n\n## B\n\n![x](gone.png)", encoding="utf-8")
    assert [(p.code, p.path) for p in bf.validate(str(path))] == [("invalid-markdown", "q4.md:4")]
    path.write_text("## B\n\n![x](gone.png)", encoding="utf-8")
    assert [(p.code, p.path) for p in bf.validate(str(path))] == [("missing-file", "q4.md:3")]
