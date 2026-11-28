"""lab.RankTracker as a reader uses it (#243): following an item by hover or focus, its card, and selecting rows."""
from __future__ import annotations

import pandas as pd
from playwright.sync_api import Locator, Page, expect

import briefing as bf
from briefing.lab._render_ranks import card_html
from tests.test_browser.conftest import Viewer
from tests.test_lab.test_ranks import _frame


def _block(page: Page) -> Locator:
    return page.locator(".bf-ranktracker")


def _opacity(item: Locator) -> float:
    value: str = item.evaluate("g => getComputedStyle(g).opacity")
    return float(value)


def test_focusing_an_item_follows_it_and_fills_its_card(viewer: Viewer) -> None:
    block = bf.lab.RankTracker(_frame(), top=3)
    page = viewer.open(bf.Briefing(block))
    page.add_style_tag(content=".bf-rt__item { transition: none !important; }")
    items = _block(page).locator(".bf-rt__item")
    items.nth(1).focus()
    expect(_block(page)).to_have_class("bf-block bf-ranktracker is-following")
    assert _opacity(items.nth(0)) < 0.5 and _opacity(items.nth(1)) == 1
    card = _block(page).locator(".bf-rt__card")
    assert card.inner_html() == card_html(block.tracking.items[1], block.tracking)
    items.nth(1).blur()
    expect(_block(page)).to_have_class("bf-block bf-ranktracker")
    assert _opacity(items.nth(0)) == 1


def test_hovering_a_line_follows_its_item(viewer: Viewer) -> None:
    page = viewer.open(bf.Briefing(bf.lab.RankTracker(_frame(), top=3)))
    first = _block(page).locator('.bf-rt__item[aria-label^="a:"] .bf-rt__name').first
    first.hover()
    expect(_block(page).locator(".bf-rt__card")).to_contain_text("best 1 · median 1 · worst 1")
    expect(_block(page).locator(".bf-rt__card a")).to_have_attribute("rel", "noopener noreferrer")


def test_tab_reaches_every_item(viewer: Viewer) -> None:
    block = bf.lab.RankTracker(_frame(), top=3)
    page = viewer.open(bf.Briefing(block))
    _block(page).locator(".bf-rt__item").first.focus()
    seen = set()
    for _ in block.tracking.items:
        seen.add(_block(page).get_attribute("data-following"))
        page.keyboard.press("Tab")
    assert seen == {str(i) for i in range(len(block.tracking.items))}


def test_an_item_selects_its_rows_by_keyboard(viewer: Viewer) -> None:
    rows = pd.concat([_frame(), _frame().assign(date=_frame()["date"] + pd.Timedelta(days=4))])
    page = viewer.open(bf.Briefing(bf.lab.RankTracker(rows, top=3, selects="rows"), bf.DataTable(rows, name="rows")))
    item = _block(page).locator('.bf-rt__item[aria-label^="c:"]')
    item.focus()
    page.keyboard.press("Enter")
    expect(page.locator(".bf-dt__count")).to_have_text(f"{int((rows['item'] == 'c').sum())} rows")
    expect(item).to_have_attribute("aria-pressed", "true")
    expect(page.locator(".bf-sel__chip")).to_have_text("item c · from rankings×")
