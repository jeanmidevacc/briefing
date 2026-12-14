"""A deck in one Markdown file (#313): front matter, structure, text, tables and the special
slides, read by ``bf.deck.from_markdown``, ``render`` and ``validate``."""
from __future__ import annotations

import typing as t
from pathlib import Path

import pytest

import briefing as bf
from briefing._cli import main
from tests.banner_images import RED_SVG
from tests.html_helpers import parse

#: #312's example, whole: its chart (#315) and takeaway (#314) included.
EXAMPLE = """---
title: Q4 review
subtitle: Revenue and what's next
by: Data team · 12 Dec 2026
footer: Sales analytics · Internal
source: Sales sample, 2025
---

# Where we are

## Revenue fell 11% in December

::: kpis
Revenue   | $6,600 | -11.4%
Orders    | 130    | -10.3%
Customers | 95     | -13.6%
:::

## November was the year's best month

```chart bar
month, revenue
Oct, 5020
Nov, 7380
Dec, 6600
highlight: Nov
```

::: takeaway
- Every region fell in December
- January usually recovers
:::

## South fell more than any other region

| Region | November | December |
|--------|---------:|---------:|
| South  | $2,430   | $1,950   |
| East   | $1,416   | $1,220   |

::: message
Churn drops 30% after the onboarding redesign
12 weeks, 48,000 users
:::

::: closing
Questions?
team@example.com
:::
"""


def _deck(markdown: str, **options: t.Any) -> bf.deck.Deck:
    return bf.deck.from_markdown(markdown, **options)


def _kinds(deck: bf.deck.Deck) -> list[str]:
    return [type(slide).__name__ for slide in deck.slides]


def _error(markdown: str, match: str) -> None:
    with pytest.raises(bf.BriefingError, match=match):
        _deck(markdown)


# ── the example ──────────────────────────────────────────────────────────────


def test_the_example_renders_from_the_command_line_as_from_python(tmp_path: Path) -> None:
    path = tmp_path / "q4.md"
    path.write_text(EXAMPLE, encoding="utf-8")
    assert main(["validate", str(path)]) == 0
    assert main(["render", str(path)]) == 0
    html = (tmp_path / "q4.html").read_text(encoding="utf-8")
    assert html == bf.deck.to_html(bf.deck.from_markdown(path))  # no Python written, the same deck
    assert "<title>Q4 review</title>" in html
    deck = bf.deck.from_markdown(path)
    assert _kinds(deck) == ["Cover", "Section", "Slide", "Slide", "Slide", "KeyMessage", "Closing"]
    [row] = deck.slides[3].blocks
    assert isinstance(row, bf.Group) and isinstance(row.blocks[0], bf.Plot) and row.widths == [2, 1]
    assert (deck.footer, deck.source, deck.title) == ("Sales analytics · Internal", "Sales sample, 2025", "Q4 review")


# ── front matter ─────────────────────────────────────────────────────────────


def test_the_front_matter_makes_the_cover(tmp_path: Path) -> None:
    (tmp_path / "logo.svg").write_bytes(RED_SVG)
    path = tmp_path / "deck.md"
    path.write_text("---\ntitle: Q4 review\nsubtitle: 'What next'\nby: Data team\ndate: 12 Dec 2026\n"
                    "logo: logo.svg\n---\n\n## A\n\nx", encoding="utf-8")
    cover = bf.deck.from_markdown(path).slides[0]
    assert isinstance(cover, bf.deck.Cover)
    assert (cover.title, cover.subtitle, cover.by, cover.date) == ("Q4 review", "What next", "Data team", "12 Dec 2026")
    assert cover.logo == RED_SVG


def test_footer_source_and_accent_apply_to_the_deck() -> None:
    deck = _deck("---\nfooter: Team\nsource: CRM\naccent: '#0f766e'\n---\n## A\n\nx")
    assert (deck.footer, deck.source) == ("Team", "CRM")
    assert deck.formatting == bf.Formatting.from_accent("#0f766e")
    assert deck.title is None and _kinds(deck) == ["Slide"]  # no title, no cover
    html = bf.deck.to_html(deck)
    assert bf.Formatting.from_accent("#0f766e").accent_color in html


def test_python_options_win_over_the_front_matter() -> None:
    deck = _deck("---\nfooter: Team\n---\n## A\n\nx", footer="Mine", source="Mine too")
    assert (deck.footer, deck.source) == ("Mine", "Mine too")


@pytest.mark.parametrize(("markdown", "match"), [
    ("---\ntitle: Q4\ncolours: dark\n---\n## A\n\nx", r"<markdown>:3: the front matter has no key 'colours'\..*It takes:"),
    ("---\ntitel: Q4\n---\n## A\n\nx", r"<markdown>:2: .*'titel'.*Did you mean 'title'"),
    ("---\ntitle: Q4\ntitle: Q5\n---\n## A", r"<markdown>:3: 'title' is given twice .*line 2"),
    ("---\ntitle Q4\n---\n## A", r"<markdown>:2: the front matter holds 'key: value' lines"),
    ("---\ntitle: Q4\n", r"<markdown>:1: the front matter isn't closed"),
    ("---\nsubtitle: S\n---\n## A\n\nx", r"<markdown>:2: 'subtitle' goes on the cover"),
    ("---\ntitle: Q4\nlogo: none.png\n---\n## A", r"<markdown>:3: there is no logo file 'none.png'"),
    ("---\naccent: teal\n---\n## A\n\nx", r"<markdown>:2: 'accent' isn't a colour briefing reads: 'teal'"),
])
def test_front_matter_errors_name_the_key_and_its_line(markdown: str, match: str) -> None:
    _error(markdown, match)


# ── structure, text and tables ───────────────────────────────────────────────


def test_headings_breaks_and_names_make_the_slides() -> None:
    deck = _deck("# Part one {#one}\n\n## Revenue {#rev}\n\nUp.\n\n---\n\nStill up.\n\n## Churn {#auto}\n\nDown.\n\n"
                 "# Part two")
    assert _kinds(deck) == ["Section", "Slide", "Slide", "Slide", "Section"]
    assert [s.title for s in deck.slides] == ["Part one", "Revenue", "Revenue", "Churn", "Part two"]
    assert [s.name for s in deck.slides] == ["one", "rev", None, "churn", None]
    numbers = [n.get_text() for n in parse(bf.deck.to_html(deck)).select(".bf-divider__number")]
    assert numbers == ["1", "2"]  # numbered as the agenda numbers them (#307)


def test_a_source_line_is_its_slides_source() -> None:
    deck = _deck("---\nsource: Sales sample\n---\n## A\n\nUp.\n\nSource: CRM export, Nov\n\n## B\n\nDown.")
    assert [s.source for s in deck.slides] == ["CRM export, Nov", None]
    sources = [s.get_text() for s in parse(bf.deck.to_html(deck)).select(".bf-slide__source")]
    assert sources == ["Source: CRM export, Nov", "Source: Sales sample"]
    _error("## A\n\nx\n\nSource: one\n\nSource: two", r"<markdown>:7: a slide has one 'Source:' line")


def test_a_pipe_table_is_a_table_that_keeps_its_alignment_and_inline_markdown() -> None:
    deck = _deck("## T\n\n| Region | Note | Revenue |\n|:--|:-:|--:|\n| **South** | <b>x</b> | $2,430 |\n| East |\n")
    [table] = deck.slides[0].blocks
    assert isinstance(table, bf.Table)
    soup = parse(bf.deck.to_html(deck))
    cells = [td.decode_contents() for td in soup.select(".bf-table td")]
    assert cells == ["<strong>South</strong>", "&lt;b&gt;x&lt;/b&gt;", "$2,430", "East", "", ""]
    css = " ".join(style.get_text() for style in soup.find_all("style"))
    for align in ("left", "center", "right"):
        assert f"text-align: {align}" in css


def test_a_table_row_wider_than_its_header_is_an_error() -> None:
    _error("## T\n\n| a | b |\n|---|---|\n| 1 | 2 | 3 |", r"<markdown>:5: this table row has 3 cells; the header has 2")


def test_user_text_is_escaped_as_everywhere_and_values_fill_it() -> None:
    deck = _deck("---\ntitle: <i>Q4</i>\n---\n## Revenue <b>{growth}</b>\n\nGrew **{growth}**\n\n"
                 "::: kpis\n<b>Units</b> | <i>5</i> | +1\n:::\n\n::: message\n<b>Up</b>\n:::", values={"growth": "12%"})
    soup = parse(bf.deck.to_html(deck))
    titles = [h.decode_contents() for h in soup.select(".bf-cover__title, .bf-slide__title, .bf-message__text")]
    assert titles == ["&lt;i&gt;Q4&lt;/i&gt;", "Revenue &lt;b&gt;12%&lt;/b&gt;", "&lt;b&gt;Up&lt;/b&gt;"]
    assert "<strong>12%</strong>" in str(soup)  # the text is Markdown, as in bf.Text
    assert not soup.select(".bf-bignumber b, .bf-bignumber i")
    # Raw HTML in the text passes through, as it does in bf.Text; titles and fields are escaped.
    assert parse(bf.deck.to_html(_deck("## A\n\n<b>bold</b>"))).select(".bf-slide b")


# ── directives ───────────────────────────────────────────────────────────────


def test_kpis_make_a_group_of_numbers_the_sign_giving_the_arrow() -> None:
    deck = _deck("## K\n\n::: kpis\nRevenue | $6,600 | -11.4%\nChurn | 3.1% | -0.4 pt (lower is better)\n"
                 "Orders | 130 |\nFlat | 5 | 0%\n:::")
    [group] = deck.slides[0].blocks
    assert isinstance(group, bf.Group) and group.columns == 4
    numbers = t.cast(list[bf.BigNumber], group.blocks)
    assert [(n.heading, n.value, n.change) for n in numbers] == [
        ("Revenue", "$6,600", "-11.4%"), ("Churn", "3.1%", "-0.4 pt"), ("Orders", "130", None), ("Flat", "5", "0%")]
    assert [(n.is_upward_change, n.is_positive_intent) for n in numbers] == [
        (False, False), (False, True), (None, None), (None, None)]


@pytest.mark.parametrize(("body", "match"), [
    ("Revenue | $6,600", r"<markdown>:4: a kpis line is 'label \| value \| change', three parts; this one has 2"),
    ("", r"<markdown>:3: '::: kpis' holds no number"),
])
def test_a_kpis_line_without_its_three_parts_says_which(body: str, match: str) -> None:
    _error(f"## K\n\n::: kpis\n{body}\n:::", match)


def test_a_number_is_a_big_number_and_its_line_of_context() -> None:
    deck = _deck("## Conversion\n\n::: number\nConversion\n12.4% | +1.2 pt\nTreatment against control.\n:::")
    number, context = deck.slides[0].blocks
    assert isinstance(number, bf.BigNumber) and (number.heading, number.value, number.change) == \
        ("Conversion", "12.4%", "+1.2 pt")
    assert number.is_upward_change and isinstance(context, bf.Text)
    assert "bf-slide--number" in bf.deck.to_html(deck)  # drawn extra-large
    _error("## C\n\n::: number\nConversion\n:::", r"<markdown>:3: '::: number' holds a label, then its value")


def test_message_agenda_and_closing_make_their_slides() -> None:
    deck = _deck("::: agenda\n:::\n\n# One\n\n::: agenda\ncurrent: 1\n:::\n\n::: message\nChurn drops 30%\n"
                 "12 weeks\n:::\n\n::: closing\nThanks\nNext step: a pilot\nteam@example.com\n:::")
    assert _kinds(deck) == ["Agenda", "Section", "Agenda", "KeyMessage", "Closing"]
    agenda, message, closing = deck.slides[2], deck.slides[3], deck.slides[4]
    assert isinstance(agenda, bf.deck.Agenda) and agenda.current == 1
    assert isinstance(message, bf.deck.KeyMessage)
    assert (message.message, message.note) == ("Churn drops 30%", "12 weeks")
    assert isinstance(closing, bf.deck.Closing)
    assert (closing.title, closing.note, closing.contact) == ("Thanks", "Next step: a pilot", "team@example.com")


def test_a_closing_without_lines_says_questions() -> None:
    closing = _deck("::: closing\n:::").slides[0]
    assert isinstance(closing, bf.deck.Closing) and closing.title == "Questions?"


@pytest.mark.parametrize(("markdown", "match"), [
    ("## A\n\n::: kpi\nx | 1 | 2\n:::", r"<markdown>:3: there is no directive '::: kpi'\. Did you mean 'kpis'"),
    ("## A\n\n::: kpis\nx | 1 | 2\n", r"<markdown>:3: '::: kpis' isn't closed"),
    ("::: message\none\ntwo\nthree\n:::", r"<markdown>:1: '::: message' holds one sentence"),
    ("::: agenda\nsoon\n:::", r"<markdown>:2: '::: agenda' holds nothing"),
    ("::: closing\nQ\na@b.c\nd@e.f\n:::", r"<markdown>:4: '::: closing' holds a title"),
    ("## A\n\n:::\n", r"<markdown>:3: a ':::' line opens a directive"),
])
def test_directive_errors_name_their_line(markdown: str, match: str) -> None:
    _error(markdown, match)


def test_a_slot_still_takes_a_block_from_python() -> None:
    deck = _deck("---\ntitle: Q4\n---\n## Trend\n\n::: block trend\nthe chart\n:::", blocks={"trend": bf.Text("x")})
    assert _kinds(deck) == ["Cover", "Slide"] and isinstance(deck.slides[1].blocks[0], bf.Text)


# ── validate ─────────────────────────────────────────────────────────────────


def _problems(tmp_path: Path, markdown: str) -> list[tuple[str, str, str]]:
    path = tmp_path / "q4.md"
    path.write_text(markdown, encoding="utf-8")
    return [(p.severity, p.code, p.path) for p in bf.validate(str(path))]


@pytest.mark.parametrize(("markdown", "expected"), [
    ("---\ncolours: dark\n---\n## A\n\nx", ("error", "unknown-key", "q4.md:2")),
    ("---\ntheme: bright\n---\n## A\n\nx", ("error", "invalid-value", "q4.md:2")),
    ("---\naccent: teal\n---\n## A\n\nx", ("error", "invalid-color", "q4.md:2")),
    ("## A\n\n::: kpi\n:::", ("error", "unknown-directive", "q4.md:3")),
    ("## A\n\n::: kpis\nRevenue\n:::", ("error", "invalid-markdown", "q4.md:4")),
    ("---\ntitle: Q4\nlogo: x.png\n---\n## A", ("error", "missing-file", "q4.md:3")),
    ("## A\n\n::: block trend\n:::", ("error", "unknown-ref", "q4.md:3")),
])
def test_validate_points_at_the_line(tmp_path: Path, markdown: str, expected: tuple[str, str, str]) -> None:
    assert _problems(tmp_path, markdown) == [expected]


def test_validate_points_a_decks_warning_at_its_line(tmp_path: Path) -> None:
    words = " ".join(["word"] * 400)
    found = _problems(tmp_path, f"## A\n\nx\n\n## Long\n\n{words}")
    assert found == [("warning", "long-slide", "q4.md:5")]  # the line its slide starts on


def test_the_command_line_says_where_and_fails_on_an_error(tmp_path: Path,
                                                            capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "q4.md"
    path.write_text("## A\n\n::: kpi\n:::", encoding="utf-8")
    assert main(["validate", str(path)]) == 1
    assert capsys.readouterr().out.startswith("error unknown-directive at q4.md:3: there is no directive")
    assert main(["validate", str(path), "--json"]) == 1
    assert '"path": "q4.md:3"' in capsys.readouterr().out
    assert main(["render", str(path)]) == 1
    assert "q4.md:3: there is no directive '::: kpi'" in capsys.readouterr().err
    assert not (tmp_path / "q4.html").exists()
    assert main(["render", str(tmp_path / "missing.md")]) == 1


# ── charts need their library (#317) ─────────────────────────────────────────


def test_chart_fences_are_found_with_their_kind_and_line_and_not_inside_code() -> None:
    from briefing._mdfile import chart_fences

    lines = ["## A", "```chart bar", "a, b", "```", "", "````markdown", "```chart line", "```", "````",
             "::: block x", "~~~chart", "~~~", ":::", "```python", "print(1)", "```"]
    assert chart_fences(lines) == [(2, "bar"), (11, "")]


@pytest.mark.parametrize(("output", "library", "article"), [("deck", "plotly", "a"), ("email", "matplotlib", "an")])
def test_a_missing_chart_library_names_itself_and_the_install_line(monkeypatch: pytest.MonkeyPatch, output: str,
                                                                    library: str, article: str) -> None:
    from briefing import _mdfile

    monkeypatch.setattr(_mdfile, "_installed", lambda module: False)
    document = _mdfile.read("## A\n\n```chart bar\na, b\n```\n\n```chart line\na, b\n```", _mdfile.DECK_KEYS, "test")
    with pytest.raises(_mdfile.MarkdownError) as caught:
        _mdfile.check_chart_library(document, output)
    assert caught.value.code == "missing-library" and caught.value.line == 3
    assert str(caught.value) == (f"<markdown>:3: this file's 2 charts need {library} to be drawn in {article} "
                                 f"{output}, and it isn't installed. Install it with: pip install \"briefing[charts]\"")
    _mdfile.check_chart_library(_mdfile.read("## A\n\nx", _mdfile.DECK_KEYS, "test"), output)  # no chart, no need
