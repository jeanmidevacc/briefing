"""``briefing.inputs`` — fields declared in Python whose values the report's own HTML uses (#259).

Experimental: what these blocks render may change in any release, without a deprecation
period (they warn once, with :class:`~briefing.ExperimentalWarning`).

An input is a block, placed like any other: a slider, a range, a number, a text, a switch
or a choice. Its ``name`` is its key. An :class:`~briefing.HTML` block anywhere in the
report uses its value in three ways:

* ``<b data-bf-value="price"></b>`` shows it, in the input's format (Python writes the
  default value in, so the page reads right before any script runs);
* ``var(--price)`` is the value in CSS (``--band-min`` and ``--band-max`` for a range,
  ``0`` or ``1`` for a switch);
* ``briefing.inputs.watch(element, function (values, changed) {...})`` runs a script of
  your own now and after every change.

briefing computes nothing from the values: the HTML does.

Usage::

    import briefing as bf

    price = bf.inputs.Slider("price", 19, 99, value=49, format="${:,.0f}", label="Price per seat")
    seats = bf.inputs.Number("seats", value=1200, step=50, format="{:,.0f}")

    bf.save(
        bf.Briefing(
            bf.inputs.Bar(price, seats),
            bf.HTML('<p>At <b data-bf-value="price"></b> a seat for <b data-bf-value="seats"></b> seats.</p>'),
        ),
        "pricing.html",
    )
"""
from __future__ import annotations

from briefing.blocks.inputs import Bar, Choice, Input, Number, Range, Slider, Switch, Text

__all__ = ["Bar", "Choice", "Input", "Number", "Range", "Slider", "Switch", "Text"]
