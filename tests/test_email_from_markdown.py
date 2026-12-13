"""bf.email.from_markdown (#284): an email digest written in Markdown, with Python supplying values and blocks."""
from __future__ import annotations

import warnings

import pandas as pd
import pytest

import briefing as bf


def _kinds(digest: bf.email.Digest) -> list[str]:
    return [type(b).__name__ for b in digest.blocks]


def test_prose_and_slots_make_the_digest() -> None:
    digest = bf.email.from_markdown(
        "**{failing} sources** below target.\n\n::: block kpis\n[calls, failed]\n:::\n\nDetails in the report.",
        values={"failing": 2},
        blocks={"kpis": bf.Group(bf.BigNumber("Calls", 1284), bf.BigNumber("Failed", "2.1%"), columns=2)},
        link="https://example.com/report.html",
        footer="Data team",
    )
    assert _kinds(digest) == ["Text", "Group", "Text"]
    assert isinstance(first := digest.blocks[0], bf.Text)
    assert first.content == "**2 sources** below target."
    assert digest.link == "https://example.com/report.html"
    assert digest.footer == "Data team"


def test_a_dataframe_in_a_slot_is_a_table() -> None:
    digest = bf.email.from_markdown("::: block rows\n:::", blocks={"rows": pd.DataFrame({"a": [1, 2]})})
    assert _kinds(digest) == ["Table"]


@pytest.mark.parametrize("block", [
    bf.DataTable(pd.DataFrame({"a": [1]})),
    bf.Code("print(1)"),
    bf.Group(bf.Text("ok"), bf.Code("print(1)")),
])
def test_a_block_an_email_cant_show_is_an_error_that_lists_the_allowed_ones(block: bf.Block) -> None:
    with pytest.raises(bf.BriefingError) as caught:
        bf.email.from_markdown("Hello.\n\n::: block extra\n:::", blocks={"extra": block})
    message = str(caught.value)
    assert message.startswith("<markdown>:3: the slot 'extra': an email can't show a ")
    assert "A digest takes Text, BigNumber, Alert, Group, Plot, Table" in message


def test_a_table_of_more_than_30_rows_is_an_error() -> None:
    with pytest.raises(bf.BriefingError, match=r"<markdown>:1: the slot 'rows': a Table in an email shows at most 30"):
        bf.email.from_markdown("::: block rows\n:::", blocks={"rows": pd.DataFrame({"a": range(31)})})


def test_it_gives_no_experimental_warning() -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        bf.email.from_markdown("Hello.")


@pytest.mark.parametrize(("markdown", "options", "match"), [
    ("{missing}", {}, r"<markdown>:1: no value for \{missing\}"),
    ("::: block kpis\n:::", {}, r"<markdown>:1: no block for the slot 'kpis'"),
    ("Hi.", {"blocks": {"kpis": bf.Text("x")}}, r"bf.email.from_markdown: blocks \['kpis'\] have no slot"),
    ("\n", {}, r"<markdown>: the email is empty"),
    ("Hi.", {"link": "report.html"}, r"Digest: link is the full report's address"),
])
def test_errors_say_where(markdown: str, options: dict[str, object], match: str) -> None:
    with pytest.raises(bf.BriefingError, match=match):
        bf.email.from_markdown(markdown, **options)  # type: ignore[arg-type]


def test_it_renders_the_same_email_as_the_digest_written_in_python() -> None:
    kpis = bf.Group(bf.BigNumber("Calls", 1284), bf.BigNumber("Failed", "2.1%"), columns=2)
    from_markdown = bf.email.from_markdown("Two sources fell.\n\n::: block kpis\n:::", blocks={"kpis": kpis},
                                           link="https://example.com/r.html")
    by_hand = bf.email.Digest(bf.Text("Two sources fell."), kpis, link="https://example.com/r.html")
    assert bf.email.to_html(from_markdown) == bf.email.to_html(by_hand)
