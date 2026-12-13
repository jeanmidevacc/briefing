"""Numbers are right-aligned in the browser (#310), with tabular figures; a Styler's own rule wins."""
from __future__ import annotations

import pandas as pd

import briefing as bf
from tests.test_browser.conftest import Viewer

_ALIGN = """table => Array.from(table.querySelectorAll('tr')).slice(0, 2).map(tr =>
  Array.from(tr.children).map(c => [getComputedStyle(c).textAlign, getComputedStyle(c).fontVariantNumeric]))"""


def _frame(rows: int = 2) -> pd.DataFrame:
    return pd.DataFrame({"Region": [f"R{i}" for i in range(rows)], "Units": range(rows),
                         "Share": [0.5] * rows})


def test_numbers_are_right_aligned_in_tables_and_datatables(viewer: Viewer) -> None:
    styler = _frame().style.hide(axis="index").format({"Share": "{:.0%}"}).set_properties(
        subset=["Units"], **{"text-align": "center"})
    page = viewer.open(bf.stringify(bf.Briefing(
        bf.Table(_frame()), bf.Table(styler), bf.DataTable(_frame()), bf.DataTable(_frame(1500)))))
    plain, styled, small, big = (page.locator("table").nth(i) for i in range(4))
    for table in (plain, small, big):
        for row in table.evaluate(_ALIGN):
            assert [align for align, _ in row] == ["left", "right", "right"], row
            assert row[1][1] == "tabular-nums"
    header, cells = styled.evaluate(_ALIGN)
    assert [align for align, _ in header] == ["left", "right", "right"]
    assert [align for align, _ in cells] == ["left", "center", "right"]  # the Styler's own rule wins
