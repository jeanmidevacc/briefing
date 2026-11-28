"""lab.Threshold as a reader uses it (#240): the slider, the best-F1 button, and a cell selecting its rows."""
from __future__ import annotations

import pandas as pd
from playwright.sync_api import Locator, Page, expect

import briefing as bf
from tests.test_browser.conftest import Viewer

_PREDICTIONS = bf.datasets.load("evals").predictions
_MATCHED_JS = ("d => { let n = 0; for (let i = 0; i < d.briefingDive.total; i++) n += d.briefingDive.matched(i); "
               "return n; }")


def _block(page: Page) -> Locator:
    return page.locator(".bf-threshold")


def _shown(page: Page) -> list[str]:
    """The matrix's counts and rates, then the metrics, as the page shows them."""
    counts = _block(page).locator(".bf-thr__count").all_inner_texts()
    rates = _block(page).locator(".bf-thr__rate").all_inner_texts()
    metrics = _block(page).locator(".bf-thr__metrics dd").all_inner_texts()
    return counts + rates + metrics


def _expected(i: int) -> list[str]:
    return bf.lab.Threshold(_PREDICTIONS).metrics.at[i].texts()


def _count(i: int, predicted: bool, actual: bool) -> int:
    yes = _PREDICTIONS["score"] >= i / 100
    return int(((yes == predicted) & (_PREDICTIONS["label"] == actual)).sum())


def test_the_arrow_keys_move_the_threshold_and_every_panel(viewer: Viewer) -> None:
    page = viewer.open(bf.Briefing(bf.lab.Threshold(_PREDICTIONS)))
    slider = _block(page).locator(".bf-thr__slider")
    expect(slider).to_be_enabled()
    assert _shown(page) == _expected(50)
    slider.focus()
    for _ in range(20):
        page.keyboard.press("ArrowLeft")
    expect(_block(page).locator(".bf-thr__value")).to_have_text("0.30")
    assert _shown(page) == _expected(30)
    assert _block(page).locator(".bf-thr__count").first.inner_text() == f"{_count(30, True, True):,}"
    expect(slider).to_have_attribute("aria-valuetext", "0.30")
    line = _block(page).locator(".bf-thr__line")
    expect(line).to_have_attribute("x1", f"{30 + 0.3 * 164:.2f}")


def test_the_mouse_moves_the_threshold(viewer: Viewer) -> None:
    page = viewer.open(bf.Briefing(bf.lab.Threshold(_PREDICTIONS)))
    slider = _block(page).locator(".bf-thr__slider")
    box = slider.bounding_box()
    assert box is not None
    page.mouse.click(box["x"] + box["width"] * 0.9, box["y"] + box["height"] / 2)
    index = int(slider.input_value())
    assert index > 80
    assert _shown(page) == _expected(index)


def test_the_best_f1_button_jumps_there(viewer: Viewer) -> None:
    block = bf.lab.Threshold(_PREDICTIONS)
    page = viewer.open(bf.Briefing(block))
    _block(page).get_by_role("button", name=f"Best F1 at {block.metrics.best / 100:.2f}").click()
    expect(_block(page).locator(".bf-thr__value")).to_have_text(f"{block.metrics.best / 100:.2f}")
    assert _shown(page) == _expected(block.metrics.best)


def test_the_points_hide_where_a_metric_is_undefined(viewer: Viewer) -> None:
    page = viewer.open(bf.Briefing(bf.lab.Threshold(_PREDICTIONS)))
    _block(page).evaluate("b => b.briefingThreshold.show(100)")  # nothing scores 1: no precision
    expect(_block(page).locator(".bf-thr__pr .bf-thr__point")).to_be_hidden()
    expect(_block(page).locator(".bf-thr__roc .bf-thr__point")).to_be_visible()


def test_a_cell_selects_its_rows_and_follows_the_slider(viewer: Viewer) -> None:
    page = viewer.open(bf.Briefing(
        bf.lab.Threshold(_PREDICTIONS, selects=["rows", "dive"]),
        bf.DataTable(_PREDICTIONS, name="rows"),
        bf.lab.DataDive(_PREDICTIONS, x="score", name="dive"),
    ))
    count = page.locator(".bf-dt__count")
    for cell, predicted, actual in (("tp", True, True), ("fn", False, True), ("fp", True, False),
                                    ("tn", False, False)):
        _block(page).locator(f'[data-cell="{cell}"]').click()
        expected = _count(50, predicted, actual)
        expect(count).to_have_text(f"{expected} rows")
        assert page.locator(".bf-datadive").evaluate(_MATCHED_JS) == expected
    expect(page.locator(".bf-sel__chip")).to_have_text("score < 0.50, actually no · from threshold×")
    _block(page).evaluate("b => b.briefingThreshold.show(20)")
    expect(count).to_have_text(f"{_count(20, False, False)} rows")
    expect(page.locator(".bf-sel__chip")).to_have_text("score < 0.20, actually no · from threshold×")
    page.keyboard.press("Escape")
    expect(count).to_have_text(f"{len(_PREDICTIONS)} rows")


def test_numeric_labels_select_the_same_rows(viewer: Viewer) -> None:
    frame = _PREDICTIONS.assign(label=_PREDICTIONS["label"].astype(int))
    page = viewer.open(bf.Briefing(bf.lab.Threshold(frame, selects="rows"), bf.DataTable(frame, name="rows")))
    page.locator('[data-cell="fn"]').click()
    expect(page.locator(".bf-dt__count")).to_have_text(f"{_count(50, False, True)} rows")


def test_a_cell_works_by_keyboard(viewer: Viewer) -> None:
    frame = pd.DataFrame({"score": [0.1, 0.4, 0.35, 0.8], "label": [False, False, True, True]})
    page = viewer.open(bf.Briefing(bf.lab.Threshold(frame, selects="rows"), bf.DataTable(frame, name="rows")))
    page.locator('[data-cell="tn"]').focus()
    page.keyboard.press("Enter")
    expect(page.locator(".bf-dt__count")).to_have_text("2 rows")
    expect(page.locator('[data-cell="tn"]')).to_have_attribute("aria-pressed", "true")
