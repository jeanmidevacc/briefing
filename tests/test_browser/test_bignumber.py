"""BigNumber colours follow is_positive_intent, independent of the arrow (#14); long values fit (#271)."""
from __future__ import annotations

import typing as t

import briefing as bf
from tests.test_browser.conftest import Viewer

GREEN, RED = "rgb(22, 163, 74)", "rgb(220, 38, 38)"


def test_four_combinations(viewer: Viewer) -> None:
    report = bf.Briefing(bf.Group(
        bf.BigNumber("Revenue", "$4.2M", change="+12%", is_upward_change=True, is_positive_intent=True),
        bf.BigNumber("Return Rate", "8.0 %", change="+0.2%", is_upward_change=True, is_positive_intent=False),
        bf.BigNumber("Churn", "2.1 %", change="-0.4%", is_upward_change=False, is_positive_intent=True),
        bf.BigNumber("Margin", "31 %", change="-0.8%", is_upward_change=False, is_positive_intent=False),
        columns=4,
    ))
    page = viewer.open(report)
    changes = page.locator(".bf-bignumber__change")
    seen = [(changes.nth(i).inner_text()[0], changes.nth(i).evaluate("e => getComputedStyle(e).color"))
            for i in range(4)]
    assert seen == [("▲", GREEN), ("▲", RED), ("▼", GREEN), ("▼", RED)]


def test_without_the_flag_colour_follows_the_arrow(viewer: Viewer) -> None:
    report = bf.Briefing(
        bf.BigNumber("Up", 1, change="+1%", is_upward_change=True),
        bf.BigNumber("Down", 1, change="-1%", is_upward_change=False),
    )
    changes = viewer.open(report).locator(".bf-bignumber__change")
    assert [changes.nth(i).evaluate("e => getComputedStyle(e).color") for i in range(2)] == [GREEN, RED]


def test_change_without_direction_is_neutral(viewer: Viewer) -> None:
    report = bf.Briefing(
        bf.BigNumber("Users", "142K", change="+3%"),
        bf.BigNumber("NPS", 41, change="+2", is_positive_intent=True),
    )
    page = viewer.open(report)
    changes = page.locator(".bf-bignumber__change")
    muted = page.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--bf-muted').trim()")
    assert muted == "#6b7280"
    first = (changes.nth(0).inner_text(), changes.nth(0).evaluate("e => getComputedStyle(e).color"))
    second = (changes.nth(1).inner_text(), changes.nth(1).evaluate("e => getComputedStyle(e).color"))
    assert first == ("+3%", "rgb(107, 114, 128)")  # muted, no arrow
    assert second == ("+2", GREEN)  # colour only, no arrow


def test_the_sparkline_spans_the_card_and_keeps_its_line_thin(viewer: Viewer) -> None:
    # #35: the SVG stretches to the card's width; vector-effect keeps the stroke 1.75px wide.
    block = bf.BigNumber("Revenue", 4.2, prev_value=3.8, sparkline=[3.1, 3.4, 3.2, 3.9, 4.2])
    page = viewer.open(bf.Briefing(bf.Group(block, bf.BigNumber("Users", 12), columns=2)))
    card = page.locator(".bf-bignumber").first.bounding_box()
    spark = page.locator(".bf-bignumber__spark").bounding_box()
    assert card is not None and spark is not None
    assert spark["width"] > 0.7 * card["width"] and 28 <= spark["height"] <= 36
    width = page.locator(".bf-bignumber__spark path").first.evaluate("p => getComputedStyle(p).strokeWidth")
    assert width == "1.75px"


# ── a long value fits its tile (#271) ─────────────────────────────────────────

_ROW = (("Revenue", "$4,200,000"), ("Orders", "18,240"), ("Margin", "31%"), ("NPS", "41"))

#: Each tile's value, measured as drawn: where its text ends against the tile's content box, its size, its lines.
_MEASURE = """tiles => tiles.map(t => {
    const v = t.querySelector('.bf-bignumber__value'), s = getComputedStyle(t);
    const r = document.createRange(); r.selectNodeContents(v);
    const text = r.getBoundingClientRect(), tile = t.getBoundingClientRect();
    const scale = tile.width / t.offsetWidth;  // a slide is scaled to the window
    const right = tile.right - (parseFloat(s.paddingRight) + parseFloat(s.borderRightWidth)) * scale;
    return {past: text.right - right, size: getComputedStyle(v).fontSize, lines: r.getClientRects().length}; })"""


def _row() -> bf.Group:
    return bf.Group(*(bf.BigNumber(heading, value) for heading, value in _ROW), columns=4)


def _check_row(page: t.Any) -> list[dict[str, t.Any]]:
    tiles: list[dict[str, t.Any]] = page.locator(".bf-bignumber").evaluate_all(_MEASURE)
    assert len(tiles) == 4
    assert all(tile["past"] <= 0.5 for tile in tiles), tiles  # every value ends inside its tile's padding
    assert all(tile["lines"] == 1 for tile in tiles), tiles
    assert len({tile["size"] for tile in tiles}) == 1, tiles  # the row shares one size
    return tiles


def test_a_long_value_fits_its_tile_on_a_slide(viewer: Viewer) -> None:
    page = viewer.open(bf.deck.to_html(bf.deck.Deck(bf.deck.Slide(_row(), title="This quarter")), name="KPIs"))
    tiles = _check_row(page)
    root = float(page.evaluate("parseFloat(getComputedStyle(document.documentElement).fontSize)"))
    assert 0.6 * 2 * root <= float(tiles[0]["size"].removesuffix("px")) < 2 * root  # shrunk, above the floor


def test_a_long_value_fits_its_tile_in_a_report(viewer: Viewer) -> None:
    viewer.page.set_viewport_size({"width": 1024, "height": 900})
    _check_row(viewer.open(bf.Briefing(_row())))


def test_short_values_keep_their_size(viewer: Viewer) -> None:
    viewer.page.set_viewport_size({"width": 1024, "height": 900})
    page = viewer.open(bf.Briefing(bf.Group(*(bf.BigNumber(h, v) for h, v in _ROW[2:]), columns=4),
                                   bf.BigNumber("Alone", "$4,200,000")))
    sizes = page.locator(".bf-bignumber__value").evaluate_all("vs => vs.map(v => getComputedStyle(v).fontSize)")
    assert sizes == ["32px", "32px", "32px"]  # 2rem: short values, and a long one with the report's width to itself


# ── the theme's up and down colours (#343) ───────────────────────────────────

TEAL, WINE = "rgb(29, 116, 113)", "rgb(122, 36, 64)"
_THEMED = bf.Formatting(up_color="#1d7471", down_color="#7a2440")


def _computed() -> list[bf.BigNumber]:
    """Changes computed from prev_value: higher, lower, and lower where lower is better."""
    return [
        bf.BigNumber("Revenue", 120, prev_value=100),
        bf.BigNumber("Orders", 80, prev_value=100),
        bf.BigNumber("Churn", 2.0, prev_value=2.5, higher_is_better=False),
    ]


def test_a_computed_change_takes_the_theme_s_colours(viewer: Viewer) -> None:
    changes = viewer.open(bf.Briefing(bf.Group(*_computed(), columns=3)), formatting=_THEMED).locator(
        ".bf-bignumber__change")
    assert [changes.nth(i).evaluate("e => getComputedStyle(e).color") for i in range(3)] == [TEAL, WINE, TEAL]


def test_a_computed_change_on_a_slide_takes_the_theme_s_colours(viewer: Viewer) -> None:
    deck = bf.deck.Deck(bf.deck.Slide(bf.Group(*_computed(), columns=3), title="Numbers"), formatting=_THEMED)
    changes = viewer.open(bf.deck.to_html(deck)).locator(".bf-bignumber__change")
    assert [changes.nth(i).evaluate("e => getComputedStyle(e).color") for i in range(3)] == [TEAL, WINE, TEAL]
