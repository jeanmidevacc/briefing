"""Find and run the live examples of the documentation, without Sphinx.

The ``briefing-example`` directive (``briefing_example.py``) runs each example
at build time through :func:`run_example`; ``tests/test_docs_gallery.py`` runs
the same examples through the same function and checks the reports against the
contract rules, so a gallery example can never need the network.

An example is Python code that saves exactly one report with ``bf.save``, to a
file name of its choice, in the current directory.
"""
from __future__ import annotations

import contextlib
import os
import re
import warnings
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

#: Pinned timestamp for every example: 2024-01-01 00:00 UTC.
SOURCE_DATE_EPOCH = "1704067200"

# A MyST directive fence: ```{briefing-example}, its :options:, the code, ```.
_FENCE = re.compile(r"^(`{3,})\{briefing-example\}[^\n]*\n(.*?)^\1[ \t]*$", re.M | re.S)
_OPTION = re.compile(r"^:([\w-]+):[ \t]*(.*)$")


class ExampleError(Exception):
    """An example raised, warned, or didn't save exactly one report."""


@dataclass(frozen=True)
class Example:
    source: str  # file it was found in, relative to docs/
    line: int  # 1-based line of the opening fence
    code: str
    options: dict[str, str]

    @property
    def id(self) -> str:
        return f"{self.source}:{self.line}"


def split_options(lines: list[str]) -> tuple[dict[str, str], str]:
    """Separate a directive body's leading ``:key: value`` lines from its code."""
    options: dict[str, str] = {}
    rest = list(lines)
    while rest and (match := _OPTION.match(rest[0])):
        options[match.group(1)] = match.group(2).strip()
        rest.pop(0)
    while rest and not rest[0].strip():
        rest.pop(0)
    return options, "\n".join(rest).rstrip() + "\n"


def find_examples(docs: Path) -> Iterator[Example]:
    """Every ``briefing-example`` in the Markdown pages under *docs*."""
    for page in sorted(docs.rglob("*.md")):
        if "_build" in page.parts:
            continue
        text = page.read_text(encoding="utf-8")
        for match in _FENCE.finditer(text):
            options, code = split_options(match.group(2).splitlines())
            line = text.count("\n", 0, match.start()) + 1
            yield Example(page.relative_to(docs).as_posix(), line, code, options)


@contextlib.contextmanager
def _environment(workdir: Path) -> Iterator[None]:
    saved = {key: os.environ.get(key) for key in ("SOURCE_DATE_EPOCH", "MPLBACKEND")}
    os.environ["SOURCE_DATE_EPOCH"] = SOURCE_DATE_EPOCH
    os.environ["MPLBACKEND"] = "Agg"  # no display at build time
    try:
        with contextlib.chdir(workdir):
            yield
    finally:
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def run_example(code: str, workdir: Path, *, where: str = "<example>") -> Path:
    """Run *code* in *workdir* and return the one report it saved.

    Raises:
        ExampleError: When the code raises or warns, or saves no report or several.
    """
    namespace: dict[str, object] = {"__name__": "__example__"}
    with _environment(workdir), warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            exec(compile(code, where, "exec"), namespace)  # noqa: S102 - the docs' own examples
        except Exception as exc:
            raise ExampleError(f"{where} raised {type(exc).__name__}: {exc}") from exc
        finally:
            _close_figures()
    # An experimental feature's guide says so in an admonition; its warning, given once per
    # session, would stop only whichever example happens to run first.
    caught = [w for w in caught if w.category.__name__ != "ExperimentalWarning"]
    if caught:
        first = caught[0]
        raise ExampleError(f"{where} warned ({first.category.__name__}): {first.message}")
    reports = sorted(workdir.glob("*.html"))
    if len(reports) != 1:
        names = ", ".join(p.name for p in reports) or "none"
        raise ExampleError(f"{where} must save exactly one report with bf.save(); it saved {names}.")
    return reports[0]


def run_template(name: str, workdir: Path, *, variant: str = "python") -> Path:
    """Render a template of the gallery (#278) into *workdir*, as its ``bf.run`` would, and return the file.

    Raises:
        ExampleError: When the template raises or warns.
    """
    from briefing import gallery as templates

    where = f"the {name} template ({variant})"
    with _environment(workdir), warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            html = templates.render(templates.get(name), variant)
        except Exception as exc:
            raise ExampleError(f"{where} raised {type(exc).__name__}: {exc}") from exc
        finally:
            _close_figures()
    if caught:
        first = caught[0]
        raise ExampleError(f"{where} warned ({first.category.__name__}): {first.message}")
    out = workdir / f"{name}.html"
    out.write_text(html, encoding="utf-8")
    return out


def _close_figures() -> None:
    """Free Matplotlib figures between examples, if Matplotlib was used."""
    import sys

    pyplot = sys.modules.get("matplotlib.pyplot")
    if pyplot is not None:
        pyplot.close("all")


# A Markdown example (#323): ```{briefing-markdown} path/to/file.md, or the Markdown as its body.
_MARKDOWN_FENCE = re.compile(r"^(`{3,})\{briefing-markdown\}[ \t]*([^\n]*)\n(.*?)^\1[ \t]*$", re.M | re.S)


@dataclass(frozen=True)
class MarkdownExample:
    source: str  # file it was found in, relative to docs/
    line: int  # 1-based line of the opening fence
    markdown: str
    outputs: tuple[str, ...]  # what to render it as: deck, report or email; () for its own output:

    @property
    def id(self) -> str:
        return f"{self.source}:{self.line}"


def markdown_outputs(options: dict[str, str]) -> tuple[str, ...]:
    """The outputs a ``briefing-markdown`` directive's ``:as:`` names, checked."""
    outputs = tuple(options.get("as", "").split())
    unknown = [o for o in outputs if o not in ("deck", "report", "email")]
    if unknown:
        raise ExampleError(f":as: takes deck, report or email, not {', '.join(unknown)}.")
    return outputs


def find_markdown_examples(docs: Path) -> Iterator[MarkdownExample]:
    """Every ``briefing-markdown`` in the Markdown pages under *docs*, its file read when it names one."""
    for page in sorted(docs.rglob("*.md")):
        if "_build" in page.parts:
            continue
        text = page.read_text(encoding="utf-8")
        for match in _MARKDOWN_FENCE.finditer(text):
            options, body = split_options(match.group(3).splitlines())
            path = match.group(2).strip()
            markdown = (page.parent / path).read_text(encoding="utf-8") if path else body
            line = text.count("\n", 0, match.start()) + 1
            yield MarkdownExample(page.relative_to(docs).as_posix(), line, markdown, markdown_outputs(options))


def render_markdown(markdown: str, workdir: Path, output: str | None = None, *, where: str = "<example>") -> Path:
    """Render *markdown* as ``python -m briefing render`` does, as *output* (else its own ``output:``),
    into *workdir*; return the HTML file: a deck, a report, or an email's preview.

    Raises:
        ExampleError: When it raises or warns.
    """
    from briefing import deck, email, from_markdown, stringify
    from briefing._mdfile import DECK_KEYS, output_of, read

    source = workdir / "example.md"
    source.write_text(markdown, encoding="utf-8")
    with _environment(workdir), warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            made = output_of(read(source, DECK_KEYS, who="render"), output)
            if made == "deck":
                page = deck.to_html(deck.from_markdown(source))
            elif made == "report":
                page = stringify(from_markdown(source))
            else:
                page = email.to_preview(email.from_markdown(source))
        except Exception as exc:
            raise ExampleError(f"{where} ({output or 'its output'}) raised {type(exc).__name__}: {exc}") from exc
        finally:
            _close_figures()
    caught = [w for w in caught if w.category.__name__ != "ExperimentalWarning"]
    if caught:
        first = caught[0]
        raise ExampleError(f"{where} warned ({first.category.__name__}): {first.message}")
    out = workdir / f"{made}.html"
    out.write_text(page, encoding="utf-8")
    return out
