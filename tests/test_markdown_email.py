"""One Markdown file as an email (#319): each row of #312 §5's mapping, `--as` over `output:`, and
the email's rules as `validate` warnings."""
from __future__ import annotations

import json
import typing as t
from email import message_from_bytes
from pathlib import Path

import pytest

import briefing as bf
from briefing import _cli
from briefing._mdreport import MAX_EMAIL_WORDS, MAX_SUBJECT
from briefing.email import _frame
from tests.banner_images import RED_SVG
from tests.test_markdown_report import EXAMPLE

ROOT = Path(__file__).resolve().parent.parent
_LINK = "https://example.com/q4.html"


def _digest(markdown: str, **options: t.Any) -> bf.email.Digest:
    return bf.email.from_markdown(markdown, **options)


def _blocks(markdown: str, **options: t.Any) -> list[t.Any]:
    return list(_digest(markdown, **options).blocks)


def _warnings(tmp_path: Path, markdown: str) -> list[tuple[str, str]]:
    path = tmp_path / "e.md"
    path.write_text(markdown, encoding="utf-8")
    return [(p.code, p.path) for p in bf.validate(str(path))]


_EMAIL = f"---\noutput: email\nlink: {_LINK}\n---\n"


# ── the mapping, row by row ──────────────────────────────────────────────────


def test_the_front_matter_is_the_first_heading_and_the_subject() -> None:
    digest = _digest(f"---\ntitle: Q4 review\nsubtitle: What's next\nby: Data team\nlink: {_LINK}\nfooter: Sales\n"
                     "theme: warm\n---\n## Revenue fell 11%\n\nx")
    first = digest.blocks[0]
    assert isinstance(first, bf.Text) and first.content == "# Q4 review\n\nWhat's next\n\n*Data team*"
    assert (digest.subject, digest.link, digest.footer) == ("Q4 review", _LINK, "Sales")
    assert digest.formatting == bf.Formatting.warm()
    message = bf.email.to_message(digest)
    assert message["Subject"] == "Q4 review"
    assert "<title>Q4 review</title>" in bf.email.to_preview(digest)


def test_python_options_win_over_the_front_matter() -> None:
    digest = _digest(f"---\nlink: {_LINK}\nfooter: Team\n---\nx", link="https://example.com/mine", footer="Mine")
    assert (digest.link, digest.footer) == ("https://example.com/mine", "Mine")


def test_headings_prose_and_rules_are_text() -> None:
    [text] = _blocks("# Where we are\n\n## Revenue fell 11%\n\nAll regions.\n\n---\n\nAfter.")
    assert isinstance(text, bf.Text)
    assert text.content == "# Where we are\n\n## Revenue fell 11%\n\nAll regions.\n\n---\n\nAfter."


def test_numbers_stay_numbers_and_a_message_is_a_short_paragraph() -> None:
    _, kpis, number, message = _blocks("## Revenue fell\n\n::: kpis\nRevenue | $6,600 | -11.4%\nOrders | 130 |\n"
                                       ":::\n\n::: number\nConversion\n12.4% | +1.2 pt\n:::\n\n"
                                       "::: message\nChurn drops 30%\n12 weeks\n:::")
    assert isinstance(kpis, bf.Group) and all(isinstance(b, bf.BigNumber) for b in kpis.blocks)
    assert isinstance(number, bf.BigNumber)
    assert isinstance(message, bf.Text) and message.content == "**Churn drops 30%**\n\n12 weeks"


def test_layouts_set_their_parts_one_after_another() -> None:
    table = "| Region | Dec |\n|---|--:|\n| South | $1,950 |\n"
    blocks = _blocks(f"## South fell most\n\n{table}\n::: takeaway Why\n- South fell most\n:::\n\n"
                     "::: compare\n### Build\nSlow\n### Buy\nFast\n:::")
    kinds = [type(b).__name__ for b in blocks]
    assert kinds == ["Text", "Table", "Text", "Text", "Text", "Text", "Text", "Text"]
    assert [b.content for b in blocks[2:]] == ["**Why**", "- South fell most", "**Build**", "Slow", "**Buy**", "Fast"]
    assert not any(isinstance(b, bf.Group) for b in blocks)


def test_what_an_email_can_t_show_is_left_out_with_a_note(tmp_path: Path) -> None:
    (tmp_path / "map.svg").write_bytes(RED_SVG)
    markdown = (f"{_EMAIL}## Revenue fell 11%\n\nx\n\n::: steps\n- Plan\n- Ship\n:::\n\n::: timeline\nQ1: Pilot\n"
                ":::\n\n![The map](map.svg)\n\n::: agenda\n:::\n\n::: closing\nQuestions?\n:::\n")
    path = tmp_path / "e.md"
    path.write_text(markdown, encoding="utf-8")
    assert [type(b).__name__ for b in bf.email.from_markdown(path).blocks] == ["Text"]
    assert [(p.code, p.path) for p in bf.validate(str(path))] == [
        ("left-out", "e.md:9"), ("left-out", "e.md:14"), ("left-out", "e.md:18"), ("left-out", "e.md:20"),
        ("left-out", "e.md:23")]


def test_a_chart_is_a_matplotlib_picture(tmp_path: Path) -> None:
    pytest.importorskip("matplotlib")
    _, plot = _blocks("## Nov was best\n\n```chart bar\nmonth, revenue\nOct, 5020\nNov, 7380\nhighlight: Nov\n```")
    assert isinstance(plot, bf.Plot) and type(plot.figure).__module__.startswith("matplotlib")
    _, pictures = bf.email.to_html(bf.email.Digest(plot))
    assert len(pictures) == 1 and pictures[0].png.startswith(b"\x89PNG")


def test_a_long_table_is_cut_to_thirty_rows(tmp_path: Path) -> None:
    rows = "".join(f"| R{i} | {i} |\n" for i in range(bf.email.MAX_TABLE_ROWS + 5))
    markdown = f"{_EMAIL}## R34 leads\n\n| Region | Dec |\n|---|--:|\n{rows}"
    _, table, note = _blocks(markdown)
    assert isinstance(table, bf.Table) and len(_frame(table)) == bf.email.MAX_TABLE_ROWS
    assert isinstance(note, bf.Text) and note.content.startswith("First 30 of 35 rows")
    assert _warnings(tmp_path, markdown) == [("long-table", "e.md:7")]


def test_a_source_captions_the_charts_and_tables() -> None:
    table = "| Region | Dec |\n|---|--:|\n| South | $1,950 |\n"
    _, captioned = _blocks(f"---\nsource: Ledger\n---\n## South fell most\n\n{table}")
    assert captioned.caption == "Source: Ledger"


def test_a_slot_holds_only_what_an_email_shows() -> None:
    import pandas as pd

    _, table = _blocks("## x is y\n\n::: block t\n:::", blocks={"t": pd.DataFrame({"a": [1]})})
    assert isinstance(table, bf.Table)
    with pytest.raises(bf.BriefingError, match=r"<markdown>:3: .*an email can't show a DataTable"):
        _blocks("## x is y\n\n::: block t\n:::", blocks={"t": bf.DataTable(pd.DataFrame({"a": [1]}))})


# ── --as and output: ─────────────────────────────────────────────────────────


@pytest.mark.parametrize(("front", "made_as", "email"), [
    ("output: email\n", None, True),
    ("output: email\n", "deck", False),
    ("", "email", True),
])
def test_as_wins_over_output(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
                             front: str, made_as: str | None, email: bool) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "q4.md").write_text(f"---\ntitle: Q4\n{front}---\n## Revenue fell 11%\n\nx\n", encoding="utf-8")
    assert _cli.main(["render", "q4.md", *(["--as", made_as] if made_as else [])]) == 0
    assert (tmp_path / "q4.eml").exists() is email
    if email:
        message = message_from_bytes((tmp_path / "q4.eml").read_bytes())
        assert message["Subject"] == "Q4"


# ── the email's rules ────────────────────────────────────────────────────────


def test_an_email_links_to_the_full_report(tmp_path: Path) -> None:
    assert _warnings(tmp_path, "---\noutput: email\ntitle: Q4\n---\n## Revenue fell\n\nx") == \
        [("missing-link", "e.md:3")]
    assert _warnings(tmp_path, f"{_EMAIL}## Revenue fell\n\nx") == []


def test_a_subject_fits_a_mail_app(tmp_path: Path) -> None:
    long = "Revenue " * (MAX_SUBJECT // 8 + 1)
    assert _warnings(tmp_path, f"---\noutput: email\nlink: {_LINK}\ntitle: {long.strip()}\n---\nx") == \
        [("long-subject", "e.md:4")]


def test_an_email_is_short(tmp_path: Path) -> None:
    words = " ".join(["word"] * (MAX_EMAIL_WORDS + 1))
    assert _warnings(tmp_path, f"{_EMAIL}## Revenue fell\n\n{words}") == [("long-email", "e.md:1")]
    assert _warnings(tmp_path, f"{_EMAIL}{' '.join(['word'] * (MAX_EMAIL_WORDS - 4))}") == []


def test_the_report_s_rules_aren_t_an_email_s(tmp_path: Path) -> None:
    table = "| Region | Dec |\n|---|--:|\n| South | $1,950 |\n"
    assert _warnings(tmp_path, f"{_EMAIL}Context first.\n\n## Overview\n\n{table}") == []


@pytest.mark.parametrize("code", ["long-email", "missing-link", "long-subject", "left-out", "long-table"])
def test_each_rule_has_a_code_and_docs(code: str) -> None:
    from briefing.spec._diagnostic import CODES

    assert CODES[code][0] == "warning"
    guide = (ROOT / "docs" / "agent-skills" / "skills.md").read_text(encoding="utf-8")  # with its fix (#323)
    assert f"| `{code}` |" in guide
    assert f"| `{code}` |" in (ROOT / "docs" / "guides" / "json.md").read_text(encoding="utf-8")


# ── the same file, every output ──────────────────────────────────────────────


def test_the_example_renders_as_an_email_with_no_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                       capsys: pytest.CaptureFixture[str]) -> None:
    pytest.importorskip("matplotlib")
    monkeypatch.chdir(tmp_path)
    (tmp_path / "q4.md").write_text(EXAMPLE, encoding="utf-8")
    assert _cli.main(["validate", "q4.md", "--as", "email", "--json"]) == 0
    problems = json.loads(capsys.readouterr().out)
    assert [(p["code"], p["path"]) for p in problems] == [("missing-link", "q4.md:2"), ("left-out", "q4.md:46")]
    assert _cli.main(["render", "q4.md", "--as", "email"]) == 0
    assert (tmp_path / "q4.html").stat().st_size > 0 and (tmp_path / "q4.eml").stat().st_size > 0
