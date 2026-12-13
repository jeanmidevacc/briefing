"""Special slides (#273): Cover, Closing, Section and KeyMessage, and the big number."""
from __future__ import annotations

import typing as t
from pathlib import Path

import pytest

import briefing as bf
from briefing.deck._render import on_accent
from tests.banner_images import RED_SVG
from tests.html_helpers import classes, parse


def _slides(*slides: bf.deck.Slide, formatting: bf.Formatting | None = None) -> list[t.Any]:
    return list(parse(bf.deck.to_html(bf.deck.Deck(*slides), formatting=formatting)).select("section.bf-slide"))


# ── what each takes ──────────────────────────────────────────────────────────


def test_each_is_a_slide_a_deck_takes() -> None:
    deck = bf.deck.Deck(bf.deck.Cover("Q4"), bf.deck.Section("Where we are", number=1),
                        bf.deck.KeyMessage("Churn drops 30%"), bf.deck.Closing())
    assert all(isinstance(slide, bf.deck.Slide) for slide in deck)
    assert [slide.title for slide in deck] == ["Q4", "Where we are", "Churn drops 30%", "Questions?"]
    assert all(slide.blocks == [] for slide in deck)


@pytest.mark.parametrize("make", [
    lambda: bf.deck.Cover(""),
    lambda: bf.deck.Cover(t.cast(t.Any, None)),
    lambda: bf.deck.Closing("  "),
    lambda: bf.deck.Section(""),
    lambda: bf.deck.KeyMessage(""),
])
def test_the_main_text_is_needed(make: t.Callable[[], bf.deck.Slide]) -> None:
    with pytest.raises(bf.BriefingError, match="needs"):
        make()


def test_the_lines_under_the_title_are_one_line() -> None:
    with pytest.raises(bf.BriefingError, match="Cover 'subtitle' is one line of text"):
        bf.deck.Cover("Q4", subtitle="two\nlines")
    with pytest.raises(bf.BriefingError, match="KeyMessage 'note' is one line of text"):
        bf.deck.KeyMessage("A finding", note=t.cast(t.Any, 3))


@pytest.mark.parametrize("number", [-1, 1.5, True, "1"])
def test_a_section_number_is_a_whole_number(number: object) -> None:
    with pytest.raises(bf.BriefingError, match="Section 'number' is a whole number"):
        bf.deck.Section("Where we are", number=t.cast(t.Any, number))


def test_pictures_are_read_as_a_banners_are(tmp_path: Path) -> None:
    path = tmp_path / "cover.svg"
    path.write_bytes(RED_SVG)
    assert bf.deck.Cover("Q4", image=path).image == RED_SVG
    assert bf.deck.Closing(logo=str(path)).logo_mime == "image/svg+xml"
    with pytest.raises(bf.BriefingError, match="Cover: image file not found"):
        bf.deck.Cover("Q4", image=tmp_path / "missing.png")
    with pytest.raises(bf.BriefingError, match="Closing: the logo must be a PNG, JPEG, GIF, WebP or SVG"):
        bf.deck.Closing(logo=b"not an image")


# ── how each draws ───────────────────────────────────────────────────────────


def test_a_cover_shows_its_placeholders_escaped() -> None:
    [cover] = _slides(bf.deck.Cover("Q4 <review>", subtitle="Sales *analytics*", by="A. <b>Martin</b>",
                                    date="12 Dec 2026", logo=RED_SVG))
    assert {"bf-slide--cover"} <= set(classes(cover)) and "bf-slide--image" not in classes(cover)
    assert cover.select_one(".bf-cover__title").get_text() == "Q4 <review>"
    assert cover.select_one(".bf-cover__subtitle em").get_text() == "analytics"
    assert cover.select_one(".bf-cover__by").get_text() == "A. <b>Martin</b> · 12 Dec 2026"
    assert cover.select_one("img.bf-cover__logo")["src"].startswith("data:image/svg+xml;base64,")
    assert cover.select_one(".bf-slide__title") is None and cover.select_one(".bf-slide__body") is None


def test_a_cover_with_a_picture_shows_it_full_bleed() -> None:
    [cover] = _slides(bf.deck.Cover("Q4", image=RED_SVG))
    assert "bf-slide--image" in classes(cover)
    assert "data:image/svg+xml;base64," in cover.select_one(".bf-cover__image")["style"]


def test_a_closing_slide_looks_like_the_cover() -> None:
    [closing] = _slides(bf.deck.Closing(note="Next step: a pilot", contact="team@example.com"))
    assert {"bf-slide--cover", "bf-slide--closing"} <= set(classes(closing))
    assert closing.select_one(".bf-cover__title").get_text() == "Questions?"
    assert [p.get_text() for p in closing.select(".bf-cover p")] == ["Next step: a pilot", "team@example.com"]


def test_a_section_shows_its_number_and_quiet_is_for_the_appendix() -> None:
    numbered, appendix = _slides(bf.deck.Section("Where we are", number=2, note="Revenue"),
                                 bf.deck.Section("Appendix", quiet=True))
    assert "bf-slide--divider" in classes(numbered) and "bf-slide--quiet" not in classes(numbered)
    assert numbered.select_one(".bf-divider__number").get_text() == "2"
    assert numbered.select_one(".bf-divider__note").get_text() == "Revenue"
    assert {"bf-slide--divider", "bf-slide--quiet"} <= set(classes(appendix))
    assert appendix.select_one(".bf-divider__number") is None


def test_a_section_without_a_number_shows_the_agendas_number() -> None:
    """#307: three Sections without number= show 1, 2 and 3, as the agenda numbers them."""
    deck = _slides(bf.deck.Agenda(), bf.deck.Section("One"), bf.deck.Section("Two"), bf.deck.Section("Three"),
                   bf.deck.Section("Appendix", quiet=True))
    agenda, *sections, appendix = deck
    shown = [s.select_one(".bf-divider__number").get_text() for s in sections]
    assert shown == ["1", "2", "3"]
    assert [n.get_text() for n in agenda.select(".bf-agenda__number")] == shown
    assert appendix.select_one(".bf-divider__number") is None


def test_a_given_number_counts_as_the_agenda_counts_and_false_shows_none() -> None:
    first, second, blank = _slides(bf.deck.Section("One", number=4), bf.deck.Section("Two"),
                                   bf.deck.Section("Three", number=False))
    assert first.select_one(".bf-divider__number").get_text() == "4"
    assert second.select_one(".bf-divider__number").get_text() == "2"  # its place, as the agenda gives it
    assert blank.select_one(".bf-divider__block") is not None
    assert blank.select_one(".bf-divider__number") is None
    numbered_appendix = _slides(bf.deck.Section("Appendix", number=9, quiet=True))[0]
    assert numbered_appendix.select_one(".bf-divider__number").get_text() == "9"


def test_number_false_round_trips() -> None:
    deck = bf.deck.Deck(bf.deck.Section("One", number=False), bf.deck.Section("Two"))
    assert bf.deck.to_html(bf.deck.from_spec(*bf.to_spec(deck))) == bf.deck.to_html(deck)
    assert repr(deck.slides[0]) == "Section('One', number=False)"


def test_a_key_message_is_one_sentence_and_a_note() -> None:
    [message] = _slides(bf.deck.KeyMessage("Churn drops **30%**", note="12 weeks"))
    assert "bf-slide--message" in classes(message)
    assert message.select_one(".bf-message__text strong").get_text() == "30%"
    assert message.select_one(".bf-message__note").get_text() == "12 weeks"
    assert message["aria-label"] == "Slide 1 of 1: Churn drops 30%"


def test_text_on_the_accent_takes_the_colour_that_contrasts_more() -> None:
    from briefing import color

    assert on_accent(bf.Formatting()) == "#ffffff"
    light = bf.Formatting(accent_color="#fde047")
    assert on_accent(light) != "#ffffff"
    for fmt in (bf.Formatting(), light, bf.Formatting.dark(), bf.Formatting(accent_color="#0f766e")):
        assert color.contrast(on_accent(fmt), fmt.accent_color) >= 4.5
    assert "--bf-on-accent: #ffffff;" in bf.deck.to_html(bf.deck.Deck(bf.deck.Cover("Q4")))


# ── the big number ───────────────────────────────────────────────────────────


def _number() -> bf.BigNumber:
    return bf.BigNumber("Conversion", 0.124, prev_value=0.112, format="{:.1%}")


def test_a_big_number_alone_or_with_one_line_is_extra_large() -> None:
    alone, with_line, after_line = _slides(
        bf.deck.Slide(_number(), title="Headline"),
        bf.deck.Slide(_number(), "Treatment against control, Q3 A/B test."),
        bf.deck.Slide("Treatment against control.", _number()),
    )
    assert all("bf-slide--number" in classes(slide) for slide in (alone, with_line, after_line))


def test_a_big_number_with_more_around_it_keeps_its_tile() -> None:
    slides = _slides(
        bf.deck.Slide(_number(), bf.BigNumber("Revenue", 42)),
        bf.deck.Slide(_number(), "First line.\n\nSecond paragraph."),
        bf.deck.Slide(_number(), "One line.", "Another."),
        bf.deck.Slide(bf.Group(_number(), columns=1)),
    )
    assert not any("bf-slide--number" in classes(slide) for slide in slides)


# ── as JSON ──────────────────────────────────────────────────────────────────


def _all() -> bf.deck.Deck:
    return bf.deck.Deck(
        bf.deck.Cover("Q4 review", subtitle="Sales", by="A. Martin", date="12 Dec", logo=RED_SVG, image=RED_SVG,
                      name="cover"),
        bf.deck.Section("Where we are", number=1, note="Revenue"),
        bf.deck.KeyMessage("Churn drops 30%", note="12 weeks"),
        bf.deck.Section("Appendix", quiet=True),
        bf.deck.Closing(note="Next: a pilot", contact="team@example.com"),
    )


def test_each_has_its_type_in_json_and_comes_back_the_same() -> None:
    spec, data = bf.to_spec(_all())
    assert [slide["type"] for slide in spec["slides"]] == ["Cover", "Section", "KeyMessage", "Section", "Closing"]
    assert spec["slides"][2] == {"type": "KeyMessage", "message": "Churn drops 30%", "note": "12 weeks"}
    assert spec["slides"][4] == {"type": "Closing", "note": "Next: a pilot", "contact": "team@example.com"}
    again = bf.deck.from_spec(spec, data)
    assert [type(slide) for slide in again] == [type(slide) for slide in _all()]
    assert bf.to_spec(again) == (spec, data)
    assert bf.validate(*bf.to_spec(_all(), inline=True)) == []


@pytest.mark.parametrize(("slide", "expected"), [
    ({"type": "Cover"}, ("missing-option", "/slides/0", 'needs "title"')),
    ({"type": "KeyMessage", "message": "x", "blocks": []},
     ("unknown-option", "/slides/0/blocks", 'no option "blocks"')),
    ({"type": "Section", "title": "S", "number": "one"}, ("wrong-type", "/slides/0/number", "")),
    ({"type": "Chapter"}, ("unknown-type", "/slides/0/type", '"Cover", "Closing", "Section", "KeyMessage", "Agenda"')),
])
def test_validate_points_at_what_is_wrong(slide: dict[str, t.Any], expected: tuple[str, str, str]) -> None:
    [finding] = [f for f in bf.validate({"briefing": 1, "slides": [slide]}) if f.severity == "error"]
    code, path, text = expected
    assert (finding.code, finding.path) == (code, path)
    assert text in finding.message + " " + (finding.hint or "")


def test_each_says_what_it_is() -> None:
    assert repr(bf.deck.Cover("Q4")) == "Cover('Q4')"
    assert repr(bf.deck.Section("Appendix", quiet=True)) == "Section('Appendix', quiet=True)"
    assert repr(bf.deck.Section("Where we are", number=1)) == "Section('Where we are', number=1)"
    assert repr(bf.deck.KeyMessage("Churn drops")) == "KeyMessage('Churn drops')"
    assert repr(bf.deck.Closing()) == "Closing('Questions?')"


# ── the agenda ───────────────────────────────────────────────────────────────


def _talk(*agendas: bf.deck.Agenda) -> list[bf.deck.Slide]:
    return [
        bf.deck.Cover("Q4 review"),
        *agendas,
        bf.deck.Section("Where we are", number=1, note="Revenue through Q3"),
        bf.deck.Slide("Revenue grew.", title="Revenue"),
        bf.deck.Section("What drove it"),
        bf.deck.Section("Appendix", quiet=True),
    ]


def test_an_agenda_lists_the_sections_but_the_appendix_each_a_link() -> None:
    agenda = _slides(*_talk(bf.deck.Agenda()))[1]
    assert "bf-slide--agenda" in classes(agenda) and "bf-slide--agenda-current" not in classes(agenda)
    assert agenda.select_one(".bf-slide__title").get_text() == "Agenda"
    items = agenda.select(".bf-agenda__link")
    assert [a.select_one(".bf-agenda__number").get_text() for a in items] == ["1", "2"]  # its own number, or its place
    assert [a.select_one(".bf-agenda__title").get_text() for a in items] == ["Where we are", "What drove it"]
    assert [a["href"] for a in items] == ["#3", "#5"]  # the section slides' places in the deck
    assert items[0].select_one(".bf-agenda__note").get_text() == "Revenue through Q3"


def test_current_marks_one_section() -> None:
    agenda = _slides(*_talk(bf.deck.Agenda(current=2, title="Where we're going")))[1]
    assert "bf-slide--agenda-current" in classes(agenda)
    current = agenda.select(".bf-agenda__item--current")
    assert [item.select_one(".bf-agenda__title").get_text() for item in current] == ["What drove it"]
    assert current[0].select_one("a")["aria-current"] == "step"
    assert agenda.select_one(".bf-slide__title").get_text() == "Where we're going"


def test_an_agenda_needs_sections_and_a_current_among_them() -> None:
    with pytest.raises(bf.BriefingError, match="Agenda has nothing to list"):
        bf.deck.Deck(bf.deck.Agenda(), bf.deck.Section("Appendix", quiet=True))
    with pytest.raises(bf.BriefingError, match=r"Agenda\(current=3\), but the deck has 2 section\(s\)"):
        bf.deck.Deck(*_talk(bf.deck.Agenda(current=3)))
    with pytest.raises(bf.BriefingError, match="Agenda 'current' is a section's place in the list"):
        bf.deck.Agenda(current=0)


def test_an_agenda_round_trips_and_validate_finds_one_with_nothing_to_list() -> None:
    deck = bf.deck.Deck(*_talk(bf.deck.Agenda(), bf.deck.Agenda(current=1)))
    spec, data = bf.to_spec(deck)
    assert spec["slides"][1:3] == [{"type": "Agenda"}, {"type": "Agenda", "current": 1}]
    assert bf.to_spec(bf.deck.from_spec(spec, data)) == (spec, data)
    [finding] = bf.validate({"briefing": 1, "slides": [{"type": "Agenda"}, {"title": "Only a title"}]})
    assert finding.code == "invalid-value" and "nothing to list" in finding.message
    assert repr(bf.deck.Agenda(current=2)) == "Agenda(current=2)"
