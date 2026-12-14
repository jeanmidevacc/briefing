"""The Markdown format's reference (#321): one per output, short, complete and true.

Its lists come from the code; these tests check that it names everything the code reads, that each
rule it lists is one ``validate`` gives for that output (and no other), and that its examples are
files that validate with no problem.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from briefing import _cli
from briefing._mdchart import KEYS as CHART_KEYS
from briefing._mdchart import KINDS as CHART_KINDS
from briefing._mdfile import DECK_KEYS, DIRECTIVES, OUTPUTS, validate_file
from briefing._mdreference import ERRORS, KEYS_FOR, RULES, example, reference
from briefing.spec._diagnostic import CODES

#: A skill reads the reference every time: about 300 lines at most (#312 §3).
MAX_LINES = 300


def _write(folder: Path, text: str, name: str = "file.md") -> Path:
    path = folder / name
    path.write_text(text, encoding="utf-8")
    return path


def _codes(path: Path, output: str) -> set[str]:
    return {problem.code for problem in validate_file(path, output=output)}


@pytest.mark.parametrize("output", OUTPUTS)
def test_each_output_s_reference_is_short_enough_to_read_every_time(output: str) -> None:
    assert len(reference(output).splitlines()) <= MAX_LINES


@pytest.mark.parametrize("output", OUTPUTS)
def test_it_names_every_directive_chart_kind_and_chart_key(output: str) -> None:
    text = reference(output)
    for name in DIRECTIVES:
        if name != "block":  # a slot filled from Python, which a file made without Python can't use
            assert f"`::: {name}`" in text, name
    for kind in CHART_KINDS:
        assert f"- `{kind}`:" in text, kind
    for key in CHART_KEYS:
        assert f"- `{key}:`" in text, key


@pytest.mark.parametrize("output", OUTPUTS)
def test_it_names_the_front_matter_keys_its_output_reads(output: str) -> None:
    text = reference(output)
    for key in KEYS_FOR[output]:
        assert f"- `{key}`:" in text, key
    for key in set(DECK_KEYS) - set(KEYS_FOR[output]):
        assert f"- `{key}`:" not in text, f"{key} does nothing in {output}"


def test_every_front_matter_key_belongs_to_an_output() -> None:
    assert set(DECK_KEYS) == {key for keys in KEYS_FOR.values() for key in keys}


@pytest.mark.parametrize("output", OUTPUTS)
def test_it_lists_its_output_s_rules_and_the_errors_with_their_meaning(output: str) -> None:
    text = reference(output)
    for code in (*RULES[output], *ERRORS):
        assert f"- `{code}`: {CODES[code][1]}" in text, code
    for code in {c for rules in RULES.values() for c in rules} - set(RULES[output]):
        assert f"- `{code}`:" not in text, f"{code} isn't a rule of {output}"


#: A file that breaks every rule of one output.
_BREAKS = {
    "deck": """---
title: Q4
---

## Revenue fell in December in every one of our regions, all four, as every year

{words}

## Twelve months

| Month | Revenue |
|---|---:|
{rows8}
""",
    "report": """---
title: Q4
---

It was a quarter.

## Revenue

| Month | Revenue |
|---|---:|
{rows21}

::: closing
Questions?
:::
""",
    "email": """---
title: December revenue fell eleven percent, as it does in every single year
---

{words}

::: steps
- One
- Two
:::

| Month | Revenue |
|---|---:|
{rows31}
""",
}


def _breaks(output: str) -> str:
    rows = {f"rows{n}": "\n".join(f"| M{i} | {i} |" for i in range(n)) for n in (8, 21, 31)}
    return _BREAKS[output].format(words=" ".join(["word"] * 210), **rows)


@pytest.mark.parametrize("output", OUTPUTS)
def test_the_rules_it_lists_are_the_warnings_validate_gives_that_output(output: str, tmp_path: Path) -> None:
    found = _codes(_write(tmp_path, _breaks(output)), output)
    assert found == set(RULES[output])


@pytest.mark.parametrize("made", OUTPUTS)
@pytest.mark.parametrize("output", OUTPUTS)
def test_no_output_warns_beyond_its_rules(made: str, output: str, tmp_path: Path) -> None:
    """Every rule-breaking file, made as every output: the warnings stay within its rules."""
    found = _codes(_write(tmp_path, _breaks(made)), output)
    assert found <= set(RULES[output]), found - set(RULES[output])


@pytest.mark.parametrize("output", OUTPUTS)
def test_its_example_validates_with_no_problem_and_renders(output: str, tmp_path: Path) -> None:
    text = reference(output)
    assert text.rstrip().endswith("````")
    assert example(output) in text
    path = _write(tmp_path, example(output))
    assert validate_file(path) == []  # its front matter says output: <output>
    assert _cli.main(["render", str(path)]) == 0
    made = {"deck": ["file.html"], "report": ["file.html"], "email": ["file.eml", "file.html"]}[output]
    assert sorted(p.name for p in tmp_path.iterdir() if p.suffix != ".md") == made


@pytest.mark.parametrize("output", OUTPUTS)
def test_each_markdown_snippet_in_it_reads(output: str, tmp_path: Path) -> None:
    """The snippets (numbers, layouts, a chart) are parts of a file: in one, they read with no error."""
    text = reference(output).split("## A complete example")[0]
    snippets = re.findall(r"^(`{3,4})markdown\n(.*?)^\1$", text, re.M | re.S)
    assert len(snippets) >= 3
    for _fence, snippet in snippets:
        path = _write(tmp_path, f"---\ntitle: T\nsource: S\n---\n\n## The snippet\n\n{snippet}")
        errors = [p for p in validate_file(path, output=output) if p.severity == "error"]
        assert errors == [], (snippet, errors)


def test_reference_markdown_prints_it(capsys: pytest.CaptureFixture[str]) -> None:
    assert _cli.main(["reference", "--markdown"]) == 0
    assert capsys.readouterr().out == reference("deck")
    assert _cli.main(["reference", "--markdown", "--as", "email"]) == 0
    assert capsys.readouterr().out == reference("email")


def test_as_without_markdown_is_an_error(capsys: pytest.CaptureFixture[str]) -> None:
    assert _cli.main(["reference", "--as", "report"]) == 1
    assert "--markdown" in capsys.readouterr().err
