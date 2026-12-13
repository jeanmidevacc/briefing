"""lab.SliceCompare (#241): slices, each model's mean and interval in each, the frames' checks, the selection."""
from __future__ import annotations

import json
import time
import typing as t

import pandas as pd
import pytest

import briefing as bf
from briefing.lab._render_slices import order
from tests.golden import static_files
from tests.html_helpers import attr, find_one, parse

_EVALS = bf.datasets.load("evals")


def _block(**kwargs: t.Any) -> bf.lab.SliceCompare:
    return bf.lab.SliceCompare(_EVALS.cases, _EVALS.scores, **kwargs)


def _soup(*blocks: t.Any) -> t.Any:
    return parse(bf.stringify(bf.Briefing(*blocks)))


def test_sizes_and_means_match_pandas() -> None:
    result = _block().result
    merged = _EVALS.scores.merge(_EVALS.cases, on="case")
    for piece in result.slices:
        if piece.value == "other" or piece.column == "words":
            continue
        rows = merged[merged[piece.column].astype(str) == piece.value]
        assert piece.size == rows["case"].nunique()
        for metric in result.metrics:
            means = rows[rows["metric"] == metric].groupby("model")["value"].mean()
            assert [s.mean for s in piece.stats[metric]] == pytest.approx([means[m] for m in result.models])
    words = next(p for p in result.slices if p.column == "words")  # a whole number: one slice per value
    assert words.size == int((_EVALS.cases["words"] == int(words.value)).sum())


def test_the_planted_drop_is_the_first_row() -> None:
    result = _block().result
    first = result.slices[order(result, "ndcg@10", "drop", 1)[0]]
    assert (first.column, first.value) == ("category", "children's books")
    soup = _soup(_block())
    assert find_one(soup, ".bf-slc__rows .bf-slc__row").get("data-name") == "category = children's books"


def test_intervals_are_the_same_on_every_run_and_hold_the_mean() -> None:
    one, two = _block().result, _block().result
    assert one == two
    for piece in one.slices:
        for stats in piece.stats.values():
            for s in stats:
                assert s.mean is not None and s.low is not None and s.high is not None
                assert s.low <= s.mean <= s.high
    assert bf.stringify(bf.Briefing(_block())) == bf.stringify(bf.Briefing(_block()))


def test_small_slices_are_left_out_and_counted() -> None:
    result = _block(min_size=50).result
    assert all(p.size >= 50 for p in result.slices) and result.left_out > 0
    soup = _soup(_block(min_size=50))
    assert f"{result.left_out} slices with fewer than 50 cases left out." in find_one(soup, ".bf-slc__left").get_text()


def test_numbers_are_binned_and_categories_keep_their_top_values() -> None:
    cases = pd.DataFrame({"case": range(300), "length": [i / 7 for i in range(300)],
                          "topic": [f"t{i % 25}" for i in range(300)]})
    scores = pd.DataFrame({"case": range(300), "model": "m", "metric": "acc", "value": [i % 2 for i in range(300)]})
    result = bf.lab.SliceCompare(cases, scores, min_size=1).result
    length = [p for p in result.slices if p.column == "length"]
    assert len(length) == 8 and sum(p.size for p in length) == 300
    assert length[0].test is not None and length[0].test["kind"] == "bin"
    topics = [p.value for p in result.slices if p.column == "topic"]
    assert len(topics) == 21 and topics[-1] == "other"  # the 20 most common, then the rest


def test_a_case_without_a_models_value_counts_for_the_others() -> None:
    scores = _EVALS.scores[~((_EVALS.scores["case"] == "q0001") & (_EVALS.scores["model"] == "v2"))]
    result = bf.lab.SliceCompare(_EVALS.cases, scores).result
    assert [s.n for s in result.overall["ndcg@10"]] == [240, 239]


def test_the_baseline_comes_first() -> None:
    result = _block(baseline="v2").result
    assert result.models == ["v2", "v1"]
    with pytest.raises(bf.BriefingError, match="'baseline' is one of the models, 'v1', 'v2'; not 'v3'"):
        _block(baseline="v3")


@pytest.mark.parametrize(("cases", "scores", "message"), [
    (_EVALS.cases.rename(columns={"case": "id"}), _EVALS.scores, r"'cases' needs the columns case; it has id"),
    (_EVALS.cases, _EVALS.scores.drop(columns="metric"), "'scores' needs the columns case, model, metric, value"),
    (pd.concat([_EVALS.cases, _EVALS.cases.iloc[:1]]), _EVALS.scores, "lists some cases more than once: 'q0001'"),
    (_EVALS.cases.iloc[1:], _EVALS.scores, "has cases that 'cases' doesn't list: 'q0001'"),
    (_EVALS.cases, pd.concat([_EVALS.scores, _EVALS.scores.iloc[:1]]), "repeat a case, model and metric"),
    (_EVALS.cases, _EVALS.scores.assign(value="x"), "column 'value' holds numbers"),
    (_EVALS.cases, _EVALS.scores.assign(model=[f"m{i % 5}" for i in range(len(_EVALS.scores))]),
     "up to 4 models; 'scores' has 5"),
    (_EVALS.cases, _EVALS.scores.iloc[:0], "'scores' is empty"),
])
def test_the_frames_are_checked(cases: pd.DataFrame, scores: pd.DataFrame, message: str) -> None:
    with pytest.raises(bf.BriefingError, match=message):
        bf.lab.SliceCompare(cases, scores)


@pytest.mark.parametrize("min_size", [0, -1, 2.5, True])
def test_min_size_is_a_whole_number(min_size: object) -> None:
    with pytest.raises(bf.BriefingError, match="'min_size'"):
        _block(min_size=min_size)


def test_every_metric_has_its_rows_and_one_shows_first() -> None:
    soup = _soup(_block())
    tables = soup.select(".bf-slc__table")
    assert [attr(t, "data-metric") for t in tables] == ["0", "1"]
    assert not tables[0].has_attr("hidden") and tables[1].has_attr("hidden")
    gap = find_one(tables[0], ".bf-slc__rows .bf-slc__gap")
    assert attr(gap, "data-gap-text-0") == "—" and gap.get_text() == attr(gap, "data-gap-text-1")


def test_a_slice_selects_its_cases() -> None:
    soup = _soup(_block(selects="rows"), bf.DataTable(_EVALS.cases, name="rows"))
    tests = {attr(n, "data-bf-label"): json.loads(attr(n, "data-bf-test")) for n in soup.select("[data-bf-hit]")}
    assert tests["fr"] == {"kind": "value", "column": "language", "value": "fr"}
    words = next(p.value for p in _block().result.slices if p.column == "words")
    assert tests[words] == {"kind": "range", "column": "words", "min": float(words), "max": float(words),
                            "closed": "both"}
    lacking = _soup(_block(selects="rows"), bf.DataTable(_EVALS.cases.drop(columns="words"), name="rows"))
    titles = {attr(r, "title") for r in lacking.select(".bf-slc__row[data-bf-unselectable]")}
    assert titles == {"The DataTable 'rows' has no column 'words'."}


def test_validate_and_round_trip() -> None:
    report = bf.Briefing(_block(selects="rows", baseline="v1", min_size=40), bf.DataTable(_EVALS.cases, name="rows"))
    assert bf.validate(report) == []
    spec, data = bf.to_spec(report)
    assert bf.stringify(bf.from_spec(json.dumps(spec), data)) == bf.stringify(report)


def test_ten_thousand_cases_render_in_seconds() -> None:
    big = bf.datasets.load("evals", n=10_000)
    three = pd.concat([big.scores, big.scores[big.scores["model"] == "v2"].assign(model="v3")])
    start = time.perf_counter()
    html = bf.stringify(bf.Briefing(bf.lab.SliceCompare(big.cases, three)))
    assert time.perf_counter() - start < 5
    assert len(html) < 400_000  # aggregates, not cases


def test_its_script_and_styles_ship_only_with_it() -> None:
    files = static_files()
    plain = bf.stringify(bf.Briefing(bf.Text("x")))
    html = bf.stringify(bf.Briefing(_block(), _block()))
    for path in ("lab/static/slices.js", "lab/static/slices.css"):
        assert files[path] not in plain and html.count(files[path]) == 1
