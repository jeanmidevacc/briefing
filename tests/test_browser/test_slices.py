"""lab.SliceCompare as a reader uses it (#241): sorting, search, minimum size, metric and model switches,
and a slice selecting its cases."""
from __future__ import annotations

import pandas as pd
import pytest
from playwright.sync_api import Locator, Page, expect

import briefing as bf
from briefing.lab._render_slices import order
from tests.test_browser.conftest import Viewer

_EVALS = bf.datasets.load("evals")


def _block(page: Page) -> Locator:
    return page.locator(".bf-slicecmp")


def _names(page: Page, metric: int = 0) -> list[str]:
    rows = _block(page).locator(f'.bf-slc__table[data-metric="{metric}"] .bf-slc__rows > .bf-slc__row:not([hidden])')
    return [rows.nth(i).get_attribute("data-name") or "" for i in range(rows.count())]


def _expected(block: bf.lab.SliceCompare, sort: str, focus: int, metric: int = 0) -> list[str]:
    result = block.result
    return [f"{result.slices[i].column} = {result.slices[i].value}"
            for i in order(result, result.metrics[metric], sort, focus)]


@pytest.mark.parametrize("sort", ["drop", "lowest", "far", "size"])
@pytest.mark.parametrize("focus", [0, 1])
def test_every_sort_orders_rows_as_python_does(viewer: Viewer, sort: str, focus: int) -> None:
    block = bf.lab.SliceCompare(_EVALS.cases, _EVALS.scores)
    page = viewer.open(bf.Briefing(block))
    _block(page).locator(".bf-slc__focus").select_option(str(focus))
    _block(page).locator(".bf-slc__sort").select_option(sort)
    assert _names(page) == _expected(block, sort, focus)
    assert _names(page, 1) == _expected(block, sort, focus, 1)  # the hidden metric is sorted too


def test_coming_back_to_the_default_sort_restores_the_page(viewer: Viewer) -> None:
    block = bf.lab.SliceCompare(_EVALS.cases, _EVALS.scores)
    page = viewer.open(bf.Briefing(block))
    first = _names(page)
    assert first[0] == "category = children's books"
    _block(page).locator(".bf-slc__sort").select_option("size")
    _block(page).locator(".bf-slc__sort").select_option("drop")
    assert _names(page) == first


def test_the_focus_model_changes_the_gaps(viewer: Viewer) -> None:
    page = viewer.open(bf.Briefing(bf.lab.SliceCompare(_EVALS.cases, _EVALS.scores)))
    gap = _block(page).locator(".bf-slc__row--all .bf-slc__gap").first
    expect(gap).to_have_text("+0.074")
    _block(page).locator(".bf-slc__focus").select_option("0")
    expect(gap).to_have_text("—")


def test_search_and_minimum_size_filter_the_rows(viewer: Viewer) -> None:
    block = bf.lab.SliceCompare(_EVALS.cases, _EVALS.scores)
    page = viewer.open(bf.Briefing(block))
    total = len(block.result.slices)
    _block(page).get_by_label("Search slices").fill("category")
    categories = [n for n in _expected(block, "drop", 1) if n.startswith("category")]
    assert _names(page) == categories
    expect(_block(page).locator(".bf-slc__shown")).to_have_text(f"{len(categories)} of {total} slices")
    _block(page).get_by_label("Search slices").fill("")
    _block(page).locator(".bf-slc__min").fill("60")
    assert _names(page) == [n for n, s in zip(_expected(block, "drop", 1),
                                              [block.result.slices[i].size for i in
                                               order(block.result, "ndcg@10", "drop", 1)], strict=True) if s >= 60]


def test_the_metric_switch_shows_its_table(viewer: Viewer) -> None:
    page = viewer.open(bf.Briefing(bf.lab.SliceCompare(_EVALS.cases, _EVALS.scores)))
    tables = _block(page).locator(".bf-slc__table")
    expect(tables.nth(0)).to_be_visible()
    expect(tables.nth(1)).to_be_hidden()
    _block(page).get_by_label("Metric").select_option(label="grade")
    expect(tables.nth(0)).to_be_hidden()
    expect(tables.nth(1)).to_be_visible()


def test_unticking_a_model_hides_its_dots(viewer: Viewer) -> None:
    page = viewer.open(bf.Briefing(bf.lab.SliceCompare(_EVALS.cases, _EVALS.scores)))

    def drawn(k: int) -> bool:  # lines have no area, so ask the style, not the box
        shown: bool = _block(page).locator(f'.bf-slc__rows g.bf-slc__m[data-k="{k}"]').first.evaluate(
            "g => getComputedStyle(g).display !== 'none'")
        return shown

    assert drawn(0) and drawn(1)
    _block(page).locator('.bf-slc__model[value="0"]').uncheck()
    assert not drawn(0) and drawn(1)


def test_a_slice_selects_its_cases_in_a_table(viewer: Viewer) -> None:
    page = viewer.open(bf.Briefing(
        bf.lab.SliceCompare(_EVALS.cases, _EVALS.scores, selects="rows"),
        bf.DataTable(_EVALS.cases, name="rows"),
    ))
    count = page.locator(".bf-dt__count")
    _block(page).locator('.bf-slc__table[data-metric="0"] .bf-slc__name[data-bf-label="fr"]').click()
    expect(count).to_have_text(f"{int((_EVALS.cases['language'] == 'fr').sum())} rows")
    words = next(p.value for p in bf.lab.SliceCompare(_EVALS.cases, _EVALS.scores).result.slices
                 if p.column == "words")
    _block(page).locator(f'.bf-slc__table[data-metric="0"] .bf-slc__name[data-bf-label="{words}"]').click()
    expect(count).to_have_text(f"{int((_EVALS.cases['words'] == int(words)).sum())} rows")
    expect(page.locator(".bf-sel__chip")).to_have_text(f"words {words} · from slices×")
    page.keyboard.press("Escape")
    expect(count).to_have_text(f"{len(_EVALS.cases)} rows")


def test_a_binned_slice_selects_exactly_its_cases(viewer: Viewer) -> None:
    cases = pd.DataFrame({"case": range(400), "length": [(i * 37 % 400) / 3 for i in range(400)]})
    scores = pd.DataFrame({"case": range(400), "model": "m", "metric": "acc", "value": [i % 3 for i in range(400)]})
    block = bf.lab.SliceCompare(cases, scores, min_size=1, selects="rows")
    page = viewer.open(bf.Briefing(block, bf.DataTable(cases, name="rows")))
    for piece in block.result.slices:
        _block(page).locator(f'.bf-slc__name[data-bf-label="{piece.value}"]').first.click()
        expect(page.locator(".bf-dt__count")).to_have_text(f"{piece.size} rows")
