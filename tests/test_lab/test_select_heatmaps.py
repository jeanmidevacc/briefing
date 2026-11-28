"""CalendarHeatmap and TimeHeatmap as senders of a linked selection (#238): each cell carries its test."""
from __future__ import annotations

import datetime as dt
import json
import re
import typing as t

import pandas as pd
import pytest

import briefing as bf
from tests.html_helpers import attr, find_one, parse

_DF = pd.DataFrame({
    "when": pd.to_datetime(["2026-01-05 09:10", "2026-01-05 23:30", "2026-01-07 01:00"]),
    "team": ["a", "b", "a"],
    "year": [2024, 2025, 2024],
})


def _soup(*blocks: t.Any) -> t.Any:
    return parse(bf.stringify(bf.Briefing(*blocks)))


def _tests(soup: t.Any, selector: str = "[data-bf-hit]") -> dict[str, dict[str, t.Any]]:
    return {attr(cell, "data-bf-label"): json.loads(attr(cell, "data-bf-test")) for cell in soup.select(selector)}


def _ms(stamp: str, tz: str | None = None) -> int:
    value = pd.Timestamp(stamp) if tz is None else pd.Timestamp(stamp).tz_localize(tz)
    return int(value.value // 1_000_000)


@pytest.mark.parametrize("block", ["CalendarHeatmap", "TimeHeatmap"])
def test_selects_takes_names(block: str) -> None:
    extra = {"rows": "weekday", "columns": "hour"} if block == "TimeHeatmap" else {}
    with pytest.raises(bf.BriefingError, match="'selects'"):
        getattr(bf.lab, block)(_DF, date="when", selects="1bad", **extra)


def test_a_calendar_day_selects_its_range_and_empty_days_select_nothing() -> None:
    soup = _soup(bf.lab.CalendarHeatmap(_DF, date="when", selects="rows"), bf.DataTable(_DF, name="rows"))
    assert _tests(soup) == {
        "2026-01-05": {"kind": "range", "column": "when", "min": _ms("2026-01-05"), "max": _ms("2026-01-06")},
        "2026-01-07": {"kind": "range", "column": "when", "min": _ms("2026-01-07"), "max": _ms("2026-01-08")},
    }
    empty = find_one(soup, 'rect[data-date="2026-01-06"]')
    assert not empty.has_attr("data-bf-hit") and not empty.has_attr("role")
    figure = find_one(soup, ".bf-calendar")
    assert json.loads(attr(figure, "data-bf-selects")) == ["rows"] and attr(figure, "data-bf-from") == "calendar"


def test_a_calendars_days_follow_its_time_zone() -> None:
    utc = _DF.assign(when=_DF["when"].dt.tz_localize("UTC"))
    soup = _soup(bf.lab.CalendarHeatmap(utc, date="when", tz="Asia/Tokyo", selects="rows"),
                 bf.DataTable(utc, name="rows"))
    tests = _tests(soup)
    # 23:30 UTC on the 5th is the 6th in Tokyo: a day there runs from 15:00 UTC the day before.
    assert tests["2026-01-06"]["min"] == _ms("2026-01-06", "Asia/Tokyo") == _ms("2026-01-05 15:00")


def test_a_group_adds_its_value_and_a_numeric_group_its_number() -> None:
    soup = _soup(bf.lab.CalendarHeatmap(_DF, date="when", group="team", selects="rows"), bf.DataTable(_DF, name="rows"))
    day = _tests(soup)["2026-01-05 · b"]
    assert day["kind"] == "all" and day["tests"][1] == {"kind": "value", "column": "team", "value": "b"}
    soup = _soup(bf.lab.CalendarHeatmap(_DF, date="when", group="year", selects="rows"), bf.DataTable(_DF, name="rows"))
    assert _tests(soup)["2026-01-05 · 2024"]["tests"][1] == {
        "kind": "range", "column": "year", "min": 2024.0, "max": 2024.0, "closed": "both"}


def test_a_time_cell_selects_its_wall_clock_parts() -> None:
    soup = _soup(bf.lab.TimeHeatmap(_DF, date="when", rows="weekday", columns="hour", selects="rows"),
                 bf.DataTable(_DF, name="rows"))
    tests = _tests(soup)
    assert tests["Mon 09:00"] == {"kind": "parts", "column": "when", "parts": {"weekday": 0, "hour": 9}, "offset": 0}
    assert len(tests) == 3  # cells with rows only


def test_a_time_zone_travels_by_name_or_by_offset() -> None:
    utc = _DF.assign(when=_DF["when"].dt.tz_localize("UTC"))
    soup = _soup(bf.lab.TimeHeatmap(utc, date="when", rows="weekday", columns="hour", tz="Europe/Paris",
                                    selects="rows"), bf.DataTable(utc, name="rows"))
    assert {test["tz"] for test in _tests(soup).values()} == {"Europe/Paris"}
    fixed = _DF.assign(when=_DF["when"].dt.tz_localize(dt.timezone(dt.timedelta(hours=-3))))
    soup = _soup(bf.lab.TimeHeatmap(fixed, date="when", rows="weekday", columns="hour", selects="rows"),
                 bf.DataTable(fixed, name="rows"))
    assert {test["offset"] for test in _tests(soup).values()} == {-180}


@pytest.mark.parametrize(("receiver", "why"), [
    (_DF.drop(columns="when"), "The DataTable 'rows' has no column 'when'."),
    (_DF.assign(when=_DF["when"].astype(str)), "In the DataTable 'rows', 'when' holds categories, not dates."),
    (_DF.drop(columns="team"), "The DataTable 'rows' has no column 'team'."),
])
def test_cells_the_receiver_cant_match_are_not_clickable_and_say_why(receiver: pd.DataFrame, why: str) -> None:
    soup = _soup(bf.lab.CalendarHeatmap(_DF, date="when", group="team", selects="rows"),
                 bf.DataTable(receiver, name="rows"))
    assert soup.select("[data-bf-hit]") == []
    assert {attr(c, "title") for c in soup.select(".bf-cal__calendar[data-bf-unselectable]")} == {why}


def test_rows_and_selects_together_give_a_cell_one_role() -> None:
    html = bf.stringify(bf.Briefing(bf.lab.CalendarHeatmap(_DF, date="when", on_click="rows", selects="rows"),
                                    bf.DataTable(_DF, name="rows")))
    cells = re.findall(r'<rect class="bf-cal__day"[^>]*data-bf-hit[^>]*>', html)
    assert cells and all(cell.count('role="button"') == 1 and cell.count("tabindex") == 1 for cell in cells)


def test_heatmap_selections_validate_and_round_trip() -> None:
    report = bf.Briefing(
        bf.lab.CalendarHeatmap(_DF, date="when", selects=["rows", "dive"]),
        bf.lab.TimeHeatmap(_DF, date="when", rows="weekday", columns="hour", selects="rows"),
        bf.DataTable(_DF, name="rows"), bf.lab.DataDive(_DF, name="dive"),
    )
    assert bf.validate(report) == []
    spec, data = bf.to_spec(report)
    assert spec["blocks"][0]["selects"] == ["rows", "dive"]
    assert bf.stringify(bf.from_spec(json.dumps(spec), data)) == bf.stringify(report)
    missing = bf.Briefing(bf.lab.CalendarHeatmap(_DF, date="when", selects="nowhere"))
    assert [d.code for d in bf.validate(missing) if d.severity == "error"] == ["unknown-target"]


def test_without_selects_a_heatmap_is_unchanged() -> None:
    soup = _soup(bf.lab.CalendarHeatmap(_DF, date="when"), bf.lab.TimeHeatmap(_DF, date="when", rows="weekday",
                                                                                columns="hour"))
    assert soup.select("[data-bf-hit], [data-bf-selects], [data-bf-column]") == []


def test_a_categorical_group_leaves_days_without_rows_empty_on_every_pandas() -> None:
    # Regression (#238): pandas 2 grouped every category, so a group's days without rows read "0 rows".
    frame = _DF.assign(team=pd.Categorical(_DF["team"]))
    soup = _soup(bf.lab.CalendarHeatmap(frame, date="when", group="team", on_click="rows"))
    b_days = soup.select('.bf-cal__calendar[data-group="b"] rect.bf-cal__day')
    assert [attr(r, "data-date") for r in b_days if "bf-cal__day--empty" not in attr(r, "class")] == ["2026-01-05"]
