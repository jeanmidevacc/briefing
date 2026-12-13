"""Charts on slides (#308): Plotly text at slide sizes, unless the figure sets its own."""
from __future__ import annotations

import json
import typing as t

import pytest

import briefing as bf
from briefing.renderers.plot import SLIDE_AXIS_TITLE_SIZE, SLIDE_FONT_SIZE
from tests.html_helpers import parse

go = pytest.importorskip("plotly.graph_objects")


def _layout(html: str) -> dict[str, t.Any]:
    """The layout of the one Plotly chart in *html*, as plotly.js receives it."""
    [script] = [s.get_text() for s in parse(html).find_all("script") if "Plotly.newPlot(" in s.get_text()]
    rest = script[script.index("Plotly.newPlot(") + len("Plotly.newPlot("):]
    decoder = json.JSONDecoder()
    _id, end = decoder.raw_decode(rest.lstrip())
    rest = rest.lstrip()[end:].lstrip(", \n")
    _data, end = decoder.raw_decode(rest)
    layout, _ = decoder.raw_decode(rest[end:].lstrip(", \n"))
    return t.cast(dict[str, t.Any], layout)


def _figure(**layout: t.Any) -> t.Any:
    fig = go.Figure(go.Bar(x=["North", "South"], y=[3, 1], name="Revenue"))
    fig.update_layout(xaxis_title="Region", yaxis_title="Revenue", **layout)
    return fig


def _on_slide(fig: t.Any) -> dict[str, t.Any]:
    return _layout(bf.deck.to_html(bf.deck.Deck(bf.deck.Slide(bf.Plot(fig), title="Revenue"))))


def _in_report(fig: t.Any) -> dict[str, t.Any]:
    return _layout(bf.stringify(bf.Briefing(bf.Plot(fig))))


def test_a_chart_on_a_slide_has_slide_font_sizes_and_in_a_report_keeps_its_own() -> None:
    slide = _on_slide(_figure())
    assert slide["font"]["size"] == SLIDE_FONT_SIZE == 14
    assert slide["xaxis"]["title"]["font"]["size"] == slide["yaxis"]["title"]["font"]["size"] == 16
    report = _in_report(_figure())
    assert "size" not in report.get("font", {})
    assert "font" not in report["xaxis"]["title"]


def test_sizes_the_figure_sets_win() -> None:
    fig = _figure(font_size=20)
    fig.update_xaxes(title_font_size=11)
    slide = _on_slide(fig)
    assert slide["font"]["size"] == 20
    assert slide["xaxis"]["title"]["font"]["size"] == 11
    assert slide["yaxis"]["title"]["font"]["size"] == SLIDE_AXIS_TITLE_SIZE


def test_so_do_the_sizes_its_template_sets() -> None:
    template = go.layout.Template(layout={"font": {"size": 18}, "xaxis": {"title": {"font": {"size": 9}}}})
    slide = _on_slide(_figure(template=template))
    assert "size" not in slide.get("font", {})
    assert "font" not in slide["xaxis"]["title"]


def test_every_axis_of_subplots_gets_the_size_and_the_figure_is_left_as_it_was() -> None:
    from plotly.subplots import make_subplots

    fig = make_subplots(rows=1, cols=2)
    fig.add_trace(go.Bar(x=[1], y=[2]), row=1, col=1)
    fig.add_trace(go.Bar(x=[1], y=[3]), row=1, col=2)
    slide = _on_slide(fig)
    assert slide["xaxis2"]["title"]["font"]["size"] == SLIDE_AXIS_TITLE_SIZE
    assert fig.layout.font.size is None  # drawn from a copy

