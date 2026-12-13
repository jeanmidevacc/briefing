"""Numbers are right-aligned (#310): a column of numbers, by dtype before any format, in a
``Table``, from a ``Styler``, in a ``DataTable`` and in an email."""
from __future__ import annotations

import typing as t

import pandas as pd
import pytest

import briefing as bf
from tests.html_helpers import classes, parse


def _frame() -> pd.DataFrame:
    """A text, an int, a float and a percentage column; and a boolean one, which isn't a number."""
    return pd.DataFrame({"Region": ["North", "South"], "Units": [12, 7], "Revenue": [1520.5, None],
                         "Share": [0.61, 0.39], "Active": [True, False]})


_NUMERIC = ["Units", "Revenue", "Share"]


def _aligned(html: str, cls: str) -> tuple[list[str], list[list[str]]]:
    """The headers marked *cls*, and the body cells marked so, row by row (by the column's header)."""
    table = parse(html).select_one("table")
    assert table is not None
    first = table.select_one("thead tr")  # the column names; a second row holds the index's name
    assert first is not None
    headers = [th.get_text(strip=True) for th in first.find_all("th")]
    marked = [th.get_text(strip=True) for th in first.find_all("th") if cls in classes(th)]
    rows = []
    for tr in table.select("tbody tr"):
        cells = tr.find_all("td")
        names = headers[len(headers) - len(cells):]
        rows.append([name for name, td in zip(names, cells, strict=True) if cls in classes(td)])
    return marked, rows


def test_a_table_right_aligns_its_numeric_columns() -> None:
    marked, rows = _aligned(bf.stringify(bf.Briefing(bf.Table(_frame()))), "bf-table__num")
    assert marked == _NUMERIC
    assert rows == [_NUMERIC, _NUMERIC]  # a missing value too


def test_a_column_formatted_before_the_table_still_counts_as_numbers() -> None:
    """The issue's case: a text, an int, a float and a percentage column, the last two as text."""
    frame = pd.DataFrame({"Product": ["Lamp", "Desk"], "Units": [62, 26], "Revenue": ["$4,716", "$3,665"],
                          "Share": ["25%", "–"], "Change": ["+0.8 pt", "-1.2 pt"], "Latency": ["512 ms", None]})
    marked, rows = _aligned(bf.stringify(bf.Briefing(bf.Table(frame))), "bf-table__num")
    expected = ["Units", "Revenue", "Share", "Change", "Latency"]
    assert marked == expected and rows == [expected, expected]


@pytest.mark.parametrize("values", [["12", "new"], ["Q4", "Q3"], ["+1.2 to +3.4", "+0.1 to +2"], ["", "–"]])
def test_text_that_is_not_all_numbers_stays_left(values: list[str]) -> None:
    from briefing.renderers.table import numeric_columns

    assert numeric_columns(pd.DataFrame({"a": values})) == set()


def test_with_an_index_the_columns_still_line_up() -> None:
    frame = _frame().set_index("Region")
    marked, rows = _aligned(bf.stringify(bf.Briefing(bf.Table(frame))), "bf-table__num")
    assert marked == _NUMERIC and rows == [_NUMERIC, _NUMERIC]


def test_a_styler_right_aligns_by_its_frames_dtypes_and_keeps_its_own_rules() -> None:
    styler = _frame().style.format({"Share": "{:.1%}", "Revenue": "${:,.0f}"}).set_properties(
        subset=["Units"], **{"text-align": "left"})
    html = bf.stringify(bf.Briefing(bf.Table(styler)))
    marked, rows = _aligned(html, "bf-table__num")
    assert marked == _NUMERIC and rows == [_NUMERIC, _NUMERIC]
    # The Styler's own rule is scoped to the cell's id, so it wins over the class.
    css = " ".join(style.get_text() for style in parse(html).find_all("style"))
    assert "text-align: left" in css


def test_a_datatable_right_aligns_its_numeric_columns_and_index() -> None:
    frame = _frame().set_index("Units")
    html = bf.stringify(bf.Briefing(bf.DataTable(frame)))
    marked, rows = _aligned(html, "bf-dt__num")
    assert marked == ["Units", "Revenue", "Share"]
    assert rows == [["Units", "Revenue", "Share"]] * 2


def test_a_big_datatable_names_its_numeric_columns_for_the_rows_it_unpacks() -> None:
    from briefing.renderers.table import _columns, _payload

    frame = pd.DataFrame({"name": [f"n{i}" for i in range(1500)], "value": range(1500)})
    block = bf.DataTable(frame)
    assert _payload(len(frame), _columns(block, show_index=False))["num"] == [1]


def test_an_email_right_aligns_numbers() -> None:
    body, _ = bf.email.to_html(bf.email.Digest(bf.Table(_frame())))
    table = parse(body).select("table")[-1]
    styles = [t.cast(str, cell["style"]) for cell in table.select("tr")[1].find_all("td")]
    assert ["text-align: right" in style for style in styles] == [False, True, True, True, False]


@pytest.mark.parametrize("frame", [pd.DataFrame({"a": ["x"]}), pd.DataFrame()])
def test_a_table_without_numbers_is_left_as_pandas_writes_it(frame: pd.DataFrame) -> None:
    from briefing.renderers.table import _align_plain

    html = frame.to_html(border=0, index=False)
    assert _align_plain(html, frame, index=False) == html
