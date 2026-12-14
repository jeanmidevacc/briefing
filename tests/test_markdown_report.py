"""One Markdown file as a report (#318): each row of #312 §5's mapping, `--as` over `output:`, and
the report's rules as `validate` warnings."""
from __future__ import annotations

import datetime as dt
import json
import typing as t
from pathlib import Path

import pytest

import briefing as bf
from briefing import _cli
from briefing._mdreport import MAX_TABLE_ROWS, is_label
from tests.banner_images import RED_SVG

ROOT = Path(__file__).resolve().parent.parent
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


def _report(markdown: str, **options: t.Any) -> bf.Briefing:
    return bf.from_markdown(markdown, **options)


def _blocks(markdown: str, **options: t.Any) -> list[t.Any]:
    return list(_report(markdown, **options).blocks)


def _texts(report: bf.Briefing) -> str:
    return "\n\n".join(b.content for b in report.blocks if isinstance(b, bf.Text))


def _warnings(tmp_path: Path, markdown: str) -> list[tuple[str, str]]:
    path = tmp_path / "r.md"
    path.write_text(markdown, encoding="utf-8")
    return [(p.code, p.path) for p in bf.validate(str(path))]


def _md(tmp_path: Path, markdown: str, name: str = "q4.md") -> Path:
    path = tmp_path / name
    path.write_text(markdown, encoding="utf-8")
    return path


# ── the mapping, row by row ──────────────────────────────────────────────────


def test_the_front_matter_makes_the_title_header_footer_and_theme(tmp_path: Path) -> None:
    (tmp_path / "logo.svg").write_bytes(RED_SVG)
    path = _md(tmp_path, "---\ntitle: Q4 review\nsubtitle: What's next\nby: Data team\ndate: 12 Dec 2026\n"
                         "logo: logo.svg\nfooter: Sales\ntheme: warm\n---\n## Revenue fell 11%\n\nx\n")
    report = bf.from_markdown(path)
    assert report.title == "Q4 review" and report.footer == "Sales"
    assert report.formatting == bf.Formatting.warm()
    assert report.header is not None
    assert (report.header.subtitle, report.header.author) == ("What's next", "Data team · 12 Dec 2026")
    assert report.header.logo_bytes is not None
    html = bf.stringify(report)
    assert "<title>Q4 review</title>" in html


def test_an_iso_date_is_the_data_as_of_date() -> None:
    report = _report("---\ntitle: Q4\ndate: 2026-12-12\n---\n## Revenue fell 11%\n\nx")
    assert report.header is not None and report.header.as_of == dt.date(2026, 12, 12)
    assert report.header.author is None


def test_save_s_name_wins_over_the_title() -> None:
    report = _report("---\ntitle: Q4\n---\n## Revenue fell 11%\n\nx")
    assert "<title>Mine</title>" in bf.stringify(report, name="Mine")
    assert "<title>Report</title>" in bf.stringify(bf.Briefing(bf.Text("x")))


def test_a_report_s_title_round_trips_through_json() -> None:
    report = bf.Briefing(bf.Text("x"), title="Q4 review")
    spec, _ = bf.to_spec(report)
    assert spec["title"] == "Q4 review"
    assert bf.from_spec(spec).title == "Q4 review"


def test_headings_and_prose_are_one_text_and_keep_their_names() -> None:
    [text] = _blocks("# Where we are\n\n## Revenue fell {pct} {#auto}\n\nAll regions.\n\n---\n\nAfter.",
                     values={"pct": "11%"})
    assert isinstance(text, bf.Text)
    assert text.content == "# Where we are\n\n## Revenue fell 11% {#auto}\n\nAll regions.\n\n---\n\nAfter."
    html = bf.stringify(bf.Briefing(text))
    assert 'id="revenue-fell-11"' in html and "<hr" in html


def test_with_pages_each_hash_heading_is_a_page() -> None:
    markdown = "---\npages: true\n---\n# Summary {#auto}\n\n## Revenue fell 11%\n\nx\n\n# Detail\n\ny"
    pages = _blocks(markdown)
    assert [type(p) for p in pages] == [bf.Page, bf.Page]
    assert [(p.title, p.name) for p in pages] == [("Summary", "summary"), ("Detail", None)]
    assert all(isinstance(p, bf.Text) for p in _blocks(markdown, pages=False))  # the option wins


@pytest.mark.parametrize(("markdown", "match"), [
    ("---\npages: true\n---\nBefore\n\n# Page\n\nx", r"<markdown>:4: with 'pages: true', the report starts"),
    ("---\npages: yes\n---\n# Page\n\nx", r"<markdown>:2: pages is true or false"),
    ("---\npages: true\n---\n# Empty\n\n# Full\n\nx", r"<markdown>:4: the page 'Empty' is empty"),
])
def test_pages_errors_say_where(markdown: str, match: str) -> None:
    with pytest.raises(bf.BriefingError, match=match):
        _report(markdown)


def test_numbers_stay_numbers() -> None:
    _, kpis, number, text = _blocks("## Revenue fell 11%\n\n::: kpis\nRevenue | $6,600 | -11.4%\nOrders | 130 |\n"
                                 ":::\n\n::: number\nConversion\n12.4% | +1.2 pt\nTreatment against control.\n:::")
    assert isinstance(kpis, bf.Group) and all(isinstance(b, bf.BigNumber) for b in kpis.blocks)
    assert isinstance(number, bf.BigNumber) and isinstance(text, bf.Text)


def test_a_message_is_a_callout() -> None:
    [_, alert] = _blocks("## Churn fell\n\n::: message\nChurn drops 30% after the redesign\n12 weeks\n:::")
    assert isinstance(alert, bf.Alert)
    assert (alert.title, alert.message) == ("Churn drops 30% after the redesign", "12 weeks")
    [_, alone] = _blocks("## Churn fell\n\n::: message\nChurn drops 30%\n:::")
    assert isinstance(alone, bf.Alert) and (alone.title, alone.message) == (None, "Churn drops 30%")


def test_agenda_and_closing_are_left_out_with_a_note(tmp_path: Path) -> None:
    markdown = "---\noutput: report\n---\n## Revenue fell 11%\n\nx\n\n::: agenda\n:::\n\n::: closing\nQuestions?\n:::\n"
    assert len(_blocks(markdown)) == 1
    assert _warnings(tmp_path, markdown) == [("left-out", "r.md:8"), ("left-out", "r.md:11")]


def test_takeaway_columns_and_compare_sit_side_by_side() -> None:
    table = "| Region | Dec |\n|---|--:|\n| South | $1,950 |\n"
    _, row = _blocks(f"## South fell most\n\n{table}\n::: takeaway\n- South fell most\n:::")
    assert isinstance(row, bf.Group) and (row.columns, row.widths) == (2, [2, 1])
    assert isinstance(row.blocks[0], bf.Table) and isinstance(row.blocks[1], bf.Card)
    _, columns = _blocks("## Two views agree\n\n::: columns\nLeft\n+++\nRight\n:::")
    assert isinstance(columns, bf.Group) and columns.columns == 2
    _, compare = _blocks("## Buy wins\n\n::: compare\n### Build\nSlow\n### Buy\nFast\n:::")
    assert isinstance(compare, bf.Group) and all(isinstance(b, bf.Card) for b in compare.blocks)


def test_a_takeaway_after_text_is_an_error() -> None:
    with pytest.raises(bf.BriefingError, match=r"<markdown>:5: '::: takeaway' goes right after a chart or a table"):
        _report("## South fell most\n\nSome text.\n\n::: takeaway\n- x\n:::")


def test_steps_and_timeline_are_drawn() -> None:
    _, steps, timeline = _blocks("## The rollout is on track\n\n::: steps\n- Plan\n- Build *\n- Ship\n:::\n\n"
                                 "::: timeline\nQ1: Pilot\nQ2: Launch\nnow: Q1\n:::")
    assert isinstance(steps, bf.Steps) and isinstance(timeline, bf.Timeline)


def test_charts_tables_and_pictures(tmp_path: Path) -> None:
    pytest.importorskip("plotly")
    (tmp_path / "map.svg").write_bytes(RED_SVG)
    path = _md(tmp_path, "## Sales grew in every region\n\n```chart bar\nregion, sales\nNorth, 3\nSouth, 5\n```\n\n"
                         "| Region | Sales |\n|---|--:|\n| North | 3 |\n\n![The regions](map.svg)\n")
    _, plot, table, image = bf.from_markdown(path).blocks
    assert isinstance(plot, bf.Plot) and isinstance(table, bf.Table) and isinstance(image, bf.Image)


def test_a_source_captions_its_section_s_charts_and_tables() -> None:
    table = "| Region | Dec |\n|---|--:|\n| South | $1,950 |\n"
    blocks = _blocks(f"---\nsource: Sales sample\n---\n## South fell most\n\n{table}\nSource: The ledger\n\n"
                     f"## East fell least\n\n{table}")
    first, second = (b for b in blocks if isinstance(b, bf.Table))
    assert (first.caption, second.caption) == ("Source: The ledger", "Source: Sales sample")


def test_a_slot_holds_blocks_not_slides() -> None:
    assert isinstance(_blocks("## x is y\n\n::: block n\n:::", blocks={"n": bf.BigNumber("N", 1)})[1], bf.BigNumber)
    with pytest.raises(bf.BriefingError, match="a report has no slides"):
        _report("## x is y\n\n::: block n\n:::", blocks={"n": bf.deck.Slide("x")})


def test_python_options_win_over_the_front_matter() -> None:
    report = _report("---\ntitle: Q4\nfooter: Team\ntheme: warm\n---\n## Revenue fell\n\nx", footer="Mine",
                     title="Mine too", formatting="ocean")
    assert (report.footer, report.title, report.formatting) == ("Mine", "Mine too", bf.Formatting.ocean())


# ── --as and output: ─────────────────────────────────────────────────────────


@pytest.mark.parametrize(("front", "made_as", "expected"), [
    ("", None, "deck"),
    ("output: report\n", None, "report"),
    ("output: report\n", "deck", "deck"),
    ("", "report", "report"),
])
def test_as_wins_over_output(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
                             front: str, made_as: str | None, expected: str) -> None:
    monkeypatch.chdir(tmp_path)
    _md(tmp_path, f"---\ntitle: Q4\n{front}---\n## Revenue fell 11%\n\nx\n")
    assert _cli.main(["render", "q4.md", *(["--as", made_as] if made_as else [])]) == 0
    html = (tmp_path / "q4.html").read_text(encoding="utf-8")
    assert ("data-bf-deck" in html) == (expected == "deck")


def test_output_takes_three_values(tmp_path: Path) -> None:
    assert _warnings(tmp_path, "---\noutput: slides\n---\n## A\n\nx") == [("invalid-value", "r.md:2")]


def test_as_is_for_markdown_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                  capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "r.json").write_text(json.dumps({"briefing": 1, "blocks": [{"type": "Text", "text": "x"}]}))
    for command in ("render", "validate"):
        assert _cli.main([command, "r.json", "--as", "report"]) == 1
        assert "--as picks what a Markdown file makes" in capsys.readouterr().err


def test_validate_as_report_checks_the_report_s_rules(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                      capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.chdir(tmp_path)
    _md(tmp_path, "## Overview\n\nx\n")
    assert _cli.main(["validate", "q4.md", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == []  # a deck: no report rule
    assert _cli.main(["validate", "q4.md", "--as", "report", "--json"]) == 0
    assert {p["code"] for p in json.loads(capsys.readouterr().out)} == {"label-heading", "answer-first"}


# ── the report's rules ───────────────────────────────────────────────────────

_REPORT = "---\noutput: report\n---\n"


@pytest.mark.parametrize(("body", "expected"), [
    ("## Revenue fell 11% in December\n\nAll regions fell.", []),
    ("## Overview\n\n::: kpis\nRevenue | $6,600 | -11%\n:::", [("label-heading", "r.md:4")]),
    ("::: message\nChurn fell 30%\n:::\n\n## Churn fell after the redesign\n\nx", []),
    ("Some context first.\n\n## Revenue fell 11%\n\nx", [("answer-first", "r.md:4")]),
    ("## Overview\n\nSome context first.", [("label-heading", "r.md:4"), ("answer-first", "r.md:6")]),
])
def test_the_answer_comes_first(tmp_path: Path, body: str, expected: list[tuple[str, str]]) -> None:
    assert _warnings(tmp_path, _REPORT + body) == expected


@pytest.mark.parametrize(("title", "label"), [
    ("Overview", True), ("Revenue", True), ("Key metrics", True), ("Next steps", True), ("Every run", True),
    ("Revenue fell 11% in December", False), ("Q4", False), ("South fell more than any other region", False),
])
def test_a_label_names_a_topic(title: str, label: bool) -> None:
    assert is_label(title) is label


def test_a_chart_or_table_needs_a_source(tmp_path: Path) -> None:
    table = "| Region | Dec |\n|---|--:|\n| South | $1,950 |\n"
    assert _warnings(tmp_path, f"{_REPORT}## South fell most\n\n{table}") == [("missing-source", "r.md:6")]
    assert _warnings(tmp_path, f"{_REPORT}## South fell most\n\n{table}\nSource: Ledger\n") == []
    assert _warnings(tmp_path, f"---\noutput: report\nsource: Ledger\n---\n## South fell most\n\n{table}") == []


def test_a_long_table_should_be_a_data_table(tmp_path: Path) -> None:
    rows = "".join(f"| R{i} | {i} |\n" for i in range(MAX_TABLE_ROWS + 1))
    found = _warnings(tmp_path, f"{_REPORT}## R20 leads\n\n| Region | Dec |\n|---|--:|\n{rows}\nSource: Ledger\n")
    assert found == [("long-table", "r.md:6")]
    rows = "".join(f"| R{i} | {i} |\n" for i in range(MAX_TABLE_ROWS))
    assert _warnings(tmp_path, f"{_REPORT}## R19 leads\n\n| Region | Dec |\n|---|--:|\n{rows}\nSource: Ledger\n") == []


@pytest.mark.parametrize("code", ["answer-first", "label-heading", "left-out", "missing-source", "long-table"])
def test_each_rule_has_a_code_and_docs(code: str) -> None:
    from briefing.spec._diagnostic import CODES

    assert CODES[code][0] == "warning"
    guide = (ROOT / "docs" / "agent-skills" / "skills.md").read_text(encoding="utf-8")  # with its fix (#323)
    assert f"| `{code}` |" in guide
    assert f"| `{code}` |" in (ROOT / "docs" / "guides" / "json.md").read_text(encoding="utf-8")


# ── the same file, every output ──────────────────────────────────────────────


@pytest.mark.parametrize("made_as", ["deck", "report"])
def test_the_example_renders_with_no_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                           capsys: pytest.CaptureFixture[str], made_as: str) -> None:
    pytest.importorskip("plotly")
    monkeypatch.chdir(tmp_path)
    _md(tmp_path, EXAMPLE)
    assert _cli.main(["validate", "q4.md", "--as", made_as, "--json"]) == 0
    problems = json.loads(capsys.readouterr().out)
    assert all(p["severity"] == "warning" for p in problems)
    if made_as == "report":
        assert [(p["code"], p["path"]) for p in problems] == [("left-out", "q4.md:46")]
    assert _cli.main(["render", "q4.md", "--as", made_as, "-o", f"{made_as}.html"]) == 0
    assert (tmp_path / f"{made_as}.html").stat().st_size > 0
