"""The documentation's live examples run offline and follow the report contract (#41).

``docs/_ext/gallery.py`` is what the ``briefing-example`` directive runs at build
time; running it here too keeps the gallery honest without building the site.
"""
from __future__ import annotations

import importlib.util
import inspect
import re
import sys
import typing as t
from pathlib import Path

import pytest

import briefing as bf
from briefing.blocks.base import Block
from tests.contract import FRAGMENT_RULES, RULES, parse_report

DOCS = Path(__file__).resolve().parents[1] / "docs"


def _load_gallery() -> t.Any:
    spec = importlib.util.spec_from_file_location("docs_gallery", DOCS / "_ext" / "gallery.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses look their module up while being created
    spec.loader.exec_module(module)
    return module


gallery = _load_gallery()
EXAMPLES = list(gallery.find_examples(DOCS))
BY_ID = {example.id: example for example in EXAMPLES}

#: Rules every report fails today, as in tests/test_contract.py.
KNOWN_FAILURES: dict[str, str] = {}

_reports: dict[str, str] = {}


def _report(example_id: str, tmp_path_factory: pytest.TempPathFactory) -> str:
    if example_id not in _reports:
        workdir = tmp_path_factory.mktemp("example")
        path = gallery.run_example(BY_ID[example_id].code, workdir, where=example_id)
        _reports[example_id] = path.read_text(encoding="utf-8")
    return _reports[example_id]


def _rules(example_id: str) -> dict[str, t.Any]:
    """The contract of what the example saves: a report, or a fragment (full_html=False, #122)."""
    return FRAGMENT_RULES if "full_html=False" in BY_ID[example_id].code else RULES


def _cases() -> list[t.Any]:
    cases = []
    for ex in EXAMPLES:
        for rule in _rules(ex.id):
            marks = [pytest.mark.xfail(reason=KNOWN_FAILURES[rule], strict=True)] if rule in KNOWN_FAILURES else []
            cases.append(pytest.param(rule, ex.id, marks=marks, id=f"{rule}:{ex.id}"))
    return cases


def test_the_docs_have_live_examples() -> None:
    assert len(EXAMPLES) >= 10, [e.id for e in EXAMPLES]


@pytest.mark.parametrize(("rule", "example_id"), _cases())
def test_example_follows_rule(rule: str, example_id: str, tmp_path_factory: pytest.TempPathFactory) -> None:
    _rules(example_id)[rule](parse_report(_report(example_id, tmp_path_factory)))


@pytest.mark.parametrize("example_id", [ex.id for ex in EXAMPLES])
def test_example_is_deterministic(example_id: str, tmp_path_factory: pytest.TempPathFactory) -> None:
    again = gallery.run_example(BY_ID[example_id].code, tmp_path_factory.mktemp("again"), where=example_id)
    assert again.read_text(encoding="utf-8") == _report(example_id, tmp_path_factory)


MARKDOWN = list(gallery.find_markdown_examples(DOCS))
MARKDOWN_BY_ID = {example.id: example for example in MARKDOWN}


def test_the_docs_have_live_markdown() -> None:
    assert len(MARKDOWN) >= 2, [e.id for e in MARKDOWN]  # the worked example and the three outputs (#323)


@pytest.mark.parametrize(("example_id", "output"),
                         [(e.id, o) for e in MARKDOWN for o in (e.outputs or (None,))])
def test_markdown_example_follows_the_contract(example_id: str, output: str | None, tmp_path: Path) -> None:
    example = MARKDOWN_BY_ID[example_id]
    path = gallery.render_markdown(example.markdown, tmp_path, output, where=example_id)
    soup = parse_report(path.read_text(encoding="utf-8"))
    for rule in RULES.values():
        rule(soup)


def _public_blocks() -> list[str]:
    names = [f"bf.{n}" for n in bf.__all__ if inspect.isclass(getattr(bf, n)) and issubclass(getattr(bf, n), Block)]
    names += [f"lab.{n}" for n in bf.lab.__all__ if issubclass(getattr(bf.lab, n), Block)]
    names += [f"inputs.{n}" for n in bf.inputs.__all__ if n != "Input"]  # #259
    return [n for n in names if n != "bf.Block"]


@pytest.mark.parametrize("name", _public_blocks())
def test_every_block_has_a_live_example(name: str) -> None:
    # bf.inputs.Text is not bf.Text: an input needs its module in the call.
    call = name if name.startswith("inputs.") else name.split(".", 1)[1]
    call += "("
    assert any(f".{call}" in ex.code for ex in EXAMPLES), f"no briefing-example in docs/ uses {name}"


# ── the runner itself ─────────────────────────────────────────────────────────


def test_find_examples_reads_options_and_code(tmp_path: Path) -> None:
    (tmp_path / "page.md").write_text(
        "# Page\n\n```{briefing-example}\n:height: 300\n\nx = 1\n```\n\n````{briefing-example}\ny = 2\n````\n"
    )
    found = list(gallery.find_examples(tmp_path))
    assert [(e.id, e.options, e.code) for e in found] == [
        ("page.md:3", {"height": "300"}, "x = 1\n"),
        ("page.md:9", {}, "y = 2\n"),
    ]


def test_run_example_lets_the_experimental_warning_through(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Guides say so in an admonition; the warning comes once per session, so it would stop only the first example.
    monkeypatch.setattr("briefing._experimental._warned", set())
    code = 'import briefing as bf\nbf.save(bf.inputs.Switch("on"), "on.html", name="On")\n'
    assert gallery.run_example(code, tmp_path).name == "on.html"


def test_run_example_returns_the_saved_report(tmp_path: Path) -> None:
    code = 'import briefing as bf\nbf.save(bf.Text("hi"), "hi.html", name="Hi")\n'
    path = gallery.run_example(code, tmp_path)
    assert path.name == "hi.html"
    assert "2024-01-01" in path.read_text()  # SOURCE_DATE_EPOCH is pinned


@pytest.mark.parametrize(
    ("code", "message"),
    [
        pytest.param("raise ValueError('boom')", "raised ValueError: boom", id="raises"),
        pytest.param("import warnings\nwarnings.warn('careful')", "warned (UserWarning): careful", id="warns"),
        pytest.param("x = 1", "saved none", id="no-report"),
        pytest.param(
            'import briefing as bf\nbf.save(bf.Text("a"), "a.html")\nbf.save(bf.Text("b"), "b.html")',
            "saved a.html, b.html",
            id="two-reports",
        ),
    ],
)
def test_run_example_rejects(code: str, message: str, tmp_path: Path) -> None:
    with pytest.raises(gallery.ExampleError, match=re.escape(message)):
        gallery.run_example(code, tmp_path)
