"""lab.Threshold (#240): metrics at 101 thresholds, the predictions frame's checks, the matrix's selection."""
from __future__ import annotations

import json
import typing as t

import numpy as np
import pandas as pd
import pytest

import briefing as bf
from briefing.lab._render_threshold import cell_test
from briefing.lab._threshold import At
from tests.golden import static_files
from tests.html_helpers import attr, find_one, parse

# The textbook example: two negatives (0.1, 0.4) and two positives (0.35, 0.8).
_SMALL = pd.DataFrame({"score": [0.1, 0.4, 0.35, 0.8], "label": [False, False, True, True]})


def _metrics(frame: pd.DataFrame = _SMALL) -> t.Any:
    return bf.lab.Threshold(frame).metrics


def _soup(*blocks: t.Any) -> t.Any:
    return parse(bf.stringify(bf.Briefing(*blocks)))


# ── the numbers ───────────────────────────────────────────────────────────────


def test_a_hand_checked_threshold() -> None:
    at = _metrics().at[50]  # 0.8 is predicted yes; 0.35 is missed; 0.1 and 0.4 are rejected
    assert (at.tp, at.fn, at.fp, at.tn) == (1, 1, 0, 2)
    assert (at.precision, at.recall, at.accuracy) == (1.0, 0.5, 0.75)
    assert at.f1 == pytest.approx(2 / 3)
    assert at.texts() == ["1", "1", "0", "2", "50.0%", "50.0%", "0.0%", "100.0%", "1.000", "0.500", "0.667", "0.750"]


def test_a_score_equal_to_the_threshold_is_predicted_yes() -> None:
    at = _metrics().at[35]
    assert (at.tp, at.fp) == (2, 1)  # 0.35, 0.8 and 0.4 are at least 0.35


def test_the_edge_thresholds() -> None:
    metrics = _metrics(pd.DataFrame({"score": [0.0, 1.0, 0.5], "label": [False, True, True]}))
    assert (metrics.at[0].tp, metrics.at[0].fp) == (2, 1)  # every score is at least 0
    assert (metrics.at[100].tp, metrics.at[100].fp, metrics.at[100].fn) == (1, 0, 1)  # only a score of 1


def test_auc_and_best_f1() -> None:
    metrics = _metrics()
    assert metrics.auc == pytest.approx(0.75)  # 3 of the 4 positive–negative pairs are ordered right
    assert metrics.best == 11  # 0.11 to 0.35 keep both positives and one negative: F1 0.8, the lowest first
    tied = _metrics(pd.DataFrame({"score": [0.5, 0.5], "label": [True, False]}))
    assert tied.auc == pytest.approx(0.5)


def test_no_positives_leave_recall_and_auc_undefined() -> None:
    metrics = _metrics(pd.DataFrame({"score": [0.2, 0.7], "label": [False, False]}))
    assert metrics.auc is None and metrics.at[50].recall is None
    assert metrics.at[50].texts()[8:] == ["0.000", "—", "0.000", "0.500"]  # precision 0 of 1 predicted yes
    html = bf.stringify(bf.Briefing(bf.lab.Threshold(pd.DataFrame({"score": [0.2, 0.7], "label": [False, False]}))))
    assert "ROC AUC" not in html


def test_the_counts_match_pandas_at_every_threshold() -> None:
    predictions = bf.datasets.load("evals").predictions
    metrics = _metrics(predictions)
    for i in range(101):
        yes = predictions["score"] >= i / 100
        assert metrics.at[i].tp == int((yes & predictions["label"]).sum()), i
        assert metrics.at[i].fp == int((yes & ~predictions["label"]).sum()), i


def test_ties_round_the_same_way_everywhere() -> None:
    # 1/16 = 0.0625 sits exactly between 0.062 and 0.063: formatted once, in Python, for the page.
    assert At(tp=1, fp=15, fn=0, tn=0).texts()[8] == f"{1 / 16:.3f}"


def test_the_page_carries_aggregates_whatever_the_rows() -> None:
    rng = np.random.default_rng(0)
    big = pd.DataFrame({"score": rng.random(200_000), "label": rng.random(200_000) < 0.3})
    html = bf.stringify(bf.Briefing(bf.lab.Threshold(big)))
    small = bf.stringify(bf.Briefing(bf.lab.Threshold(_SMALL)))
    assert len(html) - len(small) < 10_000


# ── the frame's checks ────────────────────────────────────────────────────────


@pytest.mark.parametrize(("frame", "message"), [
    (_SMALL.rename(columns={"score": "proba"}), r"needs the columns score, label; it has proba, label. Rename"),
    (_SMALL.iloc[:0], "'predictions' is empty"),
    (_SMALL.assign(score=["a", "b", "c", "d"]), "column 'score' holds numbers from 0 to 1"),
    (_SMALL.assign(score=t.cast(t.Any, [0.1, None, 0.2, 0.3])), "1 row without a score; drop them first"),
    (_SMALL.assign(score=[0.1, 1.5, 0.2, -1.0]), "2 scores outside 0 to 1"),
    (_SMALL.assign(label=["yes", "no", "yes", "no"]), "column 'label' holds True or False"),
    (_SMALL.assign(label=t.cast(t.Any, [True, None, False, True])), "1 row without a label"),
    (_SMALL.assign(label=[0, 2, 1, 0]), "column 'label' holds True or False"),
])
def test_the_predictions_are_checked(frame: pd.DataFrame, message: str) -> None:
    with pytest.raises(bf.BriefingError, match=message):
        bf.lab.Threshold(frame)


def test_labels_may_be_ones_and_zeros_and_other_columns_are_ignored() -> None:
    ones = bf.lab.Threshold(_SMALL.assign(label=[0, 0, 1, 1], extra=["x"] * 4))
    assert ones.metrics == bf.lab.Threshold(_SMALL).metrics


# ── the HTML and the selection ────────────────────────────────────────────────


def test_it_draws_the_default_threshold_and_carries_every_other() -> None:
    soup = _soup(bf.lab.Threshold(_SMALL))
    assert [c.get_text() for c in soup.select(".bf-thr__count")] == ["1", "1", "0", "2"]
    assert attr(find_one(soup, ".bf-thr__best"), "data-index") == "11"
    data = json.loads(find_one(soup, "script.bf-thr__data").get_text())
    assert len(data["texts"]) == 101 and data["texts"][35][:4] == ["2", "0", "1", "1"]
    assert data["labels"] is None and soup.select("[data-bf-hit]") == []


def test_every_chart_labels_both_axes() -> None:
    # The charts labelled their x axis with 0 and 1 only, and their y axis not at all (#269).
    from briefing.lab._render_threshold import _Y0, _Y1

    soup = _soup(bf.lab.Threshold(bf.datasets.load("evals").predictions))
    for chart in ("pr", "roc", "hist"):
        svg = find_one(soup, f"svg.bf-thr__{chart}")
        assert [x.get_text() for x in svg.select("text.bf-thr__tick:not(.bf-thr__tick--y)")] == ["0", "0.5", "1"]
        ticks = svg.select("text.bf-thr__tick--y")
        if chart != "hist":
            assert [y.get_text() for y in ticks] == ["0", "0.5", "1"]
            assert [float(attr(y, "y")) - 3 for y in ticks] == [_Y1, (_Y0 + _Y1) / 2, _Y0]
            continue
        # The histogram's top tick is a count, placed on the bars' own scale.
        bars = svg.select("rect.bf-thr__bar")
        scale = {round(float(attr(b, "height")) / int(b.get_text().replace(",", "")), 6) for b in bars}
        assert len(scale) == 1  # pixels per example, the same for every bar
        zero, top = ticks
        assert zero.get_text() == "0" and float(attr(zero, "y")) - 3 == _Y1
        value = int(top.get_text().replace("k", "000"))
        assert float(attr(top, "y")) - 3 == pytest.approx(_Y1 - value * scale.pop(), abs=0.01)


@pytest.mark.parametrize(("top", "tick"), [
    (0, (1, "1")), (7, (7, "7")), (37, (30, "30")), (999, (900, "900")), (1234, (1000, "1k")),
    (99_999, (90_000, "90k")), (2_500_000, (2_000_000, "2M")),
])
def test_the_histogram_tick_is_a_round_count_written_short(top: int, tick: tuple[int, str]) -> None:
    from briefing.lab._render_threshold import count_tick

    assert count_tick(top) == tick


def test_a_matrix_cell_selects_its_score_range_and_class() -> None:
    soup = _soup(bf.lab.Threshold(_SMALL, selects="rows"), bf.DataTable(_SMALL, name="rows"))
    tests = {attr(c, "data-cell"): json.loads(attr(c, "data-bf-test")) for c in soup.select("[data-bf-hit]")}
    assert tests["tp"] == {"kind": "all", "tests": [
        {"kind": "range", "column": "score", "min": 0.5, "max": 1, "closed": "both"},
        {"kind": "value", "column": "label", "value": "True"}]}
    assert tests["tn"]["tests"][0] == {"kind": "range", "column": "score", "min": 0, "max": 0.5}
    assert attr(find_one(soup, '[data-cell="fp"]'), "data-bf-label") == "≥ 0.50, actually no"


def test_a_numeric_label_is_selected_by_its_number() -> None:
    frame = _SMALL.assign(label=[0, 0, 1, 1])
    soup = _soup(bf.lab.Threshold(frame, selects="rows"), bf.DataTable(frame, name="rows"))
    data = json.loads(find_one(soup, "script.bf-thr__data").get_text())
    assert data["labels"]["yes"] == {"kind": "range", "column": "label", "min": 1.0, "max": 1.0, "closed": "both"}
    assert cell_test("fn", 20, data["labels"])["tests"][0]["max"] == 0.2


def test_a_receiver_without_score_or_label_makes_the_matrix_unclickable() -> None:
    soup = _soup(bf.lab.Threshold(_SMALL, selects="rows"), bf.DataTable(_SMALL.drop(columns="label"), name="rows"))
    assert soup.select("[data-bf-hit]") == []
    assert attr(find_one(soup, ".bf-thr__matrix"), "title") == "The DataTable 'rows' has no column 'label'."


def test_validate_and_round_trip() -> None:
    report = bf.Briefing(bf.lab.Threshold(_SMALL, selects="rows"), bf.DataTable(_SMALL, name="rows"))
    assert bf.validate(report) == []
    spec, data = bf.to_spec(report)
    assert bf.stringify(bf.from_spec(json.dumps(spec), data)) == bf.stringify(report)


def test_its_script_and_styles_ship_only_with_it() -> None:
    files = static_files()
    plain = bf.stringify(bf.Briefing(bf.Text("x")))
    html = bf.stringify(bf.Briefing(bf.lab.Threshold(_SMALL), bf.lab.Threshold(_SMALL)))
    for path in ("lab/static/threshold.js", "lab/static/threshold.css"):
        assert files[path] not in plain and html.count(files[path]) == 1
