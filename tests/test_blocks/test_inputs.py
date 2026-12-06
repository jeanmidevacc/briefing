"""The inputs' constructors (#259): defaults, and refusals that say what to pass instead."""
from __future__ import annotations

import warnings
from collections.abc import Iterator

import pytest

import briefing as bf
from briefing import BriefingError, _experimental


@pytest.fixture(autouse=True)
def _quiet() -> Iterator[None]:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", bf.ExperimentalWarning)
        yield


# ── every input ───────────────────────────────────────────────────────────────


def test_inputs_warn_once_that_they_are_experimental(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_experimental, "_warned", set())
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        bf.inputs.Slider("a", 0, 1)
        bf.inputs.Number("b")
        bf.inputs.Bar(bf.inputs.Switch("c"))
    found = [w for w in caught if issubclass(w.category, bf.ExperimentalWarning)]
    assert len(found) == 1
    assert "bf.inputs is experimental" in str(found[0].message)
    assert found[0].filename == __file__  # it points at the caller


@pytest.mark.parametrize("name", [None, 5])
def test_a_name_is_required(name: object) -> None:
    with pytest.raises(BriefingError, match="name is required"):
        bf.inputs.Switch(name)  # type: ignore[arg-type]


def test_names_follow_the_block_rule() -> None:
    with pytest.raises(BriefingError, match="Invalid block name"):
        bf.inputs.Switch("2fast")


def test_names_starting_with_bf_are_briefings_own() -> None:
    with pytest.raises(BriefingError, match="'bf-'"):
        bf.inputs.Switch("bf-accent")


def test_the_label_defaults_to_the_name() -> None:
    assert bf.inputs.Switch("annual").shown_label == "annual"
    assert bf.inputs.Switch("annual", label="Annual billing").shown_label == "Annual billing"


# ── Slider ────────────────────────────────────────────────────────────────────


def test_a_slider_starts_at_min() -> None:
    slider = bf.inputs.Slider("price", 19, 99)
    assert (slider.min, slider.max, slider.step, slider.value, slider.format) == (19, 99, 1, 19, None)


def test_a_slider_takes_float_steps() -> None:
    slider = bf.inputs.Slider("growth", 0, 0.1, step=0.005, value=0.03, format="{:.1%}")
    assert slider.value == 0.03


@pytest.mark.parametrize(("kwargs", "message"), [
    ({"min": 5, "max": 5}, "min must be below max"),
    ({"min": 0, "max": 1, "step": 0}, "step must be above 0"),
    ({"min": 0, "max": 10, "value": 11}, "outside min=0 and max=10"),
    ({"min": 0, "max": 10, "step": 2, "value": 3}, "isn't min plus a whole number of steps"),
    ({"min": "0", "max": 1}, "min must be a number"),
    ({"min": 0, "max": float("inf")}, "max must be a finite number"),
    ({"min": 0, "max": 1, "format": "{:d}"}, "format must be"),
])
def test_a_slider_refuses(kwargs: dict[str, object], message: str) -> None:
    with pytest.raises(BriefingError, match=message):
        bf.inputs.Slider("x", **kwargs)  # type: ignore[arg-type]


# ── Range ─────────────────────────────────────────────────────────────────────


def test_a_range_spans_everything_by_default() -> None:
    assert bf.inputs.Range("band", 0, 100).value == (0, 100)
    assert bf.inputs.Range("band", 0, 100, value=[35, 65]).value == (35, 65)  # type: ignore[arg-type]


@pytest.mark.parametrize(("value", "message"), [
    ((65, 35), "low end 65 is above its high end 35"),
    ((0, 101), "high end 101 is outside"),
    ((0.5, 10), "isn't min plus a whole number of steps"),
    ((1, 2, 3), "two numbers"),
    ("0-1", "two numbers"),
])
def test_a_range_refuses(value: object, message: str) -> None:
    with pytest.raises(BriefingError, match=message):
        bf.inputs.Range("band", 0, 100, value=value)  # type: ignore[arg-type]


# ── Number ────────────────────────────────────────────────────────────────────


def test_a_number_starts_at_zero_with_no_bounds() -> None:
    number = bf.inputs.Number("seats")
    assert (number.value, number.min, number.max, number.step) == (0, None, None, None)


@pytest.mark.parametrize(("kwargs", "message"), [
    ({"value": 5, "min": 10}, "outside min=10"),
    ({"value": 5, "max": 1}, "outside min=None and max=1"),
    ({"min": 3, "max": 3}, "min must be below max"),
    ({"step": -1}, "step must be above 0"),
    ({"value": True}, "value must be a number"),
])
def test_a_number_refuses(kwargs: dict[str, object], message: str) -> None:
    with pytest.raises(BriefingError, match=message):
        bf.inputs.Number("seats", **kwargs)  # type: ignore[arg-type]


# ── Text, Switch, Choice ──────────────────────────────────────────────────────


def test_a_text_starts_empty() -> None:
    text = bf.inputs.Text("scenario")
    assert (text.value, text.placeholder) == ("", None)


def test_a_text_refuses_what_isnt_text() -> None:
    with pytest.raises(BriefingError, match="Text: value"):
        bf.inputs.Text("scenario", value=5)  # type: ignore[arg-type]
    with pytest.raises(BriefingError, match="Text: placeholder"):
        bf.inputs.Text("scenario", placeholder=5)  # type: ignore[arg-type]


def test_a_switch_takes_true_or_false() -> None:
    assert bf.inputs.Switch("annual").value is False
    with pytest.raises(BriefingError, match="True or False"):
        bf.inputs.Switch("annual", value=1)  # type: ignore[arg-type]


def test_a_choice_starts_on_its_first_option() -> None:
    assert bf.inputs.Choice("region", ("EMEA", "APAC")).value == "EMEA"
    assert bf.inputs.Choice("region", ["EMEA", "APAC"], value="APAC").options == ["EMEA", "APAC"]


@pytest.mark.parametrize(("kwargs", "message"), [
    ({"options": []}, "at least one"),
    ({"options": "EMEA"}, "a list of texts"),
    ({"options": ["EMEA", 2]}, "each option is a text"),
    ({"options": ["EMEA", "EMEA"]}, "'EMEA' appears more than once"),
    ({"options": ["EMEA"], "value": "APAC"}, "isn't one of the options: 'EMEA'"),
])
def test_a_choice_refuses(kwargs: dict[str, object], message: str) -> None:
    with pytest.raises(BriefingError, match=message):
        bf.inputs.Choice("region", **kwargs)  # type: ignore[arg-type]


# ── Bar ───────────────────────────────────────────────────────────────────────


def test_a_bar_holds_inputs() -> None:
    bar = bf.inputs.Bar(bf.inputs.Switch("a"), blocks=None, sticky=True)
    assert bar.sticky and len(bar) == 1


def test_a_bar_refuses_other_blocks() -> None:
    with pytest.raises(BriefingError, match="a bar holds inputs .* not a Text. Put other blocks in a bf.Group"):
        bf.inputs.Bar(bf.inputs.Switch("a"), "## Not an input")


def test_a_bar_takes_sticky_as_true_or_false() -> None:
    with pytest.raises(BriefingError, match="sticky is True or False"):
        bf.inputs.Bar(bf.inputs.Switch("a"), sticky="yes")  # type: ignore[arg-type]
