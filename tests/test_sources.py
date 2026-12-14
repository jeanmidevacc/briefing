"""Guidelines for a source a skill transforms (#324): ``reference --source``, the guide page under
the same headings, and the ``source-notes`` skeleton."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from briefing import _cli
from briefing._mdfile import OUTPUTS
from briefing._mdreference import skill
from briefing._scaffold import SOURCE_TEMPLATE, list_templates
from briefing._sources import CHECKS, GUIDELINES, SKELETON, reference, skeleton

PAGE = (Path(__file__).resolve().parent.parent / "docs" / "guides" / "sources.md").read_text(encoding="utf-8")


def test_the_page_explains_each_guideline_under_its_heading_in_order() -> None:
    headings = re.findall(r"^## (.+)$", PAGE, re.M)
    assert headings[: len(GUIDELINES)] == [title for title, _ in GUIDELINES]


def test_the_page_lists_what_a_skill_checks() -> None:
    checks = PAGE.split("## What a skill does with it")[1]
    assert re.findall(r"^- (.+?)[;.]$", checks, re.M) == list(CHECKS)


def test_the_page_shows_the_skeleton_new_writes() -> None:
    assert "../../src/briefing/sources/notes.md" in PAGE
    assert f"--template {SOURCE_TEMPLATE}" in PAGE


def test_reference_source_is_short_and_holds_every_guideline_and_check(capsys: pytest.CaptureFixture[str]) -> None:
    assert _cli.main(["reference", "--source"]) == 0
    text = capsys.readouterr().out
    assert text == reference()
    assert len(text.splitlines()) <= 60
    for title, _ in GUIDELINES:
        assert f"**{title}.**" in text
    for check in CHECKS:
        assert f"- {check}" in text
    assert "**Never invent a number, a comparison or a source.**" in text


@pytest.mark.parametrize("output", OUTPUTS)
def test_each_skill_checks_its_source_and_never_invents(output: str) -> None:
    text = skill(output)
    assert "check it against `python -m briefing reference --source`" in text
    assert "**Never invent a number, a comparison or a source**" in text


def test_the_skeleton_has_every_part_a_skill_recognises() -> None:
    text = skeleton()
    for line in ("**For:**", "**To decide:**", "**Length:**"):
        assert line in text  # purpose first
    headings = re.findall(r"^## (.+)$", text, re.M)
    assert headings[0] == "Conclusion"
    for part in ("Decision", "Next steps", "Risks", "Asks", "Glossary"):
        assert part in headings
    assert text.count("Source: ") >= 2  # data with its source
    assert re.search(r"^\|.*\|$", text, re.M)  # data as data


def test_new_source_notes_writes_notes_md_alone(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    folder = tmp_path / "my-notes"
    assert _cli.main(["new", str(folder), "--template", SOURCE_TEMPLATE]) == 0
    assert [p.name for p in folder.iterdir()] == [SKELETON]
    assert (folder / SKELETON).read_text(encoding="utf-8") == skeleton()
    assert "reference --source" in capsys.readouterr().out
    assert _cli.main(["new", str(folder), "--template", SOURCE_TEMPLATE]) == 1  # there already
    assert _cli.main(["new", str(folder), "--template", SOURCE_TEMPLATE, "--title", "December", "--force"]) == 0
    assert (folder / SKELETON).read_text(encoding="utf-8").startswith("# December\n")


def test_source_notes_has_no_python_variant(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _cli.main(["new", str(tmp_path), "--template", SOURCE_TEMPLATE, "--python-only"]) == 1
    assert "--python-only" in capsys.readouterr().err


def test_new_list_lists_it_apart_from_the_templates() -> None:
    assert list_templates().splitlines()[-2:][0] == "Sources:"
    assert list_templates().splitlines()[-1].split()[0] == SOURCE_TEMPLATE
