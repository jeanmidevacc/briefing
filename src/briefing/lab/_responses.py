"""ResponseCompare's data (#242): each case's answers side by side, their scores and the links they cite.

The frames have fixed column names (``bf.datasets.load("evals")`` has all four):

- ``cases``: ``case``, and an optional ``prompt``;
- ``responses``: ``case``, ``model``, ``response`` (Markdown); optional ``run`` and ``rationale``;
- ``scores`` (optional): ``case``, ``model``, ``metric``, ``value``;
- ``sources`` (optional): ``case``, ``model``, ``url``; optional ``title`` and ``run``.

With a ``run`` column, each case shows each model's latest run (the largest ``run``), and the
sources of that run. Answers are model output, so they are untrusted: their Markdown keeps raw
HTML escaped, shows images as text, and keeps links only to ``http`` and ``https`` addresses
(``_render_responses.answer_html``).
"""
from __future__ import annotations

import math
import typing as t
from dataclasses import dataclass, field

from briefing._error import BriefingError

if t.TYPE_CHECKING:
    import pandas as pd

RESPONSES = ("case", "model", "response")
SOURCES = ("case", "model", "url")
MAX_CASES = 2_000
MAX_RUNS = 10


@dataclass
class Source:
    url: str
    title: str | None


@dataclass
class Answer:
    text: str  # Markdown
    rationale: str | None
    run: str | None  # the run shown, when there are runs
    sources: list[Source] = field(default_factory=list)
    values: dict[str, float] = field(default_factory=dict)  # metric -> value


@dataclass
class Case:
    id: str
    prompt: str | None
    answers: list[Answer | None]  # per model
    gaps: dict[str, float | None] = field(default_factory=dict)  # metric -> the largest gap to the baseline


@dataclass
class Comparison:
    models: list[str]  # the baseline first
    metrics: list[str]
    runs: int  # how many runs the responses hold (1 without a run column)
    cases: list[Case]


def _text(value: object) -> str | None:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    text = str(value)
    return text if text.strip() else None


def _run_key(value: object) -> tuple[int, float | str]:
    """Runs sort as numbers when they are numbers, else as text."""
    try:
        return 0, float(t.cast(t.Any, value))
    except (TypeError, ValueError):
        return 1, str(value)


def compare(cases: pd.DataFrame, responses: pd.DataFrame, scores: pd.DataFrame | None,
            sources: pd.DataFrame | None, baseline: str | None) -> Comparison:
    """Check the frames and gather each case's answers (see the module's docstring)."""
    import pandas as pd

    from briefing.lab._evals import _ids, _missing, _shown, check_cases, check_columns, check_scores

    block = "ResponseCompare"
    ids, cases = check_cases(cases, block)
    if len(ids) > MAX_CASES:
        raise BriefingError(f"{block} shows up to {MAX_CASES:,} cases; 'cases' has {len(ids):,}. Sample them first.")
    prompts = [_text(v) for v in cases["prompt"].tolist()] if "prompt" in cases.columns else [None] * len(ids)

    check_columns(responses, block, "responses", RESPONSES)
    responses = responses.rename(columns=str)
    if responses.empty:
        raise BriefingError(f"{block} 'responses' is empty: it needs one row per case and model.")
    frame = pd.DataFrame({
        "case": _ids(responses["case"], "case", "responses", block),
        "model": _ids(responses["model"], "model", "responses", block),
        "run": responses["run"].tolist() if "run" in responses.columns else [None] * len(responses),
        "response": [_text(v) or "" for v in responses["response"].tolist()],
        "rationale": [_text(v) for v in responses["rationale"].tolist()] if "rationale" in responses.columns
        else [None] * len(responses),
    })
    if "run" in responses.columns and responses["run"].isna().any():
        raise _missing(int(responses["run"].isna().sum()), "run", "responses", block)
    unknown = sorted(set(frame["case"]) - set(ids))
    if unknown:
        raise BriefingError(f"{block} 'responses' has cases that 'cases' doesn't list: {_shown(unknown)}.")
    keys = frame[["case", "model"]].assign(run=frame["run"].map(lambda v: str(v)))
    if keys.duplicated().any():
        first = keys[keys.duplicated()].iloc[0]
        what = "case and model" if "run" not in responses.columns else "case, model and run"
        raise BriefingError(f"{block} 'responses' answers the same {what} twice, such as {first['case']!r}, "
                            f"{first['model']!r}: keep one answer for each.")
    models = list(dict.fromkeys(frame["model"]))
    if len(models) > 4:
        raise BriefingError(f"{block} shows up to 4 models side by side; 'responses' has {len(models)}: "
                            f"{_shown(models)}. Keep the ones to compare.")
    if baseline is not None:
        if baseline not in models:
            raise BriefingError(f"{block} 'baseline' is one of the models, {', '.join(map(repr, models))}; "
                                f"not {baseline!r}.")
        models = [baseline] + [m for m in models if m != baseline]
    runs = sorted({str(v) for v in frame["run"]}, key=_run_key) if "run" in responses.columns else []
    if len(runs) > MAX_RUNS:
        raise BriefingError(f"{block} takes up to {MAX_RUNS} runs; 'responses' has {len(runs)}.")

    # The latest run of each case and model.
    latest: dict[tuple[str, str], tuple[t.Any, str, str | None]] = {}
    for case, model, run, text, rationale in frame.itertuples(index=False, name=None):
        here = (case, model)
        if here not in latest or _run_key(run) > _run_key(latest[here][0]):
            latest[here] = (run, text, rationale)

    answers: dict[tuple[str, str], Answer] = {
        here: Answer(text, rationale, None if run is None else str(run))
        for here, (run, text, rationale) in latest.items()
    }
    if sources is not None:
        check_columns(sources, block, "sources", SOURCES)
        sources = sources.rename(columns=str)
        cases_of = _ids(sources["case"], "case", "sources", block)
        models_of = _ids(sources["model"], "model", "sources", block)
        titles = [_text(v) for v in sources["title"].tolist()] if "title" in sources.columns else [None] * len(sources)
        source_runs = sources["run"].tolist() if "run" in sources.columns else [None] * len(sources)
        for case, model, url, title, run in zip(cases_of, models_of, sources["url"].tolist(), titles, source_runs,
                                                strict=True):
            answer = answers.get((case, model))
            link = _text(url)
            if answer is None or link is None:
                continue
            if run is not None and answer.run is not None and str(run) != answer.run:
                continue  # a link another run cited
            answer.sources.append(Source(link.strip(), title))
    metrics: list[str] = []
    if scores is not None:
        checked = check_scores(scores, ids, block)
        metrics = list(dict.fromkeys(checked["metric"]))
        for case, model, metric, value in checked.itertuples(index=False, name=None):
            answer = answers.get((case, model))
            if answer is not None:
                answer.values[metric] = float(value)

    out = []
    for case, prompt in zip(ids, prompts, strict=True):
        row = [answers.get((case, model)) for model in models]
        gaps: dict[str, float | None] = {}
        for metric in metrics:
            base = row[0].values.get(metric) if row[0] is not None else None
            found = [abs(a.values[metric] - base) for a in row[1:]
                     if a is not None and base is not None and metric in a.values]
            gaps[metric] = round(max(found), 9) if found else None
        out.append(Case(case, prompt, row, gaps))
    return Comparison(models, metrics, max(1, len(runs)), out)


__all__ = ["MAX_CASES", "RESPONSES", "SOURCES", "Answer", "Case", "Comparison", "Source", "compare"]
