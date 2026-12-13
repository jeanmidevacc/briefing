"""bf.deck.from_markdown (#284): a deck written in Markdown, with Python supplying values and blocks."""
from __future__ import annotations

import warnings
from pathlib import Path

import pandas as pd
import pytest

import briefing as bf
from briefing.blocks.text import Text
from tests.banner_images import RED_SVG


def _text(block: bf.Block) -> str:
    assert isinstance(block, Text)
    return block.content


def _shape(deck: bf.deck.Deck) -> list[tuple[str, str | None, str | None, list[str]]]:
    return [(type(s).__name__, s.title, s.name, [type(b).__name__ for b in s.blocks]) for s in deck.slides]


def test_a_level_one_heading_makes_a_section_slide() -> None:
    deck = bf.deck.from_markdown("# Where we are {#where}\n\n## Revenue\n\nUp.")
    assert _shape(deck) == [("Section", "Where we are", "where", []), ("Slide", "Revenue", None, ["Text"])]
    assert isinstance(deck.slides[0], bf.deck.Section)


def test_a_level_two_heading_starts_a_slide_and_names_it() -> None:
    deck = bf.deck.from_markdown("## Revenue {#revenue}\n\nUp.\n\n## Costs {#auto}\n\nDown.\n\n## Plan\n\nHire.")
    assert _shape(deck) == [
        ("Slide", "Revenue", "revenue", ["Text"]),
        ("Slide", "Costs", "costs", ["Text"]),
        ("Slide", "Plan", None, ["Text"]),
    ]
    assert _text(deck.slides[0].blocks[0]) == "Up."


def test_a_break_starts_a_slide_that_keeps_the_title() -> None:
    deck = bf.deck.from_markdown("## Revenue\n\nFirst.\n\n---\n\nSecond.")
    assert _shape(deck) == [("Slide", "Revenue", None, ["Text"]), ("Slide", "Revenue", None, ["Text"])]
    assert [_text(s.blocks[0]) for s in deck.slides] == ["First.", "Second."]


def test_headings_and_breaks_in_code_stay_code() -> None:
    deck = bf.deck.from_markdown("## Setup\n\n```bash\n# a comment\n---\n```")
    assert len(deck.slides) == 1
    assert "# a comment\n---" in _text(deck.slides[0].blocks[0])


def test_slots_put_their_blocks_on_the_current_slide() -> None:
    deck = bf.deck.from_markdown(
        "## Revenue\n\nGrew {growth:.0%}.\n\n::: block kpis\n[two numbers]\n:::\n\nThat's all.",
        values={"growth": 0.12},
        blocks={"kpis": [bf.BigNumber("Revenue", 4.2), bf.BigNumber("Margin", "31%")]},
    )
    assert _shape(deck) == [("Slide", "Revenue", None, ["Text", "BigNumber", "BigNumber", "Text"])]
    assert _text(deck.slides[0].blocks[0]) == "Grew 12\\%."


def test_a_dataframe_in_a_slot_is_a_datatable_as_in_a_report() -> None:
    deck = bf.deck.from_markdown("## Data\n\n::: block rows\n:::", blocks={"rows": pd.DataFrame({"a": [1]})})
    assert _shape(deck) == [("Slide", "Data", None, ["DataTable"])]


def test_a_banner_in_the_first_slot_is_the_title_slide() -> None:
    banner = bf.Banner("# Q3 review", image=RED_SVG)
    deck = bf.deck.from_markdown("::: block cover\n:::\n\n## Summary\n\nUp.", blocks={"cover": banner})
    assert _shape(deck) == [("Slide", None, None, ["Banner"]), ("Slide", "Summary", None, ["Text"])]
    assert deck.slides[0].blocks[0] is banner


def test_a_banner_after_prose_stays_on_its_slide() -> None:
    banner = bf.Banner("# Later", image=RED_SVG)
    deck = bf.deck.from_markdown("## Intro\n\nHello.\n\n::: block b\n:::", blocks={"b": banner})
    assert _shape(deck) == [("Slide", "Intro", None, ["Text", "Banner"])]


def test_a_slide_in_a_slot_becomes_that_slide() -> None:
    cover = bf.deck.Cover("Q3 review", subtitle="Sales", name="cover")
    message = bf.deck.KeyMessage("Revenue grew in every region.")
    deck = bf.deck.from_markdown(
        "::: block cover\n:::\n\n## Revenue\n\nUp.\n\n::: block message\n:::\n\nAfter.",
        blocks={"cover": cover, "message": message},
    )
    assert [type(s).__name__ for s in deck.slides] == ["Cover", "Slide", "KeyMessage", "Slide"]
    assert deck.slides[0] is cover and deck.slides[2] is message
    assert _shape(deck)[3] == ("Slide", "Revenue", None, ["Text"])  # prose after it keeps the title


def test_a_named_slide_in_a_slot_keeps_its_name_from_a_heading() -> None:
    deck = bf.deck.from_markdown("::: block s\n:::\n\n## Summary {#summary}\n\nUp.",
                                 blocks={"s": bf.deck.Slide(bf.Text("x"), name="summary")})
    assert [s.name for s in deck.slides] == ["summary", "summary-2"]


def test_the_footer_and_the_source_are_the_decks() -> None:
    deck = bf.deck.from_markdown("## A\n\nx", footer="Sales analytics", source="Sales sample")
    assert (deck.footer, deck.source) == ("Sales analytics", "Sales sample")


def test_it_reads_a_file(tmp_path: Path) -> None:
    path = tmp_path / "deck.md"
    path.write_text("## From a file\n\nYes.", encoding="utf-8")
    assert _shape(bf.deck.from_markdown(path)) == [("Slide", "From a file", None, ["Text"])]
    assert _shape(bf.deck.from_markdown(str(path))) == [("Slide", "From a file", None, ["Text"])]


def test_it_gives_no_experimental_warning() -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        bf.deck.from_markdown("## A\n\nx")


@pytest.mark.parametrize(("markdown", "options", "match"), [
    ("## A\n\n{missing}", {}, r"<markdown>:3: no value for \{missing\}"),
    ("## A\n\n::: block kpis\n:::", {}, r"<markdown>:3: no block for the slot 'kpis'"),
    ("## A\n\n::: block kpis\n", {"blocks": {"kpis": bf.Text("x")}}, r"<markdown>:3: the slot 'kpis' isn't closed"),
    ("## A", {"blocks": {"kpis": bf.Text("x")}}, r"bf.deck.from_markdown: blocks \['kpis'\] have no slot"),
    ("## A\n\n::: block a\n:::", {"blocks": {"a": 3}}, r"<markdown>:3: the block for the slot 'a'"),
    ("\n\n", {}, r"<markdown>: the deck is empty"),
    ("/no/such/deck.md", {}, r"bf.deck.from_markdown: file not found"),
])
def test_errors_say_where(markdown: str, options: dict[str, object], match: str) -> None:
    with pytest.raises(bf.BriefingError, match=match):
        bf.deck.from_markdown(markdown, **options)  # type: ignore[arg-type]


def test_it_renders_the_same_html_as_the_deck_written_in_python() -> None:
    fig: dict[str, object] = {"data": [], "layout": {}}
    markdown = """
::: block cover
:::

# Results {#results}

## Revenue {#revenue}

Revenue grew {growth}, to {revenue}.

::: block trend
[the monthly chart]
:::

---

Every region grew.

::: block closing
:::
"""
    cover, closing = bf.deck.Cover("Q3 review", subtitle="Sales"), bf.deck.Closing()
    trend = bf.Plot(fig)
    from_markdown = bf.deck.from_markdown(
        markdown, values={"growth": "a lot", "revenue": "4 million"},
        blocks={"cover": cover, "trend": trend, "closing": closing}, footer="Sales analytics",
    )
    by_hand = bf.deck.Deck(
        cover,
        bf.deck.Section("Results", name="results"),
        bf.deck.Slide(bf.Text("Revenue grew a lot, to 4 million."), trend, title="Revenue", name="revenue"),
        bf.deck.Slide(bf.Text("Every region grew."), title="Revenue"),
        closing,
        footer="Sales analytics",
    )
    assert bf.deck.to_html(from_markdown, name="Q3") == bf.deck.to_html(by_hand, name="Q3")
