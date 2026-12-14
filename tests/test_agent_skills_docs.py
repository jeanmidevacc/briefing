"""The docs section "briefing with agent skills" (#323) follows the code: every rule `validate` can
give is listed with its fix, the format page shows every key and directive live, and the worked
example still says what briefing says today."""
from __future__ import annotations

import re
import typing as t
from pathlib import Path

import pytest

from briefing._cli import main
from briefing._mdfile import DECK_KEYS, DIRECTIVES
from briefing._mdreference import ERRORS, RULES

DOCS = Path(__file__).resolve().parent.parent / "docs"
SECTION = DOCS / "agent-skills"
WORKED = SECTION / "worked-example"


def _load_gallery() -> t.Any:
    from tests.test_docs_gallery import gallery

    return gallery


def _part(page: str, start: str, end: str = "\n## ") -> str:
    """The text of *page* from *start* to the next *end*."""
    return page.split(start, 1)[1].split(end, 1)[0]


def _codes(table: str) -> list[str]:
    return re.findall(r"^\| `([a-z-]+)` \|", table, re.M)


@pytest.mark.parametrize("output", sorted(RULES))
def test_every_rule_of_an_output_is_listed_with_its_fix(output: str) -> None:
    page = (SECTION / "skills.md").read_text(encoding="utf-8")
    listed = _codes(_part(page, f"(briefing-{output}-rules)=\n"))
    assert sorted(listed) == sorted(RULES[output])  # each once, and nothing it can't give


def test_every_error_is_listed_with_its_fix() -> None:
    page = (SECTION / "skills.md").read_text(encoding="utf-8")
    table = _part(page, "## Errors, whatever")
    assert sorted(_codes(table)) == sorted(ERRORS)
    rows = [re.split(r"(?<!\\)\|", line)[1:-1] for line in table.splitlines() if line.startswith("| `")]
    assert all(len(cells) == 3 and all(c.strip() for c in cells) for cells in rows)  # what happened, what to do


def test_the_format_page_shows_every_key_and_directive_live() -> None:
    gallery = _load_gallery()
    live = [e.code for e in gallery.find_examples(DOCS) if e.source == "guides/markdown-deck.md"]
    live += [e.markdown for e in gallery.find_markdown_examples(DOCS) if e.source == "guides/markdown-deck.md"]
    text = "\n".join(live)
    assert [k for k in DECK_KEYS if not re.search(rf"^{k}:", text, re.M)] == []
    assert [d for d in DIRECTIVES if not re.search(rf"^::: {d}\b", text, re.M)] == []


def test_the_format_page_shows_one_file_as_the_three_outputs() -> None:
    gallery = _load_gallery()
    shown = [e.outputs for e in gallery.find_markdown_examples(DOCS) if e.source == "guides/markdown-deck.md"]
    assert ("deck", "report", "email") in shown


def _said(markdown: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> str:
    """What ``validate`` says of *markdown*, saved as ``deck.md`` as the run saved it."""
    deck = tmp_path / "deck.md"
    deck.write_text(markdown.read_text(encoding="utf-8"), encoding="utf-8")
    capsys.readouterr()
    main(["validate", str(deck)])
    return capsys.readouterr().out


@pytest.mark.parametrize(("draft", "said"), [("draft-1.md", "validate-1.txt"), ("deck.md", "validate-2.txt")])
def test_the_worked_example_says_what_validate_says_today(draft: str, said: str, tmp_path: Path,
                                                          capsys: pytest.CaptureFixture[str]) -> None:
    # nox -s docs-assets rebuilds these files from the run's drafts (docs/make_export_assets.py)
    assert (WORKED / said).read_text(encoding="utf-8") == _said(WORKED / draft, tmp_path, capsys)


def test_the_worked_example_is_one_run() -> None:
    first, final = ((WORKED / n).read_text(encoding="utf-8").splitlines() for n in ("draft-1.md", "deck.md"))
    changed = [(a, b) for a, b in zip(first, final, strict=True) if a != b]
    assert changed == [("3.2 hours |", "3.2 hours")]  # the one fix validate asked for, nothing else
    assert (WORKED / "deck.pdf").read_bytes().startswith(b"%PDF")
    notes = (WORKED / "notes.md").read_text(encoding="utf-8")
    reply = (WORKED / "reply.md").read_text(encoding="utf-8")
    assert "CSAT: 87%." in notes and "87%" not in "\n".join(final)  # a gap stays out of the deck...
    assert "**Satisfaction:**" in reply  # ...and is listed in the reply


def test_the_section_is_in_the_sidebar_in_order() -> None:
    index = (DOCS / "index.md").read_text(encoding="utf-8")
    toctree = _part(index, ":caption: briefing with agent skills\n", "```")
    pages = [line for line in toctree.splitlines() if line and not line.startswith(":")]
    assert pages == ["agent-skills/index", "guides/markdown-deck", "agent-skills/skills", "guides/build-a-skill",
                     "agent-skills/where-it-runs", "agent-skills/troubleshooting", "guides/sources"]
    for page in pages:
        assert (DOCS / f"{page}.md").is_file()
