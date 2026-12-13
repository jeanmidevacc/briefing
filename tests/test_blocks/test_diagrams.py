"""bf.Steps and bf.Timeline (#273): what they take, and how they draw."""
from __future__ import annotations

import typing as t

import pytest

import briefing as bf
from briefing.renderers.diagrams import DIAGRAMS_CSS
from tests.html_helpers import attr, classes, parse


def _block(block: bf.Block) -> t.Any:
    return parse(bf.stringify(bf.Briefing(block)))


# ── Steps ────────────────────────────────────────────────────────────────────


def test_steps_are_boxes_in_order_one_highlighted() -> None:
    soup = _block(bf.Steps(["Data", "Model", ("Output", "a *score*")], current=3))
    steps = soup.select(".bf-steps__step")
    assert [s.select_one(".bf-steps__text").get_text() for s in steps] == ["Data", "Model", "Output"]
    assert [s.select_one(".bf-steps__number").get_text() for s in steps] == ["1", "2", "3"]
    assert "bf-steps__step--current" in classes(steps[2]) and attr(steps[2], "aria-current") == "step"
    assert not any("bf-steps__step--current" in classes(s) for s in steps[:2])
    assert steps[2].select_one(".bf-steps__note em").get_text() == "score"
    assert "--bf-steps: 3" in attr(soup.select_one(".bf-steps"), "style")


@pytest.mark.parametrize(("steps", "current", "message"), [
    (["Only one"], None, "give 2 to 8 steps, not 1"),
    ([f"s{i}" for i in range(9)], None, "give 2 to 8 steps, not 9"),
    ("Data, Model", None, "steps is a list"),
    (["Data", ""], None, "needs its text"),
    (["Data", ("Model", "a", "b")], None, "a text or a (text, note) pair"),
    (["Data", "Model"], 3, "current is a step's place, from 1 to 2"),
    (["Data", "Model"], True, "current is a step's place"),
])
def test_steps_say_what_they_take(steps: t.Any, current: t.Any, message: str) -> None:
    with pytest.raises(bf.BriefingError, match=message.replace("(", r"\(").replace(")", r"\)")):
        bf.Steps(steps, current=current)


# ── Timeline ─────────────────────────────────────────────────────────────────


def _milestones() -> list[tuple[str, str]]:
    return [("Jan", "Discovery"), ("Mar", "Pilot"), ("Jun", "Rollout"), ("Sep", "Review")]


def test_a_timeline_marks_what_is_done_and_now_between_two_milestones() -> None:
    soup = _block(bf.Timeline(_milestones(), now=2.5, now_label="Today"))
    milestones = soup.select(".bf-timeline__milestone")
    assert [m.select_one(".bf-timeline__when").get_text() for m in milestones] == ["Jan", "Mar", "Jun", "Sep"]
    assert [("bf-timeline__milestone--done" in classes(m)) for m in milestones] == [True, True, False, False]
    assert soup.select_one(".bf-timeline__now-label").get_text() == "Today"
    # Milestone i sits at (i - 0.5) / n of the width: 2.5 of 4 is at half.
    assert "--bf-now: 0.5000" in attr(soup.select_one(".bf-timeline"), "style")


def test_now_on_a_milestone_marks_it_current_without_a_marker() -> None:
    soup = _block(bf.Timeline(_milestones(), now=2))
    current = soup.select(".bf-timeline__milestone--current")
    assert [m.select_one(".bf-timeline__what").get_text() for m in current] == ["Pilot"]
    assert attr(current[0], "aria-current") == "step"
    assert soup.select_one(".bf-timeline__now") is None


def test_without_now_nothing_is_marked() -> None:
    soup = _block(bf.Timeline(_milestones()))
    assert "bf-timeline--now" not in classes(soup.select_one(".bf-timeline"))
    assert not soup.select(".bf-timeline__milestone--done, .bf-timeline__milestone--current")


@pytest.mark.parametrize(("milestones", "now", "message"), [
    ([("Jan", "Discovery")], None, "give 2 to 10 milestones, not 1"),
    (["Jan", "Mar"], None, r"each milestone is a \(when, what\) pair"),
    (_milestones(), 0.5, "now is a place on the milestones' scale, from 1 to 4"),
    (_milestones(), 5, "from 1 to 4"),
])
def test_a_timeline_says_what_it_takes(milestones: t.Any, now: t.Any, message: str) -> None:
    with pytest.raises(bf.BriefingError, match=message):
        bf.Timeline(milestones, now=now)


# ── both ─────────────────────────────────────────────────────────────────────


def test_their_stylesheet_ships_only_with_them() -> None:
    assert DIAGRAMS_CSS.strip() in bf.stringify(bf.Briefing(bf.Steps(["a", "b"])))
    assert ".bf-steps__list" not in bf.stringify(bf.Briefing(bf.Text("a")))


def test_they_work_on_slides_and_emails_leave_them_out() -> None:
    import warnings

    deck = bf.deck.Deck(bf.deck.Slide(bf.Steps(["a", "b"]), bf.Timeline(_milestones(), now=3)))
    assert parse(bf.deck.to_html(deck)).select(".bf-slide .bf-steps, .bf-slide .bf-timeline")
    with pytest.raises(bf.BriefingError, match="an email can't show a Steps"):
        bf.email.Digest(bf.Steps(["a", "b"]))
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        digest = bf.email.from_report(bf.Briefing(bf.Text("Hello."), bf.Timeline(_milestones())))
    assert "Timeline" in " ".join(str(w.message) for w in caught)
    assert not any(type(b).__name__ == "Timeline" for b in digest.blocks)


def test_they_round_trip_in_json() -> None:
    report = bf.Briefing(bf.Steps(["Data", ("Output", "a score")], current=2),
                         bf.Timeline(_milestones(), now=2.5, now_label="Now"))
    spec, data = bf.to_spec(report)
    assert spec["blocks"][0] == {"type": "Steps", "steps": ["Data", ["Output", "a score"]], "current": 2}
    assert spec["blocks"][1]["milestones"][0] == ["Jan", "Discovery"]
    assert bf.to_spec(bf.from_spec(spec, data)) == (spec, data)
    assert bf.validate(spec, data) == []
