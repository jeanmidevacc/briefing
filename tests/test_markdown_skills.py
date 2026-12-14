"""The three skills built on the Markdown format (#321): briefing-deck, briefing-report and
briefing-email, written by ``python -m briefing skill --markdown``.

They follow the Agent Skills specification (agentskills.io/specification), name no agent, never let
a number be invented, and every command they give runs.
"""
from __future__ import annotations

import re
import shlex
import typing as t
from pathlib import Path

import pytest

from briefing import _cli
from briefing._mdfile import OUTPUTS
from briefing._mdreference import AGENT_FOLDERS, agents_md, example, skill, skill_name

#: The standard's rules for a name: lowercase letters, digits and single hyphens, at most 64 characters.
_NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
#: Words that would tie a skill to one agent or one agent's tools.
_AGENT_WORDS = re.compile(r"\b(?:Claude|Anthropic|Codex|OpenAI|Gemini|Copilot|Cursor|Bash|tool|tools)\b", re.I)


def _front(text: str) -> tuple[dict[str, str], str]:
    match = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    assert match, "a SKILL.md opens with its front matter"
    fields = dict(line.split(": ", 1) for line in match.group(1).splitlines())
    return fields, match.group(2)


def _commands(text: str) -> list[str]:
    return re.findall(r"`(python -m briefing [^`]+)`", text)


@pytest.mark.parametrize("output", OUTPUTS)
def test_each_skill_follows_the_agent_skills_specification(output: str) -> None:
    fields, body = _front(skill(output))
    assert set(fields) == {"name", "description", "compatibility"}
    assert fields["name"] == skill_name(output) == f"briefing-{output}"
    assert _NAME.match(fields["name"]) and len(fields["name"]) <= 64
    assert 0 < len(fields["description"]) <= 1024
    assert "Use when" in fields["description"]  # says when to use it, as the standard asks
    assert len(fields["compatibility"]) <= 500
    assert len(body.splitlines()) < 500


@pytest.mark.parametrize("output", OUTPUTS)
def test_a_skill_names_no_agent_and_no_agent_s_tools(output: str) -> None:
    assert not _AGENT_WORDS.search(skill(output)), _AGENT_WORDS.findall(skill(output))


@pytest.mark.parametrize("output", OUTPUTS)
def test_a_skill_never_invents_and_lists_what_is_missing(output: str) -> None:
    text = skill(output)
    assert "**Never invent a number, a comparison or a source**" in text
    assert "List what's missing" in text
    assert "what was missing from the source" in text  # and gives that list at the end


@pytest.mark.parametrize("output", OUTPUTS)
def test_a_skill_reads_its_output_s_reference_and_renders_with_briefing(output: str) -> None:
    commands = _commands(skill(output))
    assert f"python -m briefing reference --markdown --as {output}" in commands
    assert "python -m briefing reference --source" in commands  # the source checked before outlining (#324)
    assert "python -m briefing validate FILE.md" in commands
    assert "python -m briefing render FILE.md" in commands
    assert f"output: {output}" in skill(output)


def _run(command: str, folder: Path, monkeypatch: pytest.MonkeyPatch) -> int:
    monkeypatch.chdir(folder)
    args = shlex.split(command)[3:]  # past "python -m briefing"
    try:
        return _cli.main(args)
    except SystemExit as exc:  # --version exits from argparse
        return t.cast(int, exc.code or 0)


@pytest.mark.parametrize("output", OUTPUTS)
def test_every_command_in_a_skill_runs(output: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                       capsys: pytest.CaptureFixture[str]) -> None:
    """FILE.md is the reference's example for that output; pdf runs in the browser tests."""
    (tmp_path / "FILE.md").write_text(example(output), encoding="utf-8")
    commands = [c for c in _commands(skill(output)) if " pdf " not in c]
    assert len(commands) >= 4
    for command in commands:
        assert _run(command, tmp_path, monkeypatch) == 0, (command, capsys.readouterr().err)
    assert (tmp_path / "FILE.html").is_file()


@pytest.mark.browser
@pytest.mark.parametrize("output", ["deck", "report"])
def test_the_pdf_command_in_a_skill_runs(output: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "FILE.md").write_text(example(output), encoding="utf-8")
    pdf = [c for c in _commands(skill(output)) if " pdf " in c]
    assert pdf == ["python -m briefing pdf FILE.html"]
    assert _run("python -m briefing render FILE.md", tmp_path, monkeypatch) == 0
    assert _run(pdf[0], tmp_path, monkeypatch) == 0
    assert (tmp_path / "FILE.pdf").read_bytes().startswith(b"%PDF")


def test_skill_markdown_install_writes_the_three_skills(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _cli.main(["skill", "--markdown", "--install", "--dir", str(tmp_path)]) == 0
    folder = tmp_path / ".claude" / "skills"
    assert sorted(p.name for p in folder.iterdir()) == ["briefing-deck", "briefing-email", "briefing-report"]
    for output in OUTPUTS:
        # The standard: the name matches the folder.
        written = (folder / skill_name(output) / "SKILL.md").read_text(encoding="utf-8")
        assert written == skill(output)
        assert _front(written)[0]["name"] == skill_name(output)
    assert capsys.readouterr().out.count("SKILL.md") == 3
    assert _cli.main(["skill", "--markdown", "--install", "--dir", str(tmp_path)]) == 0  # the same again: fine


def test_as_installs_one_skill(tmp_path: Path) -> None:
    assert _cli.main(["skill", "--markdown", "--as", "report", "--install", "--dir", str(tmp_path)]) == 0
    assert [p.name for p in (tmp_path / ".claude" / "skills").iterdir()] == ["briefing-report"]


def test_a_skill_that_differs_stays_unless_forced_and_nothing_is_written(tmp_path: Path) -> None:
    mine = tmp_path / ".claude" / "skills" / "briefing-email" / "SKILL.md"
    mine.parent.mkdir(parents=True)
    mine.write_text("my own", encoding="utf-8")
    assert _cli.main(["skill", "--markdown", "--install", "--dir", str(tmp_path)]) == 1
    assert mine.read_text(encoding="utf-8") == "my own"
    assert not (tmp_path / ".claude" / "skills" / "briefing-deck").exists()  # all or nothing
    assert _cli.main(["skill", "--markdown", "--install", "--dir", str(tmp_path), "--force"]) == 0
    assert mine.read_text(encoding="utf-8") == skill("email")


def test_skill_markdown_prints_them(capsys: pytest.CaptureFixture[str]) -> None:
    assert _cli.main(["skill", "--markdown", "--as", "deck"]) == 0
    assert capsys.readouterr().out == skill("deck")
    assert _cli.main(["skill", "--markdown"]) == 0
    assert capsys.readouterr().out == "\n".join(skill(output) for output in OUTPUTS)


def test_as_without_markdown_is_an_error(capsys: pytest.CaptureFixture[str]) -> None:
    assert _cli.main(["skill", "--as", "deck"]) == 1
    assert "--markdown" in capsys.readouterr().err


#: The example skills of the "Build a skill on briefing" page, each built on one of briefing's.
EXAMPLES = Path(__file__).resolve().parent.parent / "docs" / "skills"
_BUILT_ON = {"notes-to-deck": "briefing-deck", "weekly-email": "briefing-email", "report-to-deck": "briefing-deck"}


def test_the_guide_shows_three_example_skills() -> None:
    assert sorted(p.name for p in EXAMPLES.iterdir()) == sorted(_BUILT_ON)
    page = (EXAMPLES.parent / "guides" / "build-a-skill.md").read_text(encoding="utf-8")
    for name in _BUILT_ON:
        assert f"../skills/{name}/SKILL.md" in page


@pytest.mark.parametrize("name", sorted(_BUILT_ON))
def test_an_example_skill_follows_the_standard_and_builds_on_briefing_s(name: str) -> None:
    text = (EXAMPLES / name / "SKILL.md").read_text(encoding="utf-8")
    fields, body = _front(text)
    assert set(fields) <= {"name", "description", "compatibility"}
    assert fields["name"] == name and _NAME.match(name)  # the name matches its folder
    assert 0 < len(fields["description"]) <= 1024 and "Use when" in fields["description"]
    assert f"Follow the {_BUILT_ON[name]} skill" in body
    assert "Never invent a number, a comparison or a source" in body
    assert not _AGENT_WORDS.search(text), _AGENT_WORDS.findall(text)


@pytest.mark.parametrize("name", sorted(_BUILT_ON))
def test_every_command_in_an_example_skill_is_one_briefing_reads(name: str) -> None:
    """The files they name are the project's, so each command is parsed rather than run."""
    commands = _commands((EXAMPLES / name / "SKILL.md").read_text(encoding="utf-8"))
    assert commands
    for command in commands:
        _cli._parser().parse_args(shlex.split(command)[3:])  # exits on an unknown command or option


# ── Any agent (#325) ─────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("output", OUTPUTS)
def test_the_front_matter_is_plain_yaml(output: str) -> None:
    """A value holding ": " isn't valid YAML unquoted: the standard's checker (skills-ref) refuses it."""
    for key, value in _front(skill(output))[0].items():
        assert ": " not in value and not value.startswith(("'", '"', "[", "{", "&", "*", "!", "|", ">")), key


@pytest.mark.parametrize(("agent", "folder"), list(AGENT_FOLDERS.items()))
def test_install_writes_the_skills_where_each_agent_reads_them(agent: str, folder: str, tmp_path: Path) -> None:
    assert _cli.main(["skill", "--markdown", "--install", "--agent", agent, "--dir", str(tmp_path)]) == 0
    for output in OUTPUTS:
        assert (tmp_path / folder / skill_name(output) / "SKILL.md").read_text(encoding="utf-8") == skill(output)
    assert [p.name for p in tmp_path.iterdir()] == [folder.split("/")[0]]  # nothing anywhere else


def test_the_agents_folders_are_those_the_spec_names() -> None:
    assert AGENT_FOLDERS == {"claude": ".claude/skills", "codex": ".codex/skills", "gemini": ".gemini/skills",
                             "copilot": ".github/skills"}


def test_to_writes_the_skills_in_any_folder(tmp_path: Path) -> None:
    folder = tmp_path / "my-agent" / "skills"
    assert _cli.main(["skill", "--markdown", "--install", "--to", str(folder)]) == 0
    assert sorted(p.name for p in folder.iterdir()) == ["briefing-deck", "briefing-email", "briefing-report"]


@pytest.mark.parametrize("args", [
    ["--to", "x", "--agent", "codex"],  # --to is the folder itself
    ["--to", "x", "--dir", "y"],
    ["--agent", "codex"],  # where to install, with nothing to install
])
def test_where_to_install_must_make_sense(args: list[str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    install = [] if args == ["--agent", "codex"] else ["--install"]
    assert _cli.main(["skill", "--markdown", *install, *args]) == 1
    assert list(tmp_path.iterdir()) == []


def test_agents_md_prints_a_section_that_points_to_the_same_commands(capsys: pytest.CaptureFixture[str]) -> None:
    assert _cli.main(["skill", "--agents-md"]) == 0
    text = capsys.readouterr().out
    assert text == agents_md()
    assert text.startswith("## ")  # a section to paste into AGENTS.md
    commands = _commands(text)
    for output in OUTPUTS:
        assert f"python -m briefing reference --markdown --as {output}" in commands
    assert {"python -m briefing reference --source", "python -m briefing validate FILE.md",
            "python -m briefing render FILE.md"} <= set(commands)
    assert "**Never invent a number, a comparison or a source.**" in text
    assert not _AGENT_WORDS.search(text)
    for command in commands:
        _cli._parser().parse_args(shlex.split(command)[3:])


def test_the_standard_s_checker_accepts_every_skill(tmp_path: Path) -> None:
    """CI runs skills-ref on the installed skills; here too, when it is installed."""
    validator = pytest.importorskip("skills_ref.validator")
    assert _cli.main(["skill", "--markdown", "--install", "--to", str(tmp_path)]) == 0
    for folder in [*tmp_path.iterdir(), *EXAMPLES.iterdir()]:
        assert validator.validate(folder) == [], folder.name
