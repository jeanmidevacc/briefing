"""Steps and Timeline (#273): HTML and CSS drawn by Python, with no script.

Their stylesheet, ``static/diagrams.css``, is inlined only in reports, fragments and decks that
hold one of them.
"""
from __future__ import annotations

import html as _html
import re
from importlib.resources import files

from briefing.blocks.diagrams import Steps, Timeline
from briefing.renderers.inline import inline_markdown
from briefing.renderers.registry import IdGen, register_renderer

DIAGRAMS_CSS = (files("briefing") / "static" / "diagrams.css").read_text(encoding="utf-8")


def _word_ems(labels: list[str]) -> float:
    """How wide the longest word of *labels* is, in em of its font (#344).

    ``diagrams.css`` sizes every label of the row with it, so that word fits its box on one line
    and the labels shrink together, as a row of BigNumber values does (#271).
    """
    from briefing.renderers.html import value_ems  # html.py imports this module

    words = (w for label in labels for w in _html.unescape(re.sub(r"<[^>]+>", "", label)).split())
    return max((value_ems(w) for w in words), default=1.0)


def _render_steps(block: Steps, _: IdGen) -> str:
    labels = [inline_markdown(text) for text, _note in block.steps]
    items = []
    for i, (_text, note) in enumerate(block.steps, start=1):
        here = block.current == i
        cls = "bf-steps__step" + (" bf-steps__step--current" if here else "")
        current = ' aria-current="step"' if here else ""
        note_html = f'<span class="bf-steps__note">{inline_markdown(note)}</span>' if note else ""
        items.append(f'<li class="{cls}"{current}><span class="bf-steps__number">{i}</span>'
                     f'<span class="bf-steps__text">{labels[i - 1]}</span>{note_html}</li>')
    return (f'<div class="bf-block bf-steps" style="--bf-steps: {len(block.steps)}; '
            f'--bf-word-ems: {_word_ems(labels):g}">'
            f'<ol class="bf-steps__list">{"".join(items)}</ol></div>')


def _render_timeline(block: Timeline, _: IdGen) -> str:
    count = len(block.milestones)
    now = block.now
    items = []
    for i, (when, what) in enumerate(block.milestones, start=1):
        state = "" if now is None else " bf-timeline__milestone--done" if i < now else (
            " bf-timeline__milestone--current" if i == now else "")
        current = ' aria-current="step"' if now is not None and i == now else ""
        items.append(f'<li class="bf-timeline__milestone{state}"{current}>'
                     f'<span class="bf-timeline__when">{inline_markdown(when)}</span>'
                     f'<span class="bf-timeline__dot" aria-hidden="true"></span>'
                     f'<span class="bf-timeline__what">{inline_markdown(what)}</span></li>')
    style = f"--bf-milestones: {count}"
    marker = ""
    if now is not None:
        style += f"; --bf-now: {(now - 0.5) / count:.4f}"
        if now != int(now):  # between two milestones: a marker of its own
            marker = (f'<div class="bf-timeline__now">'
                      f'<span class="bf-timeline__now-label">{_html.escape(block.now_label)}</span></div>')
    return (f'<div class="bf-block bf-timeline{" bf-timeline--now" if now is not None else ""}" style="{style}">'
            f'{marker}<ol class="bf-timeline__list">{"".join(items)}</ol></div>')


register_renderer(Steps, _render_steps, css_asset=DIAGRAMS_CSS)
register_renderer(Timeline, _render_timeline, css_asset=DIAGRAMS_CSS)

__all__ = ["DIAGRAMS_CSS"]
