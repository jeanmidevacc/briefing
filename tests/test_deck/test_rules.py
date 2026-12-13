"""The slide-layout guide's rules as validate warnings, each with its code (#316)."""
from __future__ import annotations

import typing as t
from pathlib import Path

import pytest

import briefing as bf
from briefing.deck._rules import MAX_ROWS, MAX_TITLE_WORDS, MAX_WORDS
from briefing.spec._diagnostic import CODES


def _found(*slides: bf.deck.Slide, **deck: t.Any) -> list[tuple[str, str]]:
    return [(d.code, d.path) for d in bf.validate(bf.deck.Deck(*slides, **deck)) if d.severity == "warning"]


def _words(n: int) -> str:
    return " ".join(["word"] * n)


def _table(rows: int) -> bf.Table:
    return bf.Table({"region": [f"r{i}" for i in range(rows)], "revenue": list(range(rows))})


@pytest.mark.parametrize("code", ["long-slide", "missing-source", "long-table", "long-title"])
def test_each_rule_has_a_warning_code_and_a_line_in_the_guide(code: str) -> None:
    assert CODES[code][0] == "warning"
    guide = (Path(__file__).resolve().parents[2] / "docs" / "guides" / "json.md").read_text(encoding="utf-8")
    assert f"| `{code}` | warning |" in guide


def test_a_slide_over_about_120_words() -> None:
    assert _found(bf.deck.Slide(_words(MAX_WORDS), title="Fine")) == []
    assert _found(bf.deck.Slide(_words(MAX_WORDS + 1), title="Long")) == [("long-slide", "/slides/0")]


def test_a_title_over_12_words() -> None:
    assert _found(bf.deck.Slide("x", title=_words(MAX_TITLE_WORDS))) == []
    assert _found(bf.deck.Slide("x", title=_words(MAX_TITLE_WORDS + 1))) == [("long-title", "/slides/0")]


def test_a_table_over_7_rows_on_a_slide() -> None:
    assert _found(bf.deck.Slide(_table(MAX_ROWS), title="T"), source="CRM") == []
    assert _found(bf.deck.Slide(_table(MAX_ROWS + 1), title="T"), source="CRM") == [("long-table", "/slides/0")]
    big = bf.DataTable({"a": list(range(20))})
    assert _found(bf.deck.Slide(big, title="T"), source="CRM") == [("long-table", "/slides/0")]
    styled = bf.Table(__import__("pandas").DataFrame({"a": range(9)}).style)  # a Styler counts its frame's rows
    assert _found(bf.deck.Slide(styled, title="T"), source="CRM") == [("long-table", "/slides/0")]


@pytest.mark.parametrize("block", [_table(2), bf.BigNumber("Revenue", "$6,600")], ids=["table", "numbers"])
def test_data_without_a_source_from_the_slide_or_the_deck(block: bf.Block) -> None:
    assert _found(bf.deck.Slide(block, title="Data")) == [("missing-source", "/slides/0")]
    assert _found(bf.deck.Slide(block, title="Data", source="CRM export")) == []
    assert _found(bf.deck.Slide(block, title="Data"), source="Sales sample") == []
    assert _found(bf.deck.Slide(bf.Group(block, bf.Text("x")), title="Inside a group")) == \
        [("missing-source", "/slides/0")]
    assert _found(bf.deck.Slide("Only words.", title="Text")) == []


def test_a_chart_without_a_source() -> None:
    go = pytest.importorskip("plotly.graph_objects")
    [problem] = [d for d in bf.validate(bf.deck.Deck(bf.deck.Slide(bf.Plot(go.Figure()), title="Trend")))
                 if d.severity == "warning"]
    assert problem.code == "missing-source" and "shows a chart but cites no source" in problem.message


def test_special_slides_need_no_source() -> None:
    assert _found(bf.deck.Cover("Q4"), bf.deck.KeyMessage("Churn drops 30%"), bf.deck.Closing()) == []


def test_a_markdown_files_warnings_point_at_their_slides_line(tmp_path: Path) -> None:
    rows = "\n".join(f"| r{i} | {i} |" for i in range(8))
    path = tmp_path / "q4.md"
    path.write_text(f"## {_words(13)}\n\nx\n\n## Regions\n\n| Region | N |\n|---|--:|\n{rows}\n\n"
                    "## Numbers\n\n::: kpis\nRevenue | $6,600 | -11.4%\n:::\n", encoding="utf-8")
    found = [(d.code, d.path) for d in bf.validate(str(path))]
    assert found == [("long-title", "q4.md:1"), ("long-table", "q4.md:5"), ("missing-source", "q4.md:5"),
                     ("missing-source", "q4.md:18")]
    path.write_text("---\nsource: CRM\n---\n## Numbers\n\n::: kpis\nRevenue | $6,600 | -11.4%\n:::\n",
                    encoding="utf-8")
    assert bf.validate(str(path)) == []  # the front matter's source counts
