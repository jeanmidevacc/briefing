"""The template gallery (#278): every template runs both ways, keeps the contract, and both ways agree."""
from __future__ import annotations

import ast
import warnings
from datetime import UTC, datetime
from pathlib import Path

import pytest

import briefing as bf
from briefing import gallery
from briefing._cli import main
from tests.contract import RULES, parse_report

pytest.importorskip("plotly")

TEMPLATES = gallery.TEMPLATES
DOCS = Path(__file__).resolve().parents[1] / "docs"
_rendered: dict[tuple[str, str], str] = {}


def _html(template: gallery.Template, variant: str) -> str:
    """A variant's HTML at a pinned time, rendered once per test session."""
    key = (template.name, variant)
    if key not in _rendered:
        with warnings.catch_warnings():
            warnings.simplefilter("error")  # a template runs without a warning,
            # but pandas 2 warns from inside its own code with NumPy 2.5 ("the 'generic' unit for NumPy
            # timedelta is deprecated"), which a template can't avoid and Python hides by default.
            warnings.filterwarnings("ignore", category=DeprecationWarning, module="pandas")
            _rendered[key] = gallery.render(template, variant, now=datetime(2024, 1, 1, tzinfo=UTC))
    return _rendered[key]


@pytest.mark.parametrize("template", TEMPLATES, ids=lambda t: t.name)
def test_both_ways_make_the_same_report(template: gallery.Template) -> None:
    assert _html(template, "markdown") == _html(template, "python")


@pytest.mark.parametrize("template", TEMPLATES, ids=lambda t: t.name)
def test_each_template_keeps_the_contract(template: gallery.Template) -> None:
    soup = parse_report(_html(template, "python"))
    for rule in RULES.values():
        rule(soup)


@pytest.mark.parametrize("template", TEMPLATES, ids=lambda t: t.name)
@pytest.mark.parametrize("variant", gallery.VARIANTS)
def test_each_script_says_what_to_install_and_defines_what_the_docs_run(template: gallery.Template,
                                                                        variant: str) -> None:
    source = template.path(variant, template.script).read_text(encoding="utf-8")
    tree = ast.parse(source)
    docstring = ast.get_docstring(tree) or ""
    assert f"pip install {template.install}" in docstring.splitlines()[2]  # the first lines say it
    names = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
    names |= {t.id for n in tree.body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
    assert {"TITLE", "THEME", "load", "build"} <= names
    assert 'if __name__ == "__main__":' in source
    if template.data:  # a template with its rows written in load() loads no sample
        assert f'bf.datasets.load("{template.data}")' in source
    else:
        assert "bf.datasets" not in source


def test_the_registry_matches_the_folders() -> None:
    names = [t.name for t in TEMPLATES]
    assert len(set(names)) == len(names)
    assert all(t.family in gallery.FAMILIES and t.output in ("report", "deck", "email") for t in TEMPLATES)
    root = Path(gallery.__file__).parent
    folders = sorted(p.name for p in root.iterdir() if p.is_dir() and not p.name.startswith("__"))
    assert folders == sorted(n.replace("-", "_") for n in names)
    for template in TEMPLATES:
        for variant in gallery.VARIANTS:
            on_disk = {p.name for p in (root / template.name.replace("-", "_") / variant).iterdir()
                       if p.is_file() and p.suffix in (".py", ".md") and p.name != "__init__.py"}
            assert on_disk == set(template.files(variant)), (template.name, variant)


def test_a_wrong_name_lists_the_right_ones() -> None:
    with pytest.raises(bf.BriefingError, match="kpi-review, pipeline-health"):
        gallery.get("kpi")


@pytest.mark.parametrize("template", TEMPLATES, ids=lambda t: t.name)
@pytest.mark.parametrize("python_only", [False, True], ids=["markdown", "python"])
def test_new_writes_a_templates_files_and_no_more(tmp_path: Path, template: gallery.Template,
                                                   python_only: bool) -> None:
    folder = tmp_path / "my-report"
    assert main(["new", str(folder), "--template", template.name, *(["--python-only"] if python_only else [])]) == 0
    variant = "python" if python_only else "markdown"
    assert sorted(p.name for p in folder.iterdir()) == sorted([*template.files(variant), "README.md"])
    script = (folder / template.script).read_text(encoding="utf-8")
    assert 'TITLE = "My report"' in script
    assert script.replace('TITLE = "My report"', f'TITLE = "{template.title}"') == \
        template.path(variant, template.script).read_text(encoding="utf-8")  # the file, as the docs show it
    readme = (folder / "README.md").read_text(encoding="utf-8")
    assert f"pip install {template.install}" in readme
    assert (f"`{template.data}` sample" if template.data else "its rows are written in it") in readme
    assert ("--deck" in readme) == (template.output == "report")  # --diff and --deck are for reports


def test_new_lists_the_templates(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["new", "--list"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("Reports:\n") and all(f"  {t.name}" in out for t in TEMPLATES)


def test_new_without_a_folder_says_how(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["new"]) == 1
    assert "new needs a folder" in capsys.readouterr().err


@pytest.mark.parametrize("template", TEMPLATES, ids=lambda t: t.name)
def test_each_template_has_its_page_and_thumbnail(template: gallery.Template) -> None:
    page = (DOCS / "gallery" / f"{template.name}.md").read_text(encoding="utf-8")
    assert f"```{{briefing-template}} {template.name}\n" in page and "## What to change" in page
    assert template.name in (DOCS / "gallery" / "index.md").read_text(encoding="utf-8")
    assert (DOCS / "_static" / "gallery" / f"{template.name}.png").is_file()  # nox -s docs-assets


@pytest.mark.parametrize("template", [t for t in TEMPLATES if t.output == "deck"], ids=lambda t: t.name)
def test_a_deck_template_builds_a_deck_and_new_lists_it_with_the_decks(template: gallery.Template,
                                                                        capsys: pytest.CaptureFixture[str]) -> None:
    built, _ = gallery.run(template, "python")
    assert isinstance(built, bf.deck.Deck)
    assert main(["new", "--list"]) == 0
    decks = capsys.readouterr().out.split("Decks:\n")[1]
    assert f"  {template.name}" in decks


def test_slide_layouts_holds_all_18_layouts() -> None:
    deck, _ = gallery.run(gallery.get("slide-layouts"), "python")
    slides = deck.slides
    special = {type(s).__name__ for s in slides}
    assert {"Cover", "Agenda", "Section", "KeyMessage", "Closing"} <= special  # 1, 2, 3, 7, 16
    assert any(isinstance(s, bf.deck.Section) and s.quiet for s in slides)  # the appendix divider
    content = {s.name for s in slides if type(s) is bf.deck.Slide}
    assert {"title-content", "two-columns", "comparison", "big-number", "kpis", "chart-takeaway",
            "full-width-chart", "table", "process", "timeline", "title-only", "blank"} <= content  # 4-6, 8-15, blank
    blank = next(s for s in slides if s.name == "blank")
    assert blank.title is None and blank.blocks


@pytest.mark.parametrize("template", [t for t in TEMPLATES if t.output == "email"], ids=lambda t: t.name)
def test_an_email_template_builds_a_digest_and_new_lists_it_with_the_emails(
        template: gallery.Template, capsys: pytest.CaptureFixture[str]) -> None:
    built, _ = gallery.run(template, "python")
    assert isinstance(built, bf.email.Digest) and built.link
    assert "cid:" not in _html(template, "python")  # the preview has its charts written in
    assert main(["new", "--list"]) == 0
    assert f"  {template.name}" in capsys.readouterr().out.split("Emails:\n")[1]
