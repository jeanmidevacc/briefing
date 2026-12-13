"""Content fills the slide (#273): short content grows and sits in the middle, a chart alone takes
the room left, a card beside it stretches, and ``Slide(align="top")`` opts out."""
from __future__ import annotations

import typing as t

from playwright.sync_api import Page

import briefing as bf
from tests.scenarios import plotly_figure
from tests.test_browser.conftest import Viewer

_SHORT = "Revenue grew in **every** region.\n\n- New customers: +12%\n- Churn: -3 pt"

#: What fitting did to each slide, in the slide's own pixels (the stage is scaled to the window):
#: its scale, where its content sits, and its chart's and card's heights.
_MEASURE = """() => Array.from(document.querySelectorAll('.bf-slide')).map(slide => {
  const px = slide.offsetWidth / slide.getBoundingClientRect().width;
  const box = el => { const r = el.getBoundingClientRect();
    return {top: r.top * px, bottom: r.bottom * px, height: r.height * px}; };
  const body = slide.querySelector('.bf-slide__body'), content = slide.querySelector('.bf-slide__content');
  const room = box(body);
  const first = box(content.firstElementChild), last = box(content.lastElementChild);
  const plot = slide.querySelector('.js-plotly-plot'), card = slide.querySelector('.bf-card');
  const caption = slide.querySelector('.bf-plot__caption');
  return {
    fit: Number(content.style.getPropertyValue('--bf-fit') || 1),
    room: room.height,
    above: first.top - room.top,
    below: room.bottom - last.bottom,
    plot: plot ? plot.offsetHeight : null,
    plotBottom: plot ? box(plot).bottom : null,
    captionTop: caption ? box(caption).top : null,
    cell: plot ? box(plot.closest('.bf-group > *, .bf-slide__content > *')).height : null,
    card: card ? box(card).height : null,
    zoom: Array.from(slide.querySelectorAll('.bf-group > *')).map(c => Number(c.style.zoom || 1)),
    values: Array.from(slide.querySelectorAll('.bf-bignumber__value')).map(v => getComputedStyle(v).fontSize),
    overflow: slide.classList.contains('bf-slide--overflow'),
  };
})"""


def _measure(page: Page) -> list[dict[str, t.Any]]:
    return t.cast(list[dict[str, t.Any]], page.evaluate(_MEASURE))


def _open(viewer: Viewer, *slides: bf.deck.Slide) -> Page:
    return viewer.open(bf.deck.to_html(bf.deck.Deck(*slides), name="Deck"))


def test_short_content_grows_and_sits_in_the_middle(viewer: Viewer) -> None:
    [slide] = _measure(_open(viewer, bf.deck.Slide(bf.Text(_SHORT), title="Short")))
    assert 1 < slide["fit"] <= 1.5
    assert abs(slide["above"] - slide["below"]) < 2, slide  # the room left is split above and below
    assert slide["above"] > 20


def test_growth_stops_at_one_and_a_half(viewer: Viewer) -> None:
    [slide] = _measure(_open(viewer, bf.deck.Slide(bf.Text("One line."), title="Tiny")))
    assert slide["fit"] == 1.5


def test_a_chart_alone_takes_the_room_left_with_its_caption_under_it(viewer: Viewer) -> None:
    page = _open(viewer, bf.deck.Slide(bf.Plot(plotly_figure(), caption="Source: a sample"), title="Chart"))
    [slide] = _measure(page)
    assert slide["fit"] == 1  # the chart grows, the text around it doesn't
    assert slide["plot"] > 460, slide  # taller than Plotly's 450 px default
    assert slide["below"] < 12, slide  # down to the footer
    assert slide["captionTop"] >= slide["plotBottom"] - 1
    # Plotly drew at the new height too, not just its box.
    assert page.locator(".js-plotly-plot .main-svg").first.evaluate("el => el.height.baseVal.value") > 460


def test_a_card_beside_a_chart_is_as_tall_as_the_chart(viewer: Viewer) -> None:
    takeaway = bf.Card(bf.Text("- North leads\n- South is flat"), title="Takeaway")
    [slide] = _measure(_open(viewer, bf.deck.Slide(bf.Group(bf.Plot(plotly_figure()), takeaway, columns=2,
                                                            widths=[2, 1]), title="Chart and takeaway")))
    assert slide["plot"] > 460
    assert abs(slide["card"] - slide["cell"]) < 2, slide


def _two_columns(height: int = 300) -> bf.deck.Slide:
    fig = plotly_figure()
    fig.update_layout(height=height)
    return bf.deck.Slide(bf.Group(bf.Text(_SHORT), bf.Plot(fig), columns=2), title="Words beside a chart")


def test_a_chart_beside_text_fills_the_room_left_and_the_text_grows(viewer: Viewer) -> None:
    """#308: on a two-column slide, the chart takes the room left and the text grows as short text does."""
    [slide] = _measure(_open(viewer, _two_columns()))
    assert slide["fit"] == 1
    assert slide["plot"] > 440, slide  # from its own 300 px down to the footer
    assert slide["below"] < 12, slide
    text_zoom, chart_zoom = slide["zoom"]
    assert 1 < text_zoom <= 1.5 and chart_zoom == 1, slide
    assert not slide["overflow"]


def test_a_card_beside_a_chart_grows_and_the_chart_stays_as_tall(viewer: Viewer) -> None:
    takeaway = bf.Card(bf.Text("- North leads\n- South is flat\n- East grew"), title="Takeaway")
    [slide] = _measure(_open(viewer, bf.deck.Slide(bf.Group(bf.Plot(plotly_figure()), takeaway, columns=2,
                                                            widths=[2, 1]), title="Chart and takeaway")))
    assert slide["zoom"][1] > 1, slide
    assert abs(slide["card"] - slide["cell"]) < 2, slide
    assert slide["below"] < 12, slide


def test_fitting_a_chart_beside_text_again_changes_nothing(viewer: Viewer) -> None:
    page = _open(viewer, _two_columns())
    first = _measure(page)
    for _ in range(2):
        page.locator(".bf-slide--current .bf-slide__title").click()
        page.wait_for_timeout(50)
    assert _measure(page) == first


def test_a_row_of_numbers_grows_no_further_than_its_values_allow(viewer: Viewer) -> None:
    def row() -> bf.Group:
        return bf.Group(*(bf.BigNumber(label, value, format="{:,.0f}")
                          for label, value in [("Orders", 48210), ("Users", 9120), ("Returns", 311), ("Tickets", 87)]),
                        columns=4)

    page = _open(viewer, bf.deck.Slide(row(), title="Grown"), bf.deck.Slide(row(), title="As is", align="top"))
    grown, as_is = _measure(page)
    assert grown["fit"] > 1
    assert grown["values"] == as_is["values"]  # no value had to shrink to fit its tile
    assert page.locator(".bf-slide").first.locator(".bf-bignumber__value").evaluate_all(
        "vs => vs.every(v => v.scrollWidth <= v.clientWidth)")


def test_long_numbers_that_already_fill_their_tiles_do_not_grow(viewer: Viewer) -> None:
    numbers = bf.Group(*(bf.BigNumber(label, value, format="${:,.0f}")
                         for label, value in [("Revenue", 4_215_000), ("Cost", 2_100_000), ("Margin", 1_900_000),
                                              ("Pipeline", 12_480_000)]), columns=4)
    [slide] = _measure(_open(viewer, bf.deck.Slide(numbers, title="Long numbers")))
    assert slide["fit"] == 1


def test_align_top_keeps_the_content_at_its_size_and_at_the_top(viewer: Viewer) -> None:
    page = _open(viewer, bf.deck.Slide(bf.Text(_SHORT), title="Top", align="top"),
                 bf.deck.Slide(bf.Plot(plotly_figure()), title="Chart at the top", align="top"))
    text, chart = _measure(page)
    assert text["fit"] == 1 and text["above"] < 1
    assert chart["fit"] == 1 and chart["above"] < 1 and abs(chart["plot"] - 450) < 2


def test_fitting_again_changes_nothing(viewer: Viewer) -> None:
    page = _open(
        viewer,
        bf.deck.Slide(bf.Text(_SHORT), title="Short"),
        bf.deck.Slide(bf.Plot(plotly_figure(), caption="Source: a sample"), title="Chart"),
    )
    first = _measure(page)
    for number in (1, 2):
        page.goto(page.url.split("#")[0] + f"#{number}")
        for _ in range(2):  # a click on a slide fits it again (a tab or a toggle may have changed it)
            page.locator(".bf-slide--current .bf-slide__title").click()
            page.wait_for_timeout(50)
    assert _measure(page) == first


def test_a_slide_prints_at_the_size_it_shows(viewer: Viewer) -> None:
    page = _open(
        viewer,
        bf.deck.Slide(bf.Text(_SHORT), title="Short"),
        bf.deck.Slide(bf.Plot(plotly_figure()), title="Chart"),
    )
    shown = _measure(page)
    page.emulate_media(media="print")
    page.evaluate("() => window.dispatchEvent(new Event('beforeprint'))")
    printed = _measure(page)
    for on_screen, on_paper in zip(shown, printed, strict=True):
        assert on_paper["fit"] == on_screen["fit"]
        assert on_paper["plot"] == on_screen["plot"]
        assert abs(on_paper["above"] - on_screen["above"]) < 2, (on_screen, on_paper)
