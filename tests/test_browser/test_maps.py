"""Plotly outline maps draw offline: briefing embeds their outlines (#257).

The ``viewer`` fixture fails the test on any network request, so these also prove that
plotly.js never asks its CDN for the outlines.
"""
from __future__ import annotations

import pytest
from playwright.sync_api import Page

import briefing as bf
from tests.test_browser.conftest import Viewer

px = pytest.importorskip("plotly.express")
_GAP = px.data.gapminder().query("year == 2007")


def _count(page: Page, selector: str) -> int:
    page.wait_for_selector(selector, state="attached", timeout=15_000)
    return page.locator(selector).count()


def test_world_and_europe_maps_draw_their_land(viewer: Viewer) -> None:
    europe = _GAP.query("continent == 'Europe'")
    page = viewer.open(bf.Briefing(
        bf.Plot(px.scatter_geo(_GAP, locations="iso_alpha", size="pop")),
        bf.Plot(px.scatter_geo(europe, locations="iso_alpha", scope="europe")),
    ))
    _count(page, ".bf-plot .geo .layer.land path")
    maps = page.locator(".bf-plot .main-svg .geo")
    assert maps.count() == 2
    for i in range(2):
        land = maps.nth(i).locator(".layer.land path").first.get_attribute("d") or ""
        assert len(land) > 1000, "the land outline is drawn"
        assert maps.nth(i).locator(".scattergeo .point").count() > 20


def test_a_choropleth_fills_every_country(viewer: Viewer) -> None:
    page = viewer.open(bf.Briefing(bf.Plot(px.choropleth(_GAP, locations="iso_alpha", color="lifeExp"))))
    assert _count(page, ".bf-plot path.choroplethlocation") == len(_GAP)
    filled = page.locator("path.choroplethlocation").first.evaluate("p => p.getAttribute('d').length")
    assert filled > 50


def test_us_states_draw_from_the_usa_outlines(viewer: Viewer) -> None:
    states = ["CA", "TX", "NY", "FL", "WA"]
    figure = px.choropleth(locations=states, locationmode="USA-states", color=[1, 2, 3, 4, 5], scope="usa")
    page = viewer.open(bf.Briefing(bf.Plot(figure)))
    assert _count(page, ".bf-plot path.choroplethlocation") == len(states)
