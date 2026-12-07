"""The inputs' HTML, the bindings Python fills, and where inputs.js goes (#259)."""
from __future__ import annotations

import warnings
from collections.abc import Iterator

import pytest

import briefing as bf
from briefing import BriefingError
from briefing.renderers.inputs import INPUTS_CSS, INPUTS_JS
from tests.html_helpers import attr, classes, find_one, parse


@pytest.fixture(autouse=True)
def _quiet() -> Iterator[None]:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", bf.ExperimentalWarning)
        yield


def _html(*blocks: bf.Block, **kwargs: object) -> str:
    return bf.stringify(bf.Briefing(*blocks, **kwargs))  # type: ignore[arg-type]


def _price() -> bf.inputs.Slider:
    return bf.inputs.Slider("price", 19, 99, value=49, format="${:,.0f}", label="Price per seat")


# ── the fields ────────────────────────────────────────────────────────────────


def test_a_slider_is_a_labelled_range_field_showing_its_value() -> None:
    soup = parse(_html(_price()))
    box = find_one(soup, "[data-bf-input=price]")
    assert attr(box, "data-bf-kind") == "slider" and attr(box, "data-bf-format") == "${:,.0f}"
    field = find_one(box, "input")
    assert (attr(field, "type"), attr(field, "min"), attr(field, "max"), attr(field, "step"), attr(field, "value")) == (
        "range", "19", "99", "1", "49")
    assert attr(find_one(box, "label"), "for") == attr(field, "id")
    assert find_one(box, "label").get_text() == "Price per seat"
    assert find_one(box, "output").get_text() == "$49"


def test_a_range_is_two_labelled_sliders_and_shows_both_ends() -> None:
    soup = parse(_html(bf.inputs.Range("band", 0, 100, step=5, value=(35, 65), format="${:,.0f}")))
    box = find_one(soup, "[data-bf-input=band]")
    low, high = box.select("input")
    assert (attr(low, "aria-label"), attr(low, "value")) == ("band, from", "35")
    assert (attr(high, "aria-label"), attr(high, "value")) == ("band, to", "65")
    assert [o.get_text() for o in box.select("output")] == ["$35", "$65"]
    track = find_one(box, ".bf-input__range")
    assert attr(track, "aria-labelledby") == attr(find_one(box, ".bf-input__label"), "id")
    assert "--bf-low: 35.0000%" in attr(track, "style")


def test_a_number_takes_any_number_without_a_step() -> None:
    field = find_one(parse(_html(bf.inputs.Number("seats", value=0.5))), "[data-bf-input=seats] input")
    assert (attr(field, "type"), attr(field, "step"), attr(field, "value")) == ("number", "any", "0.5")
    assert field.get("min") is None and field.get("max") is None


def test_a_text_switch_and_choice_are_native_fields() -> None:
    soup = parse(_html(bf.inputs.Text("who", value="Ana", placeholder="A name"), bf.inputs.Switch("on", value=True),
                       bf.inputs.Choice("region", ["EMEA", "APAC"], value="APAC")))
    text = find_one(soup, "[data-bf-input=who] input")
    assert (attr(text, "type"), attr(text, "value"), attr(text, "placeholder")) == ("text", "Ana", "A name")
    switch = find_one(soup, "[data-bf-input=on] input")
    assert (attr(switch, "type"), attr(switch, "role")) == ("checkbox", "switch") and switch.has_attr("checked")
    selected = find_one(soup, "[data-bf-input=region] option[selected]")
    assert selected.get_text() == "APAC"


def test_a_bar_is_a_row_that_can_stick() -> None:
    soup = parse(_html(bf.inputs.Bar(_price(), sticky=True)))
    assert classes(find_one(soup, ".bf-inputs-bar")) == ["bf-block", "bf-inputs-bar", "bf-inputs-bar--sticky"]
    assert find_one(soup, ".bf-inputs-bar > [data-bf-input=price]")


def test_a_named_input_links_as_a_block() -> None:
    soup = parse(_html(bf.Page(_price(), title="Inputs", name="inputs"), bf.Page("x", title="B")))
    assert attr(find_one(soup, "[data-bf-input=price]"), "id") == "inputs/price"


# ── bindings in HTML blocks ───────────────────────────────────────────────────


def _bound(markup: str, *inputs: bf.Block) -> str:
    return find_one(parse(_html(*inputs, bf.HTML(markup))), ".bf-html").decode_contents()


def test_python_writes_the_default_value_into_each_empty_binding() -> None:
    inputs = (_price(), bf.inputs.Range("band", 0, 100, value=(35, 65), format="${:,.0f}"),
              bf.inputs.Switch("annual"), bf.inputs.Choice("region", ["EMEA", "APAC"]),
              bf.inputs.Text("who", value="Ana"))
    html = _bound('<b data-bf-value="price"></b>|<b data-bf-value="band"></b>|<b data-bf-value="band" '
                  'data-bf-part="max"> </b>|<b data-bf-value="annual"></b>|'
                  '<b data-bf-value="annual" data-bf-on="yearly" '
                  "data-bf-off='monthly'></b>|<b data-bf-value=region></b>|<b data-bf-value=\"who\"></b>", *inputs)
    texts = [part[part.index(">") + 1:part.rindex("<")].strip() for part in html.split("|")]
    assert texts == ["$49", "$35–$65", "$65", "off", "monthly", "EMEA", "Ana"]


def test_a_binding_can_take_its_own_format() -> None:
    assert _bound('<i data-bf-value="price" data-bf-format="{:.1f} USD"></i>', _price()) == (
        '<i data-bf-format="{:.1f} USD" data-bf-value="price">49.0 USD</i>')


def test_text_from_an_input_is_escaped_in_a_binding() -> None:
    html = _bound('<p data-bf-value="who"></p>', bf.inputs.Text("who", value="<img src=x onerror=alert(1)>"))
    assert "<img" not in html and "&lt;img" in html


def test_a_binding_with_content_is_left_as_written() -> None:
    assert ">fallback<" in _bound('<b data-bf-value="price">fallback</b>', _price())


def test_bindings_in_scripts_and_comments_are_neither_filled_nor_checked() -> None:
    markup = ('<script>var t = \'<b data-bf-value="nope"></b>\';</script><!-- <b data-bf-value="nope"></b> -->'
              '<style>/* data-bf-value="nope" */</style>')
    assert _bound(markup, _price()).count('data-bf-value="nope"></b>') == 2


def test_a_binding_that_names_no_input_is_an_error_with_a_suggestion() -> None:
    with pytest.raises(BriefingError, match=r"data-bf-value='prices'.* Did you mean 'price'\?"):
        _html(_price(), bf.HTML('<b data-bf-value="prices"></b>'))
    with pytest.raises(BriefingError, match=r"Add one: bf.inputs.Slider"):
        _html(bf.HTML('<b data-bf-value="price"></b>'))


def test_a_bad_binding_format_is_an_error() -> None:
    with pytest.raises(BriefingError, match=r"data-bf-format of the binding of 'price'"):
        _html(_price(), bf.HTML('<b data-bf-value="price" data-bf-format="{:d}"></b>'))


def test_bindings_reach_across_pages() -> None:
    html = _html(bf.Page(_price(), title="A"), bf.Page(bf.HTML('<b data-bf-value="price"></b>'), title="B"))
    assert ">$49</b>" in html


def test_two_inputs_with_one_name_are_an_error_even_in_two_pages() -> None:
    with pytest.raises(BriefingError, match="Two inputs are named 'price'"):
        _html(bf.Page(_price(), title="A", name="a"), bf.Page(_price(), title="B", name="b"))


# ── where the script goes ─────────────────────────────────────────────────────


def _head_and_body(html: str) -> tuple[str, str]:
    return html[:html.index("</head>")], html[html.index("</head>"):]


def test_inputs_js_sits_in_the_head_once() -> None:
    head, body = _head_and_body(_html(_price(), bf.HTML('<b data-bf-value="price"></b>')))
    assert INPUTS_JS in head and INPUTS_JS not in body
    assert head.count(INPUTS_JS) == 1


def test_with_copy_embed_it_also_stays_among_the_body_scripts() -> None:
    head, body = _head_and_body(_html(_price(), bf.Text("x"), export="embed"))
    assert INPUTS_JS in head and INPUTS_JS in body


def test_html_that_calls_briefing_inputs_brings_the_script_without_inputs() -> None:
    head, _ = _head_and_body(_html(bf.HTML("<script>briefing.inputs.watch(null, function () {});</script>")))
    assert INPUTS_JS in head


def test_a_report_without_inputs_carries_neither_script_nor_styles() -> None:
    html = _html(bf.Text("x"), bf.HTML("<b>no inputs</b>"))
    assert INPUTS_JS not in html and INPUTS_CSS not in html


def test_a_deck_carries_it_in_its_head() -> None:
    deck = bf.deck.Deck(bf.deck.Slide(_price()), bf.deck.Slide(bf.HTML('<b data-bf-value="price"></b>')))
    html = bf.deck.to_html(deck)
    head, body = _head_and_body(html)
    assert INPUTS_JS in head and INPUTS_JS not in body and ">$49</b>" in body


def test_a_fragment_carries_it_before_its_blocks() -> None:
    html = bf.stringify(bf.Briefing(_price(), bf.HTML('<b data-bf-value="price"></b>')), full_html=False)
    assert html.index(INPUTS_JS) < html.index('data-bf-input="price"')


# ── validate ──────────────────────────────────────────────────────────────────


def test_validate_reports_a_binding_that_names_no_input() -> None:
    spec = {"briefing": 1, "blocks": [
        {"type": "inputs.Slider", "name": "price", "min": 0, "max": 10},
        {"type": "HTML", "html": '<b data-bf-value="cost"></b>'},
    ]}
    errors = [d for d in bf.validate(spec) if d.severity == "error"]
    assert [(d.code, d.path) for d in errors] == [("unknown-input", "/blocks/1")]


def test_validate_reports_two_inputs_with_one_name_in_two_pages() -> None:
    page = {"type": "Page", "blocks": [{"type": "inputs.Switch", "name": "on"}]}
    spec = {"briefing": 1, "blocks": [{**page, "title": "A", "name": "a"}, {**page, "title": "B", "name": "b"}]}
    errors = [d for d in bf.validate(spec) if d.severity == "error"]
    assert [(d.code, d.path) for d in errors] == [("duplicate-name", "/blocks/1/blocks/0")]


def test_validate_reports_a_value_an_input_refuses() -> None:
    spec = {"briefing": 1, "blocks": [{"type": "inputs.Slider", "name": "price", "min": 0, "max": 10, "value": 11}]}
    errors = [d for d in bf.validate(spec) if d.severity == "error"]
    assert [d.code for d in errors] == ["invalid-value"] and "outside min=0 and max=10" in errors[0].message


def test_an_input_needs_its_name_in_json() -> None:
    spec = {"briefing": 1, "blocks": [{"type": "inputs.Switch"}]}
    assert [d.code for d in bf.validate(spec) if d.severity == "error"] == ["missing-option"]


def test_validate_leaves_out_the_experimental_warning(monkeypatch: pytest.MonkeyPatch) -> None:
    # Given once per session, it would make validate's answer depend on what ran before.
    monkeypatch.setattr("briefing._experimental._warned", set())
    spec = {"briefing": 1, "blocks": [{"type": "inputs.Switch", "name": "on"}]}
    assert bf.validate(spec) == [] and bf.validate(spec) == []
