"""Inputs in the browser (#259): bindings, CSS variables and watchers follow the fields."""
from __future__ import annotations

import json
import random
import typing as t
import warnings
from collections.abc import Iterator

import pytest
from playwright.sync_api import Page

import briefing as bf
from briefing._inputs_format import show
from tests.test_browser.conftest import Viewer


@pytest.fixture(autouse=True)
def _quiet() -> Iterator[None]:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", bf.ExperimentalWarning)
        yield


#: A script in an HTML block that writes every call it gets into the element before it.
_LOG = """<pre class="log"></pre><script>
(function () {
  var log = document.currentScript.previousElementSibling;
  briefing.inputs.watch(document.currentScript, function (values, changed) {
    log.textContent += JSON.stringify([changed, values]) + "\\n";
  });
})();
</script>"""


def _inputs() -> list[bf.Block]:
    return [
        bf.inputs.Bar(
            bf.inputs.Slider("price", 19, 99, value=49, format="${:,.0f}"),
            bf.inputs.Range("band", 0, 100, step=5, value=(35, 65), format="${:,.0f}"),
            bf.inputs.Number("seats", value=1200, min=0, max=5000, step=50, format="{:,.0f}"),
            bf.inputs.Text("scenario", value="Base case"),
            bf.inputs.Switch("annual"),
            bf.inputs.Choice("region", ["EMEA", "APAC"]),
        ),
    ]


_BINDINGS = ('<p class="said"><b data-bf-value="price"></b>|<b data-bf-value="band"></b>|'
             '<b data-bf-value="band" data-bf-part="min"></b>|<b data-bf-value="seats"></b>|'
             '<b data-bf-value="scenario"></b>|'
             '<b data-bf-value="annual" data-bf-on="yearly" data-bf-off="monthly"></b>|'
             '<b data-bf-value="region"></b></p>')


def _set(page: Page, name: str, value: object, which: int = 0) -> None:
    """Set a field as a reader does, and fire its input event."""
    page.locator(f'[data-bf-input="{name}"] input, [data-bf-input="{name}"] select').nth(which).evaluate(
        """(field, value) => {
            if (field.type === 'checkbox') field.checked = value; else field.value = value;
            field.dispatchEvent(new Event('input', {bubbles: true}));
        }""", value)


def _var(page: Page, name: str) -> str:
    return str(page.evaluate("n => getComputedStyle(document.documentElement).getPropertyValue(n).trim()", name))


def _log(page: Page) -> list[t.Any]:
    """The calls the _LOG script recorded: [changed, values] each."""
    return [json.loads(line) for line in page.locator(".log").inner_text().splitlines()]


def test_the_page_shows_the_defaults_and_follows_each_field(viewer: Viewer) -> None:
    page = viewer.open(bf.Briefing(*_inputs(), bf.HTML(_BINDINGS), bf.HTML(_LOG)))
    assert page.locator(".said").inner_text() == "$49|$35–$65|$35|1,200|Base case|monthly|EMEA"
    assert (_var(page, "--price"), _var(page, "--band-min"), _var(page, "--annual")) == ("49", "35", "0")
    _set(page, "price", 72)
    _set(page, "band", 80, which=0)  # past the other thumb: it stops there
    _set(page, "seats", "9000")  # above max: kept at 5000
    _set(page, "scenario", "Premium <b>push</b>")
    _set(page, "annual", True)
    _set(page, "region", "APAC")
    assert page.locator(".said").inner_text() == "$72|$65–$65|$65|5,000|Premium <b>push</b>|yearly|APAC"
    assert page.locator(".said b").count() == 7  # the typed markup stayed text
    assert (_var(page, "--price"), _var(page, "--band-min"), _var(page, "--band-max"), _var(page, "--seats"),
            _var(page, "--annual")) == ("72", "65", "65", "5000", "1")
    assert page.locator('[data-bf-input="band"] input').first.input_value() == "65"
    log = _log(page)
    assert [changed for changed, _ in log] == [None, "price", "band", "seats", "scenario", "annual", "region"]
    assert log[0][1] == {"price": 49, "band": [35, 65], "seats": 1200, "scenario": "Base case", "annual": False,
                         "region": "EMEA"}
    assert log[-1][1]["band"] == [65, 65]


def test_an_empty_number_is_null_and_unsets_its_variable(viewer: Viewer) -> None:
    page = viewer.open(bf.Briefing(*_inputs(), bf.HTML(_BINDINGS), bf.HTML(_LOG)))
    _set(page, "seats", "")
    assert _log(page)[-1][1]["seats"] is None
    assert _var(page, "--seats") == ""
    assert page.locator(".said b").nth(3).inner_text() == ""


def test_a_script_above_the_inputs_runs_when_the_report_starts(viewer: Viewer) -> None:
    early = """<p class="early"></p><script>
    (function () {
      var out = document.currentScript.previousElementSibling;
      out.dataset.formatted = briefing.inputs.format('{:.1%}', 0.25);  // there while the page loads
      briefing.inputs.watch(document.currentScript, function (v) { out.textContent = v.price * 2; });
    })();
    </script>"""
    page = viewer.open(bf.Briefing(bf.HTML(early), *_inputs()))
    assert page.locator(".early").inner_text() == "98"
    assert page.locator(".early").get_attribute("data-formatted") == "25.0%"
    _set(page, "price", 50)
    assert page.locator(".early").inner_text() == "100"


def test_unwatch_stops_the_calls_and_get_gives_the_values(viewer: Viewer) -> None:
    page = viewer.open(bf.Briefing(*_inputs()))
    calls = page.evaluate("""() => {
        var root = document.querySelector('[data-bf-input="price"]'), calls = [];
        var stop = briefing.inputs.watch(root, function (v, changed) { calls.push(changed); });
        var field = root.querySelector('input');
        field.value = 60; field.dispatchEvent(new Event('input', {bubbles: true}));
        stop();
        field.value = 61; field.dispatchEvent(new Event('input', {bubbles: true}));
        return [calls, briefing.inputs.get(root).price];
    }""")
    assert calls == [[None, "price"], 61]


def test_a_watcher_that_throws_doesnt_stop_the_others(viewer: Viewer) -> None:
    broken = "<script>briefing.inputs.watch(document.currentScript, function () { throw new Error('mine'); });</script>"
    page = viewer.open(bf.Briefing(*_inputs(), bf.HTML(broken), bf.HTML(_LOG)))
    _set(page, "price", 60)
    assert [changed for changed, _ in _log(page)] == [None, "price"]
    page.wait_for_timeout(50)
    assert viewer.errors and all("mine" in e for e in viewer.errors)
    viewer.errors.clear()  # thrown on purpose: reported, not fatal


def test_inputs_reach_every_page(viewer: Viewer) -> None:
    page = viewer.open(bf.Briefing(bf.Page(*_inputs(), title="Inputs"), bf.Page(bf.HTML(_BINDINGS), title="Result")))
    _set(page, "price", 80)
    assert page.locator(".said b").first.text_content() == "$80"


# ── formats: the browser shows what Python shows ──────────────────────────────

_SPECS = ["{}", "{:,}", "{:+}", "${:,.0f}", "{:.1f}", "{:.2f}", "{:+.1f} pt", "{:.1%}", "{:,.0%}", "{:f}", "{:.3f}",
          "{:,.2f} €"]


def _values() -> list[float]:
    rng = random.Random(259)
    halves = [n / 2 for n in range(-11, 12)] + [n / 8 for n in range(-20, 21)] + [0.125, 0.375, 2.675, 1.005, 0.015]
    edges = [0, -0.0, 1e15 - 1, 123456789.125, 1e-7, 1.5e-5, 0.1 + 0.2, 1e14 + 0.5, 99.995, 0.0005]
    spread = [rng.uniform(-1e6, 1e6) for _ in range(200)] + [rng.uniform(-1, 1) for _ in range(200)]
    spread += [round(rng.uniform(-1000, 1000), rng.randint(0, 4)) for _ in range(200)]
    return halves + edges + spread


def test_the_browser_formats_exactly_as_python(viewer: Viewer) -> None:
    page = viewer.open(bf.Briefing(*_inputs()))
    cases = [(spec, value) for spec in _SPECS for value in _values()]
    shown = page.evaluate("cases => cases.map(c => briefing.inputs.format(c[0], c[1]))", cases)
    wrong = [(spec, value, js, show(spec, value)) for (spec, value), js in zip(cases, shown, strict=True)
             if js != show(spec, value)]
    assert wrong == []


# ── decks and fragments ───────────────────────────────────────────────────────


def test_a_deck_shares_its_inputs_and_leaves_arrow_keys_to_the_slider(viewer: Viewer) -> None:
    deck = bf.deck.Deck(
        bf.deck.Slide(bf.inputs.Slider("price", 19, 99, value=49, format="${:,.0f}"), title="Set"),
        bf.deck.Slide(bf.HTML('<p class="said"><b data-bf-value="price"></b></p>'), title="See"),
    )
    page = viewer.open(bf.deck.to_html(deck))
    page.locator('[data-bf-input="price"] input').focus()
    page.keyboard.press("ArrowRight")
    assert page.locator(".bf-slide--current").get_attribute("data-bf-slide") == "1"  # still the first slide
    assert page.locator('[data-bf-input="price"] output').inner_text() == "$50"
    assert page.locator(".said").text_content() == "$50"


def test_two_fragments_on_one_page_keep_their_own_values(viewer: Viewer) -> None:
    def fragment(embed_id: str) -> str:
        return bf.stringify(bf.Briefing(*_inputs(), bf.HTML(_BINDINGS)), full_html=False, embed_id=embed_id,
                            include_assets=False)

    assets = bf.embed_assets(bf.Briefing(*_inputs(), bf.HTML(_BINDINGS)))
    body = fragment("one") + fragment("two")
    page = viewer.open(f"<!DOCTYPE html><html><head>{assets}</head><body>{body}</body></html>")
    page.locator('#one [data-bf-input="price"] input').evaluate(
        "f => { f.value = 90; f.dispatchEvent(new Event('input', {bubbles: true})); }")
    assert page.locator("#one .said b").first.inner_text() == "$90"
    assert page.locator("#two .said b").first.inner_text() == "$49"
    assert page.evaluate("getComputedStyle(document.getElementById('one')).getPropertyValue('--price').trim()") == "90"
    assert page.evaluate("getComputedStyle(document.getElementById('two')).getPropertyValue('--price').trim()") == "49"


def test_a_switch_in_a_bar_shares_a_row_when_there_is_room(viewer: Viewer) -> None:
    bar = bf.inputs.Bar(bf.inputs.Slider("price", 19, 99), bf.inputs.Switch("annual", label="Annual billing"))
    page = viewer.open(bf.Briefing(bar))
    slider, switch = (page.locator(f'[data-bf-input="{name}"]').bounding_box() for name in ("price", "annual"))
    assert slider is not None and switch is not None
    assert switch["x"] > slider["x"] + slider["width"]  # beside the slider, not on a row of its own
    assert switch["width"] < 300
