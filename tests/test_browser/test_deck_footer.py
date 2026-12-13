"""The footer of a title slide reads over its banner, dark or light (#272)."""
from __future__ import annotations

import io

import pytest

import briefing as bf
from tests.test_browser.conftest import CONTRAST_JS, Viewer

PIL = pytest.importorskip("PIL.Image")


def _solid(colour: str) -> bytes:
    """A banner image of one colour."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900">'
            f'<rect width="100%" height="100%" fill="{colour}"/></svg>').encode()


@pytest.mark.parametrize(("banner", "theme"), [
    ("#0f3d47", bf.Formatting()),  # dark teal, as in the sample deck that found the bug
    ("#f4efe1", bf.Formatting()),  # a light one
    ("#f4efe1", bf.Formatting.dark()),
])
def test_the_footer_reads_over_the_banner(viewer: Viewer, banner: str, theme: bf.Formatting) -> None:
    deck = bf.deck.Deck(bf.deck.Slide(bf.Banner("# Q4 review\n\nRevenue and what's next", image=_solid(banner))),
                        bf.deck.Slide(bf.Text("Revenue grew."), title="Summary"), footer="Internal")
    page = viewer.open(bf.deck.to_html(deck, name="Deck", formatting=theme))
    parts = page.locator(".bf-slide--banner .bf-slide__footer > *")
    assert parts.count() == 2  # who made it, and the slide number
    for i in range(parts.count()):
        part = parts.nth(i)
        colour = part.evaluate("e => getComputedStyle(e).color")
        part.evaluate("e => { e.style.color = 'transparent'; }")  # what's behind the text, as drawn
        shot = PIL.open(io.BytesIO(part.screenshot())).convert("RGB")
        part.evaluate("e => { e.style.color = ''; }")
        width, height = shot.size
        middle = shot.crop((int(width * 0.3), int(height * 0.3), int(width * 0.7), int(height * 0.7)))
        backdrop = middle.resize((1, 1), PIL.Resampling.BOX).getpixel((0, 0))  # the mean colour
        ratio = page.evaluate(CONTRAST_JS, [colour, "rgb({}, {}, {})".format(*backdrop)])
        assert ratio >= 4.5, (part.inner_text(), colour, backdrop, ratio)


# ── read when presenting (#309) ─────────────────────────────────────────────────

_LONG = ("Order lines from the sales sample, joined to the CRM export of 30 November 2026 and the finance "
         "ledger, net of refunds and of the transfers booked in the last week of each quarter, as reconciled "
         "by the finance team on 2 December 2026 against the audited figures of the year")

#: The footer and the body of each slide, in the slide's own pixels (the stage is scaled to the window).
_FOOTER = """() => Array.from(document.querySelectorAll('.bf-slide')).map(slide => {
  const px = slide.offsetWidth / slide.getBoundingClientRect().width;
  const box = el => { const r = el.getBoundingClientRect(); return {top: r.top * px, bottom: r.bottom * px}; };
  const footer = slide.querySelector('.bf-slide__footer'), source = slide.querySelector('.bf-slide__source');
  const body = slide.querySelector('.bf-slide__body'), content = slide.querySelector('.bf-slide__content');
  const line = source ? parseFloat(getComputedStyle(source).lineHeight) : 0;
  return {
    size: Math.min(...Array.from(footer.querySelectorAll('span')).map(s => parseFloat(getComputedStyle(s).fontSize))),
    sourceLines: source ? Math.round(source.getBoundingClientRect().height * px / line) : 0,
    sourceColour: source ? getComputedStyle(source).color : null,
    byColour: getComputedStyle(slide.querySelector('.bf-slide__by')).color,
    footerTop: box(footer).top,
    bodyBottom: body ? box(body).bottom : null,
    contentBottom: content ? box(content.lastElementChild).bottom : null,
    overflow: slide.classList.contains('bf-slide--overflow'),
  };
})"""


def test_the_footer_reads_on_a_slide_and_a_long_source_stays_in_two_lines(viewer: Viewer) -> None:
    items = "\n".join(f"- Region {i}: revenue grew a few percent on last quarter" for i in range(8))
    deck = bf.deck.Deck(bf.deck.Slide("Revenue grew.", title="Short", source="Sales sample, 2025"),
                        bf.deck.Slide("Revenue grew.", title="Long", source=_LONG),
                        bf.deck.Slide(items, title="A full slide", source=_LONG), footer="Sales analytics")
    page = viewer.open(bf.deck.to_html(deck, name="Deck"))
    page.set_viewport_size({"width": 1280, "height": 720})
    short, long, full = page.evaluate(_FOOTER)
    for slide in (short, long, full):
        assert slide["size"] >= 16, slide  # 0.75rem at slide size; it was 0.55rem, 12 px
    assert short["sourceLines"] == 1 and long["sourceLines"] == 2 and full["sourceLines"] == 2, (short, long)
    assert long["sourceColour"] != long["byColour"]  # the source in the text colour, the rest muted
    # The room under the title is what the footer leaves: the full slide still fits above it.
    assert full["bodyBottom"] <= full["footerTop"] + 0.5, full
    assert full["contentBottom"] <= full["footerTop"], full
    assert not full["overflow"]


# ── the controls over the footer (#334) ─────────────────────────────────────────

_CONTROLS = "() => getComputedStyle(document.querySelector('.bf-deck__controls')).opacity"


def test_the_controls_lie_opaque_over_a_long_footer_then_fade(viewer: Viewer) -> None:
    deck = bf.deck.Deck(bf.deck.Slide(bf.Text("Revenue grew."), title="Summary", source=_LONG[:60]),
                        footer="Growth analytics · Internal")
    page = viewer.open(bf.deck.to_html(deck, name="Deck"))
    controls = page.locator(".bf-deck__controls").bounding_box()
    made = page.locator(".bf-slide__made").bounding_box()
    assert controls is not None and made is not None
    assert made["x"] + made["width"] > controls["x"]  # the footer's text runs under the controls
    page.wait_for_timeout(300)  # the fade in, if any
    assert page.evaluate(_CONTROLS) == "1"  # shown: opaque, never mixed with the text under it
    page.wait_for_function("() => document.querySelector('.bf-deck__controls--idle')", timeout=4000)
    page.wait_for_timeout(300)
    assert page.evaluate(_CONTROLS) == "0"  # two seconds after the mouse last moved
    page.mouse.move(640, 600)
    page.wait_for_timeout(300)
    assert page.evaluate(_CONTROLS) == "1"
