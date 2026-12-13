"""lab.RankTracker (#243): rank-biased overlap, the top at each step, the frame's checks, the drawing."""
from __future__ import annotations

import json
import typing as t

import pandas as pd
import pytest

import briefing as bf
from briefing.lab._ranks import rbo
from briefing.lab._render_ranks import card_html
from tests.golden import static_files
from tests.html_helpers import attr, find_one, parse

P = 0.9


def _frame() -> pd.DataFrame:
    """Four days of a top 3: a stays first, b and c swap, d enters on day 3 and leaves on day 4."""
    days = pd.to_datetime(["2026-01-01", "2026-01-02", "2026-01-03", "2026-01-04"])
    order = [["a", "b", "c"], ["a", "c", "b"], ["a", "d", "b"], ["a", "b", "c"]]
    rows = [{"date": day, "item": item, "rank": r + 1, "url": f"https://{item}.example.org/"}
            for day, items in zip(days, order, strict=True) for r, item in enumerate(items)]
    return pd.DataFrame(rows)


# ── rank-biased overlap ───────────────────────────────────────────────────────


def test_identical_and_disjoint_lists() -> None:
    assert rbo(list("abcde"), list("abcde")) == 1.0
    assert rbo(list("abc"), list("xyz")) == 0.0
    assert rbo([], []) == 1.0 and rbo(["a"], []) == 0.0


def test_one_swap_by_hand() -> None:
    # [a, b] against [b, a]: X1 = 0, X2 = 2, so RBO = (1 − p)/p · (2/2 · p²) + 2/2 · p² = p.
    assert rbo(["a", "b"], ["b", "a"]) == pytest.approx(P)
    # [a, b, c] against [a, c, b]: X = 1, 1, 3.
    expected = (1 - P) / P * (P + P ** 2 / 2 + P ** 3) + P ** 3
    assert rbo(list("abc"), list("acb")) == pytest.approx(expected)


def test_different_lengths_by_hand() -> None:
    # S = [a, b, c, d] (l = 4), L = [b, x] (s = 2): X1 = 0, X2 = 1, X3 = 1, X4 = 1; X_s = 1.
    total = 0 + P ** 2 / 2 + P ** 3 / 3 + P ** 4 / 4  # X_d / d · p^d
    total += 1 * (3 - 2) / (2 * 3) * P ** 3 + 1 * (4 - 2) / (2 * 4) * P ** 4  # the extrapolated tail
    expected = (1 - P) / P * total + ((1 - 1) / 4 + 1 / 2) * P ** 4
    assert rbo(list("abcd"), ["b", "x"]) == pytest.approx(expected)
    assert rbo(["b", "x"], list("abcd")) == pytest.approx(expected)  # symmetric


# ── the top at each step ──────────────────────────────────────────────────────


def test_each_item_through_the_top() -> None:
    tracking = bf.lab.RankTracker(_frame(), top=3).tracking
    assert tracking.steps == ["2026-01-01", "2026-01-02", "2026-01-03", "2026-01-04"]
    by_name = {item.name: item for item in tracking.items}
    assert [i.name for i in tracking.items] == ["a", "d", "b", "c"]  # by best rank, then median: d 2, b 2.5
    assert by_name["c"].ranks == [3, 2, None, 3]
    c = by_name["c"]
    assert (c.best, c.median, c.worst, c.steps_in) == (2, 3.0, 3, 3)
    assert by_name["d"].ranks == [None, None, 2, None]


def test_change_between_steps_and_the_largest_flagged() -> None:
    tracking = bf.lab.RankTracker(_frame(), top=3).tracking
    assert tracking.change == pytest.approx([1 - rbo(list("abc"), list("acb")), 1 - rbo(list("acb"), list("adb")),
                                             1 - rbo(list("adb"), list("abc"))])
    assert tracking.flagged == [0, 1, 2]  # three transitions, all flagged
    smaller = bf.lab.RankTracker(_frame(), top=1).tracking  # a is first every day: nothing changes
    assert smaller.change == [0.0, 0.0, 0.0] and smaller.flagged == []


def test_runs_instead_of_dates() -> None:
    frame = _frame().rename(columns={"date": "run"}).assign(run=lambda f: f["run"].dt.day * 10)
    tracking = bf.lab.RankTracker(frame, top=3).tracking
    assert (tracking.unit, tracking.steps) == ("run", ["10", "20", "30", "40"])


@pytest.mark.parametrize(("frame", "message"), [
    (_frame().drop(columns="date"), "'ranks' needs the columns run, item, rank"),
    (_frame().drop(columns="rank"), "'ranks' needs the columns date, item, rank"),
    (_frame().assign(rank=1.5), "whole numbers from 1"),
    (_frame().assign(rank=0), "whole numbers from 1"),
    (_frame().assign(rank="1"), "column 'rank' holds numbers"),
    (_frame().assign(item=["a"] * 12), "ranks 'a' twice at 2026-01-01"),
    (_frame().iloc[:0], "'ranks' is empty"),
])
def test_the_frame_is_checked(frame: pd.DataFrame, message: str) -> None:
    with pytest.raises(bf.BriefingError, match=message):
        bf.lab.RankTracker(frame, top=3)


@pytest.mark.parametrize("top", [0, 21, 2.5, True])
def test_top_is_one_to_twenty(top: object) -> None:
    with pytest.raises(bf.BriefingError, match="'top' is a whole number from 1 to 20"):
        bf.lab.RankTracker(_frame(), top=top)  # type: ignore[arg-type]


def test_more_than_400_steps_is_an_error() -> None:
    frame = pd.DataFrame({"run": range(401), "item": "a", "rank": 1})
    with pytest.raises(bf.BriefingError, match="up to 400 runs; 'ranks' has 401"):
        bf.lab.RankTracker(frame)


# ── the drawing ───────────────────────────────────────────────────────────────


def _soup(*blocks: t.Any) -> t.Any:
    return parse(bf.stringify(bf.Briefing(*blocks)))


def test_entries_and_exits_are_marked() -> None:
    soup = _soup(bf.lab.RankTracker(_frame(), top=3))
    c = find_one(soup, '.bf-rt__item[aria-label^="c:"]')  # in on days 1–2, out on day 3, back for day 4
    assert len(c.select(".bf-rt__leave")) == 1 and len(c.select(".bf-rt__dot")) == 1
    b = find_one(soup, '.bf-rt__item[aria-label^="b:"]')
    assert b.select(".bf-rt__enter, .bf-rt__leave") == []  # in the top every day
    reenter = bf.lab.RankTracker(pd.concat([_frame(), _frame().assign(date=_frame()["date"] + pd.Timedelta(days=4))]),
                                 top=3)
    d = find_one(_soup(reenter), '.bf-rt__item[aria-label^="d:"]')
    assert len(d.select(".bf-rt__dot")) == 2  # two one-day visits
    d = find_one(soup, '.bf-rt__item[aria-label^="d:"]')  # one day in the top: a dot only
    assert len(d.select(".bf-rt__dot")) == 1 and d.select(".bf-rt__enter, .bf-rt__leave") == []
    long_frame = pd.DataFrame({"run": [1, 2, 3, 3, 4, 4], "item": ["a", "a", "a", "b", "b", "a"],
                               "rank": [1, 1, 2, 1, 1, 2]})
    entering = find_one(_soup(bf.lab.RankTracker(long_frame, top=1)), '.bf-rt__item[aria-label^="b:"]')
    assert len(entering.select(".bf-rt__enter")) == 1  # enters the top 1 on run 3 and stays
    assert [n.get_text() for n in find_one(soup, '.bf-rt__item[aria-label^="a:"]').select(".bf-rt__name")] == ["a", "a"]


def test_the_last_date_label_has_room() -> None:
    # 30 dates labelled every 3 steps: the 28th date's label used to run into the 30th's (#267).
    from briefing.lab._render_ranks import _LEFT, _STEP

    days = pd.date_range("2026-10-01", periods=30, freq="D")
    frame = pd.DataFrame([{"date": day, "item": item, "rank": r + 1}
                          for day in days for r, item in enumerate("abc")])
    labels = _soup(bf.lab.RankTracker(frame, top=3)).select("text.bf-rt__step")
    steps = [(int(attr(label, "x")) - _LEFT) // _STEP for label in labels]
    every = 3  # ceil(84 px a label / 28 px a step)
    assert steps[0] == 0 and steps[-1] == 29
    assert labels[0].get_text() == "2026-10-01" and labels[-1].get_text() == "2026-10-30"
    assert min(b - a for a, b in zip(steps, steps[1:], strict=False)) >= every
    assert steps == [0, 3, 6, 9, 12, 15, 18, 21, 24, 29]
    short = _soup(bf.lab.RankTracker(frame[frame["date"] < days[2]], top=3)).select("text.bf-rt__step")
    assert [label.get_text() for label in short] == ["2026-10-01", "2026-10-02"]  # both ends, even when close


def test_cards_link_only_web_addresses() -> None:
    tracking = bf.lab.RankTracker(_frame(), top=3).tracking
    card = parse(card_html(tracking.items[0], tracking))
    assert attr(find_one(card, "a"), "href") == "https://a.example.org/"
    bad = bf.lab.RankTracker(_frame().assign(url="javascript:alert(1)"), top=3).tracking
    assert parse(card_html(bad.items[0], bad)).select("a") == []
    soup = _soup(bf.lab.RankTracker(_frame(), top=3))
    cards = json.loads(find_one(soup, "script.bf-rt__data").get_text())["cards"]
    names = [item.name for item in tracking.items]
    assert len(cards) == 4 and "in the top 3 for 3 of 4 dates" in cards[names.index("c")]


def test_an_item_selects_its_rows() -> None:
    soup = _soup(bf.lab.RankTracker(_frame(), top=3, selects="rows"), bf.DataTable(_frame(), name="rows"))
    tests = {attr(g, "data-bf-label"): json.loads(attr(g, "data-bf-test")) for g in soup.select("[data-bf-hit]")}
    assert tests["b"] == {"kind": "value", "column": "item", "value": "b"}
    numbers = _frame().assign(item=_frame()["item"].map({"a": 1, "b": 2, "c": 3, "d": 4}))
    soup = _soup(bf.lab.RankTracker(numbers, top=3, selects="rows"), bf.DataTable(numbers, name="rows"))
    tests = {attr(g, "data-bf-label"): json.loads(attr(g, "data-bf-test")) for g in soup.select("[data-bf-hit]")}
    assert tests["2"] == {"kind": "range", "column": "item", "min": 2.0, "max": 2.0, "closed": "both"}
    lacking = _soup(bf.lab.RankTracker(_frame(), top=3, selects="rows"),
                    bf.DataTable(_frame().drop(columns="item"), name="rows"))
    assert attr(find_one(lacking, ".bf-rt__scroll"), "title") == "The DataTable 'rows' has no column 'item'."


def test_validate_and_round_trip() -> None:
    report = bf.Briefing(bf.lab.RankTracker(_frame(), top=3, selects="rows"), bf.DataTable(_frame(), name="rows"))
    assert bf.validate(report) == []
    spec, data = bf.to_spec(report)
    assert bf.stringify(bf.from_spec(json.dumps(spec), data)) == bf.stringify(report)


def test_its_script_and_styles_ship_only_with_it() -> None:
    files = static_files()
    plain = bf.stringify(bf.Briefing(bf.Text("x")))
    html = bf.stringify(bf.Briefing(bf.lab.RankTracker(_frame()), bf.lab.RankTracker(_frame())))
    for path in ("lab/static/ranks.js", "lab/static/ranks.css"):
        assert files[path] not in plain and html.count(files[path]) == 1
