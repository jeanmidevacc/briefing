"""Plotly maps offline (#257): outline maps carry their outlines, tile maps warn."""
from __future__ import annotations

import base64
import gzip
import json
import typing as t
import warnings
from importlib.resources import files

import pytest

import briefing as bf
from briefing import OnlineMapWarning
from briefing.renderers.plot import GEO, _geo_file, geo_outlines, online_map, scan_for_plots
from tests.html_helpers import find_one, parse

px = pytest.importorskip("plotly.express")
go = pytest.importorskip("plotly.graph_objects")

_GAP = px.data.gapminder().query("year == 2007")
_WORLD = "PlotlyGeoAssets.topojson.world_110m"


def _points(**kwargs: t.Any) -> t.Any:
    return px.scatter_geo(_GAP, locations="iso_alpha", **kwargs)


def _tagged(html: str) -> list[str]:
    """The runtimes a report tags for copy-embed, in order."""
    return [str(s["data-bf-runtime"]) for s in parse(html).select("script[data-bf-runtime]")]


# ── which outlines a figure needs ─────────────────────────────────────────────


def test_outlines_follow_scope_and_resolution() -> None:
    assert geo_outlines(_points()) == {"world_110m"}
    assert geo_outlines(px.choropleth(_GAP, locations="iso_alpha", color="lifeExp", scope="europe")) == {"europe_110m"}
    fine = _points(scope="north america")
    fine.update_geos(resolution=50)
    assert geo_outlines(fine) == {"north-america_50m"}
    assert geo_outlines(px.line_geo(_GAP.head(5), locations="iso_alpha")) == {"world_110m"}


def test_each_geo_subplot_counts_and_other_figures_need_none() -> None:
    two = go.Figure([go.Scattergeo(lon=[2], lat=[48]), go.Scattergeo(lon=[-100], lat=[40], geo="geo2")])
    two.update_layout(geo2={"scope": "usa"})
    assert geo_outlines(two) == {"world_110m", "usa_110m"}
    assert geo_outlines(px.scatter(_GAP, x="gdpPercap", y="lifeExp")) == set()
    themed = _points()
    themed.update_layout(template={"layout": {"geo": {"scope": "africa"}}})
    assert geo_outlines(themed) == {"africa_110m"}  # the template's scope, when the figure sets none


def test_every_scope_plotly_knows_has_its_outlines() -> None:
    scopes = ("world", "usa", "europe", "asia", "africa", "north-america", "south-america", "antarctica", "oceania")
    for scope in scopes:
        for resolution in (110, 50):
            assert _geo_file(f"{scope}_{resolution}m") is not None, (scope, resolution)
    assert _geo_file("oceania_50m").name == "world_50m.json"  # no file of its own: plotly.js clips the world's


def test_natural_earth_is_credited_in_the_package() -> None:
    notice = (files("briefing") / "static" / "geo" / "NOTICE.md").read_text(encoding="utf-8")
    assert "Natural Earth" in notice and "public domain" in notice and "MIT" in notice
    topology = json.loads((files("briefing") / "static" / "geo" / "world_110m.json").read_text(encoding="utf-8"))
    assert topology["type"] == "Topology" and "countries" in topology["objects"]


# ── embedded once, where plotly.js looks ──────────────────────────────────────


def test_a_report_carries_each_outline_file_once() -> None:
    report = bf.Briefing(bf.Plot(_points()), bf.Plot(px.choropleth(_GAP, locations="iso_alpha", color="pop")),
                         bf.Plot(_points(scope="europe")), export="embed")
    assert {n for n in scan_for_plots(report) if n.startswith(GEO)} == {"geo:world_110m", "geo:europe_110m"}
    html = bf.stringify(report)
    assert _tagged(html) == ["Plotly", "PlotlyGeoAssets.topojson.europe_110m", _WORLD]
    head = html[:html.index("</head>")]
    assert head.count('window["PlotlyGeoAssets"]["topojson"]["world_110m"]') == 1  # defined once, before any chart


def test_reports_without_a_map_carry_no_outlines() -> None:
    assert "PlotlyGeoAssets" not in bf.stringify(bf.Briefing(bf.Plot(px.scatter(_GAP, x="pop", y="lifeExp"))))


def test_fragments_decks_and_copies_carry_them_too() -> None:
    fragment = bf.stringify(bf.Briefing(bf.Plot(_points())), full_html=False, embed_id="maps")
    assert fragment.count('["world_110m"]') == 1
    deck = bf.deck.to_html(bf.deck.Deck(bf.deck.Slide(bf.Plot(_points()), title="Where")))
    assert deck.count('["world_110m"]') == 1
    html = bf.stringify(bf.Briefing(bf.Plot(_points()), bf.Plot(px.scatter(_GAP, x="pop", y="lifeExp")),
                                    export="embed"))
    script = find_one(parse(html), "script.bf-copy-data")
    copy = json.loads(gzip.decompress(base64.b64decode(json.loads(script.get_text()))))
    assert [b["runtimes"] for b in copy["blocks"]] == [["Plotly", _WORLD], ["Plotly"]]  # copy-embed.js copies these


def test_the_size_budget_names_the_outlines() -> None:
    with pytest.warns(UserWarning, match="the world_110m map outlines"):
        bf.stringify(bf.Briefing(bf.Plot(_points())), max_size="1 KB")


# ── tile maps warn ────────────────────────────────────────────────────────────


@pytest.mark.parametrize(("make", "kind"), [
    (lambda: go.Figure(go.Scattermap(lat=[48.85], lon=[2.35])), "scattermap"),
    (lambda: go.Figure(go.Densitymap(lat=[48.85], lon=[2.35], z=[1])), "densitymap"),
    (lambda: go.Figure(go.Choroplethmap(locations=["a"], z=[1], geojson={"type": "FeatureCollection",
                                                                        "features": []})), "choroplethmap"),
])
def test_a_tile_map_warns_with_the_offline_alternative(make: t.Callable[[], t.Any], kind: str) -> None:
    with pytest.warns(OnlineMapWarning) as caught:
        bf.Plot(make())
    message = str(caught[0].message)
    assert f"its {kind} trace" in message and "offline it stays blank" in message
    assert "OpenStreetMap" in message and "px.scatter_geo" in message and "px.choropleth" in message
    assert caught[0].filename == __file__  # it points at the caller's line


class _Trace:
    def __init__(self, kind: str) -> None:
        self.type = kind


class _OldPlotlyFigure:
    """A figure of plotly before 7, which still had the *mapbox traces."""

    __module__ = "plotly.graph_objs._figure"

    def __init__(self, *kinds: str) -> None:
        self.data = [_Trace(k) for k in kinds]


class TileRenderer:
    __module__ = "bokeh.models.renderers.tile_renderer"


class _BokehFigure:
    __module__ = "bokeh.plotting._figure"

    def __init__(self, *renderers: object) -> None:
        self.renderers = list(renderers)


def test_mapbox_traces_and_bokeh_tiles_warn_the_same_way() -> None:
    assert online_map(_OldPlotlyFigure("scattermapbox")) == "Its scattermapbox trace"
    two = _OldPlotlyFigure("densitymapbox", "scattermapbox")
    assert online_map(two) == "Its densitymapbox and scattermapbox traces"
    assert online_map(_BokehFigure(TileRenderer())) == "Its tile source"
    assert online_map(_BokehFigure(object())) is None and online_map(_points()) is None
    if hasattr(go, "Scattermapbox"):  # plotly before 7
        with pytest.warns(OnlineMapWarning, match="its scattermapbox trace"):
            bf.Plot(go.Figure(go.Scattermapbox(lat=[1], lon=[2])))


def test_outline_maps_and_other_charts_dont_warn() -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        bf.Plot(_points())
        bf.Plot(px.choropleth(_GAP, locations="iso_alpha", color="pop"))
        bf.Plot(px.scatter(_GAP, x="pop", y="lifeExp"))


def test_validate_reports_a_tile_map_as_online_map() -> None:
    with pytest.warns(OnlineMapWarning):
        report = bf.Briefing(bf.Plot(go.Figure(go.Scattermap(lat=[48.85], lon=[2.35]))))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", OnlineMapWarning)
        found = bf.validate(report)
    assert [(d.severity, d.code, d.path) for d in found] == [("warning", "online-map", "/blocks/0")]
    assert "px.scatter_geo" in found[0].message
    assert bf.validate(bf.Briefing(bf.Plot(_points()))) == []
