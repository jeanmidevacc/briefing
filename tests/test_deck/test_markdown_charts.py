"""Charts in a Markdown deck (#315): a ```` ```chart <kind> ```` fence of CSV rows or a ``data:``
table, drawn with Plotly in the deck's theme."""
from __future__ import annotations

import typing as t
from pathlib import Path

import pytest

import briefing as bf
from briefing._cli import main

pytest.importorskip("plotly")

_ROWS = "month, revenue\nOct, 5020\nNov, 7380\nDec, 6600"


def _figure(markdown: str | Path, **options: t.Any) -> t.Any:
    """The Plotly figure of the deck's one chart."""
    [slide] = bf.deck.from_markdown(markdown, **options).slides
    [plot] = slide.blocks
    assert isinstance(plot, bf.Plot)
    return plot.figure


def _chart(kind: str, body: str = _ROWS) -> str:
    return f"## A chart\n\n```chart {kind}\n{body}\n```\n"


def _error(markdown: str, match: str, **options: t.Any) -> None:
    with pytest.raises(bf.BriefingError, match=match):
        bf.deck.from_markdown(markdown, **options)


# ── the four kinds ───────────────────────────────────────────────────────────


@pytest.mark.parametrize(("kind", "trace", "check"), [
    ("bar", "bar", lambda tr: True),
    ("line", "scatter", lambda tr: tr.mode == "lines" and tr.fill is None),
    ("area", "scatter", lambda tr: tr.fill == "tozeroy"),
])
def test_each_kind_draws_its_trace_from_inline_rows(kind: str, trace: str, check: t.Callable[[t.Any], bool]) -> None:
    fig = _figure(_chart(kind))
    [drawn] = fig.data
    assert drawn.type == trace and check(drawn)
    assert list(drawn.x) == ["Oct", "Nov", "Dec"] and list(drawn.y) == [5020, 7380, 6600]
    assert (fig.layout.xaxis.title.text, fig.layout.yaxis.title.text) == ("month", "revenue")
    assert fig.layout.yaxis.tickformat == ",~r"  # 7,380, not 7380
    assert fig.layout.showlegend is False


def test_a_scatter_draws_dots_and_needs_numbers_along_x() -> None:
    [drawn] = _figure(_chart("scatter", "price, units\n4.5, 120\n5, 110\n5.5, 98")).data
    assert drawn.mode == "markers" and list(drawn.x) == [4.5, 5.0, 5.5]
    _error(_chart("scatter"), r"<markdown>:3: a scatter chart's x column \('month'\) holds numbers too")


def test_several_y_columns_are_several_series_with_a_legend() -> None:
    fig = _figure(_chart("bar", "region, November, December\nSouth, \"$2,430\", \"$1,950\"\nEast, \"$1,416\", "
                                "\"$1,220\""))
    assert [tr.name for tr in fig.data] == ["November", "December"] and fig.layout.showlegend
    assert list(fig.data[0].y) == [2430, 1416]  # "$2,430" read as a number…
    assert fig.layout.yaxis.tickprefix == "$"  # …and drawn as money
    stacked = _figure(_chart("area", "week, north, south\nW1, 1, 2\nW2, 3, 4"))
    assert [tr.stackgroup for tr in stacked.data] == ["one", "one"]
    assert _figure(_chart("line", "day, rate\nMon, 12%\nTue, 14%")).layout.yaxis.ticksuffix == "%"


def test_x_and_y_choose_the_columns() -> None:
    fig = _figure(_chart("line", "region, month, revenue, orders\nS, Oct, 5, 1\nS, Nov, 7, 2\nx: month\ny: orders"))
    [drawn] = fig.data
    assert list(drawn.x) == ["Oct", "Nov"] and list(drawn.y) == [1, 2] and drawn.name == "orders"


def test_the_chart_is_drawn_in_the_decks_theme() -> None:
    theme = bf.Formatting.from_accent("#0f766e")
    fig = _figure("---\naccent: '#0f766e'\n---\n" + _chart("bar"))
    assert fig.data[0].marker.color == theme.accent_color
    assert fig.layout.template.layout.font.family == theme.font


# ── highlight ────────────────────────────────────────────────────────────────


def test_highlight_draws_the_named_values_in_the_accent_and_the_rest_in_a_tint() -> None:
    fig = _figure(_chart("bar", _ROWS + "\nhighlight: Nov"))
    accent = bf.Formatting().accent_color
    colours = list(fig.data[0].marker.color)
    assert colours[1] == accent and colours[0] == colours[2] != accent


def test_highlight_can_name_a_series() -> None:
    fig = _figure(_chart("line", "week, north, south\nW1, 1, 2\nW2, 3, 4\nhighlight: south"))
    north, south = fig.data
    assert south.line.color == bf.Formatting().accent_color and north.line.color != south.line.color


def test_highlight_on_a_line_marks_the_points() -> None:
    [drawn] = _figure(_chart("line", _ROWS + "\nhighlight: Nov, Dec")).data
    assert drawn.mode == "lines+markers" and list(drawn.marker.size) == [0, 12, 12]


# ── data: a file or a table passed in ────────────────────────────────────────


def test_data_reads_a_csv_next_to_the_file_or_a_table_passed_in(tmp_path: Path) -> None:
    import pandas as pd

    (tmp_path / "sales.csv").write_text("month,revenue\nOct,5020\nNov,7380\n", encoding="utf-8")
    path = tmp_path / "q4.md"
    path.write_text(_chart("bar", "data: sales.csv\nhighlight: Nov"), encoding="utf-8")
    assert list(_figure(path).data[0].y) == [5020, 7380]
    path.write_text(_chart("bar", "data: sales"), encoding="utf-8")
    table = pd.DataFrame({"month": ["Jan"], "revenue": [1]})
    assert list(_figure(path, data={"sales": table}).data[0].y) == [1]
    _error(str(path), r"q4.md:4: there is no file 'sales' next to q4.md")


def test_render_takes_data_from_the_command_line(tmp_path: Path) -> None:
    (tmp_path / "jan.csv").write_text("month,revenue\nJan,4100\n", encoding="utf-8")
    path = tmp_path / "q4.md"
    path.write_text(_chart("bar", "data: sales"), encoding="utf-8")
    assert main(["render", str(path), "--data", f"sales={tmp_path / 'jan.csv'}"]) == 0
    assert main(["validate", str(path), "--data", f"sales={tmp_path / 'jan.csv'}"]) == 0
    assert "4100" in (tmp_path / "q4.html").read_text(encoding="utf-8")


# ── errors at their line ─────────────────────────────────────────────────────


@pytest.mark.parametrize(("markdown", "match"), [
    (_chart("bar", "month, revenue\nOct, 5020\nNov, 7380, 9"),
     r"<markdown>:6: this row has 3 values; the header \(month, revenue\) has 2"),
    (_chart("bar", "month, region\nOct, South"), r"<markdown>:3: the column 'region' holds text, and a chart draws "
                                                  r"numbers"),
    (_chart("bar", _ROWS + "\ny: orders"), r"<markdown>:8: there is no column 'orders'; the columns are month, "
                                             r"revenue"),
    (_chart("bar", _ROWS + "\ncolour: red"), r"<markdown>:8: a chart has no option 'colour'"),
    (_chart("bar", _ROWS + "\nhighlight: Jan"), r"<markdown>:8: 'highlight:' names 'Jan', which is neither a value "
                                                  r"of 'month' nor a y column"),
    (_chart("pie"), r"<markdown>:3: 'chart pie': a chart is one of bar, line, area, scatter"),
    (_chart("bar", "month, revenue"), r"<markdown>:3: a chart holds a header row, then a row of values"),
    (_chart("bar", _ROWS + "\ndata: sales.csv"), r"<markdown>:4: this chart reads 'data:', so it holds no rows"),
    ("## A\n\n```chart bar\nmonth, revenue\n", r"<markdown>:3: this chart isn't closed"),
])
def test_a_chart_error_names_its_line(markdown: str, match: str) -> None:
    _error(markdown, match)


def test_validate_reports_a_charts_problem_at_its_line(tmp_path: Path) -> None:
    path = tmp_path / "q4.md"
    path.write_text(_chart("bar", "month, revenue\nOct, 5020\nNov"), encoding="utf-8")
    assert [(p.code, p.path) for p in bf.validate(str(path))] == [("invalid-data", "q4.md:6")]
    path.write_text(_chart("bar", "data: gone.csv"), encoding="utf-8")
    assert [(p.code, p.path) for p in bf.validate(str(path))] == [("missing-file", "q4.md:4")]


def test_a_chart_fence_inside_a_code_block_stays_code() -> None:
    [slide] = bf.deck.from_markdown("## How to\n\n````markdown\n```chart bar\nmonth, revenue\n```\n````").slides
    assert [type(b) for b in slide.blocks] == [bf.Text]


def test_a_chart_in_a_column_or_beside_a_takeaway() -> None:
    columns = f"## A\n\n::: columns\n```chart bar\n{_ROWS}\n```\n+++\nText.\n:::"
    [group] = bf.deck.from_markdown(columns).slides[0].blocks
    assert isinstance(group, bf.Group) and isinstance(group.blocks[0], bf.Plot)
    [row] = bf.deck.from_markdown(_chart("bar") + "\n::: takeaway\n- Nov was best\n:::").slides[0].blocks
    assert isinstance(row, bf.Group) and row.widths == [2, 1] and isinstance(row.blocks[0], bf.Plot)


def test_the_same_file_gives_the_same_html() -> None:
    markdown = _chart("bar", _ROWS + "\nhighlight: Nov")
    assert bf.deck.to_html(bf.deck.from_markdown(markdown)) == bf.deck.to_html(bf.deck.from_markdown(markdown))


def test_the_docs_list_every_kind_and_option() -> None:
    from briefing._mdchart import KEYS, KINDS

    page = (Path(__file__).resolve().parents[2] / "docs" / "guides" / "markdown-deck.md").read_text(encoding="utf-8")
    for name in KINDS:
        assert f"`{name}`" in page, name
    for key in KEYS:
        assert f"`{key}:`" in page, key
