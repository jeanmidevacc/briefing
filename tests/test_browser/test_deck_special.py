"""Special slides in the browser (#273): text on the accent or a picture stays readable, and a big
number alone on a slide takes the extra-large size."""
from __future__ import annotations

import pytest
from playwright.sync_api import Page, expect

import briefing as bf
from tests.banner_images import RED_SVG
from tests.test_browser.conftest import CONTRAST_JS, Viewer


def _open(viewer: Viewer, *slides: bf.deck.Slide, formatting: bf.Formatting | None = None) -> Page:
    return viewer.open(bf.deck.to_html(bf.deck.Deck(*slides, footer="Team"), formatting=formatting))


def _contrast(page: Page, text: str, backdrop: str) -> float:
    fg = page.locator(text).first.evaluate("el => getComputedStyle(el).color")
    bg = page.locator(backdrop).first.evaluate("el => getComputedStyle(el).backgroundColor")
    return float(page.evaluate(CONTRAST_JS, [fg, bg]))


@pytest.mark.parametrize("formatting", [None, bf.Formatting(accent_color="#fde047"), bf.Formatting.dark()],
                         ids=["default", "light-accent", "dark"])
def test_text_on_the_accent_keeps_its_contrast(viewer: Viewer, formatting: bf.Formatting | None) -> None:
    page = _open(viewer, bf.deck.Cover("Q4 review", subtitle="Sales analytics", by="A. Martin"),
                 bf.deck.Section("Where we are", number=1), formatting=formatting)
    for part in (".bf-cover__title", ".bf-cover__subtitle", ".bf-cover__by"):
        assert _contrast(page, part, ".bf-slide--cover") >= 4.5, part
    assert _contrast(page, ".bf-divider__number", ".bf-divider__block") >= 4.5


def test_on_a_picture_the_title_is_white_over_a_darkening(viewer: Viewer) -> None:
    page = _open(viewer, bf.deck.Cover("Q4 review", image=RED_SVG))
    assert page.locator(".bf-cover__title").evaluate("el => getComputedStyle(el).color") == "rgb(255, 255, 255)"
    scrim = page.locator(".bf-cover__image").evaluate("el => getComputedStyle(el, '::after').backgroundColor")
    assert scrim == "rgba(0, 0, 0, 0.55)"
    # White over a white picture darkened so is the worst case, and still reads.
    assert float(page.evaluate(CONTRAST_JS, ["#ffffff", "rgb(115, 115, 115)"])) >= 4.5


def test_the_footer_reads_over_the_colour(viewer: Viewer) -> None:
    page = _open(viewer, bf.deck.Cover("Q4 review"), bf.deck.Section("Where we are", number=1))
    for slide in (0, 1):
        made = page.locator(".bf-slide").nth(slide).locator(".bf-slide__made")
        fg = made.evaluate("el => getComputedStyle(el).color")
        bg = made.evaluate("el => getComputedStyle(el).backgroundColor")
        assert float(page.evaluate(CONTRAST_JS, [fg, bg])) >= 4.5


def test_a_big_number_alone_is_extra_large_in_the_accent(viewer: Viewer) -> None:
    number = bf.BigNumber("Conversion", 0.124, prev_value=0.112, format="{:.1%}", change_as="points")
    page = _open(viewer, bf.deck.Slide(number, "Treatment against control.", title="Headline", align="top"),
                 bf.deck.Slide(number, bf.BigNumber("Revenue", 42), title="Two numbers", align="top"))
    big, tile = (page.locator(".bf-slide").nth(i).locator(".bf-bignumber__value").first for i in (0, 1))
    size = float(big.evaluate("el => parseFloat(getComputedStyle(el).fontSize)"))
    assert size >= 2 * float(tile.evaluate("el => parseFloat(getComputedStyle(el).fontSize)"))
    accent = page.locator(".bf-deck").evaluate("el => getComputedStyle(el).getPropertyValue('--bf-accent').trim()")
    assert big.evaluate("el => getComputedStyle(el).color") == page.evaluate(
        "c => { const d = document.createElement('div'); d.style.color = c; document.body.append(d);"
        " const v = getComputedStyle(d).color; d.remove(); return v; }", accent)


def test_an_agenda_item_opens_its_section(viewer: Viewer) -> None:
    page = _open(viewer, bf.deck.Agenda(), bf.deck.Section("Where we are", number=1),
                 bf.deck.Slide("Revenue grew.", title="Revenue"), bf.deck.Section("What's next", number=2))
    page.locator(".bf-slide--current .bf-agenda__link").nth(1).click()
    expect(page.locator(".bf-slide--current")).to_have_attribute("data-bf-slide", "4")
    assert page.url.endswith("#4")
