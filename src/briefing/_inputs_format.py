"""The formats an input's value can be shown in (#259): the part of Python's format spec that
``static/inputs.js`` repeats exactly in the browser.

A format is ``{}``, or text, then ``{:[+][,][.N][f|%]}``, then text: ``"${:,.0f}"``,
``"{:.1%}"``, ``"{:+.1f} pt"``. :func:`show` is what Python writes into the page;
``briefing.inputs.format`` in the browser gives the same text for the same value, halves
rounded to even as Python rounds them. A text value keeps only the format's text around it.
"""
from __future__ import annotations

import math
import numbers
import re

from briefing._error import BriefingError

#: prefix, then {:[+][,][.N][f|%]} (or {}), then suffix; no other braces.
SPEC = re.compile(
    r"^(?P<prefix>[^{}]*)\{(?::(?P<sign>\+)?(?P<comma>,)?(?:\.(?P<precision>\d{1,2}))?(?P<type>[f%])?)?\}"
    r"(?P<suffix>[^{}]*)$"
)
#: The most decimals a format may ask for.
MAX_PRECISION = 20
#: Numbers past this size lose digits in the browser's arithmetic: inputs refuse them.
LIMIT = 1e15


def check_format(fmt: object, where: str) -> str | None:
    """*fmt* if it is a format :func:`show` takes (or ``None``); else raise, saying what to pass."""
    if fmt is None:
        return None
    match = SPEC.match(fmt) if isinstance(fmt, str) else None
    if match is not None and match["precision"] is not None and match["type"] is None:
        match = None  # {:.2} means significant digits in Python: not one of these
    if match is not None and match["precision"] is not None and int(match["precision"]) > MAX_PRECISION:
        raise BriefingError(f"{where}: format {fmt!r} asks for {match['precision']} decimals; "
                            f"{MAX_PRECISION} at most.")
    if match is None:
        raise BriefingError(
            f"{where}: format must be text around one {{...}} that the browser can repeat: '{{}}', "
            "or {:[+][,][.N][f|%]} such as '${:,.0f}', '{:.1%}' or '{:+.1f} pt'; "
            f"not {fmt!r}."
        )
    return match.string


def check_number(value: object, where: str) -> float:
    """*value* if it is a finite number briefing can show alike in Python and the browser; else raise."""
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        raise BriefingError(f"{where} must be a number, not {value!r}.")
    if not math.isfinite(float(value)) or abs(float(value)) >= LIMIT:
        raise BriefingError(f"{where} must be a finite number below {LIMIT:.0e} in size, not {value!r}.")
    as_float = float(value)
    return int(as_float) if as_float.is_integer() else as_float  # 5, not 5.0, in the page and the JSON


def show(fmt: str | None, value: float | str | None) -> str:
    """*value* as the browser shows it in *fmt* (``{}`` when ``None``): ``""`` for no value."""
    if value is None:
        return ""
    match = SPEC.match(fmt or "{}")
    assert match is not None, fmt  # checked by check_format
    if isinstance(value, str):
        return f"{match['prefix']}{value}{match['suffix']}"
    spec = f"{match['sign'] or ''}{match['comma'] or ''}"
    if match["type"]:
        precision = match["precision"] if match["precision"] is not None else "6"
        text = format(float(value), f"{spec}.{precision}{match['type']}")
    else:
        number = float(value)
        # The browser holds every number as a float: a whole one below 1e16 shows as an integer
        # there, any other as Python's repr() of the float does.
        shown: float | int = int(number) if number.is_integer() and abs(number) < 1e16 else number
        text = format(shown, spec)
    return f"{match['prefix']}{text}{match['suffix']}"


__all__ = ["LIMIT", "MAX_PRECISION", "SPEC", "check_format", "check_number", "show"]
