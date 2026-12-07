"""The formats an input's value shows in (#259): what Python writes, which inputs.js repeats.

``tests/test_browser/test_inputs.py`` checks that the browser gives the same text.
"""
from __future__ import annotations

import pytest

from briefing import BriefingError
from briefing._inputs_format import check_format, check_number, show


@pytest.mark.parametrize(("fmt", "value", "expected"), [
    (None, 5, "5"),
    ("{}", 5.0, "5"),  # the browser holds 5.0 as 5
    ("{}", 0.1 + 0.2, "0.30000000000000004"),
    ("{}", 1e16, "1e+16"),
    ("{}", 1.5e-05, "1.5e-05"),
    ("{}", -0.0, "0"),
    ("{:,}", 1234567, "1,234,567"),
    ("{:,}", 1234.5, "1,234.5"),
    ("${:,.0f}", 1234.5, "$1,234"),  # a half rounds to even, as Python rounds
    ("${:,.0f}", 1235.5, "$1,236"),
    ("{:.2f}", 2.675, "2.67"),  # 2.675 is a hair below a half as a float
    ("{:.1f}", -0.04, "-0.0"),
    ("{:+.1f} pt", 0.25, "+0.2 pt"),
    ("{:+.1f} pt", -3, "-3.0 pt"),
    ("{:.1%}", 0.25, "25.0%"),
    ("{:,.0%}", 12.5, "1,250%"),
    ("{:f}", 1.5, "1.500000"),
    ("Scenario: {}", "Base case", "Scenario: Base case"),  # text keeps only the words around it
])
def test_show(fmt: str | None, value: float | str, expected: str) -> None:
    assert show(fmt, value) == expected


def test_no_value_shows_nothing() -> None:
    assert show("${:,.0f}", None) == ""


@pytest.mark.parametrize("fmt", ["{}", "${:,.0f}", "{:.1%}", "{:+.1f} pt", "{:,}", "{:+}", "{:.20f}", "€ {:,.2f} net"])
def test_formats_the_browser_repeats_are_accepted(fmt: str) -> None:
    assert check_format(fmt, "Slider") == fmt


@pytest.mark.parametrize("fmt", [
    "{:.2}",  # significant digits
    "{:d}", "{:e}", "{:>8}", "{0}", "{x}", "{} and {}", "{{}}", "no braces", "{:.21f}", 5,
])
def test_other_formats_are_refused_with_what_to_pass(fmt: object) -> None:
    with pytest.raises(BriefingError, match=r"Slider: format"):
        check_format(fmt, "Slider")


def test_none_means_no_format() -> None:
    assert check_format(None, "Slider") is None


@pytest.mark.parametrize("value", [True, "5", float("nan"), float("inf"), 1e15, -1e15, None])
def test_numbers_must_be_finite_and_not_too_big(value: object) -> None:
    with pytest.raises(BriefingError, match="Slider: min"):
        check_number(value, "Slider: min")


def test_whole_numbers_come_back_as_integers() -> None:
    assert check_number(5.0, "x") == 5 and isinstance(check_number(5.0, "x"), int)
    assert check_number(0.5, "x") == 0.5
