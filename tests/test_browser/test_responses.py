"""lab.ResponseCompare as a reader uses it (#242): switching cases, search, sorting, sources and rationales."""
from __future__ import annotations

import pandas as pd
from playwright.sync_api import Locator, Page, expect

import briefing as bf
from briefing.lab._render_responses import order
from tests.test_browser.conftest import Viewer

_EVALS = bf.datasets.load("evals", n=60)


def _block(page: Page) -> Locator:
    return page.locator(".bf-responses")


def _report() -> tuple[bf.lab.ResponseCompare, bf.Briefing]:
    block = bf.lab.ResponseCompare(_EVALS.cases, _EVALS.responses, scores=_EVALS.scores, sources=_EVALS.sources)
    return block, bf.Briefing(block)


def _listed(page: Page) -> list[int]:
    items = _block(page).locator(".bf-rsp__list li:not([hidden]) .bf-rsp__case")
    return [int(items.nth(i).get_attribute("data-i") or -1) for i in range(items.count())]


def _shown(page: Page) -> str:
    return _block(page).locator(".bf-rsp__view .bf-rsp__id").inner_text()


def test_clicking_a_case_shows_its_answers(viewer: Viewer) -> None:
    block, report = _report()
    page = viewer.open(report)
    case = block.comparison.cases[7]
    _block(page).locator('.bf-rsp__case[data-i="7"]').click()
    expect(_block(page).locator(".bf-rsp__view .bf-rsp__id")).to_have_text(case.id)
    expect(_block(page).locator('.bf-rsp__case[data-i="7"]')).to_have_attribute("aria-pressed", "true")
    expect(_block(page).locator(".bf-rsp__answer")).to_have_count(2)


def test_arrow_keys_move_through_the_list(viewer: Viewer) -> None:
    block, report = _report()
    page = viewer.open(report)
    listed = _listed(page)
    _block(page).locator(f'.bf-rsp__case[data-i="{listed[0]}"]').focus()
    page.keyboard.press("ArrowDown")
    page.keyboard.press("ArrowDown")
    expect(_block(page).locator(".bf-rsp__view .bf-rsp__id")).to_have_text(block.comparison.cases[listed[2]].id)
    page.keyboard.press("ArrowUp")
    expect(_block(page).locator(".bf-rsp__view .bf-rsp__id")).to_have_text(block.comparison.cases[listed[1]].id)


def test_search_looks_in_prompts_and_answers(viewer: Viewer) -> None:
    block, report = _report()
    page = viewer.open(report)
    word = "dragons"
    expected = sorted(i for i, c in enumerate(block.comparison.cases)
                      if word in (c.prompt or "").lower() or any(word in a.text.lower() for a in c.answers if a))
    _block(page).get_by_label("Search prompts and answers").fill(word)
    assert sorted(_listed(page)) == expected
    expect(_block(page).locator(".bf-rsp__shown")).to_have_text(f"{len(expected)} of 60 cases")
    _block(page).get_by_label("Search prompts and answers").fill("no such words anywhere")
    expect(_block(page).locator(".bf-rsp__shown")).to_have_text("No case matches")


def test_every_sort_orders_the_list_as_python_does(viewer: Viewer) -> None:
    block, report = _report()
    page = viewer.open(report)
    assert _listed(page) == order(block.comparison, "ndcg@10")  # the page opens sorted by the first metric
    for value, sort in (("1", "grade"), ("case", "case"), ("0", "ndcg@10")):
        _block(page).locator(".bf-rsp__sort").select_option(value)
        assert _listed(page) == order(block.comparison, sort), sort
    _block(page).locator(".bf-rsp__sort").select_option("case")
    expect(_block(page).locator(".bf-rsp__gap").first).to_have_text("")


def test_sources_open_in_a_new_tab_and_rationales_unfold(viewer: Viewer) -> None:
    block, report = _report()
    page = viewer.open(report)
    with_links = next(i for i, c in enumerate(block.comparison.cases) if any(a and a.sources for a in c.answers))
    _block(page).locator(f'.bf-rsp__case[data-i="{with_links}"]').click()
    link = _block(page).locator("a.bf-rsp__source").first
    expect(link).to_have_attribute("target", "_blank")
    expect(link).to_have_attribute("rel", "noopener noreferrer")
    why = _block(page).locator(".bf-rsp__why").first
    expect(why.locator("p")).to_be_hidden()
    why.locator("summary").click()
    expect(why.locator("p")).to_be_visible()


def test_a_hostile_answer_runs_nothing(viewer: Viewer) -> None:
    cases = pd.DataFrame({"case": ["a", "b"], "prompt": ["first", "second"]})
    responses = pd.DataFrame({"case": ["a", "b"], "model": ["m", "m"],
                              "response": ["fine", "<script>window.pwned = 1</script><img src=x onerror='pwned=1'>"]})
    page = viewer.open(bf.Briefing(bf.lab.ResponseCompare(cases, responses)))
    _block(page).locator('.bf-rsp__case[data-i="1"]').click()
    expect(_block(page).locator(".bf-rsp__text")).to_contain_text("<script>window.pwned = 1</script>")
    assert page.evaluate("() => window.pwned === undefined")
