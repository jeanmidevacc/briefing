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
