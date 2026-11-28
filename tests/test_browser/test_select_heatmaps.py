"""A calendar day or a time-pattern cell selects its rows in a DataTable or a DataDive (#238).

Every cell is clicked, and the table must keep exactly the rows the heatmap counted in it.
"""
from __future__ import annotations

import typing as t

import pandas as pd
import pytest
from playwright.sync_api import Page, expect

import briefing as bf
from briefing.lab._render_calendar import _stamps
from briefing.lab._render_timeheatmap import _unit
from tests.test_browser.conftest import Viewer

# Every 7 h 13 min for about two years: every hour, weekday, ISO week (53 in 2026) and DST change.
_STAMPS = pd.date_range("2025-12-01", periods=2400, freq="433min")
_DF = pd.DataFrame({"when": _STAMPS, "team": [("red", "blue")[i % 2] for i in range(len(_STAMPS))]})

#: Clicks every selectable cell of the first heatmap, and reads what the table keeps after each.
_CLICK_ALL = """root => {
    const counts = {};
    root.querySelector('.bf-calendar').querySelectorAll('[data-bf-hit]').forEach(cell => {
        cell.dispatchEvent(new MouseEvent('click', {bubbles: true}));
        const group = cell.getAttribute('data-bf-label').split(' · ')[1];  // "2026-01-05 · red"
        const key = (cell.getAttribute('data-date') || cell.getAttribute('data-cell')) + (group ? '|' + group : '');
        counts[key] = parseInt(root.querySelector('.bf-dt__count').textContent.replace(/,/g, ''), 10);
    });
    return counts;
}"""


def _clicked(page: Page) -> dict[str, int]:
    counts: dict[str, int] = page.evaluate(f"({_CLICK_ALL})(document)")
    return counts


def _report(heatmap: bf.Block, frame: pd.DataFrame = _DF) -> bf.Briefing:
    return bf.Briefing(heatmap, bf.DataTable(frame, name="rows"))


@pytest.mark.parametrize("tz", [None, "America/New_York"])
def test_every_calendar_day_keeps_the_rows_it_counted(viewer: Viewer, tz: str | None) -> None:
    frame = _DF if tz is None else _DF.assign(when=_DF["when"].dt.tz_localize("UTC"))
    block = bf.lab.CalendarHeatmap(frame, date="when", tz=tz, selects="rows")
    page = viewer.open(_report(block, frame))
    expected = _stamps(block).dt.date.astype(str).value_counts().to_dict()
    assert _clicked(page) == expected


def test_a_calendar_group_keeps_its_own_rows(viewer: Viewer) -> None:
    block = bf.lab.CalendarHeatmap(_DF, date="when", group="team", selects="rows")
    page = viewer.open(_report(block))
    days = _DF["when"].dt.date.astype(str)
    expected = (days + "|" + _DF["team"]).value_counts().to_dict()
    assert _clicked(page) == expected


@pytest.mark.parametrize(("rows", "columns", "tz"), [
    ("weekday", "hour", None),
    ("weekday", "hour", "America/New_York"),  # the wall clock moves at each DST change
    ("week", "year", None),  # ISO weeks: late December can be week 1 of the next year
    ("day", "quarter", None),
    ("month", "year", "Asia/Kolkata"),
])
def test_every_time_cell_keeps_the_rows_it_counted(viewer: Viewer, rows: str, columns: str, tz: str | None) -> None:
    frame = _DF if tz is None else _DF.assign(when=_DF["when"].dt.tz_localize("UTC"))
    block = bf.lab.TimeHeatmap(frame, date="when", rows=rows, columns=columns, tz=tz, selects="rows")
    page = viewer.open(_report(block, frame))
    stamps = _stamps(block)
    keys = _unit(stamps, rows).astype(int).astype(str) + "-" + _unit(stamps, columns).astype(int).astype(str)
    assert _clicked(page) == keys.value_counts().to_dict()


def test_a_day_selects_rows_in_a_dive_too_and_shift_adds_days(viewer: Viewer) -> None:
    page = viewer.open(bf.Briefing(
        bf.lab.CalendarHeatmap(_DF, date="when", selects=["rows", "dive"]),
        bf.DataTable(_DF, name="rows"),
        bf.lab.DataDive(_DF, x="when", name="dive"),
    ))
    page.locator('rect[data-date="2026-01-05"]').click()
    page.locator('rect[data-date="2026-01-06"]').click(modifiers=["Shift"])
    days = _DF["when"].dt.date.astype(str)
    expected = int(days.isin(["2026-01-05", "2026-01-06"]).sum())
    expect(page.locator(".bf-dt__count")).to_have_text(f"{expected} rows")
    matched: int = page.locator(".bf-datadive").evaluate(
        "d => { let n = 0; for (let i = 0; i < d.briefingDive.total; i++) n += d.briefingDive.matched(i); "
        "return n; }")
    assert matched == expected
    expect(page.locator(".bf-sel__chip")).to_have_text("when 2026-01-05, 2026-01-06 · from calendar×")
    expect(page.locator('rect[data-date="2026-01-05"]')).to_have_attribute("aria-pressed", "true")


def test_a_cell_both_opens_its_rows_and_selects_them(viewer: Viewer) -> None:
    page = viewer.open(_report(bf.lab.CalendarHeatmap(_DF, date="when", on_click="rows", selects="rows")))
    page.locator('rect[data-date="2026-01-05"]').click()
    expect(page.locator(".bf-cal__panel")).to_be_visible()
    days = _DF["when"].dt.date.astype(str)
    expect(page.locator(".bf-dt__count")).to_have_text(f"{int((days == '2026-01-05').sum())} rows")


def test_cells_work_by_keyboard_and_escape_clears(viewer: Viewer) -> None:
    page = viewer.open(_report(bf.lab.TimeHeatmap(_DF, date="when", rows="weekday", columns="hour", selects="rows")))
    cell = page.locator('rect[data-cell="0-9"]')
    cell.focus()
    page.keyboard.press("Enter")
    stamps: t.Any = _DF["when"]
    expected = int(((stamps.dt.weekday == 0) & (stamps.dt.hour == 9)).sum())
    expect(page.locator(".bf-dt__count")).to_have_text(f"{expected} rows")
    page.keyboard.press("Escape")
    expect(page.locator(".bf-dt__count")).to_have_text(f"{len(_DF)} rows")
