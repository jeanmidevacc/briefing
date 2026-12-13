"""A Table from a pandas Styler gets briefing's table styling, and keeps the Styler's own (#270)."""
from __future__ import annotations

import pandas as pd

import briefing as bf
from tests.test_browser.conftest import Viewer


def test_a_styler_table_is_styled_and_keeps_its_colours(viewer: Viewer) -> None:
    frame = pd.DataFrame({"region": ["North", "South", "East"], "revenue": [1219.75, 980.5, 1504.25]})
    styler = frame.style.format({"revenue": "${:,.0f}"}).highlight_max(subset=["revenue"], color="#ffd700")
    page = viewer.open(bf.Briefing(bf.Table(styler)))
    heads = page.locator(".bf-table th.col_heading")
    padding = heads.evaluate_all("hs => hs.map(h => parseFloat(getComputedStyle(h).paddingLeft))")
    assert len(padding) == 2 and min(padding) > 5  # the header cells stand apart: "region", "revenue"
    left, right = (heads.nth(i).bounding_box() for i in range(2))
    assert left is not None and right is not None
    gap = right["x"] - (left["x"] + left["width"])
    text_gap = page.evaluate("""() => {  // between the two header words, as drawn
        const [a, b] = [...document.querySelectorAll('.bf-table th.col_heading')].map(h => {
            const r = document.createRange(); r.selectNodeContents(h); return r.getBoundingClientRect(); });
        return b.left - a.right; }""")
    assert gap >= -1 and text_gap > 10
    top = page.locator(".bf-table td", has_text="$1,504")
    assert top.evaluate("c => getComputedStyle(c).backgroundColor") == "rgb(255, 215, 0)"  # the Styler's colour
    plain = page.locator(".bf-table td", has_text="$980")
    assert plain.evaluate("c => getComputedStyle(c).borderTopStyle") == "solid"  # briefing's dividers
