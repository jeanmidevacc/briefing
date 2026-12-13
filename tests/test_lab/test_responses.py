"""lab.ResponseCompare (#242): answers side by side, untrusted Markdown, runs, sources, gaps and checks."""
from __future__ import annotations

import base64
import json
import typing as t
import zlib

import pandas as pd
import pytest

import briefing as bf
from briefing.lab._render_responses import answer_html, order
from tests.golden import static_files
from tests.html_helpers import attr, find_one, parse

_EVALS = bf.datasets.load("evals")
_CASES = pd.DataFrame({"case": ["a", "b"], "prompt": ["Books on whales?", "Bedtime stories?"]})
_RESPONSES = pd.DataFrame({
    "case": ["a", "a", "b", "a"], "model": ["v1", "v2", "v1", "v2"], "run": [1, 1, 1, 2],
    "response": ["**Moby Dick**", "Old answer", "Goodnight Moon", "New *answer*"],
    "rationale": ["Fine.", "Stale.", "Good.", "Better."],
})
_SCORES = pd.DataFrame({"case": ["a", "a", "b"], "model": ["v1", "v2", "v1"], "metric": ["grade"] * 3,
                        "value": [1.0, 3.0, 2.0]})
_SOURCES = pd.DataFrame({"case": ["a", "a", "a"], "model": ["v2", "v2", "v2"], "run": [1, 2, 2],
                         "url": ["https://old.example.org/x", "https://new.example.org/y", "javascript:alert(1)"],
                         "title": ["Old", "New", "Bad"]})


def _block(**kwargs: t.Any) -> bf.lab.ResponseCompare:
    frames: dict[str, t.Any] = {"scores": _SCORES, "sources": _SOURCES, **kwargs}
    return bf.lab.ResponseCompare(_CASES, _RESPONSES, **frames)


def _soup(block: bf.lab.ResponseCompare) -> t.Any:
    return parse(bf.stringify(bf.Briefing(block)))


def views(html: str) -> list[str]:
    """Every case's view, as the page unpacks them (raw deflate, then base64: renderers/pack.py)."""
    script = find_one(parse(html), "script.bf-rsp__data")
    packed = json.loads(script.get_text())
    data = json.loads(zlib.decompress(base64.b64decode(packed), -15).decode("utf-8"))
    out: list[str] = data["views"]
    return out


# ── untrusted Markdown ────────────────────────────────────────────────────────


@pytest.mark.parametrize(("text", "absent", "present"), [
    ("<script>alert(1)</script>", "<script>", "&lt;script&gt;"),
    ("<img src=x onerror=alert(1)>", "<img", "&lt;img"),
    ("![logo](https://example.org/a.png)", "<img", "![logo](https://example.org/a.png)"),
    ("[click](javascript:alert(1))", "href", "[click](javascript:alert(1))"),
    ("[file](file:///etc/passwd)", "href", "[file]"),
    ("<b>unclosed", "<b>", "&lt;b&gt;unclosed"),
])
def test_answers_render_as_inert_markdown(text: str, absent: str, present: str) -> None:
    out = answer_html(text)
    assert absent not in out and present in out


def test_web_links_open_apart() -> None:
    assert answer_html("[docs](https://example.org/d)") == (
        '<p><a href="https://example.org/d" target="_blank" rel="noopener noreferrer">docs</a></p>\n')


# ── what each case shows ──────────────────────────────────────────────────────


def test_the_latest_run_shows_with_its_own_sources() -> None:
    a = _block().comparison.cases[0]
    v2 = a.answers[1]
    assert v2 is not None and (v2.text, v2.run, v2.rationale) == ("New *answer*", "2", "Better.")
    assert [s.url for s in v2.sources] == ["https://new.example.org/y", "javascript:alert(1)"]


def test_a_link_that_isnt_http_is_shown_but_not_linked() -> None:
    view = parse(views(bf.stringify(bf.Briefing(_block())))[0])
    links = view.select("a.bf-rsp__source")
    assert [attr(a, "href") for a in links] == ["https://new.example.org/y"]
    assert attr(links[0], "rel") == "noopener noreferrer" and links[0].get_text() == "new.example.org"
    assert [s.get_text() for s in view.select("span.bf-rsp__source")] == ["javascript:alert(1)"]


def test_two_pages_of_one_site_get_two_labels() -> None:
    # The chips used to show the site alone, so two pages of one site read as a duplicate (#268).
    sources = pd.DataFrame({
        "case": ["b"] * 4, "model": ["v1"] * 4,
        "url": ["https://readers.example.org/cold-machine", "https://other.example.com/x",
                "https://readers.example.org/little-harbor?page=2", "https://readers.example.org/long"],
        "title": ["Cold Machine", "X", None, "A title far too long to fit on a chip whole"],
    })
    view = parse(views(bf.stringify(bf.Briefing(_block(sources=sources))))[1])
    chips = view.select("a.bf-rsp__source")
    assert [c.get_text() for c in chips] == [
        "readers.example.org · Cold Machine", "other.example.com",  # cited once: the site alone
        "readers.example.org · /little-harbor?page=2", "readers.example.org · A title far too long to fit on…"]
    assert [attr(c, "title") for c in chips[:3]] == [
        "Cold Machine\nhttps://readers.example.org/cold-machine", "X\nhttps://other.example.com/x",
        "https://readers.example.org/little-harbor?page=2"]  # the full address, after the title if any


def test_a_missing_answer_says_so_and_scores_become_chips() -> None:
    view = parse(views(bf.stringify(bf.Briefing(_block())))[1])  # b: only v1 answered
    assert [p.get_text() for p in view.select(".bf-rsp__none")] == ["No answer."]
    assert [c.get_text() for c in view.select(".bf-rsp__chip")] == ["grade 2"]


def test_cases_sort_by_their_largest_gap_and_the_first_shows() -> None:
    comparison = _block().comparison
    assert [c.gaps["grade"] for c in comparison.cases] == [2.0, None]
    assert order(comparison, "grade") == [0, 1] and order(comparison, "case") == [0, 1]
    evals = bf.lab.ResponseCompare(_EVALS.cases, _EVALS.responses, scores=_EVALS.scores)
    by_gap = order(evals.comparison, "ndcg@10")
    gaps = [evals.comparison.cases[i].gaps["ndcg@10"] for i in by_gap]
    assert gaps == sorted(gaps, key=lambda g: -t.cast(float, g))
    soup = _soup(evals)
    assert attr(find_one(soup, ".bf-rsp__view"), "data-i") == str(by_gap[0])
    assert attr(find_one(soup, '.bf-rsp__case[aria-pressed="true"]'), "data-i") == str(by_gap[0])


def test_without_scores_the_list_keeps_its_order() -> None:
    soup = _soup(bf.lab.ResponseCompare(_CASES, _RESPONSES))
    assert [o.get_text() for o in soup.select(".bf-rsp__sort option")] == ["Case order"]
    assert soup.select(".bf-rsp__chip") == []


def test_every_case_has_a_view_and_its_search_text() -> None:
    html = bf.stringify(bf.Briefing(bf.lab.ResponseCompare(_EVALS.cases, _EVALS.responses)))
    assert len(views(html)) == len(_EVALS.cases)


def test_the_baseline_comes_first() -> None:
    assert _block(baseline="v2").comparison.models == ["v2", "v1"]
    with pytest.raises(bf.BriefingError, match="'baseline' is one of the models, 'v1', 'v2'; not 'v9'"):
        _block(baseline="v9")


@pytest.mark.parametrize(("responses", "message"), [
    (_RESPONSES.drop(columns="response"), "'responses' needs the columns case, model, response"),
    (_RESPONSES.assign(case=["a", "a", "z", "a"]), "'responses' has cases that 'cases' doesn't list: 'z'"),
    (_RESPONSES.assign(run=[1, 1, 1, 1]), "answers the same case, model and run twice"),
    (_RESPONSES.drop(columns="run"), "answers the same case and model twice"),
    (pd.DataFrame({"case": ["a"] * 5, "model": [f"m{i}" for i in range(5)], "response": ["x"] * 5}),
     "up to 4 models side by side; 'responses' has 5"),
    (_RESPONSES.iloc[:0], "'responses' is empty"),
])
def test_the_responses_are_checked(responses: pd.DataFrame, message: str) -> None:
    with pytest.raises(bf.BriefingError, match=message):
        bf.lab.ResponseCompare(_CASES, responses)


def test_cases_beyond_the_limit_are_an_error() -> None:
    many = pd.DataFrame({"case": range(2001)})
    with pytest.raises(bf.BriefingError, match="up to 2,000 cases; 'cases' has 2,001"):
        bf.lab.ResponseCompare(many, pd.DataFrame({"case": [0], "model": ["m"], "response": ["x"]}))


def test_two_thousand_evals_cases_fit_the_size_budget() -> None:
    big = bf.datasets.load("evals", n=2000)
    html = bf.stringify(bf.Briefing(bf.lab.ResponseCompare(big.cases, big.responses, scores=big.scores,
                                                           sources=big.sources)))
    assert len(html.encode()) < 3_000_000  # the default budget is 10 MB


def test_validate_and_round_trip() -> None:
    report = bf.Briefing(_block(baseline="v1"))
    assert bf.validate(report) == []
    spec, data = bf.to_spec(report)
    assert bf.stringify(bf.from_spec(json.dumps(spec), data)) == bf.stringify(report)


def test_its_scripts_and_styles_ship_only_with_it() -> None:
    files = static_files()
    plain = bf.stringify(bf.Briefing(bf.Text("x")))
    html = bf.stringify(bf.Briefing(_block(), _block()))
    for path in ("lab/static/responses.js", "lab/static/responses.css", "static/unpack.js"):
        assert files[path] not in plain and html.count(files[path]) == 1
