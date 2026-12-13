"""ResponseCompare rendering (#242): a list of cases, and one case's answers side by side.

The data comes from ``lab/_responses.py``. Python renders the list and every case's view
(answers in Markdown, metric chips, cited links, the judge's rationale); the views travel
packed (``renderers/pack.py``) in ``script.bf-rsp__data`` with each case's searchable text, and
``lab/static/responses.js`` swaps the view in, searches and sorts. Without it, the first case
shows and prints.

Answers are model output: :func:`answer_html` renders them as Markdown with raw HTML escaped,
images as text, and links kept only to ``http`` and ``https`` addresses, opening in a new tab.
"""
from __future__ import annotations

import functools
import html as _html
import json
import typing as t
from collections import Counter
from urllib.parse import urlsplit

from briefing.renderers.markup import close_open_markup
from briefing.renderers.pack import pack

if t.TYPE_CHECKING:
    from markdown_it import MarkdownIt

    from briefing.lab._blocks import ResponseCompare
    from briefing.lab._responses import Answer, Case, Comparison, Source

#: What the reader may open: a link to anything else stays text.
_SCHEMES = ("http://", "https://")
#: The longest page title or path a source chip shows, in characters.
_PAGE = 32


def _e(text: object) -> str:
    return _html.escape(str(text))


def _safe(url: str) -> bool:
    return url.strip().lower().startswith(_SCHEMES)


def _link_open(self: t.Any, tokens: t.Any, idx: int, options: t.Any, env: t.Any) -> str:
    tokens[idx].attrSet("target", "_blank")
    tokens[idx].attrSet("rel", "noopener noreferrer")
    return str(self.renderToken(tokens, idx, options, env))


@functools.cache
def _parser() -> MarkdownIt:
    from markdown_it import MarkdownIt

    from briefing.renderers.inline import _image_as_text

    md = MarkdownIt("commonmark", {"html": False}).enable("table")
    md.validateLink = _safe  # type: ignore[method-assign]
    md.add_render_rule("image", _image_as_text)
    md.add_render_rule("link_open", _link_open)
    return md


def answer_html(text: str) -> str:
    """An answer's Markdown as HTML it can't escape from: no raw HTML, no image, http(s) links only."""
    return close_open_markup(str(_parser().render(text)))


def _number(value: float) -> str:
    return f"{value:.3g}" if abs(value) < 1000 else f"{value:,.0f}"


def _page(url: str, title: str | None) -> str:
    """Which page of its site a link is: its title, else its path, shortened (#268)."""
    if title:
        page = title
    else:
        parts = urlsplit(url)
        page = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
    return page if len(page) <= _PAGE else page[: _PAGE - 1].rstrip() + "…"


def _sources(sources: list[Source]) -> str:
    """The chips of the links an answer cites, in the order cited.

    A chip shows the link's site. When the answer cites several pages of one site, their chips
    name the page too, so they don't read as duplicates (#268). The tooltip gives the page's
    title, if any, and the full address.
    """
    hosts = [urlsplit(s.url).hostname if _safe(s.url) else None for s in sources]
    cited = Counter(host for host in hosts if host is not None)
    chips = ""
    for source, host in zip(sources, hosts, strict=True):
        tip = _e(f"{source.title}\n{source.url}" if source.title else source.url)
        if host is None:
            chips += f'<span class="bf-rsp__source" title="{tip}">{_e(source.url)}</span>'
            continue
        label = f"{host} · {_page(source.url, source.title)}" if cited[host] > 1 else host
        chips += (f'<a class="bf-rsp__source" href="{_e(source.url)}" target="_blank" rel="noopener noreferrer" '
                  f'title="{tip}">{_e(label)}</a>')
    return f'<div class="bf-rsp__sources">{chips}</div>'


def _answer(answer: Answer | None, k: int, model: str, comparison: Comparison) -> str:
    baseline = " <small>baseline</small>" if k == 0 and len(comparison.models) > 1 else ""
    head = f'<span class="bf-rsp__swatch"></span><b>{_e(model)}</b>{baseline}'
    if answer is None:
        return (f'<article class="bf-rsp__answer bf-rsp__answer--none" data-k="{k}"><header class="bf-rsp__head">'
                f'{head}</header><p class="bf-rsp__none">No answer.</p></article>')
    run = (f' <span class="bf-rsp__run">run {_e(answer.run)}</span>'
           if answer.run is not None and comparison.runs > 1 else "")
    chips = "".join(f'<span class="bf-rsp__chip">{_e(m)} <b>{_e(_number(answer.values[m]))}</b></span>'
                    for m in comparison.metrics if m in answer.values)
    sources = _sources(answer.sources) if answer.sources else ""
    why = (f'<details class="bf-rsp__why"><summary>The judge’s rationale</summary><p>{_e(answer.rationale)}</p>'
           "</details>" if answer.rationale else "")
    return (
        f'<article class="bf-rsp__answer" data-k="{k}"><header class="bf-rsp__head">{head}{run}'
        f'<span class="bf-rsp__chips">{chips}</span></header>'
        f'<div class="bf-rsp__text">{answer_html(answer.text)}</div>{sources}{why}</article>'
    )


def view_html(case: Case, comparison: Comparison) -> str:
    """The view of one case: its prompt, then each model's answer."""
    prompt = _e(case.prompt) if case.prompt is not None else ""
    answers = "".join(_answer(a, k, m, comparison) for k, (a, m) in enumerate(zip(case.answers, comparison.models,
                                                                                    strict=True)))
    return (f'<div class="bf-rsp__prompt"><span class="bf-rsp__id">{_e(case.id)}</span>{prompt}</div>'
            f'<div class="bf-rsp__answers">{answers}</div>')


def _search(case: Case) -> str:
    """What the search box looks in: the case's id, prompt and answers, in lower case."""
    words = [case.id, case.prompt or "", *(a.text for a in case.answers if a is not None)]
    return " ".join(words).lower()


def order(comparison: Comparison, sort: str) -> list[int]:
    """The list's order: as listed, or by the largest gap on a metric (missing last, then as listed)."""
    if sort == "case":
        return list(range(len(comparison.cases)))

    def key(i: int) -> tuple[bool, float, int]:
        gap = comparison.cases[i].gaps.get(sort)
        return (True, 0.0, i) if gap is None else (False, -gap, i)

    return sorted(range(len(comparison.cases)), key=key)


def _gap_attrs(case: Case, comparison: Comparison) -> str:
    """Each metric's gap as a sort key and as the text the list shows, for responses.js."""
    out = []
    for m, metric in enumerate(comparison.metrics):
        gap = case.gaps[metric]
        key, text = ("", "") if gap is None else (repr(gap), f"Δ {_number(gap)}")
        out.append(f'data-gap-{m}="{key}" data-gap-text-{m}="{_e(text)}"')
    return " ".join(out)


def _list(comparison: Comparison, sort: str, chosen: int) -> str:
    items = []
    for i in order(comparison, sort):
        case = comparison.cases[i]
        shown = case.gaps.get(sort) if sort != "case" else None
        gap = "" if shown is None else f"Δ {_number(shown)}"
        prompt = _e(case.prompt) if case.prompt is not None else ""
        items.append(
            f'<li><button type="button" class="bf-rsp__case" data-i="{i}" {_gap_attrs(case, comparison)} '
            f'aria-pressed="{"true" if i == chosen else "false"}"><span class="bf-rsp__id">{_e(case.id)}</span>'
            f'<span class="bf-rsp__line">{prompt}</span><span class="bf-rsp__gap">{_e(gap)}</span></button></li>'
        )
    return f'<ol class="bf-rsp__list">{"".join(items)}</ol>'


def _toolbar(comparison: Comparison, sort: str) -> str:
    options = [("case", "Case order")] + [(str(m), f"Largest gap on {metric}")
                                          for m, metric in enumerate(comparison.metrics)]
    choices = "".join(f'<option value="{_e(v)}"{" selected" if v == sort else ""}>{_e(text)}</option>'
                      for v, text in options)
    return (
        '<div class="bf-rsp__toolbar" hidden>'
        '<input type="search" class="bf-rsp__search" placeholder="Search prompts and answers" '
        'aria-label="Search prompts and answers">'
        f'<label class="bf-rsp__ctrl">Sort by <select class="bf-rsp__sort">{choices}</select></label>'
        '<span class="bf-rsp__shown" aria-live="polite"></span></div>'
    )


def render_responses(block: ResponseCompare) -> str:
    """Render a :class:`~briefing.lab.ResponseCompare`: the toolbar, the list of cases, the first case's view."""
    comparison = block.comparison
    sort_metric = comparison.metrics[0] if comparison.metrics and len(comparison.models) > 1 else None
    sort = sort_metric if sort_metric is not None else "case"
    first = order(comparison, sort)[0]
    legend = "".join(
        f'<span class="bf-rsp__model" data-k="{k}"><span class="bf-rsp__swatch"></span>{_e(m)}</span>'
        for k, m in enumerate(comparison.models)
    )
    views = [view_html(case, comparison) for case in comparison.cases]
    payload = json.dumps({"views": views, "search": [_search(c) for c in comparison.cases]},
                         ensure_ascii=False, separators=(",", ":"))
    packed, size = pack(payload)
    sort_value = "case" if sort == "case" else str(comparison.metrics.index(sort))
    return (
        f'<div class="bf-block bf-responses" style="--bf-rsp-models:{len(comparison.models)}" '
        f'data-sort="{sort_value}">'
        f'<div class="bf-rsp__legend">{legend}<span class="bf-rsp__count">{len(comparison.cases):,} cases</span></div>'
        f'{_toolbar(comparison, sort_value)}'
        f'<div class="bf-rsp__layout">{_list(comparison, sort, first)}'
        f'<section class="bf-rsp__view" data-i="{first}" aria-live="polite">{views[first]}</section></div>'
        f'<script type="application/json" class="bf-rsp__data" data-size="{size}">"{packed}"</script></div>'
    )


__all__ = ["answer_html", "order", "render_responses", "view_html"]
