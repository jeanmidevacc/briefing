"""The built-in looks (#350): sixteen presets that pass the colour checks, and the two tokens they
needed, a chart ``palette`` and a quiet ``cover``."""
from __future__ import annotations

import importlib.util
import json
import re
import sys
import typing as t
from pathlib import Path

import pytest

import briefing as bf
from briefing import _cli, _theme, color
from briefing._mdfile import validate_file
from tests.contract import RULES, parse_report
from tests.html_helpers import find_one, parse
from tests.test_docs_gallery import gallery  # docs/_ext/gallery.py, loaded once

PRESETS = _theme.PRESETS
ROOT = Path(__file__).resolve().parent.parent


# ── every preset passes the checks, now and later ────────────────────────────


@pytest.mark.parametrize("name", PRESETS)
def test_each_preset_s_palette_and_up_down_pass_the_colour_check(name: str) -> None:
    fmt = bf.Formatting.preset(name)
    for colours in (fmt.categorical(), [fmt.up_color, fmt.down_color]):
        warnings = [f.message for f in color.check(colours, background=fmt.bg_color) if f.level == "warning"]
        assert warnings == [], (name, colours)


@pytest.mark.parametrize("name", PRESETS)
def test_each_preset_s_text_muted_text_and_accent_read_on_the_background_and_the_surface(name: str) -> None:
    fmt = bf.Formatting.preset(name)
    for fg in ("text_color", "muted_color", "accent_color"):
        for bg in ("bg_color", "surface_color"):
            ratio = color.contrast(getattr(fmt, fg), getattr(fmt, bg))
            assert ratio >= 4.5, f"{name}: {fg} on {bg} is {ratio:.2f}:1"
    assert _theme.contrast(fmt) == []


def test_there_are_sixteen_presets_each_with_its_mood() -> None:
    presets = bf.Formatting.presets()
    assert [p.name for p in presets] == list(PRESETS) and len(presets) == 16
    assert PRESETS[:5] == ("dark", "corporate", "minimal", "ocean", "warm")  # the first five keep their place
    assert all(p.mood and re.fullmatch(r"[a-z]+(-[a-z]+)*", p.name) for p in presets)  # kebab-case ids
    dark = {p.name for p in presets if p.dark}
    assert dark == {"dark", "ocean", "afterglow-night", "neon-arcade", "orbital-hud", "pit-lane", "close-quarters"}


def test_the_dark_new_presets_open_quietly_and_the_others_on_the_accent() -> None:
    quiet = {name for name in PRESETS if bf.Formatting.preset(name).cover == "quiet"}
    assert quiet == {"afterglow-night", "neon-arcade", "orbital-hud", "pit-lane", "close-quarters"}
    assert bf.Formatting.dark().cover == "accent" and bf.Formatting().cover == "accent"


def test_a_preset_takes_overrides_and_a_wrong_name_lists_the_right_ones() -> None:
    assert bf.Formatting.preset("pit-lane", radius="0").radius == "0"
    assert bf.Formatting.preset("default") == bf.Formatting()
    with pytest.raises(bf.BriefingError, match="dungeon-ledger"):
        bf.Formatting.preset("dungeon")


#: What the presets' names, moods and docs must not name: their inspirations stay in code comments.
_SOURCES = ("journey", "sky:", "thatgamecompany", "ubisoft", "rainbow six", "siege", "clancy")


def test_no_name_mood_or_doc_names_a_game_studio_or_product() -> None:
    said = " ".join(f"{p.name} {p.mood}" for p in bf.Formatting.presets()).lower()
    said += " ".join(path.read_text(encoding="utf-8").lower() for path in (ROOT / "docs").rglob("*.md"))
    assert [word for word in _SOURCES if word in said] == []
    source = (ROOT / "src" / "briefing" / "renderers" / "formatting.py").read_text(encoding="utf-8")
    assert source.count("# Inspired by:") == 2  # afterglow and close-quarters say where they come from


def test_theme_list_prints_each_preset(capsys: pytest.CaptureFixture[str]) -> None:
    assert _cli.main(["theme", "--list"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 16
    assert re.match(r"neon-arcade +dark +Arcade at night", next(line for line in lines if "neon" in line))


# ── palette: the theme's chart colours ───────────────────────────────────────


def test_plotly_charts_take_the_preset_s_palette() -> None:
    pytest.importorskip("plotly")
    import plotly.express as px

    fmt = bf.Formatting.preset("afterglow")
    fig = px.bar({"x": ["a", "b"], "y": [1, 2], "c": ["p", "q"]}, x="x", y="y", color="c",
                 template=fmt.plotly_template())
    assert list(fig.layout.template.layout.colorway) == list(fmt.palette or ())
    assert fig.layout.template.layout.colorway[0] == "#a8452c"
    assert list(fmt.plotly_template(palette=["#000000"]).layout.colorway) == ["#000000"]  # palette= still wins


def test_matplotlib_and_markdown_charts_take_it_too() -> None:
    pytest.importorskip("matplotlib")
    fmt = bf.Formatting(palette=["#123456", "#abcdef"])
    assert fmt.mpl_style()["axes.prop_cycle"].by_key()["color"] == ["#123456", "#abcdef"]
    assert fmt.categorical() == ["#123456", "#abcdef"]
    assert bf.Formatting().palette is None and bf.Formatting().categorical()[0] == "#4f46e5"  # derived, as before


def test_a_palette_is_hex_colours() -> None:
    assert bf.Formatting(palette=["#ABC"]).palette == ("#aabbcc",)
    for wrong in ("#abc", [], ["red"]):
        with pytest.raises(bf.BriefingError, match="palette"):
            bf.Formatting(palette=wrong)


def test_a_theme_file_carries_a_palette_and_validate_checks_it(tmp_path: Path) -> None:
    good = {"preset": "frostbound", "palette": ["#2f6f9f", "#c2622d"]}
    assert _theme.problems(good) == []
    assert _theme.read(good).formatting.palette == ("#2f6f9f", "#c2622d")
    close = {"palette": ["#2f6f9f", "#3070a0", "#eeeeee"]}
    codes = sorted({p.code for p in _theme.problems(close)})
    assert codes == ["palette-low-contrast", "palette-too-close"]
    assert all(p.severity == "warning" and p.key == "palette" for p in _theme.problems(close))
    assert _theme.read(close).formatting.palette  # warnings don't stop it
    blind = {"palette": ["#16a34a", "#dc2626"]}
    assert [p.code for p in _theme.problems(blind)] == ["palette-colour-blind"]
    assert [p.code for p in _theme.problems({"palette": "#2f6f9f"})] == ["wrong-type"]
    assert [p.code for p in _theme.problems({"palette": ["teal"]})] == ["invalid-color"]


def test_the_json_form_reports_palette_warnings_and_still_renders() -> None:
    spec = {"briefing": 1, "formatting": {"palette": ["#2f6f9f", "#3070a0"]},
            "blocks": [{"type": "Text", "text": "# Q4"}]}
    found = bf.validate(spec)
    assert [(d.severity, d.code, d.path) for d in found] == [("warning", "palette-too-close", "/formatting/palette")]
    report = bf.from_spec(spec)
    assert report is not None


def test_a_markdown_file_s_theme_palette_is_checked_at_its_line(tmp_path: Path) -> None:
    path = tmp_path / "q4.md"
    path.write_text('---\ntitle: Q4\ntheme: {"palette": ["#2f6f9f", "#3070a0"]}\n---\n\n## Revenue rose 4%\n\nText.\n',
                    encoding="utf-8")
    found = validate_file(path)
    assert [(d.code, d.path) for d in found] == [("palette-too-close", "q4.md:3")]
    assert _cli.main(["render", str(path)]) == 0  # a warning: it renders


def test_validate_reports_a_theme_file_s_palette_warnings_for_a_markdown_file_too(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """#365: with --theme, a Markdown file lost them; a JSON file and the front matter kept them."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / "close.json").write_text('{"preset": "frostbound", "palette": ["#2e6e9e", "#2f6fa0"]}',
                                         encoding="utf-8")
    (tmp_path / "q4.md").write_text("---\ntitle: Q4\n---\n\n## Revenue rose 4%\n\nText.\n", encoding="utf-8")
    found = validate_file(tmp_path / "q4.md", theme="close.json")
    assert [(d.code, d.path) for d in found] == [("palette-too-close", "--theme/palette")]
    assert _cli.main(["validate", "q4.md", "--theme", "close.json"]) == 0
    assert capsys.readouterr().out.count("palette-too-close") == 1  # once, not again from the deck's check
    assert _cli.main(["render", "q4.md", "--theme", "close.json"]) == 0
    assert validate_file(tmp_path / "q4.md", theme="frostbound") == []


# ── cover: quiet ─────────────────────────────────────────────────────────────


def _deck(fmt: bf.Formatting) -> str:
    deck = bf.deck.Deck(bf.deck.Cover("Q4 review", subtitle="Sales"), bf.deck.Agenda(),
                        bf.deck.Section("Where we are", number=1), bf.deck.Slide("Text.", title="A slide"),
                        bf.deck.Closing("Questions?"))
    return bf.deck.to_html(deck, formatting=fmt)


def test_a_quiet_cover_marks_the_deck_and_the_accent_one_does_not() -> None:
    quiet = find_one(parse(_deck(bf.Formatting.preset("neon-arcade"))), ".bf-deck")
    assert "bf-deck--quiet" in quiet.get_attribute_list("class")
    accent = find_one(parse(_deck(bf.Formatting.dark())), ".bf-deck")
    assert accent.get_attribute_list("class") == ["bf-deck"]


def test_cover_is_accent_or_quiet() -> None:
    assert bf.Formatting(cover="quiet").cover == "quiet"
    with pytest.raises(bf.BriefingError, match="'accent' or 'quiet'"):
        bf.Formatting(cover="dim")
    assert [p.code for p in _theme.problems({"cover": "dim"})] == ["invalid-value"]
    assert _theme.read({"preset": "dark", "cover": "quiet"}).formatting.cover == "quiet"


def test_the_schema_and_theme_files_carry_both_tokens(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    tokens = bf.schema()["$defs"]["theme"]["anyOf"][1]["properties"]
    assert tokens["palette"]["type"] == "array" and tokens["cover"]["enum"] == ["accent", "quiet"]
    assert _cli.main(["theme", "--preset", "pit-lane"]) == 0
    written = json.loads(capsys.readouterr().out)
    assert written["cover"] == "quiet" and written["palette"][0] == "#ff6a13"
    path = tmp_path / "theme.json"
    path.write_text(json.dumps(written), encoding="utf-8")
    assert _theme.read(str(path)).formatting == bf.Formatting.preset("pit-lane")


# ── the theming page shows every look (#350 §4) ──────────────────────────────

def _load_looks() -> t.Any:
    spec = importlib.util.spec_from_file_location("docs_looks", ROOT / "docs" / "_ext" / "looks.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses look their module up while being created
    spec.loader.exec_module(module)
    return module


looks = _load_looks()
LOOKS = ["default", *PRESETS]


def test_the_docs_list_every_look_with_its_mood_and_ground() -> None:
    listed = looks.looks()
    assert [look.name for look in listed] == LOOKS
    by_name = {p.name: p for p in bf.Formatting.presets()}
    for look in listed[1:]:
        assert (look.mood, look.dark) == (by_name[look.name].mood, by_name[look.name].dark)


@pytest.mark.parametrize("name", LOOKS)
def test_the_theming_page_has_a_card_and_a_live_section_for_each_look(name: str) -> None:
    page = (ROOT / "docs" / "guides" / "theming.md").read_text(encoding="utf-8")
    assert "```{briefing-looks}" in page
    section = f"(look-{name})=\n### `{name}`\n\n```{{briefing-look}} {name}\n"
    assert section in page, f"theming.md has no section for the {name} look"
    assert (looks.THUMBNAILS / f"{name}.png").is_file(), "run nox -s docs-assets for the looks' thumbnails"


@pytest.mark.parametrize("name", LOOKS)
def test_each_look_s_sample_report_follows_the_contract_in_its_colours(name: str, tmp_path: Path) -> None:
    path = gallery.run_example(looks.report_code(name), tmp_path, where=f"the {name} look")
    page = path.read_text(encoding="utf-8")
    soup = parse_report(page)
    for rule in RULES.values():
        rule(soup)
    fmt = bf.Formatting.preset(name)
    assert ",".join(f'"{c}"' for c in fmt.categorical()[:3]) in page  # the chart's colorway is the look's
