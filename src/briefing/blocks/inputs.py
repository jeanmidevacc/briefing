"""Inputs (#259): fields declared in Python whose values a report's own HTML uses.

Each input is a block placed like any other. Its ``name`` is its key: an ``HTML`` block
shows its value with ``data-bf-value="name"``, styles itself with the CSS variable
``--name`` and runs code on it with ``briefing.inputs.watch``. briefing computes nothing
from the values: the HTML does. Rendering lives in ``renderers/inputs.py``; the browser
side in ``static/inputs.js``.
"""
from __future__ import annotations

import math
import typing as t
from collections.abc import Sequence

from briefing._error import BriefingError
from briefing._experimental import experimental
from briefing._inputs_format import check_format, check_number
from briefing.blocks.base import Block, BlockId, BlockOrPrimitive, ContainerBlock

#: How a whole number of steps may miss: floats such as 0.1 + 0.2 aren't exact.
_STEP_TOLERANCE = 1e-9


class Input(Block):
    """Base class of the inputs: a named field whose value the report's HTML uses.

    Args:
        name: The input's key, which HTML uses (``data-bf-value="price"``, ``var(--price)``).
        label: The text next to the field; the name when left out.
    """

    #: What ``static/inputs.js`` reads the field as (``data-bf-kind``).
    kind: t.ClassVar[str] = ""
    #: Marks inputs for the renderer's pre-pass, which knows no input class (``IdGen.enlist``).
    is_input: t.ClassVar[bool] = True
    #: The value the field opens with; each input narrows its type.
    value: t.Any

    def __init__(self, name: BlockId, label: str | None = None) -> None:
        kind = type(self).__name__
        experimental("bf.inputs", stacklevel=4)
        if not isinstance(name, str):
            raise BriefingError(f"{kind}: name is required: the input's key, such as 'price', not {name!r}.")
        if name.startswith("bf-"):
            raise BriefingError(f"{kind}: names that start with 'bf-' are briefing's own (its CSS variables "
                                f"are --bf-*); rename {name!r}.")
        super().__init__(name=name, label=label)
        self.name: str = name

    @property
    def shown_label(self) -> str:
        """The text next to the field: the label, or else the name."""
        return self.label or self.name


def _on_grid(value: float, start: float, step: float) -> bool:
    """Whether *value* is *start* plus a whole number of *step*s, as a browser's slider snaps it."""
    steps = (value - start) / step
    return math.isclose(steps, round(steps), rel_tol=_STEP_TOLERANCE, abs_tol=_STEP_TOLERANCE)


def _bounds(kind: str, low: object, high: object, step: object) -> tuple[float, float, float]:
    low_n = check_number(low, f"{kind}: min")
    high_n = check_number(high, f"{kind}: max")
    step_n = check_number(step, f"{kind}: step")
    if low_n >= high_n:
        raise BriefingError(f"{kind}: min must be below max; got min={low!r}, max={high!r}.")
    if step_n <= 0:
        raise BriefingError(f"{kind}: step must be above 0, not {step!r}.")
    return low_n, high_n, step_n


def _within(kind: str, what: str, value: float, low: float, high: float, step: float) -> None:
    if not low <= value <= high:
        raise BriefingError(f"{kind}: {what} {value!r} is outside min={low!r} and max={high!r}.")
    if not _on_grid(value, low, step):
        raise BriefingError(f"{kind}: {what} {value!r} isn't min plus a whole number of steps "
                            f"(min={low!r}, step={step!r}), so the slider would move it. Pick a value "
                            "on the steps, or change step.")


class Slider(Input):
    """A slider: a number between ``min`` and ``max``, in steps.

    Its value shows next to the label, in ``format``. In the report's HTML, the value is
    ``data-bf-value="name"`` (text), ``var(--name)`` (CSS) and ``values.name`` in a
    ``briefing.inputs.watch`` function. Experimental (#259).

    Args:
        name: The input's key, which HTML uses (``data-bf-value="price"``, ``var(--price)``).
            Unique in the report; it can't start with ``bf-``.
        min: The smallest value.
        max: The largest value.
        step: How far one move goes: the value is always ``min`` plus a whole number of steps.
        value: Where it starts: ``min`` when left out.
        format: How the value shows: ``"{}"``, or text around ``{:[+][,][.N][f|%]}`` such as
            ``"${:,.0f}"``, ``"{:.1%}"`` or ``"{:+.1f} pt"``. The browser shows it exactly as
            Python does.
        label: The text next to the field; the name when left out.

    Example::

        bf.inputs.Slider("price", 19, 99, value=49, format="${:,.0f}", label="Price per seat")
        bf.inputs.Slider("growth", 0, 0.1, step=0.005, value=0.03, format="{:.1%}")
    """

    kind: t.ClassVar[str] = "slider"

    def __init__(
        self,
        name: BlockId,
        min: float,  # noqa: A002
        max: float,  # noqa: A002
        step: float = 1,
        value: float | None = None,
        format: str | None = None,  # noqa: A002
        label: str | None = None,
    ) -> None:
        super().__init__(name, label)
        self.min, self.max, self.step = _bounds("Slider", min, max, step)
        self.value: float = self.min if value is None else check_number(value, "Slider: value")
        _within("Slider", "value", self.value, self.min, self.max, self.step)
        self.format = check_format(format, "Slider")


class Range(Input):
    """Two sliders on one track: a low and a high value between ``min`` and ``max``.

    The thumbs can't cross. In the report's HTML, ``data-bf-value="name"`` shows
    ``low–high`` (``data-bf-part="min"`` or ``"max"`` shows one end), ``var(--name-min)``
    and ``var(--name-max)`` are the ends in CSS, and ``values.name`` is ``[low, high]`` in a
    ``briefing.inputs.watch`` function. Experimental (#259).

    Args:
        name: The input's key, which HTML uses (``data-bf-value="band"``, ``var(--band-min)``).
            Unique in the report; it can't start with ``bf-``.
        min: The smallest value.
        max: The largest value.
        step: How far one move goes: each end is always ``min`` plus a whole number of steps.
        value: Where the ends start, ``(low, high)``: ``(min, max)`` when left out.
        format: How the ends show: ``"{}"``, or text around ``{:[+][,][.N][f|%]}`` such as
            ``"${:,.0f}"``. The browser shows them exactly as Python does.
        label: The text next to the field; the name when left out.

    Example::

        bf.inputs.Range("band", 0, 100, value=(35, 65), format="${:,.0f}", label="Competitor prices")
    """

    kind: t.ClassVar[str] = "range"

    def __init__(
        self,
        name: BlockId,
        min: float,  # noqa: A002
        max: float,  # noqa: A002
        step: float = 1,
        value: tuple[float, float] | None = None,
        format: str | None = None,  # noqa: A002
        label: str | None = None,
    ) -> None:
        super().__init__(name, label)
        self.min, self.max, self.step = _bounds("Range", min, max, step)
        if value is None:
            value = (self.min, self.max)
        if isinstance(value, str) or not isinstance(value, Sequence) or len(value) != 2:
            raise BriefingError(f"Range: value is (low, high), two numbers; not {value!r}.")
        low = check_number(value[0], "Range: value's low end")
        high = check_number(value[1], "Range: value's high end")
        if low > high:
            raise BriefingError(f"Range: value's low end {low!r} is above its high end {high!r}.")
        _within("Range", "value's low end", low, self.min, self.max, self.step)
        _within("Range", "value's high end", high, self.min, self.max, self.step)
        self.value: tuple[float, float] = (low, high)
        self.format = check_format(format, "Range")


class Number(Input):
    """A field to type a number in.

    In the report's HTML, the value is ``data-bf-value="name"`` (text, in ``format``),
    ``var(--name)`` (CSS) and ``values.name`` in a ``briefing.inputs.watch`` function: kept
    within ``min`` and ``max``, and ``null`` while the field is empty. Experimental (#259).

    Args:
        name: The input's key, which HTML uses (``data-bf-value="seats"``, ``var(--seats)``).
            Unique in the report; it can't start with ``bf-``.
        value: The number it starts with.
        min: The smallest value it takes, if any.
        max: The largest value it takes, if any.
        step: How far its arrows move it; any number can be typed when left out.
        format: How the value shows in text: ``"{}"``, or text around ``{:[+][,][.N][f|%]}``
            such as ``"{:,.0f}"``. The browser shows it exactly as Python does.
        label: The text next to the field; the name when left out.

    Example::

        bf.inputs.Number("seats", value=1200, min=0, step=50, format="{:,.0f}", label="Seats")
    """

    kind: t.ClassVar[str] = "number"

    def __init__(
        self,
        name: BlockId,
        value: float = 0,
        min: float | None = None,  # noqa: A002
        max: float | None = None,  # noqa: A002
        step: float | None = None,
        format: str | None = None,  # noqa: A002
        label: str | None = None,
    ) -> None:
        super().__init__(name, label)
        self.value: float = check_number(value, "Number: value")
        self.min = None if min is None else check_number(min, "Number: min")
        self.max = None if max is None else check_number(max, "Number: max")
        self.step = None if step is None else check_number(step, "Number: step")
        if self.min is not None and self.max is not None and self.min >= self.max:
            raise BriefingError(f"Number: min must be below max; got min={min!r}, max={max!r}.")
        if self.step is not None and self.step <= 0:
            raise BriefingError(f"Number: step must be above 0, not {step!r}.")
        if (self.min is not None and self.value < self.min) or (self.max is not None and self.value > self.max):
            raise BriefingError(f"Number: value {value!r} is outside min={min!r} and max={max!r}.")
        self.format = check_format(format, "Number")


class Text(Input):
    """A field to type text in.

    In the report's HTML, the value is ``data-bf-value="name"`` (text) and ``values.name``
    in a ``briefing.inputs.watch`` function, as the reader typed it: show it with
    ``textContent``, never ``innerHTML``. Experimental (#259).

    Args:
        name: The input's key, which HTML uses (``data-bf-value="scenario"``).
            Unique in the report; it can't start with ``bf-``.
        value: The text it starts with.
        placeholder: A hint shown while the field is empty.
        label: The text next to the field; the name when left out.

    Example::

        bf.inputs.Text("scenario", value="Base case", label="Scenario name")
    """

    kind: t.ClassVar[str] = "text"

    def __init__(
        self,
        name: BlockId,
        value: str = "",
        placeholder: str | None = None,
        label: str | None = None,
    ) -> None:
        super().__init__(name, label)
        if not isinstance(value, str):
            raise BriefingError(f"Text: value is the text the field starts with, not {value!r}.")
        if placeholder is not None and not isinstance(placeholder, str):
            raise BriefingError(f"Text: placeholder is a text, not {placeholder!r}.")
        self.value: str = value
        self.placeholder = placeholder


class Switch(Input):
    """An on/off switch.

    In the report's HTML, ``data-bf-value="name"`` shows ``on`` or ``off`` (or the text of
    ``data-bf-on`` and ``data-bf-off``), ``var(--name)`` is ``1`` or ``0`` in CSS and
    ``values.name`` is ``true`` or ``false`` in a ``briefing.inputs.watch`` function.
    Experimental (#259).

    Args:
        name: The input's key, which HTML uses (``data-bf-value="annual"``, ``var(--annual)``).
            Unique in the report; it can't start with ``bf-``.
        value: Whether it starts on.
        label: The text next to the switch; the name when left out.

    Example::

        bf.inputs.Switch("annual", label="Annual billing (-15 %)")
    """

    kind: t.ClassVar[str] = "switch"

    def __init__(
        self,
        name: BlockId,
        value: bool = False,
        label: str | None = None,
    ) -> None:
        super().__init__(name, label)
        if not isinstance(value, bool):
            raise BriefingError(f"Switch: value is True or False, not {value!r}.")
        self.value: bool = value


class Choice(Input):
    """A dropdown: one of a few options.

    In the report's HTML, the option picked is ``data-bf-value="name"`` (text) and
    ``values.name`` in a ``briefing.inputs.watch`` function. Experimental (#259).

    Args:
        name: The input's key, which HTML uses (``data-bf-value="region"``).
            Unique in the report; it can't start with ``bf-``.
        options: The options, as the dropdown lists them: texts, each once.
        value: The option it starts on: the first when left out.
        label: The text next to the dropdown; the name when left out.

    Example::

        bf.inputs.Choice("region", ["EMEA", "APAC", "AMER"], label="Region")
    """

    kind: t.ClassVar[str] = "choice"

    def __init__(
        self,
        name: BlockId,
        options: Sequence[str],
        value: str | None = None,
        label: str | None = None,
    ) -> None:
        super().__init__(name, label)
        if isinstance(options, str) or not isinstance(options, Sequence) or not options:
            raise BriefingError(f"Choice: options is a list of texts, at least one; not {options!r}.")
        for option in options:
            if not isinstance(option, str):
                raise BriefingError(f"Choice: each option is a text, not {option!r}.")
        repeated = sorted({o for o in options if list(options).count(o) > 1})
        if repeated:
            raise BriefingError(f"Choice: each option must appear once; {', '.join(map(repr, repeated))} "
                                "appears more than once.")
        self.options = list(options)
        if value is None:
            value = self.options[0]
        if value not in self.options:
            raise BriefingError(f"Choice: value {value!r} isn't one of the options: "
                                f"{', '.join(map(repr, self.options))}.")
        self.value: str = value


class Bar(ContainerBlock):
    """A row of inputs: they wrap onto more lines when the page is narrow.

    Inputs can sit anywhere in a report; a Bar puts a few of them together, on the
    theme's surface colour. Experimental (#259).

    Args:
        *arg_blocks: The inputs, in order.
        blocks: The inputs as a list, instead of positional arguments.
        sticky: Keep the bar at the top of the window while the page scrolls under it.
        name: Stable block id (letters, digits, ``_`` and ``-``), its link in the report (``#page/name``).
        label: Tab or dropdown label when the block is inside a ``Select``.

    Example::

        bf.inputs.Bar(
            bf.inputs.Slider("price", 19, 99, value=49, format="${:,.0f}"),
            bf.inputs.Number("seats", value=1200, step=50),
            sticky=True,
        )
    """

    def __init__(
        self,
        *arg_blocks: BlockOrPrimitive,
        blocks: Sequence[BlockOrPrimitive] | None = None,
        sticky: bool = False,
        name: BlockId | None = None,
        label: str | None = None,
    ) -> None:
        experimental("bf.inputs")
        super().__init__(*arg_blocks, blocks=blocks, name=name, label=label)
        for block in self.blocks:
            if not isinstance(block, Input):
                raise BriefingError(f"Bar: a bar holds inputs (bf.inputs.Slider, Number…), not a "
                                    f"{type(block).__name__}. Put other blocks in a bf.Group.")
        if not isinstance(sticky, bool):
            raise BriefingError(f"Bar: sticky is True or False, not {sticky!r}.")
        self.sticky = sticky


__all__ = ["Bar", "Choice", "Input", "Number", "Range", "Slider", "Switch", "Text"]
