"""A source line on every slide (#273): ``Slide(source=)``, with ``Deck(source=)`` as the default."""
from __future__ import annotations

import pytest

import briefing as bf
from tests.html_helpers import attr, classes, parse


def _sources(deck: bf.deck.Deck) -> list[str | None]:
    slides = parse(bf.deck.to_html(deck)).select("section.bf-slide")
    return [source.get_text() if (source := s.select_one(".bf-slide__source")) is not None else None
            for s in slides]


def test_a_slide_cites_its_source_at_the_start_of_its_footer() -> None:
    deck = bf.deck.Deck(bf.deck.Slide("Revenue grew.", title="Revenue", source="Sales sample, 2025"), footer="Team")
    made = parse(bf.deck.to_html(deck)).select_one(".bf-slide__made")
    assert made is not None
    source, by = made.find_all(recursive=False)
    assert classes(source) == ["bf-slide__source"] and source.get_text() == "Source: Sales sample, 2025"
    assert classes(by) == ["bf-slide__by"] and by.get_text().startswith("· Team · Made with briefing")


def test_the_whole_source_is_in_its_tooltip_as_plain_text() -> None:
    """#309: a long source shows two lines at most; its title holds all of it."""
    deck = bf.deck.Deck(bf.deck.Slide("x", source='CRM via [the "warehouse"](https://example.org/w) & **ledger**'))
    source = parse(bf.deck.to_html(deck)).select_one(".bf-slide__source")
    assert source is not None
    assert attr(source, "title") == 'Source: CRM via the "warehouse" & ledger'


def test_without_a_source_the_footer_is_who_made_it() -> None:
    by = parse(bf.deck.to_html(bf.deck.Deck(bf.deck.Slide("x"), footer="Team"))).select_one(".bf-slide__by")
    assert by is not None and by.get_text().startswith("Team · Made with briefing")


def test_the_deck_sets_the_default_for_slides_of_blocks_only() -> None:
    from tests.banner_images import RED_SVG

    deck = bf.deck.Deck(
        bf.deck.Cover("Q4"),
        bf.deck.Slide(bf.Banner("# Q4", image=RED_SVG)),
        bf.deck.Slide(title="Part one"),
        bf.deck.Slide("Revenue grew.", title="Revenue"),
        bf.deck.Slide("Churn fell.", title="Churn", source="CRM export, Nov 2026"),
        bf.deck.KeyMessage("Churn drops 30%"),
        source="Sales sample, 2025",
    )
    assert _sources(deck) == [None, None, None, "Source: Sales sample, 2025", "Source: CRM export, Nov 2026", None]


def test_a_source_is_escaped_and_may_be_a_link() -> None:
    deck = bf.deck.Deck(bf.deck.Slide("x", source="<b>CRM</b> via [the warehouse](https://example.org/w)"))
    source = parse(bf.deck.to_html(deck)).select_one(".bf-slide__source")
    assert source is not None
    assert source.get_text() == "Source: <b>CRM</b> via the warehouse"
    link = source.select_one("a")
    assert link is not None and link["href"] == "https://example.org/w"


@pytest.mark.parametrize("make", [lambda: bf.deck.Slide("x", source="two\nlines"),
                                  lambda: bf.deck.Deck(bf.deck.Slide("x"), source=3)])  # type: ignore[arg-type]
def test_a_source_is_one_line_of_text(make: object) -> None:
    with pytest.raises(bf.BriefingError, match="'source' is one line of text"):
        make()  # type: ignore[operator]


def test_sources_round_trip_in_json() -> None:
    deck = bf.deck.Deck(bf.deck.Slide("x", source="CRM"), bf.deck.Slide("y"), source="Sales sample")
    spec, data = bf.to_spec(deck)
    assert spec["source"] == "Sales sample" and spec["slides"][0]["source"] == "CRM"
    assert "source" not in spec["slides"][1]
    assert bf.to_spec(bf.deck.from_spec(spec, data)) == (spec, data)
    assert repr(deck) == "Deck(2 slide(s), source='Sales sample')"
