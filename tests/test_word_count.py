"""Word counts see what a reader sees (#358): HTML tags and link targets aren't words."""
from __future__ import annotations

from pathlib import Path

import briefing as bf
from briefing._mdfile import validate_file
from briefing._prose import count_words
from briefing.deck._rules import MAX_WORDS, deck_rules

#: Ten words a reader sees, in markup with long attributes (as the slide-layouts template's matrix).
_HTML = ('<div style="display: grid; grid-template-columns: auto 1fr 1fr; gap: 8px; align-items: stretch">'
         + "".join(f'<div style="padding: 16px; border-radius: var(--bf-radius); border: 1px solid '
                   f'var(--bf-border); color: var(--bf-muted)"><b>Word{i}</b></div>' for i in range(10))
         + "</div>")


def test_tags_link_targets_and_anchors_are_not_words() -> None:
    assert count_words(_HTML) == 10
    assert count_words("Read [the full report](https://example.com/q4/report-final.html) today.") == 5
    assert count_words("## Revenue fell {#revenue}") == 2


def test_a_slide_of_markup_with_few_words_is_not_long() -> None:
    assert count_words(_HTML * 13) == 130 > MAX_WORDS  # and a long one still is
    deck = bf.deck.Deck(bf.deck.Slide(bf.Text(_HTML), title="A matrix"))
    assert [code for _, code, _ in deck_rules(deck)] == []


def test_an_email_s_link_targets_do_not_count(tmp_path: Path) -> None:
    link = "[a link](https://example.com/" + "/".join(["part"] * 30) + ")"
    words = " ".join(["word"] * 150)
    path = tmp_path / "e.md"
    path.write_text(f"---\ntitle: T\nlink: https://example.com\noutput: email\n---\n\n{words} {link} {link}\n",
                    encoding="utf-8")
    assert [p.code for p in validate_file(path)] == []
