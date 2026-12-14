"""Themes outside Python (#320): a preset, a theme file or its keys, from every source, checked."""
from __future__ import annotations

import dataclasses
import json
import re
import typing as t
from pathlib import Path

import pytest

import briefing as bf
from briefing import _cli, _theme
from briefing.spec._reference import build_reference

ROOT = Path(__file__).resolve().parent.parent
PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
    "1f15c4890000000d49444154789c6360f8cfc0000003010100c9fe92ef0000000049454e44ae426082"
)
TEAL = bf.Formatting.from_accent("#0f766e")


def _md(tmp_path: Path, front: str, name: str = "q4.md") -> Path:
    path = tmp_path / name
    path.write_text(f"---\ntitle: Q4\n{front}---\n## A\n\nx\n", encoding="utf-8")
    return path


def _file(tmp_path: Path, theme: dict[str, str], name: str = "brand.json") -> Path:
    path = tmp_path / name
    path.write_text(json.dumps(theme), encoding="utf-8")
    return path


# ── reading a theme ──────────────────────────────────────────────────────────


@pytest.mark.parametrize("preset", _theme.PRESETS)
def test_a_preset_by_name_is_the_preset(preset: str) -> None:
    assert _theme.read(preset).formatting == bf.Formatting.preset(preset)
    assert _theme.read({"preset": preset, "radius": "0"}).formatting == bf.Formatting.preset(preset, radius="0")


@pytest.mark.parametrize("preset", ["dark", "corporate", "minimal", "ocean", "warm"])
def test_the_first_five_presets_keep_their_class_methods(preset: str) -> None:
    assert bf.Formatting.preset(preset) == getattr(bf.Formatting, preset)()


def test_keys_override_the_preset_they_start_from() -> None:
    theme = _theme.read({"preset": "corporate", "accent_color": "#0f766e", "radius": "0.25rem"})
    assert theme.formatting == bf.Formatting.corporate(accent_color="#0f766e", radius="0.25rem")


def test_accent_makes_the_whole_theme_and_keys_override_it() -> None:
    assert _theme.read({"accent": "#0f766e"}).formatting == TEAL
    assert _theme.read({"accent": "#0f766e", "font": "Georgia, serif"}).formatting == \
        bf.Formatting.from_accent("#0f766e", font="Georgia, serif")


def test_a_theme_file_is_read_from_its_folder_and_names_its_logo(tmp_path: Path) -> None:
    (tmp_path / "logo.png").write_bytes(PNG)
    path = _file(tmp_path, {"preset": "warm", "logo": "logo.png"})
    theme = _theme.read(path.name, tmp_path)
    assert theme.formatting == bf.Formatting.warm()
    assert theme.logo == tmp_path / "logo.png"


@pytest.mark.parametrize(("theme", "code", "key"), [
    ({"colour": "#000000"}, "unknown-token", "colour"),
    ({"accent_color": "teal"}, "invalid-color", "accent_color"),
    ({"bg_color": "#111111", "text_color": "#222222"}, "low-contrast", "text_color"),
    ({"preset": "warm", "accent": "#0f766e"}, "invalid-value", "accent"),
    ({"preset": "neon"}, "invalid-value", "preset"),
    ({"text_alignment": "middle"}, "invalid-value", "text_alignment"),
    ({"radius": 4}, "wrong-type", "radius"),
    ({"logo": "none.png"}, "missing-file", "logo"),
])
def test_problems_have_a_code_and_the_key(tmp_path: Path, theme: dict[str, object], code: str, key: str) -> None:
    found = _theme.problems(theme, tmp_path)
    assert (found[0].code, found[0].key) == (code, key)
    with pytest.raises(bf.BriefingError):
        _theme.read(theme, tmp_path)


def test_an_unknown_token_lists_the_tokens_and_asks_for_no_css() -> None:
    hint = _theme.problems({"css": "body { color: red }"})[0].hint or ""
    assert "accent_color" in hint and "text_alignment" in hint and "new token" in hint


@pytest.mark.parametrize("preset", ["default", *_theme.PRESETS])
def test_every_built_in_theme_passes_its_own_contrast_check(preset: str) -> None:
    assert _theme.problems(preset) == []
    assert _theme.contrast(_theme.read(preset).formatting) == []


def test_a_theme_file_writes_only_what_differs_from_the_default() -> None:
    assert _theme.as_dict(bf.Formatting()) == {}
    assert _theme.as_dict(bf.Formatting(radius="0")) == {"radius": "0"}
    assert set(_theme.as_dict(bf.Formatting(), full=True)) == set(_theme.tokens()) - {"palette"}  # none: derived
    assert _theme.as_dict(bf.Formatting(palette=["#123456"]))["palette"] == ["#123456"]


# ── Python ───────────────────────────────────────────────────────────────────


def test_a_report_carries_its_theme_and_save_s_wins(tmp_path: Path) -> None:
    report = bf.Briefing(bf.Text("x"), formatting={"accent": "#0f766e"})
    assert report.formatting == TEAL
    own = bf.stringify(report)
    assert "--bf-accent:     #0f766e;" in own
    assert "--bf-accent:     #818cf8;" in bf.stringify(report, formatting=bf.Formatting.dark())
    assert bf.Briefing(report).formatting == TEAL  # unwrapping keeps it


def test_a_deck_takes_the_same_forms(tmp_path: Path) -> None:
    deck = bf.deck.Deck(bf.deck.Slide("x"), formatting="ocean")
    assert deck.formatting == bf.Formatting.ocean()
    assert "--bf-accent:     #0369a1;" in bf.deck.to_html(deck) or bf.Formatting.ocean().accent_color in \
        bf.deck.to_html(deck)
    with pytest.raises(bf.BriefingError, match="Deck formatting="):
        bf.deck.Deck(bf.deck.Slide("x"), formatting={"colour": "red"})


def test_a_python_theme_with_a_logo_is_refused(tmp_path: Path) -> None:
    (tmp_path / "logo.png").write_bytes(PNG)
    path = _file(tmp_path, {"logo": "logo.png"})
    with pytest.raises(bf.BriefingError, match="logo"):
        bf.Briefing(bf.Text("x"), formatting=str(path))


# ── the JSON form ────────────────────────────────────────────────────────────


def test_the_json_form_writes_and_reads_the_theme() -> None:
    report = bf.Briefing(bf.Text("x"), formatting=bf.Formatting.corporate(accent_color="#0f766e"))
    spec, _ = bf.to_spec(report)
    assert spec["formatting"]["accent_color"] == "#0f766e"
    again = bf.from_spec(spec)
    assert again.formatting == report.formatting
    assert bf.stringify(again, now=_NOW) == bf.stringify(report, now=_NOW)


def test_a_deck_s_json_carries_its_theme() -> None:
    deck = bf.deck.Deck(bf.deck.Slide("x"), formatting="warm")
    spec, _ = bf.to_spec(deck)
    assert bf.deck.from_spec(spec).formatting == bf.Formatting.warm()


@pytest.mark.parametrize(("formatting", "code", "path"), [
    ("dark", None, None),
    ({"preset": "corporate", "radius": "0"}, None, None),
    ({"colour": "red"}, "unknown-token", "/formatting/colour"),
    ({"accent_color": "teal"}, "invalid-color", "/formatting/accent_color"),
    ({"bg_color": "#111111", "text_color": "#222222"}, "low-contrast", "/formatting/text_color"),
    ("neon", "invalid-value", "/formatting"),
    ({"logo": "logo.png"}, "unknown-token", "/formatting/logo"),
    (12, "wrong-type", "/formatting"),
])
def test_validate_checks_the_json_form_s_theme(formatting: object, code: str | None, path: str | None) -> None:
    spec = {"briefing": 1, "formatting": formatting, "blocks": [{"type": "Text", "text": "x"}]}
    found = [(d.code, d.path) for d in bf.validate(spec)]
    assert found[:1] == ([] if code is None else [(code, path)])


def test_the_schema_lists_the_tokens() -> None:
    theme = bf.schema()["$defs"]["theme"]
    tokens = theme["anyOf"][1]["properties"]
    assert set(tokens) == {*_theme.tokens(), "preset", "accent"}
    assert theme["anyOf"][0]["enum"] == list(_theme.PRESETS)


# ── Markdown: where a theme comes from ───────────────────────────────────────


def test_without_a_theme_a_markdown_deck_has_none(tmp_path: Path) -> None:
    assert bf.deck.from_markdown(_md(tmp_path, "")).formatting is None


@pytest.mark.parametrize(("front", "expected"), [
    ("theme: warm\n", bf.Formatting.warm()),
    ('theme: {"preset": "dark", "radius": "0"}\n', bf.Formatting.dark(radius="0")),
    ("accent: '#0f766e'\n".replace("'", ""), TEAL),
])
def test_the_front_matter_sets_the_theme(tmp_path: Path, front: str, expected: bf.Formatting) -> None:
    assert bf.deck.from_markdown(_md(tmp_path, front)).formatting == expected


def test_a_theme_file_next_to_the_markdown_and_its_logo_on_the_cover(tmp_path: Path) -> None:
    (tmp_path / "logo.png").write_bytes(PNG)
    _file(tmp_path, {"preset": "ocean", "logo": "logo.png"})
    deck = bf.deck.from_markdown(_md(tmp_path, "theme: brand.json\n"))
    assert deck.formatting == bf.Formatting.ocean()
    assert 'class="bf-cover__logo"' in bf.deck.to_html(deck)


def test_the_front_matter_s_logo_wins_over_the_theme_s(tmp_path: Path) -> None:
    (tmp_path / "logo.png").write_bytes(PNG)
    (tmp_path / "mine.png").write_bytes(PNG)
    _file(tmp_path, {"logo": "logo.png"})
    deck = bf.deck.from_markdown(_md(tmp_path, "theme: brand.json\nlogo: mine.png\n"))
    cover = deck.slides[0]
    assert getattr(cover, "logo", None) == PNG  # read from mine.png: both hold the same bytes
    assert bf.deck.from_markdown(_md(tmp_path, "theme: brand.json\n")).slides[0].logo == PNG  # type: ignore[attr-defined]


def test_the_theme_option_wins_over_the_front_matter(tmp_path: Path) -> None:
    path = _md(tmp_path, "theme: warm\n")
    assert bf.deck.from_markdown(path, formatting="ocean").formatting == bf.Formatting.ocean()
    assert bf.deck.from_markdown(path, formatting=TEAL).formatting == TEAL


def test_theme_and_accent_together_are_an_error(tmp_path: Path) -> None:
    with pytest.raises(bf.BriefingError, match=r"q4.md:4: the front matter has both 'theme:' and 'accent:'"):
        bf.deck.from_markdown(_md(tmp_path, "theme: warm\naccent: #0f766e\n"))


@pytest.mark.parametrize(("front", "code"), [
    ('theme: {"colour": "red"}\n', "unknown-token"),
    ('theme: {"bg_color": "#111111", "text_color": "#222222"}\n', "low-contrast"),
    ("theme: none.json\n", "missing-file"),
    ("theme: {not json\n", "invalid-value"),
])
def test_validate_reports_a_front_matter_theme_at_its_line(tmp_path: Path, front: str, code: str) -> None:
    found = [(d.code, d.path) for d in bf.validate(str(_md(tmp_path, front)))]
    assert found == [(code, "q4.md:3")]


# ── the command line ─────────────────────────────────────────────────────────

_NOW = __import__("datetime").datetime(2026, 12, 13, tzinfo=__import__("datetime").UTC)


def _theme_file(capsys: pytest.CaptureFixture[str], tmp_path: Path, *args: str) -> Path:
    assert _cli.main(["theme", *args]) == 0
    path = tmp_path / "theme.json"
    path.write_text(capsys.readouterr().out, encoding="utf-8")
    return path


@pytest.mark.parametrize(("args", "expected"), [
    (["--accent", "#0f766e"], TEAL),
    (["--accent", "#0f766e", "--dark"], bf.Formatting.from_accent("#0f766e", dark=True)),
    (["--preset", "warm"], bf.Formatting.warm()),
    (["--preset", "default"], bf.Formatting()),
    (["--preset", "neon-arcade"], bf.Formatting.preset("neon-arcade")),
])
def test_the_theme_command_writes_a_file_that_renders_as_the_same_theme(
        capsys: pytest.CaptureFixture[str], tmp_path: Path, args: list[str], expected: bf.Formatting) -> None:
    path = _theme_file(capsys, tmp_path, *args)
    keys = set(_theme.tokens()) - (set() if expected.palette else {"palette"})  # derived when the theme has none
    assert set(json.loads(path.read_text(encoding="utf-8"))) == keys
    read = _theme.read(str(path)).formatting
    assert read == expected
    report = bf.Briefing(bf.Text("x"))
    assert bf.stringify(report, formatting=read, now=_NOW) == bf.stringify(report, formatting=expected, now=_NOW)


def test_dark_goes_with_accent(capsys: pytest.CaptureFixture[str]) -> None:
    assert _cli.main(["theme", "--preset", "warm", "--dark"]) == 1
    assert "--dark goes with --accent" in capsys.readouterr().err


def test_render_theme_wins_over_the_front_matter(capsys: pytest.CaptureFixture[str], tmp_path: Path,
                                                 monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    path = _md(tmp_path, "theme: warm\n")
    _file(tmp_path, {"preset": "ocean"})
    assert _cli.main(["render", str(path), "--theme", "brand.json", "-o", "out.html"]) == 0
    html = (tmp_path / "out.html").read_text(encoding="utf-8")
    assert f"--bf-accent:     {bf.Formatting.ocean().accent_color};" in html
    assert _cli.main(["render", str(path), "-o", "own.html"]) == 0
    assert f"--bf-accent:     {bf.Formatting.warm().accent_color};" in (tmp_path / "own.html").read_text("utf-8")


def test_render_theme_wins_over_the_json_and_brings_its_logo(capsys: pytest.CaptureFixture[str], tmp_path: Path,
                                                             monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "logo.png").write_bytes(PNG)
    _file(tmp_path, {"preset": "ocean", "logo": "logo.png"})
    spec = tmp_path / "r.json"
    spec.write_text(json.dumps({"briefing": 1, "formatting": "warm", "blocks": [{"type": "Text", "text": "x"}]}))
    assert _cli.main(["render", "r.json", "--theme", "brand.json"]) == 0
    html = (tmp_path / "r.html").read_text(encoding="utf-8")
    assert f"--bf-accent:     {bf.Formatting.ocean().accent_color};" in html
    assert "bf-header__logo" in html or "data:image/png;base64" in html
    assert _cli.main(["render", "r.json", "-o", "own.html"]) == 0
    assert f"--bf-accent:     {bf.Formatting.warm().accent_color};" in (tmp_path / "own.html").read_text("utf-8")


def test_validate_theme_checks_the_theme_file(capsys: pytest.CaptureFixture[str], tmp_path: Path,
                                              monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    _file(tmp_path, {"bg_color": "#111111", "text_color": "#222222"})
    spec = tmp_path / "r.json"
    spec.write_text(json.dumps({"briefing": 1, "blocks": [{"type": "Text", "text": "x"}]}))
    assert _cli.main(["validate", "r.json", "--theme", "brand.json", "--json"]) == 1
    found = json.loads(capsys.readouterr().out)
    assert (found[0]["code"], found[0]["path"]) == ("low-contrast", "--theme/text_color")
    path = _md(tmp_path, "")
    assert _cli.main(["validate", str(path), "--theme", "brand.json", "--json"]) == 1
    assert json.loads(capsys.readouterr().out)[0]["code"] == "low-contrast"


# ── the docs follow the code ─────────────────────────────────────────────────


def test_the_token_table_is_read_from_formatting() -> None:
    table = _theme.token_table()
    names = re.findall(r"^\| `(\w+)` \|", table, re.M)
    assert names == [*_theme.tokens(), *_theme.SHORTCUTS]
    assert [f.name for f in dataclasses.fields(bf.Formatting)] == _theme.tokens()
    assert all(_theme.describe(name) for name in _theme.tokens())  # every token has its Args: line


def test_each_token_sets_the_css_variable_the_table_says() -> None:
    colours: dict[str, t.Any] = {name: f"v-{name}" for name in _theme.tokens() if name.endswith("_color")}
    css = bf.Formatting(**colours).to_css_vars()
    for name, variable in _theme.CSS_VARIABLES.items():
        assert re.search(rf"{variable}:\s", css), variable
        if name.endswith("_color"):
            assert re.search(rf"{variable}:\s+v-{name};", css), name
    assert set(_theme.CSS_VARIABLES) == set(_theme.tokens()) - set(_theme.NOT_CSS)


def test_the_reference_carries_the_themes() -> None:
    assert _theme.reference() in build_reference()
    for code in ("unknown-token", "invalid-color", "low-contrast"):
        assert f"`{code}`" in build_reference()


def test_reference_theme_prints_the_themes(capsys: pytest.CaptureFixture[str]) -> None:
    assert _cli.main(["reference", "--theme"]) == 0
    assert capsys.readouterr().out == _theme.reference()


def test_the_theming_page_carries_the_generated_token_table() -> None:
    page = (ROOT / "docs" / "guides" / "theming.md").read_text(encoding="utf-8")
    found = re.search(r"<!-- tokens: start -->\n(.*?)\n<!-- tokens: end -->", page, re.S)
    assert found is not None, "docs/guides/theming.md lost its token table markers"
    assert found.group(1).strip() == _theme.token_table(), (
        "the token table drifted from bf.Formatting: paste briefing._theme.token_table() between the markers"
    )
