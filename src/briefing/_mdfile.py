"""One Markdown file for a deck (#312 §1, #313): front matter, structure, text, tables and
directives, each problem reported with its line.

The file is read in two steps. :func:`parse` turns it into nodes, each with the line it starts
on: headings, ``---`` breaks, prose, pipe tables, a ``Source:`` line and ``::: name`` directives.
:func:`build_deck` then makes the slides, keeping the line each one starts on, so that
``validate`` can point at it.
"""
from __future__ import annotations

import difflib
import re
import typing as t
import warnings
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from briefing._error import BriefingError
from briefing._prose import fill, slug
from briefing.blocks.base import Block

if t.TYPE_CHECKING:
    from briefing.deck._blocks import Deck, Slide


class MarkdownError(BriefingError):
    """A problem in a Markdown file: its kind (a ``validate`` code), its line and what to do."""

    def __init__(self, where: str, line: int, code: str, message: str, hint: str | None = None) -> None:
        self.where, self.line, self.code, self.detail, self.hint = where, line, code, message, hint
        super().__init__(f"{where}:{line}: {message}" + (f" {hint}" if hint else ""))


# ── front matter ─────────────────────────────────────────────────────────────

#: The front matter's keys a deck reads, and what each sets.
DECK_KEYS: dict[str, str] = {
    "title": "the cover's title, and the page's",
    "subtitle": "a line under the cover's title",
    "by": "who presents it, on the cover",
    "date": "when, on the cover",
    "logo": "a logo on the cover: an image file next to the Markdown file",
    "footer": "the line at the foot of every slide",
    "source": "the source line of every slide with data, unless the slide gives its own",
    "accent": "the theme's colour, as hex: the whole theme is made from it",
    "theme": "the theme: a preset's name, a theme file next to the Markdown file, or its keys as inline JSON",
    "output": "what render makes: deck (the default), report or email; render --as overrides it",
    "pages": "a report's '#' sections as pages, each a tab: true or false (the default)",
    "link": "an email's 'Open the full report' button: the full report's address (https://…)",
}

#: What one Markdown file can make (#318, #319); ``output:`` picks one, ``render --as`` overrides it.
OUTPUTS: tuple[str, ...] = ("deck", "report", "email")


def output_of(document: Document, chosen: str | None = None) -> str:
    """What *document* makes: *chosen* (``--as``), else its ``output:``, else a deck."""
    value = chosen or document.front.get("output") or "deck"
    if value not in OUTPUTS:
        line = 1 if chosen else document.front.lines.get("output", 1)
        raise MarkdownError(document.where, line, "invalid-value", f"output is {', '.join(OUTPUTS)}, not {value!r}.")
    return value

_KEY = re.compile(r"^([A-Za-z][\w-]*)[ \t]*:[ \t]*(.*?)[ \t]*$")
_FENCE_LINE = re.compile(r"^(?:---|\.\.\.)[ \t]*$")


@dataclass
class FrontMatter:
    """The ``key: value`` lines between the ``---`` fences at the top, and the line of each."""

    values: dict[str, str] = field(default_factory=dict)
    lines: dict[str, int] = field(default_factory=dict)

    def get(self, key: str) -> str | None:
        return self.values.get(key)


def _unquote(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        return value[1:-1]
    return value


def closest(name: str, known: t.Iterable[str]) -> str:
    """A hint naming the closest of *known* to *name*, and all of them."""
    known = sorted(known)
    near = difflib.get_close_matches(name, known, n=1)
    did = f"Did you mean {near[0]!r}? " if near else ""
    return f"{did}It takes: {', '.join(known)}."


def front_matter(lines: list[str], where: str, keys: Mapping[str, str]) -> tuple[FrontMatter, int]:
    """The front matter at the top of *lines*, and the index of the first line after it."""
    found = FrontMatter()
    if not lines or not _FENCE_LINE.match(lines[0]) or lines[0].strip() != "---":
        return found, 0
    for index in range(1, len(lines)):
        line, number = lines[index], index + 1
        if _FENCE_LINE.match(line):
            return found, index + 1
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        match = _KEY.match(line)
        if match is None:
            raise MarkdownError(where, number, "invalid-markdown",
                                f"the front matter holds 'key: value' lines, not {line.strip()!r}.",
                                "Such as 'title: Q4 review'; it ends with a '---' line.")
        key, value = match.group(1), _unquote(match.group(2))
        if key not in keys:
            raise MarkdownError(where, number, "unknown-key", f"the front matter has no key {key!r}.",
                                closest(key, keys))
        if key in found.values:
            raise MarkdownError(where, number, "invalid-markdown",
                                f"{key!r} is given twice in the front matter (first on line {found.lines[key]}).")
        found.values[key], found.lines[key] = value, number
    raise MarkdownError(where, 1, "invalid-markdown", "the front matter isn't closed.",
                        "End it with a '---' line after its last 'key: value' line.")


# ── the nodes of the body ────────────────────────────────────────────────────


@dataclass
class Heading:
    line: int
    level: int
    title: str
    name: str | None
    auto: bool = False  # written {#auto}: a report's Text makes its name from the filled title


@dataclass
class Break:
    line: int


@dataclass
class Prose:
    line: int
    text: str


@dataclass
class PipeTable:
    line: int
    header: list[str]
    aligns: list[str | None]
    rows: list[list[str]]


@dataclass
class SourceLine:
    line: int
    text: str


@dataclass
class Directive:
    line: int
    name: str
    args: str
    body: list[tuple[int, str]]  # each line of what it holds, with its number


@dataclass
class Picture:
    line: int
    alt: str
    path: str
    caption: str | None


@dataclass
class Chart:
    line: int
    kind: str
    body: list[tuple[int, str]]


Node = Heading | Break | Prose | PipeTable | SourceLine | Directive | Picture | Chart

_FENCE = re.compile(r"^[ ]{0,3}(`{3,}|~{3,})")
_HEADING = re.compile(r"^[ ]{0,3}(#{1,2})[ \t]+(.*?)(?:[ \t]+\{#([A-Za-z][\w-]*)\})?[ \t#]*$")
_BREAK = re.compile(r"^[ ]{0,3}(?:-[ \t]*){3,}$")
_OPEN = re.compile(r"^:::[ \t]*([A-Za-z][\w-]*)[ \t]*(.*?)[ \t]*$")
_CLOSE = re.compile(r"^:::[ \t]*$")
_SOURCE = re.compile(r"^[ \t]*Source:[ \t]*(.+?)[ \t]*$")
_PICTURE = re.compile(r'^[ \t]*!\[([^\]]*)\]\(([^)\s]+)(?:[ \t]+"([^"]*)")?\)[ \t]*$')
_DELIMITER = re.compile(r"^[ \t]*\|?[ \t]*:?-+:?[ \t]*(?:\|[ \t]*:?-+:?[ \t]*)*\|?[ \t]*$")


def cells(line: str) -> list[str]:
    """The cells of a pipe-table row: split at each ``|`` not escaped, the outer ones optional."""
    text = line.strip()
    if text.startswith("|"):
        text = text[1:]
    if text.endswith("|") and not text.endswith("\\|"):
        text = text[:-1]
    return [cell.strip().replace("\\|", "|") for cell in re.split(r"(?<!\\)\|", text)]


def _align(cell: str) -> str | None:
    cell = cell.strip()
    left, right = cell.startswith(":"), cell.endswith(":")
    return "center" if left and right else "right" if right else "left" if left else None


def _prose_nodes(lines: list[tuple[int, str]]) -> list[Node]:
    """A run of prose as nodes: pipe tables, a ``Source:`` paragraph of one line, and the rest."""
    nodes: list[Node] = []
    text: list[tuple[int, str]] = []

    def keep() -> None:
        body = "\n".join(line for _, line in text).strip("\n")
        if body.strip():
            first = next(number for number, line in text if line.strip())
            nodes.append(Prose(first, body))
        text.clear()

    index = 0
    while index < len(lines):
        number, line = lines[index]
        after = lines[index + 1][1] if index + 1 < len(lines) else ""
        if "|" in line and _DELIMITER.match(after) and "-" in after:
            keep()
            header = cells(line)
            aligns = [_align(cell) for cell in cells(after)]
            rows = []
            index += 2
            while index < len(lines) and lines[index][1].strip() and "|" in lines[index][1]:
                rows.append(cells(lines[index][1]))
                index += 1
            nodes.append(PipeTable(number, header, aligns, rows))
            continue
        alone = (not text or not text[-1][1].strip()) and not after.strip()
        if alone and (found := _SOURCE.match(line)) is not None:
            keep()
            nodes.append(SourceLine(number, found.group(1)))
            index += 1
            continue
        if alone and (picture := _PICTURE.match(line)) is not None:
            keep()
            nodes.append(Picture(number, picture.group(1), picture.group(2), picture.group(3)))
            index += 1
            continue
        text.append((number, line))
        index += 1
    keep()
    return nodes


def parse(lines: list[str], first: int, where: str) -> list[Node]:
    """The nodes of the body, *lines* from index *first*, each with its line number."""
    nodes: list[Node] = []
    prose: list[tuple[int, str]] = []
    fence: str | None = None
    directive: Directive | None = None
    chart: Chart | None = None
    depth = 0

    def flush() -> None:
        nodes.extend(_prose_nodes(prose))
        prose.clear()

    for index in range(first, len(lines)):
        line, number = lines[index], index + 1
        if directive is not None:  # inside a directive: its lines, nested ones too
            if _CLOSE.match(line) and fence is None:
                depth -= 1
                if depth == 0:
                    nodes.append(directive)
                    directive = None
                    continue
            elif _OPEN.match(line) and fence is None:
                depth += 1
            elif (opened := _FENCE.match(line)) is not None:
                fence = None if fence is not None and line.strip().startswith(fence) else (fence or opened.group(1))
            directive.body.append((number, line))
            continue
        if fence is not None:  # inside a code block: as written
            closing = line.strip().startswith(fence) and not line.strip().strip(fence[0])
            if chart is not None:
                if closing:
                    nodes.append(chart)
                    chart, fence = None, None
                else:
                    chart.body.append((number, line))
                continue
            prose.append((number, line))
            if closing:
                fence = None
            continue
        if (opened := _FENCE.match(line)) is not None:
            fence = opened.group(1)
            if (found := _CHART_FENCE.match(line)) is not None:
                flush()
                chart = Chart(number, found.group(2), [])
            else:
                prose.append((number, line))
            continue
        if (found := _OPEN.match(line)) is not None:
            flush()
            directive, depth = Directive(number, found.group(1), found.group(2), []), 1
            continue
        if line.startswith(":::"):
            raise MarkdownError(where, number, "invalid-markdown",
                                f"a ':::' line opens a directive, such as '::: kpis', or closes one; not {line!r}.")
        if (heading := _HEADING.match(line)) is not None:
            flush()
            name = heading.group(3)
            title = heading.group(2).strip()
            nodes.append(Heading(number, len(heading.group(1)), title, slug(title) if name == "auto" else name,
                                 auto=name == "auto"))
            continue
        if _BREAK.match(line):
            flush()
            nodes.append(Break(number))
            continue
        prose.append((number, line))
    if chart is not None:
        raise MarkdownError(where, chart.line, "invalid-markdown", "this chart isn't closed.",
                            f"End it with a {fence} line.")
    if directive is not None:
        what = f"the slot {directive.args.strip()!r}" if directive.name == "block" else f"'::: {directive.name}'"
        raise MarkdownError(where, directive.line, "invalid-markdown", f"{what} isn't closed.",
                            "End it with a ':::' line.")
    flush()
    return nodes


# ── what each directive makes ───────────────────────────────────────────────


@dataclass
class Context:
    """What a directive's handler can use: values, the Python blocks, the file's folder, the
    tables a chart's ``data:`` may name, and the theme charts are drawn in."""

    where: str
    values: Mapping[str, t.Any]
    blocks: Mapping[str, t.Any]
    folder: Path
    used: set[str] = field(default_factory=set)
    data: Mapping[str, t.Any] = field(default_factory=dict)
    formatting: t.Any = None
    logo: Path | None = None  # the theme's, for a cover whose front matter names none
    output: str = "deck"  # an email's charts are Matplotlib PNGs (#319)

    def fill(self, text: str, line: int) -> str:
        try:
            return fill(text, self.values)
        except BriefingError as exc:
            raise MarkdownError(self.where, line, "invalid-markdown", str(exc).removeprefix("Text: ")) from exc

    def error(self, line: int, message: str, hint: str | None = None, code: str = "invalid-markdown") -> MarkdownError:
        return MarkdownError(self.where, line, code, message, hint)


#: A directive's handler: its blocks and whole slides, in order.
Handler = Callable[[Directive, Context], list[t.Any]]


def _lines(directive: Directive, context: Context) -> list[tuple[int, str]]:
    """The directive's lines that aren't blank, filled from the values."""
    return [(number, context.fill(line.strip(), number)) for number, line in directive.body if line.strip()]


_LOWER = re.compile(r"\(\s*lower is better\s*\)\s*$", re.IGNORECASE)
_SIGN = re.compile(r"^\s*([+\-−])")


def number_block(label: str, value: str, change: str, line: int, context: Context) -> Block:
    """A ``BigNumber``: the change's sign gives the arrow, ``(lower is better)`` after it flips the colour."""
    from briefing.blocks.text import BigNumber

    lower = _LOWER.search(change) is not None
    change = _LOWER.sub("", change).strip()
    sign = _SIGN.match(change)
    up = None if sign is None or not re.search(r"[1-9]", change) else sign.group(1) == "+"
    good = None if up is None else up != lower
    try:
        return BigNumber(label, value, change=change or None, is_upward_change=up, is_positive_intent=good)
    except BriefingError as exc:
        raise context.error(line, str(exc), code="invalid-value") from exc


def _kpis(directive: Directive, context: Context) -> list[t.Any]:
    from briefing.blocks.layout import Group

    numbers = []
    for number, line in _lines(directive, context):
        parts = [part.strip().replace("\\|", "|") for part in re.split(r"(?<!\\)\|", line)]
        if len(parts) != 3:
            raise context.error(number, f"a kpis line is 'label | value | change', three parts; this one has "
                                        f"{len(parts)}: {line!r}.", "Leave the change empty when there is none: "
                                                                    "'Orders | 130 |'.")
        numbers.append(number_block(parts[0], parts[1], parts[2], number, context))
    if not numbers:
        raise context.error(directive.line, "'::: kpis' holds no number.",
                            "Write one 'label | value | change' line per number.")
    return [Group(*numbers, columns=min(len(numbers), 4))]


def _number(directive: Directive, context: Context) -> list[t.Any]:
    from briefing.blocks.text import Text

    lines = _lines(directive, context)
    if len(lines) < 2:
        raise context.error(directive.line, "'::: number' holds a label, then its value, then a line of context.",
                            "Such as 'Conversion', then '12.4% | +1.2 pt', then 'Treatment against control.'")
    (_, label), (value_line, value) = lines[0], lines[1]
    parts = cells(value) if "|" in value else [value, ""]
    if len(parts) != 2:
        raise context.error(value_line, f"the value line is 'value' or 'value | change', not {value!r}.")
    blocks: list[t.Any] = [number_block(label, parts[0], parts[1], value_line, context)]
    if len(lines) > 2:
        blocks.append(Text("\n".join(text for _, text in lines[2:])))
    return blocks


def _message(directive: Directive, context: Context) -> list[t.Any]:
    from briefing.deck._slides import KeyMessage

    lines = _lines(directive, context)
    if not lines or len(lines) > 2:
        raise context.error(directive.line, "'::: message' holds one sentence, then an optional supporting line.")
    try:
        return [KeyMessage(lines[0][1], note=lines[1][1] if len(lines) > 1 else None)]
    except BriefingError as exc:
        raise context.error(directive.line, str(exc), code="invalid-value") from exc


_CONTACT = re.compile(r"@|://|^www\.|^\+?[\d ()-]{7,}$")


def _closing(directive: Directive, context: Context) -> list[t.Any]:
    from briefing.deck._slides import Closing

    lines = _lines(directive, context)
    title = lines[0][1] if lines else "Questions?"
    note = contact = None
    for number, line in lines[1:]:
        if _CONTACT.search(line) and contact is None:
            contact = line
        elif note is None and not _CONTACT.search(line):
            note = line
        else:
            raise context.error(number, "'::: closing' holds a title, then a line for the next step and one "
                                        "for a contact (an address or a link); this line is one too many.")
    return [Closing(title, note=note, contact=contact)]


_CURRENT = re.compile(r"^current[ \t]*:[ \t]*(\d+)$")


def _agenda(directive: Directive, context: Context) -> list[t.Any]:
    from briefing.deck._slides import Agenda

    current = None
    for number, line in _lines(directive, context):
        found = _CURRENT.match(line)
        if found is None:
            raise context.error(number, f"'::: agenda' holds nothing, or 'current: 2' to mark a section; "
                                        f"not {line!r}.", "The agenda lists the deck's '#' sections itself.")
        current = int(found.group(1))
    return [Agenda(current=current)]


def _slot(directive: Directive, context: Context) -> list[t.Any]:
    from briefing._markdown_first import items
    from briefing.blocks.base import wrap_block
    from briefing.deck._blocks import Slide

    name = directive.args.strip()
    if not re.fullmatch(r"[A-Za-z][\w-]*", name):
        raise context.error(directive.line, f"a slot is '::: block <name>', its name made of letters, digits, "
                                            f"'_' and '-'; not {directive.args!r}.")
    if name not in context.blocks:
        raise context.error(directive.line, f"no block for the slot {name!r}; blocks has {sorted(context.blocks)!r}.",
                            "Pass it from Python: bf.deck.from_markdown(path, blocks={...}).", code="unknown-ref")
    context.used.add(name)
    try:
        return [item if isinstance(item, Slide) else wrap_block(item) for item in items(context.blocks[name])]
    except BriefingError as exc:
        raise context.error(directive.line, f"the block for the slot {name!r}: {exc}", code="invalid-value") from exc


@dataclass
class Beside:
    """A takeaway: a ``Card`` to set beside the chart or table just before it (the builder does)."""

    line: int
    card: Block


def _part_blocks(part: list[tuple[int, str]], context: Context, what: str) -> list[t.Any]:
    """The blocks of a part of a directive (a column, a side of a comparison), from its Markdown."""
    from briefing.deck._blocks import Slide

    lines = [line for _, line in part]
    first = part[0][0] if part else 1
    blocks: list[t.Any] = []
    for node in parse([""] * (first - 1) + lines, first - 1, context.where):
        if isinstance(node, Heading | Break | SourceLine):
            raise context.error(node.line, f"{what} holds text, tables, pictures and directives such as "
                                           f"'::: kpis'; not a heading, a '---' line or a 'Source:' line.")
        for piece in node_blocks(node, context):
            if isinstance(piece, Slide | Beside):
                raise context.error(node.line, f"{what} can't hold '::: {t.cast(Directive, node).name}'.")
            blocks.append(piece)
    return blocks


def _cell(blocks: list[t.Any]) -> t.Any:
    """One grid cell: the block, or several under one another."""
    from briefing.blocks.layout import Group

    return blocks[0] if len(blocks) == 1 else Group(*blocks)


def _takeaway(directive: Directive, context: Context) -> list[t.Any]:
    from briefing.blocks.layout import Card

    body = [(number, context.fill(line, number)) for number, line in directive.body]
    blocks = _part_blocks(body, context, "'::: takeaway'")
    if not blocks:
        raise context.error(directive.line, "'::: takeaway' holds the points to take away, such as a list.")
    title = context.fill(directive.args, directive.line) or None
    return [Beside(directive.line, Card(*blocks, title=title))]


_SPLIT = re.compile(r"^[ \t]*\+\+\+[ \t]*$")


def _columns(directive: Directive, context: Context) -> list[t.Any]:
    from briefing.blocks.layout import Group

    parts: list[list[tuple[int, str]]] = [[]]
    for number, line in directive.body:
        if _SPLIT.match(line):
            parts.append([])
        else:
            parts[-1].append((number, context.fill(line, number)))
    if not 2 <= len(parts) <= 3:
        raise context.error(directive.line, f"'::: columns' holds two or three columns, split by '+++' lines; "
                                            f"this one has {len(parts)}.")
    cells = []
    for index, part in enumerate(parts, 1):
        blocks = _part_blocks(part, context, f"column {index}")
        if not blocks:
            raise context.error(part[0][0] if part else directive.line, f"column {index} of '::: columns' is empty.")
        cells.append(_cell(blocks))
    return [Group(*cells, columns=len(cells))]


_SIDE = re.compile(r"^[ ]{0,3}###[ \t]+(.+?)[ \t#]*$")


def _compare(directive: Directive, context: Context) -> list[t.Any]:
    from briefing.blocks.layout import Card, Group

    sides: list[tuple[int, str, list[tuple[int, str]]]] = []
    for number, line in directive.body:
        if (side := _SIDE.match(line)) is not None:
            sides.append((number, context.fill(side.group(1), number), []))
        elif not sides:
            if line.strip():
                raise context.error(number, "'::: compare' starts each side with a '### Heading' line.")
        else:
            sides[-1][2].append((number, context.fill(line, number)))
    if len(sides) != 2:
        raise context.error(directive.line, f"'::: compare' holds two sides, each starting with a '### Heading' "
                                            f"line; this one has {len(sides)}.")
    cards = [Card(*_part_blocks(part, context, f"the side {title!r}"), title=title) for _, title, part in sides]
    return [Group(*cards, columns=2)]


_ITEM = re.compile(r"^[ \t]*(?:[-+*]|\d+[.)])[ \t]+(.*?)[ \t]*$")
_CURRENT_MARK = re.compile(r"[ \t]+\*$")


def _steps(directive: Directive, context: Context) -> list[t.Any]:
    from briefing.blocks.diagrams import Steps

    steps: list[str | tuple[str, str]] = []
    current = None
    for number, line in _lines(directive, context):
        item = _ITEM.match(line)
        if item is None:
            raise context.error(number, f"'::: steps' holds a list, one '- step' line each; not {line!r}.",
                                "End the current step with ' *': '- Two regions *'.")
        text = item.group(1)
        if _CURRENT_MARK.search(text):
            if current is not None:
                raise context.error(number, "only one step is the current one; this is the second marked ' *'.")
            current, text = len(steps) + 1, _CURRENT_MARK.sub("", text)
        parts = [part.strip() for part in re.split(r"(?<!\\)\|", text)]
        if len(parts) > 2:
            raise context.error(number, f"a step is 'text' or 'text | note', not {text!r}.")
        steps.append((parts[0], parts[1]) if len(parts) == 2 else parts[0])
    if not steps:
        raise context.error(directive.line, "'::: steps' holds a list of steps.")
    try:
        return [Steps(steps, current=current)]
    except BriefingError as exc:
        raise context.error(directive.line, str(exc), code="invalid-value") from exc


_WHEN = re.compile(r"^(.+?)[ \t]*:[ \t]*(.*)$")


def _timeline(directive: Directive, context: Context) -> list[t.Any]:
    from briefing.blocks.diagrams import Timeline

    milestones: list[tuple[str, str]] = []
    now: tuple[int, str] | None = None
    for number, line in _lines(directive, context):
        found = _WHEN.match(line)
        if found is None:
            raise context.error(number, f"'::: timeline' holds 'when: what' lines, and 'now: <when>'; not {line!r}.",
                                "Such as 'Mar: Pilot', then 'now: Mar'.")
        when, what = found.group(1).strip(), found.group(2).strip()
        if when.lower() == "now":
            now = (number, what)
        else:
            milestones.append((when, what))
    position = None
    if now is not None:
        whens = [when for when, _ in milestones]
        if now[1] in whens:
            position = float(whens.index(now[1]) + 1)
        else:
            try:
                position = float(now[1])
            except ValueError:
                raise context.error(now[0], f"'now: {now[1]}' names no milestone; they are {whens!r}.",
                                    "Give one of them, or a position such as 2.5.") from None
    try:
        return [Timeline(milestones, now=position)]
    except BriefingError as exc:
        raise context.error(directive.line, str(exc), code="invalid-value") from exc


#: Each directive a deck reads, with its handler and what it makes.
DIRECTIVES: dict[str, tuple[Handler, str]] = {
    "kpis": (_kpis, "a row of numbers: one 'label | value | change' line each"),
    "number": (_number, "one number, large: its label, its value, then a line of context"),
    "message": (_message, "a key message slide: one sentence, then an optional line"),
    "agenda": (_agenda, "the agenda slide, listing the deck's sections"),
    "closing": (_closing, "the closing slide: a title, then lines for the next step and a contact"),
    "takeaway": (_takeaway, "a card beside the chart or table just before it, in a 2:1 row"),
    "columns": (_columns, "two or three columns, split by '+++' lines"),
    "compare": (_compare, "two cards side by side, each starting with a '### Heading' line"),
    "steps": (_steps, "a process: a list, the current step ending with ' *'"),
    "timeline": (_timeline, "milestones: 'when: what' lines, and 'now: <when>'"),
    "block": (_slot, "a slot filled from Python: '::: block <name>'"),
}


def _table(node: PipeTable, context: Context) -> Block:
    """A pipe table as a ``Table``: its cells' inline Markdown kept, and its ``---:`` alignment."""
    import pandas as pd

    from briefing.blocks.asset import Table
    from briefing.renderers.inline import inline_markdown

    width = len(node.header)
    for offset, row in enumerate(node.rows, start=2):
        if len(row) > width:
            raise context.error(node.line + offset, f"this table row has {len(row)} cells; the header has {width}.")
    rows = [[context.fill(cell, node.line) for cell in row] + [""] * (width - len(row)) for row in node.rows]
    header = [context.fill(cell, node.line) for cell in node.header]
    frame = pd.DataFrame(rows, columns=pd.Index(header))
    def shown(cell: object) -> str:  # each cell's inline Markdown, escaped as in a caption
        return inline_markdown(str(cell))

    styler = frame.style.hide(axis="index").format(shown).format_index(shown, axis=1)
    aligns = [node.aligns[j] if j < len(node.aligns) else None for j in range(width)]
    if any(aligns):
        css = [f"text-align: {align}" if align else "" for align in aligns]
        styler = styler.apply(lambda _: pd.DataFrame([css] * len(frame), index=frame.index, columns=frame.columns),
                              axis=None)
        styler = styler.apply_index(lambda labels: css, axis=1)
    return Table(styler)


# ── the deck ─────────────────────────────────────────────────────────────────



def _picture(node: Picture, context: Context) -> Block:
    from briefing.blocks.files import Image

    path = context.folder / node.path
    if not path.is_file():
        raise context.error(node.line, f"there is no picture {node.path!r} next to {context.where}.",
                            "Give the path of an image file next to the Markdown file.", code="missing-file")
    try:
        return Image(path, alt=node.alt or None, caption=node.caption)
    except BriefingError as exc:
        raise context.error(node.line, str(exc), code="invalid-value") from exc


def chart_block(node: Chart, context: Context) -> Block:
    """A chart fence as a ``Plot`` (``_mdchart``)."""
    from briefing._mdchart import chart

    return chart(node, context)


def node_blocks(node: Prose | PipeTable | Picture | Chart | Directive, context: Context) -> list[t.Any]:
    """The blocks (and whole slides, or a takeaway) a node of a slide's body makes."""
    from briefing.blocks.text import Text

    if isinstance(node, Prose):
        return [Text(context.fill(node.text, node.line))]
    if isinstance(node, PipeTable):
        return [_table(node, context)]
    if isinstance(node, Picture):
        return [_picture(node, context)]
    if isinstance(node, Chart):
        return [chart_block(node, context)]
    entry = DIRECTIVES.get(node.name)
    if entry is None:
        raise MarkdownError(context.where, node.line, "unknown-directive",
                            f"there is no directive '::: {node.name}'.", closest(node.name, DIRECTIVES))
    return entry[0](node, context)

@dataclass
class Document:
    """A Markdown file read: its front matter, its nodes, the name its errors use, and the line
    and kind of each chart fence."""

    where: str
    front: FrontMatter
    nodes: list[Node]
    folder: Path
    charts: list[tuple[int, str]] = field(default_factory=list)


def read(markdown: str | Path, keys: Mapping[str, str], who: str) -> Document:
    """Read *markdown* (a ``.md`` path or the text itself) into its front matter and nodes."""
    from briefing._markdown_first import _source

    text, where = _source(markdown, who)
    folder = Path(markdown).expanduser().parent if where != "<markdown>" else Path.cwd()
    lines = text.splitlines()
    front, first = front_matter(lines, where, keys)
    return Document(where, front, parse(lines, first, where), folder, chart_fences(lines, first))


_CHART_FENCE = re.compile(r"^[ \t]*(`{3,}|~{3,})[ \t]*chart\b[ \t]*(\S*)")


def chart_fences(lines: list[str], first: int = 0) -> list[tuple[int, str]]:
    """The line and kind (``bar``…) of each ```` ```chart ```` fence, inside directives too."""
    found: list[tuple[int, str]] = []
    fence: str | None = None
    for index in range(first, len(lines)):
        line = lines[index]
        if fence is not None:
            if line.strip().startswith(fence) and not line.strip().strip(fence[0]):
                fence = None
            continue
        if (chart := _CHART_FENCE.match(line)) is not None:
            found.append((index + 1, chart.group(2)))
        if (opened := re.match(r"^[ \t]*(`{3,}|~{3,})", line)) is not None:
            fence = opened.group(1)
    return found


#: The library that draws a Markdown file's charts, by what the file makes (#312, decided).
CHART_LIBRARY = {"deck": "plotly", "report": "plotly", "email": "matplotlib"}
#: How to install it.
INSTALL_CHARTS = 'pip install "briefing[charts]"'


def _installed(module: str) -> bool:
    import importlib.util

    try:
        return importlib.util.find_spec(module) is not None
    except (ImportError, ValueError):
        return False


def check_chart_library(document: Document, output: str) -> None:
    """Raise, at its first chart, when *document* has charts and the library that draws them in
    an *output* (``deck``, ``report`` or ``email``) isn't installed; before anything is drawn.
    A file without charts needs no chart library."""
    if not document.charts:
        return
    library = CHART_LIBRARY[output]
    if not _installed(library):
        line = document.charts[0][0]
        count = len(document.charts)
        what = "this chart needs" if count == 1 else f"this file's {count} charts need"
        raise MarkdownError(document.where, line, "missing-library",
                            f"{what} {library} to be drawn in {'an' if output == 'email' else 'a'} {output}, "
                            f"and it isn't installed.", f"Install it with: {INSTALL_CHARTS}")


@dataclass
class _Draft:
    line: int
    title: str | None = None
    name: str | None = None
    blocks: list[t.Any] = field(default_factory=list)
    source: str | None = None
    explicit: bool = False


@dataclass
class Built:
    """A deck built from a Markdown file, with the line each slide starts on, and (when asked
    for) the warnings building it gave, each with its line."""

    deck: Deck
    lines: list[int]
    where: str
    warnings: list[tuple[int, str]] = field(default_factory=list)


class _DeckBuilder:
    """Slides from a document's nodes, one node at a time, each slide with the line it starts on."""

    def __init__(self, document: Document, context: Context) -> None:
        self.document, self.context, self.where = document, context, document.where
        self.slides: list[Slide] = []
        self.lines: list[int] = []
        self.names: set[str] = set()
        self.draft = _Draft(line=1)

    def at(self, key: str) -> int:
        return self.document.front.lines.get(key, 1)

    def unique(self, name: str | None) -> str | None:
        if name is None:
            return None
        found, n = name, 1
        while found in self.names:
            n += 1
            found = f"{name}-{n}"
        self.names.add(found)
        return found

    def add(self, slide: Slide, line: int) -> None:
        if slide.name is not None:
            self.names.add(slide.name)
        self.slides.append(slide)
        self.lines.append(line)

    def made(self, line: int, build: Callable[[], Slide]) -> Slide:
        """A slide built by *build*, its errors pointing at *line*."""
        try:
            return build()
        except MarkdownError:
            raise
        except BriefingError as exc:
            raise self.context.error(line, str(exc), code="invalid-value") from exc

    def cover(self) -> None:
        from briefing.deck._slides import Cover

        front, folder = self.document.front, self.document.folder
        title = front.get("title")
        if not title:
            for key in ("subtitle", "by", "date", "logo"):
                if front.get(key):
                    raise MarkdownError(self.where, self.at(key), "invalid-markdown", f"{key!r} goes on the cover, "
                                        "and there is no cover without a title.", "Add 'title:' to the front matter.")
            return
        logo = self.context.logo
        if front.get("logo"):
            logo = folder / t.cast(str, front.get("logo"))
            if not logo.is_file():
                raise MarkdownError(self.where, self.at("logo"), "missing-file",
                                    f"there is no logo file {front.get('logo')!r} next to {self.where}.",
                                    "Give the path of an image file next to the Markdown file.")
        line = self.at("title")
        self.add(self.made(line, lambda: Cover(self.context.fill(title, line), subtitle=front.get("subtitle"),
                                               by=front.get("by"), date=front.get("date"), logo=logo)), line)

    def flush(self) -> None:
        from briefing.deck._blocks import Slide

        draft = self.draft
        if draft.blocks or (draft.explicit and draft.title):
            self.add(self.made(draft.line, lambda: Slide(*draft.blocks, title=draft.title, name=draft.name,
                                                         source=draft.source)), draft.line)
        elif draft.name is not None:
            self.names.discard(draft.name)  # an empty slide gives its name back
        elif draft.source is not None:
            raise self.context.error(draft.line, "this 'Source:' line is on no slide with content.")
        self.draft = _Draft(line=draft.line)

    def node(self, node: Node) -> None:
        from briefing.blocks.banner import Banner
        from briefing.deck._blocks import Slide
        from briefing.deck._slides import Section

        context = self.context
        if isinstance(node, Heading):
            self.flush()
            title = context.fill(node.title, node.line).replace("\\", "")
            if node.level == 1:
                name = self.unique(node.name)
                self.add(self.made(node.line, lambda: Section(title, name=name)), node.line)
                self.draft = _Draft(line=node.line + 1)
            else:
                self.draft = _Draft(line=node.line, title=title, name=self.unique(node.name), explicit=True)
        elif isinstance(node, Break):
            kept = self.draft.title
            self.flush()
            self.draft = _Draft(line=node.line + 1, title=kept)
        elif isinstance(node, SourceLine):
            if self.draft.source is not None:
                raise context.error(node.line, "a slide has one 'Source:' line; this is its second.")
            self.draft.source = context.fill(node.text, node.line)
        else:
            if isinstance(node, Prose) and not self.draft.blocks and self.draft.title is None:
                self.draft.line = node.line
            for piece in node_blocks(node, context):
                if isinstance(piece, Beside):
                    self.beside(piece)
                elif isinstance(piece, Banner) and not (self.slides or self.draft.blocks or self.draft.title):
                    self.add(Slide(piece), node.line)  # a Banner first is the title slide
                elif isinstance(piece, Slide):
                    kept = self.draft.title
                    self.flush()
                    self.add(piece, node.line)
                    self.draft = _Draft(line=node.line + 1, title=kept)
                else:
                    self.draft.blocks.append(piece)

    def beside(self, takeaway: Beside) -> None:
        """Set a takeaway's card beside the chart or table just before it, 2:1 (a slide grows the
        card's text beside them)."""
        from briefing.blocks.asset import DataTable, Plot, Table
        from briefing.blocks.layout import Group

        blocks = self.draft.blocks
        if not blocks or not isinstance(blocks[-1], Plot | Table | DataTable):
            after = f"a {type(blocks[-1]).__name__}" if blocks else "nothing on this slide"
            raise self.context.error(takeaway.line, f"'::: takeaway' goes right after a chart or a table, to sit "
                                                    f"beside it; here it follows {after}.")
        blocks[-1] = Group(blocks[-1], takeaway.card, columns=2, widths=[2, 1])

    def deck(self, footer: str | None, source: str | None) -> Deck:
        from briefing.deck._blocks import Deck

        front = self.document.front
        unused = sorted(set(self.context.blocks) - self.context.used)
        if unused:
            raise MarkdownError(self.where, 1, "unknown-ref", f"blocks {unused!r} have no slot in {self.where}.",
                                f"Add '::: block {unused[0]}' where it goes, or drop it.")
        if not self.slides:
            raise MarkdownError(self.where, 1, "invalid-markdown", "the deck is empty.",
                                "Start a slide with a '## Title' line.")
        formatting = self.context.formatting
        try:
            return Deck(*self.slides, footer=footer if footer is not None else front.get("footer"),
                        source=source if source is not None else front.get("source"),
                        title=front.get("title"), formatting=formatting)
        except BriefingError as exc:
            raise MarkdownError(self.where, 1, "invalid-value", str(exc)) from exc


def front_theme(document: Document, theme: object = None) -> t.Any:
    """The file's theme (#320), the first one found winning: *theme* (``--theme``, or
    ``formatting=`` from Python), then the front matter's ``theme:`` or ``accent:``; ``None``
    for briefing's own. A :class:`~briefing._theme.Theme`."""
    from briefing import _theme
    from briefing.renderers.formatting import Formatting

    front = document.front
    if theme is not None:
        if isinstance(theme, _theme.Theme):
            return theme
        if isinstance(theme, Formatting):
            return _theme.Theme(theme)
        return _read_theme(document, theme, Path.cwd(), "--theme", 1)
    if front.get("theme") and front.get("accent"):
        raise MarkdownError(document.where, front.lines["accent"], "invalid-markdown",
                            "the front matter has both 'theme:' and 'accent:'.",
                            "Keep one: 'accent:' makes the whole theme from one colour; a theme file can say "
                            '{"preset": ..., "accent_color": ...}.')
    if front.get("theme"):
        return _read_theme(document, front.get("theme"), document.folder, "theme", front.lines["theme"])
    if front.get("accent"):
        return _read_theme(document, {"accent": front.get("accent")}, document.folder, "accent",
                           front.lines["accent"])
    return None


def _read_theme(document: Document, value: object, folder: Path, key: str, line: int) -> t.Any:
    from briefing import _theme

    found = [p for p in _theme.problems(value, folder) if p.severity == "error"]  # warnings: theme_warnings
    if found:
        first = found[0]
        where = "--theme" if key == "--theme" else f"'{key}:'"
        said = first.message if first.key == key else f"{where}" + (f" ({first.key})" if first.key else "") + \
            f": {first.message}"
        raise MarkdownError(document.where, line, first.code, said, first.hint)
    return _theme.read(value, folder)


def build_deck(
    document: Document,
    values: Mapping[str, t.Any] | None = None,
    blocks: Mapping[str, t.Any] | None = None,
    footer: str | None = None,
    source: str | None = None,
    record: bool = False,
    data: Mapping[str, t.Any] | None = None,
    theme: object = None,
) -> Built:
    """The deck *document* describes, and the line each of its slides starts on; with *record*,
    the warnings its blocks give are kept with their line instead of shown. *data* holds the
    tables a chart's ``data:`` may name; *theme* (``--theme``) wins over the front matter's."""
    check_chart_library(document, "deck")
    chosen = front_theme(document, theme)
    context = Context(document.where, dict(values or {}), dict(blocks or {}), document.folder,
                      data=dict(data or {}), formatting=chosen.formatting if chosen else None,
                      logo=chosen.logo if chosen else None)
    builder = _DeckBuilder(document, context)
    caught: list[tuple[int, str]] = []

    def step(line: int, work: Callable[[], t.Any]) -> t.Any:
        if not record:
            return work()
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter("always")
            result = work()
        caught.extend((line, str(w.message)) for w in seen)
        return result

    step(1, builder.cover)
    for node in document.nodes:
        step(node.line, lambda node=node: builder.node(node))  # type: ignore[misc]
    step(builder.draft.line, builder.flush)
    deck = step(1, lambda: builder.deck(footer, source))
    return Built(deck, builder.lines, document.where, caught)


_SLIDE_PATH = re.compile(r"^/slides/(\d+)")


#: The codes of a theme's warnings (#350: its palette), which ``theme_warnings`` reports once.
_THEME_WARNINGS = frozenset(("palette-too-close", "palette-colour-blind", "palette-low-contrast"))


def theme_warnings(document: Document, theme: object = None) -> list[t.Any]:
    """The warnings of the theme that dresses *document* (#350: its palette): ``--theme``'s (*theme*), at
    ``--theme/<token>`` as for a JSON file (#365), else the front matter's, at the line that names it."""
    from briefing import _theme
    from briefing.spec._diagnostic import Diagnostic

    if theme is not None:
        return [Diagnostic("warning", p.code, "--theme" + (f"/{p.key}" if p.key else ""), p.message, p.hint)
                for p in _theme.problems(theme, Path.cwd()) if p.severity == "warning"]
    front = document.front
    key = "theme" if front.get("theme") else "accent" if front.get("accent") else None
    if key is None:
        return []
    value = front.get(key) if key == "theme" else {"accent": front.get(key)}
    return [Diagnostic("warning", p.code, f"{document.where}:{front.lines[key]}",
                       f"'{key}:' ({p.key}): {p.message}" if p.key else p.message, p.hint)
            for p in _theme.problems(value, document.folder) if p.severity == "warning"]


def validate_file(markdown: str | Path, data: Mapping[str, t.Any] | None = None,
                  max_size: int | str | None = None, theme: object = None, output: str | None = None) -> list[t.Any]:
    """Every problem in a Markdown file, each at its line (``q4.md:12``): ``validate`` for
    ``.md`` files. A problem in the file itself stops there; then the deck is checked as any
    deck is, each problem pointing at the line its slide starts on."""
    from briefing.spec._diagnostic import Diagnostic

    try:
        document = read(markdown, DECK_KEYS, who="validate")
    except MarkdownError as exc:
        return [Diagnostic("error", exc.code, f"{exc.where}:{exc.line}", exc.detail, exc.hint)]
    except BriefingError as exc:  # the file itself can't be read
        return [Diagnostic("error", "unreadable-file", "", str(exc))]
    found = _validate_document(document, data, max_size, theme, output)
    if not any(d.severity == "error" for d in found):
        found = [*theme_warnings(document, theme), *found]
    return found


def _validate_document(document: Document, data: Mapping[str, t.Any] | None, max_size: int | str | None,
                       theme: object, output: str | None) -> list[t.Any]:
    from briefing.spec._diagnostic import Diagnostic
    from briefing.spec._validate import validate

    try:
        made = output_of(document, output)
        if made == "report":
            return _validate_report(document, data, max_size, theme)
        if made == "email":
            return _validate_email(document, data, theme)
        built = build_deck(document, record=True, data=data, theme=theme)
    except MarkdownError as exc:
        return [Diagnostic("error", exc.code, f"{exc.where}:{exc.line}", exc.detail, exc.hint)]
    except BriefingError as exc:  # the file itself can't be read
        return [Diagnostic("error", "unreadable-file", "", str(exc))]
    where = built.where
    found = [Diagnostic("warning", "block-warning", f"{where}:{line}", message) for line, message in built.warnings]
    for problem in validate(built.deck, data, max_size=max_size):
        if problem.code in _THEME_WARNINGS:  # theme_warnings gives them at the theme's line
            continue
        slide = _SLIDE_PATH.match(problem.path)
        line = built.lines[int(slide.group(1))] if slide and int(slide.group(1)) < len(built.lines) else 1
        found.append(Diagnostic(problem.severity, problem.code, f"{where}:{line}", problem.message, problem.hint))
    return found


def _validate_report(document: Document, data: Mapping[str, t.Any] | None, max_size: int | str | None,
                     theme: object) -> list[t.Any]:
    """``validate`` for a Markdown file made into a report: the report rules, then the report's own checks."""
    from briefing._mdreport import build_report
    from briefing.spec._diagnostic import Diagnostic
    from briefing.spec._validate import validate

    built = build_report(document, record=True, data=data, theme=theme)
    where = built.where
    found = [Diagnostic("warning", "block-warning", f"{where}:{line}", message) for line, message in built.warnings]
    found += [Diagnostic("warning", code, f"{where}:{line}", message) for line, code, message in built.rules]

    def line_of(path: str) -> int:
        hits = [p for p in built.paths if path == p or path.startswith(p + "/")]
        return built.paths[max(hits, key=len)] if hits else 1

    for problem in validate(built.report, data, max_size=max_size):
        if problem.code in _THEME_WARNINGS:  # theme_warnings gives them at the theme's line
            continue
        found.append(Diagnostic(problem.severity, problem.code, f"{where}:{line_of(problem.path)}", problem.message,
                                problem.hint))
    return found


def _validate_email(document: Document, data: Mapping[str, t.Any] | None, theme: object) -> list[t.Any]:
    """``validate`` for a Markdown file made into an email (#319): the email rules, then drawing it."""
    from briefing._mdreport import build_email
    from briefing.email import to_html
    from briefing.spec._diagnostic import Diagnostic

    built = build_email(document, record=True, data=data, theme=theme)
    where = built.where
    found = [Diagnostic("warning", "block-warning", f"{where}:{line}", message) for line, message in built.warnings]
    found += [Diagnostic("warning", code, f"{where}:{line}", message) for line, code, message in built.rules]
    try:
        to_html(built.digest)
    except BriefingError as exc:
        found.append(Diagnostic("error", "render-error", f"{where}:1", str(exc)))
    return found


def is_markdown_path(value: object) -> bool:
    """Whether *value* names a Markdown file (``.md``, ``.markdown``)."""
    return isinstance(value, str | Path) and "\n" not in str(value) and \
        str(value).strip().lower().endswith((".md", ".markdown"))


__all__ = ["DECK_KEYS", "DIRECTIVES", "OUTPUTS", "Built", "Document", "MarkdownError", "build_deck",
           "is_markdown_path", "output_of", "parse", "read", "validate_file"]
