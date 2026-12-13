"""bf.Steps and bf.Timeline in the browser (#273): arrows between boxes, stacking when narrow, and
the timeline's marker where it belongs."""
from __future__ import annotations

import briefing as bf
from tests.test_browser.conftest import Viewer


def test_steps_sit_in_a_row_and_stack_when_narrow(viewer: Viewer) -> None:
    page = viewer.open(bf.stringify(bf.Briefing(bf.Steps(["Data", "Features", "Model", "Output"], current=4))))
    boxes = [page.locator(".bf-steps__step").nth(i).bounding_box() for i in range(4)]
    assert all(b is not None for b in boxes)
    tops = {round(b["y"]) for b in boxes if b}
    assert len(tops) == 1  # one row
    widths = {round(b["width"]) for b in boxes if b}
    assert max(widths) - min(widths) <= 1  # equal boxes
    arrow = page.locator(".bf-steps__step").first.evaluate("el => getComputedStyle(el, '::after').content")
    assert arrow == '""'
    page.set_viewport_size({"width": 400, "height": 900})
    lefts = {round(b["x"]) for i in range(4) if (b := page.locator(".bf-steps__step").nth(i).bounding_box())}
    assert len(lefts) == 1  # one column


def test_the_timeline_marker_sits_between_its_milestones(viewer: Viewer) -> None:
    milestones = [("Jan", "Discovery"), ("Mar", "Pilot"), ("Jun", "Rollout"), ("Sep", "Review")]
    page = viewer.open(bf.stringify(bf.Briefing(bf.Timeline(milestones, now=2.5))))
    dots = [page.locator(".bf-timeline__dot").nth(i).bounding_box() for i in range(4)]
    marker = page.locator(".bf-timeline__now").bounding_box()
    assert marker is not None and all(d is not None for d in dots)
    centres = [d["x"] + d["width"] / 2 for d in dots if d]
    assert abs(marker["x"] - (centres[1] + centres[2]) / 2) < 3
    gaps = [b - a for a, b in zip(centres, centres[1:], strict=False)]
    assert max(gaps) - min(gaps) < 2  # evenly spaced
    # The line runs through the dots' centres.
    line_top = page.locator(".bf-timeline__list").evaluate(
        "el => el.getBoundingClientRect().top + parseFloat(getComputedStyle(el, '::before').top) + 2")
    first = dots[0]
    assert first is not None and abs(line_top - (first["y"] + first["height"] / 2)) < 2
