"""The template gallery (#262, #278, #322): whole reports to copy, each written three ways.

A template is a folder here (``kpi_review``, ``kpi-review`` on the command line) with three
variants of the same report:

- ``markdown/``: the words in ``report.md``, with ``{values}`` and ``::: block`` slots, and
  ``build_report.py``, which loads the data, works out the numbers and fills them in;
- ``python/``: ``build_report.py`` alone, the words written in Python;
- ``markdown_only/``: ``report.md`` alone (#322), every number, table and chart's rows typed
  in it, rendered by ``python -m briefing render report.md``.

Each ``build_report.py`` defines ``TITLE``, ``THEME``, ``load()`` and ``build(df)`` and ends
with ``bf.run(...)`` under ``if __name__ == "__main__":``. The documentation, the tests and
``python -m briefing new --template`` all read these files. A test checks that the first two
variants of a template render the same HTML, byte for byte; the Markdown-only one, its numbers
typed rather than worked out, is held by the contract and ``validate``.

The ``__init__.py`` files only make each script a module of its own, so mypy and ruff check
the templates like the rest of the package; ``new`` doesn't copy them.
"""
from __future__ import annotations

import typing as t
from collections.abc import Mapping
from dataclasses import dataclass
from importlib.resources import files
from pathlib import Path

from briefing._error import BriefingError

#: The three ways each template is written, as the docs' tabs name them.
VARIANTS: Mapping[str, str] = {"markdown": "Markdown + Python", "python": "Python", "markdown_only": "Markdown only"}

#: The variants with a build script: the Markdown-only one is its Markdown file alone.
SCRIPTED = ("markdown", "python")

#: The families the gallery groups templates in, in the order it shows them.
FAMILIES = ("business", "data health", "experiment", "model")


@dataclass(frozen=True)
class Template:
    """A template of the gallery.

    Args:
        name: Its name on the command line: ``kpi-review``.
        title: Its title in the gallery: ``KPI review``.
        output: What it makes: ``"report"``, and with #285 and #286 ``"deck"`` or ``"email"``.
        family: Its family in the gallery: one of :data:`FAMILIES`.
        data: The :mod:`briefing.datasets` sample it runs on, or ``""`` when its rows are
            written in its script.
        summary: What it shows, in a sentence.
        install: What to install before running it, as ``pip install`` takes it.
    """

    name: str
    title: str
    output: str
    family: str
    data: str
    summary: str
    install: str = "briefing plotly"

    @property
    def script(self) -> str:
        """The build script's file name: ``build_report.py``."""
        return f"build_{self.output}.py"

    @property
    def markdown(self) -> str:
        """The Markdown variant's words: ``report.md``."""
        return f"{self.output}.md"

    def files(self, variant: str) -> list[str]:
        """A variant's files, in the order the docs show them: the words first."""
        _check_variant(variant)
        return {"markdown": [self.markdown, self.script], "python": [self.script],
                "markdown_only": [self.markdown]}[variant]

    def installs(self, variant: str) -> str:
        """What to install before running a variant, as ``pip install`` takes it.

        The Markdown-only variant draws its charts itself, so it needs ``briefing[charts]`` when
        it has one, and nothing else.
        """
        _check_variant(variant)
        if variant != "markdown_only":
            return self.install
        from briefing._mdfile import chart_fences

        lines = self.path(variant, self.markdown).read_text(encoding="utf-8").splitlines()
        return '"briefing[charts]"' if chart_fences(lines) else "briefing"

    def path(self, variant: str, file: str) -> Path:
        """Where one of a variant's files is, in the installed package."""
        _check_variant(variant)
        return Path(str(files(__name__) / self.name.replace("-", "_") / variant / file))


TEMPLATES: tuple[Template, ...] = (
    Template("kpi-review", "KPI review", "report", "business", "sales",
             "The latest month against the one before: four numbers with their trends, revenue by month "
             "and by region, and the products that brought in the most."),
    Template("pipeline-health", "Pipeline health", "report", "data health", "collection_log",
             "How a daily pipeline ran: today's status, rows per day, failures week by week, the failed "
             "runs, and every run to search."),
    Template("experiment-readout", "Experiment readout", "report", "experiment", "experiment",
             "An A/B test's result, the decision first: the lift with its interval, conversion day by day, "
             "the segments where the change loses, and the guardrails."),
    Template("model-evaluation", "Model evaluation", "report", "model", "evals",
             "A new version of a model against the one in use: the scores, the slices where it does worse, "
             "the answers side by side, and a pass mark for its own score.", install="briefing"),
    Template("dataset-card", "Dataset card", "report", "data health", "train_test",
             "What a dataset holds: a glossary of its columns, how complete they are, a profile, how the "
             "test set differs from train, and every row to explore.", install="briefing"),
    Template("quarterly-review", "Quarterly business review", "deck", "business", "sales",
             "The last quarter against the one before, as slides: a cover, three numbers, revenue by month "
             "and by region, the top products, and next quarter's focus."),
    Template("project-status", "Project status update", "deck", "business", "",
             "Where a project stands, as slides: each workstream's status, the milestones on a timeline, the "
             "risks in cards, and what the team needs.", install="briefing"),
    Template("experiment-results", "Experiment results", "deck", "experiment", "experiment",
             "An A/B test told as slides: the question, the result as one big number, the segments, the "
             "guardrails, and the decision."),
    Template("model-review", "Model review", "deck", "model", "evals",
             "A new version of a model against the one in use, as slides: the headline scores, the slices "
             "to click through, the answers side by side, and the decision.", install="briefing"),
    Template("five-findings", "Five things we learned", "deck", "business", "recsys",
             "Five findings from what users watched, one slide each with its chart: the slides of a "
             "short talk on an analysis."),
    Template("slide-layouts", "Slide layouts", "deck", "business", "sales",
             "One slide per layout, all 18: the cover, agenda and dividers, content, comparison and key "
             "message, the data slides, process, timeline and closing."),
    Template("daily-digest", "Daily metrics digest", "email", "business", "sales",
             "Yesterday against the day before, as an email: three numbers, the last 30 days in a small "
             "chart, and a button to the full report.", install="briefing matplotlib"),
    Template("pipeline-alert", "Pipeline alert", "email", "data health", "collection_log",
             "A data pipeline's state, as an email: what failed and since when, rows per run, the failed "
             "runs, and a button to the full report.", install="briefing matplotlib"),
    Template("weekly-summary", "Weekly KPI summary", "email", "business", "sales",
             "The last full week against the one before, as an email: its numbers, revenue day by day, "
             "and each region.", install="briefing matplotlib"),
    Template("experiment-decision", "Experiment decision", "email", "experiment", "experiment",
             "An A/B test's decision, as an email: what to do, the lift with its interval, the guardrails, "
             "and a button to the full readout.", install="briefing"),
    Template("release-note", "Model release note", "email", "model", "evals",
             "A model's new version, as an email: what changed from the one in use, its scores, where it "
             "does better and worse, and a button to the evaluation.", install="briefing matplotlib"),
)


def _check_variant(variant: str) -> None:
    if variant not in VARIANTS:
        raise BriefingError(f"A template's variant is one of {', '.join(map(repr, VARIANTS))}, not {variant!r}.")


def get(name: str) -> Template:
    """The template called *name* on the command line (``kpi-review``)."""
    for template in TEMPLATES:
        if template.name == name:
            return template
    raise BriefingError(f"No template {name!r}. Pass one of: {', '.join(t.name for t in TEMPLATES)}.")


def run(template: Template, variant: str) -> tuple[t.Any, dict[str, t.Any]]:
    """Run a variant's build script as the docs do: ``build(load())``, without its ``__main__`` part.

    Returns what ``build`` returns and the script's names (its ``TITLE`` and ``THEME``). The
    Markdown-only variant is read as ``python -m briefing render`` reads it, with no names: its
    title and theme are in its front matter.
    """
    if variant == "markdown_only":
        return _from_markdown(template), {}
    script = template.path(variant, template.script)
    namespace: dict[str, t.Any] = {"__name__": "__example__", "__file__": str(script)}
    exec(compile(script.read_text(encoding="utf-8"), str(script), "exec"), namespace)  # noqa: S102 - our own files
    return namespace["build"](namespace["load"]()), namespace


def render(template: Template, variant: str, **options: t.Any) -> str:
    """A variant's HTML, as its ``bf.run(...)`` would save it; *options* go to ``bf.stringify``.

    A deck has no time on it, so ``now=`` is left out for one; an email is its preview,
    :func:`briefing.email.to_preview`.
    """
    from briefing import deck, email, stringify

    built, names = run(template, variant)
    title, theme = names.get("TITLE"), names.get("THEME")
    if isinstance(built, deck.Deck):
        options.pop("now", None)
        return deck.to_html(built, name=title, formatting=theme, **options)
    if isinstance(built, email.Digest):
        return email.to_preview(built, name=title, formatting=theme)
    return stringify(built, name=title, formatting=theme, **options)


def _from_markdown(template: Template) -> t.Any:
    """The Markdown-only variant's deck, report or email, as its ``output:`` says."""
    from briefing import deck, email, from_markdown

    path = template.path("markdown_only", template.markdown)
    if template.output == "deck":
        return deck.from_markdown(path)
    if template.output == "email":
        return email.from_markdown(path)
    return from_markdown(path)


__all__ = ["FAMILIES", "SCRIPTED", "TEMPLATES", "VARIANTS", "Template", "get", "render", "run"]
