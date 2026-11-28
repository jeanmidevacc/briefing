"""Property tests: any text, markup and dataframe render into a report that follows the contract (#45).

Hypothesis draws strings (unicode, control characters, markup, the contract's
script payload), raw HTML and dataframes (every common dtype, nulls, extreme
numbers) from ``tests/strategies.py``, and checks that each block renders them
without error, keeps user text escaped, leaves the rest of the report in place,
passes every rule in ``tests/contract.py`` and gives the same bytes twice.

The ``ci`` profile in ``conftest.py`` makes runs reproducible: CI draws the same
examples every time. Locally, examples are random and failures are kept in
``.hypothesis/`` so the next run tries them first.
"""
from __future__ import annotations

from collections.abc import Callable

import pandas as pd
import pytest
from hypothesis import assume, given
from hypothesis import strategies as st

import briefing as bf
from briefing.blocks.base import Block
from tests.contract import MARKER, RULES, check_deterministic, check_user_text_escaped, parse_report
from tests.golden import NOW
from tests.html_helpers import find_one
from tests.strategies import dataframes, inline_markdown, markup, texts


def _check(make: Callable[[], Block]) -> None:
    """Render ``make()`` and check it against the contract, twice for determinism."""

    def render() -> str:
        return bf.stringify(bf.Briefing(make()), name="Property report", now=NOW)

    soup = parse_report(render())
    for rule in RULES.values():
        rule(soup)
    check_user_text_escaped(soup)
    # Nothing a block holds may swallow what follows it, down to the last line.
    assert "Made with briefing" in find_one(soup, ".bf-report__footer").get_text()
    check_deterministic(render)


@given(content=texts.filter(lambda s: s and MARKER not in s), label=texts)
def test_text_renders_any_string(content: str, label: str) -> None:
    # Text("") is an error on purpose. Text is markdown with raw HTML by design, so the
    # script payload goes only in its label, which must stay escaped.
    _check(lambda: bf.Select(bf.Text(content, label=label), bf.Text("other", label="Other")))


def _parser_follows_raw_text_rules() -> bool:
    """Python's html.parser reads <textarea> as raw text, as browsers do, since its 2025 security releases."""
    return parse_report("<textarea><script></textarea><p id='after'></p>").find(id="after") is not None


@pytest.mark.skipif(not _parser_follows_raw_text_rules(), reason="this Python's html.parser predates the raw-text "
                    "rules browsers follow; CI's current Pythons and the browser test in test_text.py cover it")
@given(content=markup)
def test_raw_markup_stays_in_its_block(content: str) -> None:
    # Browsers end a comment at "<!-->" and "<!--->", as the HTML standard says; Python's
    # html.parser, which the contract uses, doesn't. The browser test in test_text.py covers them.
    assume("<!-->" not in content and "<!--->" not in content)
    _check(lambda: bf.Select(bf.HTML(content, label="A"), bf.Text(f"x{content}", label="B")))


@given(df=dataframes(), caption=texts)
def test_table_renders_any_frame(df: pd.DataFrame, caption: str) -> None:
    _check(lambda: bf.Table(df, caption=caption))


@given(df=dataframes(), caption=texts)
def test_datatable_renders_any_frame(df: pd.DataFrame, caption: str) -> None:
    _check(lambda: bf.DataTable(df, caption=caption))


@given(text=inline_markdown)
def test_inline_markdown_fields_render_any_string(text: str) -> None:
    # Captions, alerts and BigNumber headings render inline Markdown, with raw HTML escaped (#26).
    assume(text.strip())
    _check(lambda: bf.Group(bf.Alert(text, title=text), bf.BigNumber(text, 1),
                            bf.Code("x", caption=text), columns=3))
    html = bf.stringify(bf.Briefing(bf.Alert(text, title=text)), now=NOW)
    for tag in parse_report(html).select(".bf-alert__message *, .bf-alert__title *"):
        assert tag.name in ("strong", "em", "code", "a"), tag
        assert set(tag.attrs) <= {"href"}, tag
        assert not str(tag.get("href", "")).lower().startswith(("javascript:", "vbscript:", "data:"))


@given(df=dataframes())
def test_dataprofile_renders_any_frame(df: pd.DataFrame) -> None:
    _check(lambda: bf.lab.DataProfile(df))


@given(df=dataframes())
def test_datadive_renders_any_frame(df: pd.DataFrame) -> None:
    _check(lambda: bf.lab.DataDive(df))


@given(a=dataframes(), b=dataframes(), name=texts.filter(lambda s: s.strip() and s != "b"))
def test_datacompare_renders_any_two_frames(a: pd.DataFrame, b: pd.DataFrame, name: str) -> None:
    _check(lambda: bf.lab.DataCompare({name: a, "b": b}))


_HOSTILE = st.lists(st.sampled_from([
    "<script>alert(1)</script>", "<img src=x onerror=alert(1)>", "[x](javascript:alert(1))", "<b>", "</div>",
    "<!--", "**bold", "[ok](https://example.org)", "![i](https://example.org/i.png)", "\n\n- item", "<iframe>",
    "<a href='javascript:x'>a</a>", "`code", "<style>body{}</style>", "&lt;", "\u0000",
]), max_size=10).map("".join)


@given(answers=st.lists(st.one_of(_HOSTILE, texts), min_size=2, max_size=4), prompt=texts, url=st.one_of(
    st.sampled_from(["javascript:alert(1)", "https://example.org/a", "data:text/html,x", "//evil", ""]), texts))
def test_responsecompare_keeps_hostile_answers_inert(answers: list[str], prompt: str, url: str) -> None:
    # Answers are model output (#242): whatever they hold, the page and every packed view stay inert.
    from tests.test_lab.test_responses import views

    cases = pd.DataFrame({"case": ["c1", "c2"], "prompt": [prompt, "second"]})
    responses = pd.DataFrame({"case": ["c1", "c1", "c2", "c2"][: len(answers)],
                              "model": ["m1", "m2", "m1", "m2"][: len(answers)], "response": answers})
    sources = pd.DataFrame({"case": ["c1"], "model": ["m1"], "url": [url], "title": [prompt]})
    block = bf.lab.ResponseCompare(cases, responses, sources=sources)
    _check(lambda: block)
    for view in views(bf.stringify(bf.Briefing(block))):
        soup = parse_report(f"<div>{view}</div>")
        assert not soup.select("script, style, iframe, img, object, embed")
        for tag in soup.find_all(True):
            assert not [a for a in tag.attrs if a.lower().startswith("on")], tag
        for link in soup.select("a[href]"):
            assert str(link["href"]).lower().startswith(("http://", "https://")), link
