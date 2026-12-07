"""The HTML of the inputs (#259), and the values Python writes into an ``HTML`` block's bindings.

An input renders as a native, labelled field inside a ``div`` that names it
(``data-bf-input``), says how to read it (``data-bf-kind``) and carries its format
(``data-bf-format``). ``static/inputs.js`` reads those fields and updates the page.

An element of an ``HTML`` block with ``data-bf-value="name"`` is a binding: when it is
empty, :func:`fill_bindings` writes the input's default value into it, so the page reads
right before any script runs. Every binding's name is noted on the :class:`IdGen`, which
checks it names an input once the whole report has rendered.

The script sits in the page's ``<head>`` (see ``render_report``): a script in an ``HTML``
block runs while the page loads, before the scripts at the end of ``<body>``.
"""
from __future__ import annotations

import html as _html
import re
from importlib.resources import files

from briefing._inputs_format import check_format, show
from briefing.blocks.inputs import Choice, Input, Number, Range, Slider, Switch, Text
from briefing.blocks.text import HTML
from briefing.renderers.registry import IdGen, register_assets, register_renderer

INPUTS_JS = (files("briefing") / "static" / "inputs.js").read_text(encoding="utf-8")
INPUTS_CSS = (files("briefing") / "static" / "inputs.css").read_text(encoding="utf-8")


def _num(value: float) -> str:
    """A number as an attribute: ``5``, ``0.005``."""
    return str(int(value)) if float(value).is_integer() else repr(float(value))


def _box(block: Input, inner: str) -> str:
    """The input's outer element: what inputs.js reads it by."""
    fmt = getattr(block, "format", None)
    fmt_attr = f' data-bf-format="{_html.escape(fmt)}"' if fmt else ""
    return (f'<div class="bf-block bf-input bf-input--{block.kind}" data-bf-input="{block.name}" '
            f'data-bf-kind="{block.kind}"{fmt_attr}>{inner}</div>')


def _label(block: Input, field_id: str) -> str:
    return f'<label class="bf-input__label" for="{field_id}">{_html.escape(block.shown_label)}</label>'


def _render_slider(block: Slider, idgen: IdGen) -> str:
    uid = idgen.next("in")
    shown = _html.escape(show(block.format, block.value))
    return _box(block, (
        f'<div class="bf-input__head">{_label(block, uid)}'
        f'<output class="bf-input__value" for="{uid}" data-bf-value="{block.name}">{shown}</output></div>'
        f'<input class="bf-input__field" id="{uid}" type="range" min="{_num(block.min)}" max="{_num(block.max)}" '
        f'step="{_num(block.step)}" value="{_num(block.value)}">'
    ))


def _render_range(block: Range, idgen: IdGen) -> str:
    uid = idgen.next("in")
    low, high = block.value
    label = _html.escape(block.shown_label)
    bounds = f'min="{_num(block.min)}" max="{_num(block.max)}" step="{_num(block.step)}"'
    span = block.max - block.min
    fill = f"--bf-low: {(low - block.min) / span:.4%}; --bf-high: {(high - block.min) / span:.4%}"
    return _box(block, (
        f'<div class="bf-input__head"><span class="bf-input__label" id="{uid}">{label}</span>'
        f'<span class="bf-input__value"><output data-bf-value="{block.name}" data-bf-part="min">'
        f"{_html.escape(show(block.format, low))}</output>–"
        f'<output data-bf-value="{block.name}" data-bf-part="max">'
        f"{_html.escape(show(block.format, high))}</output></span></div>"
        f'<div class="bf-input__range" role="group" aria-labelledby="{uid}" style="{fill}">'
        f'<input class="bf-input__field" type="range" aria-label="{label}, from" data-bf-end="min" {bounds} '
        f'value="{_num(low)}">'
        f'<input class="bf-input__field" type="range" aria-label="{label}, to" data-bf-end="max" {bounds} '
        f'value="{_num(high)}"></div>'
    ))


def _render_number(block: Number, idgen: IdGen) -> str:
    uid = idgen.next("in")
    bounds = "".join(f' {key}="{_num(value)}"' for key, value in (("min", block.min), ("max", block.max))
                     if value is not None)
    step = _num(block.step) if block.step is not None else "any"
    return _box(block, (
        _label(block, uid) +
        f'<input class="bf-input__field" id="{uid}" type="number" inputmode="decimal"{bounds} step="{step}" '
        f'value="{_num(block.value)}">'
    ))


def _render_text(block: Text, idgen: IdGen) -> str:
    uid = idgen.next("in")
    hint = f' placeholder="{_html.escape(block.placeholder)}"' if block.placeholder else ""
    return _box(block, (
        _label(block, uid) +
        f'<input class="bf-input__field" id="{uid}" type="text" value="{_html.escape(block.value)}"{hint}>'
    ))


def _render_switch(block: Switch, idgen: IdGen) -> str:
    uid = idgen.next("in")
    checked = " checked" if block.value else ""
    return _box(block, (
        f'<input class="bf-input__field" id="{uid}" type="checkbox" role="switch"{checked}>'
        + _label(block, uid)
    ))


def _render_choice(block: Choice, idgen: IdGen) -> str:
    uid = idgen.next("in")
    options = "".join(
        f'<option value="{_html.escape(o)}"{" selected" if o == block.value else ""}>{_html.escape(o)}</option>'
        for o in block.options
    )
    return _box(block, _label(block, uid) + f'<select class="bf-input__field" id="{uid}">{options}</select>')


for _cls, _fn in ((Slider, _render_slider), (Range, _render_range), (Number, _render_number), (Text, _render_text),
                  (Switch, _render_switch), (Choice, _render_choice)):
    register_renderer(_cls, _fn, js_asset=INPUTS_JS, css_asset=INPUTS_CSS)


# ── bindings in HTML blocks ───────────────────────────────────────────────────

#: Script, style and comment: no binding there is filled or checked.
_SKIP = re.compile(r"<script\b.*?</script\s*>|<style\b.*?</style\s*>|<!--.*?-->", re.DOTALL | re.IGNORECASE)
#: A start tag holding data-bf-value, then what follows it up to its end tag when it is empty.
_TAG = re.compile(r"""<([a-zA-Z][\w-]*)((?:[^>"']|"[^"]*"|'[^']*')*\bdata-bf-value\s*=(?:[^>"']|"[^"]*"|'[^']*')*)>""")
_ATTR = re.compile(r"""([^\s=/>"']+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'>]+)))?""")


def uses_inputs(block: HTML) -> bool:
    """Whether *block*'s HTML uses inputs: a binding, or a script that calls ``briefing.inputs``."""
    return "data-bf-value" in block.content or "briefing.inputs" in block.content


def _attrs(text: str) -> dict[str, str]:
    return {m[1].lower(): _html.unescape(m[2] if m[2] is not None else m[3] if m[3] is not None else m[4] or "")
            for m in _ATTR.finditer(text)}


def binding_text(block: Input, attrs: dict[str, str]) -> str:
    """What a binding with *attrs* shows for *block*'s default value, as inputs.js shows it."""
    value = block.value
    if isinstance(block, Switch):
        return attrs.get("data-bf-on" if value else "data-bf-off") or ("on" if value else "off")
    fmt = attrs.get("data-bf-format") or getattr(block, "format", None)
    if isinstance(block, Range):
        part = attrs.get("data-bf-part")
        if part in ("min", "max"):
            return show(fmt, value[0 if part == "min" else 1])
        return f"{show(fmt, value[0])}–{show(fmt, value[1])}"
    return show(fmt, value)


def fill_bindings(block: HTML, content: str, idgen: IdGen) -> str:
    """*content* with each empty binding holding its input's default value; every binding noted on *idgen*."""
    if "data-bf-value" not in content:
        return content
    out = []
    last = 0
    for skipped in [*_SKIP.finditer(content), None]:
        end = skipped.start() if skipped is not None else len(content)
        out.append(_fill(block, content[last:end], idgen))
        if skipped is not None:
            out.append(skipped.group(0))
            last = skipped.end()
    return "".join(out)


def _fill(block: HTML, text: str, idgen: IdGen) -> str:
    def replace(match: re.Match[str]) -> str:
        attrs = _attrs(match.group(2))
        name = attrs.get("data-bf-value", "")
        idgen.bind(block, name)
        if attrs.get("data-bf-format"):
            check_format(attrs["data-bf-format"], f"HTML: data-bf-format of the binding of {name!r}")
        source = idgen.inputs.get(name)
        rest = text[match.end():]
        closing = re.match(rf"\s*</{re.escape(match.group(1))}\s*>", rest, re.IGNORECASE)
        if not isinstance(source, Input) or closing is None:
            return match.group(0)  # left as written: inputs.js fills it in the browser
        return match.group(0) + _html.escape(binding_text(source, attrs))

    return _TAG.sub(replace, text)


register_assets(HTML, uses_inputs, js=INPUTS_JS, css=None)


__all__ = ["INPUTS_CSS", "INPUTS_JS", "binding_text", "fill_bindings", "uses_inputs"]
