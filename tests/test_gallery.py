"""The template gallery (#278, #322): every template runs three ways, keeps the contract, and the ways agree."""
from __future__ import annotations

import ast
import warnings
from datetime import UTC, datetime
from pathlib import Path

import pytest

import briefing as bf
from briefing import gallery
from briefing._cli import main
from briefing._mdfile import validate_file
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


#: The headings the Markdown-only variant words differently, and why (#322).
_RENAMED = {
    "pipeline-health": {"Every run"},  # a Markdown table holds the last 20 runs, not a searchable table of all
    "slide-layouts": {"Full-width chart: revenue, day by day"},  # 52 weeks typed in, not 365 days
}


def _soup_texts(html: str, selector: str) -> list[str]:
    return [e.get_text(" ", strip=True) for e in parse_report(html).select(selector)]


@pytest.mark.parametrize("template", TEMPLATES, ids=lambda t: t.name)
def test_the_markdown_only_variant_keeps_the_contract_and_validates(template: gallery.Template) -> None:
    for rule in RULES.values():
        rule(parse_report(_html(template, "markdown_only")))
    path = template.path("markdown_only", template.markdown)
    assert [(p.code, p.message) for p in validate_file(path)] == []  # no error, no warning
    assert main(["validate", str(path)]) == 0


@pytest.mark.parametrize("template", TEMPLATES, ids=lambda t: t.name)
def test_the_markdown_only_variant_says_what_the_others_say(template: gallery.Template) -> None:
    """Its numbers are typed, not worked out, so it can't be the same HTML byte for byte (#322); it
    holds every headline number of the others, in their order, and every heading but those it
    words differently on purpose."""
    python, only = _html(template, "python"), _html(template, "markdown_only")
    numbers = iter(_soup_texts(only, ".bf-bignumber__value"))
    assert all(n in numbers for n in _soup_texts(python, ".bf-bignumber__value"))  # in order
    headings = set(_soup_texts(only, "h1, h2"))
    assert [h for h in _soup_texts(python, "h1, h2") if h not in headings] == sorted(_RENAMED.get(template.name, ()))


def test_the_markdown_only_variant_needs_the_charts_extra_only_for_charts() -> None:
    assert gallery.get("kpi-review").installs("markdown_only") == '"briefing[charts]"'
    assert gallery.get("project-status").installs("markdown_only") == "briefing"
    assert gallery.get("kpi-review").installs("python") == "briefing plotly"


@pytest.mark.parametrize("template", TEMPLATES, ids=lambda t: t.name)
@pytest.mark.parametrize("variant", gallery.SCRIPTED)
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


_FLAGS = {"markdown": [], "python": ["--python-only"], "markdown_only": ["--markdown-only"]}


@pytest.mark.parametrize("template", TEMPLATES, ids=lambda t: t.name)
@pytest.mark.parametrize("variant", gallery.SCRIPTED)
def test_new_writes_a_templates_files_and_no_more(tmp_path: Path, template: gallery.Template, variant: str) -> None:
    folder = tmp_path / "my-report"
    assert main(["new", str(folder), "--template", template.name, *_FLAGS[variant]]) == 0
    assert sorted(p.name for p in folder.iterdir()) == sorted([*template.files(variant), "README.md"])
    script = (folder / template.script).read_text(encoding="utf-8")
    assert f'TITLE = "{template.title}"' in script  # the template's own name, not the folder's (#311)
    assert script == template.path(variant, template.script).read_text(encoding="utf-8")  # as the docs show it
    readme = (folder / "README.md").read_text(encoding="utf-8")
    assert f"pip install {template.install}" in readme
    assert (f"`{template.data}` sample" if template.data else "its rows are written in it") in readme
    assert ("--deck" in readme) == (template.output == "report")  # --diff and --deck are for reports
    assert readme.startswith(f"# {template.title}\n\n{'An email' if template.output == 'email' else 'A '}")


@pytest.mark.parametrize("template", TEMPLATES, ids=lambda t: t.name)
def test_new_markdown_only_writes_the_markdown_alone_and_it_renders(tmp_path: Path, template: gallery.Template,
                                                                   capsys: pytest.CaptureFixture[str]) -> None:
    folder = tmp_path / "mine"
    assert main(["new", str(folder), "--template", template.name, "--markdown-only", "--title", "Ours"]) == 0
    assert capsys.readouterr().out.endswith(f"python -m briefing render {template.markdown}\n")
    assert sorted(p.name for p in folder.iterdir()) == sorted([template.markdown, "README.md"])
    text = (folder / template.markdown).read_text(encoding="utf-8")
    shipped = template.path("markdown_only", template.markdown).read_text(encoding="utf-8")
    assert text.splitlines()[1] == "title: Ours"  # the title in its front matter, the rest as shipped
    assert text.splitlines()[2:] == shipped.splitlines()[2:]
    readme = (folder / "README.md").read_text(encoding="utf-8")
    install = template.installs("markdown_only")
    assert f"pip install {install}\npython -m briefing validate {template.markdown}" in readme
    assert "load()" not in readme and template.script not in readme
    assert main(["render", str(folder / template.markdown)]) == 0
    html = (folder / f"{template.output}.html").read_text(encoding="utf-8")
    assert "Ours" in parse_report(html).get_text()


def test_new_takes_one_way_of_writing_a_template(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        main(["new", str(tmp_path), "--python-only", "--markdown-only"])
    assert "not allowed with" in capsys.readouterr().err
    with pytest.raises(bf.BriefingError, match="pass one of them"):
        from briefing._scaffold import new_project

        new_project(tmp_path, python_only=True, markdown_only=True)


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
