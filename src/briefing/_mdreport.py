"""A Markdown file as a report (#318): the deck's format, mapped onto a report (#312 §5).

The front matter makes the report's header, a ``#`` heading a top-level section (a page with
``pages: true``), a ``##`` heading a heading and the blocks under it, ``---`` a rule. The
directives make what they make in a deck, but for ``::: message`` (a callout, an ``Alert``)
and the slides a report has no place for (``::: agenda``, ``::: closing``), which are left out
with a note. A ``Source:`` line, or the front matter's ``source:``, captions the charts and
tables of its section.

Each report rule is a ``validate`` warning with its code: the answer first, headings that
state findings, a source for each chart and table, long tables as a ``DataTable``.
"""
from __future__ import annotations

import datetime as dt
import re
import typing as t
import warnings
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

from briefing._error import BriefingError
from briefing._mdfile import (
    Beside,
    Break,
    Chart,
    Context,
    Directive,
    Document,
    Heading,
    MarkdownError,
    Picture,
    PipeTable,
    Prose,
    SourceLine,
    check_chart_library,
    front_theme,
    node_blocks,
)
from briefing._prose import count_words

if t.TYPE_CHECKING:
    from briefing.blocks.layout import Briefing
    from briefing.email import Digest

#: Above this many rows, a table reads better as a DataTable: sortable, searchable, paged.
MAX_TABLE_ROWS = 20
#: Headings that name a topic rather than state what was found.
LABELS = frozenset({
    "overview", "summary", "introduction", "intro", "background", "context", "results", "result", "details",
    "appendix", "data", "methodology", "method", "methods", "conclusion", "conclusions", "notes", "findings",
    "analysis", "discussion", "next steps", "key metrics", "metrics", "kpis", "charts", "tables", "agenda",
})
#: Directives a report opens its answer with.
_ANSWERS = frozenset({"kpis", "number", "message"})
#: Directives that make a deck's slide, and that a report leaves out.
_LEFT_OUT = frozenset({"agenda", "closing"})
#: Directives an email can't show either (#319).
_NOT_IN_EMAIL = frozenset({"steps", "timeline"})
_WORD = re.compile(r"[^\W_]+(?:['’-][^\W_]+)*")
_ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}")


def is_label(title: str) -> bool:
    """Whether a heading names a topic ("Overview", "Revenue") rather than states a finding."""
    from briefing.renderers.inline import inline_plain

    plain = inline_plain(title).strip().rstrip(".:").strip()
    words = _WORD.findall(plain)
    return plain.lower() in LABELS or (len(words) <= 2 and not re.search(r"\d", plain))


@dataclass
class BuiltReport:
    """A report built from a Markdown file: the JSON Pointer of each of its blocks with its line,
    the warnings building it gave, and the report rules' findings, each with its line and code."""

    report: Briefing
    paths: dict[str, int]
    where: str
    warnings: list[tuple[int, str]] = field(default_factory=list)
    rules: list[tuple[int, str, str]] = field(default_factory=list)


@dataclass
class _Section:
    """A ``#`` section: a page with ``pages: true``, else the run of blocks it starts."""

    line: int
    title: str | None = None
    name: str | None = None
    blocks: list[tuple[t.Any, int]] = field(default_factory=list)


class _ReportBuilder:
    """The report's blocks from a document's nodes, one node at a time, each with its line."""

    def __init__(self, document: Document, context: Context, pages: bool, output: str = "report") -> None:
        self.document, self.context, self.where, self.pages = document, context, document.where, pages
        self.output = output  # "report", or "email" (#319): what an email can't show is left out
        self.sections: list[_Section] = [_Section(line=1)]
        self.text: list[str] = []
        self.text_line = 0
        self.rules: list[tuple[int, str, str]] = []
        # one '##' part at a time: its charts and tables, and its 'Source:' line
        self.part_line = 1
        self.part_source: str | None = None
        self.part_data: list[tuple[t.Any, int]] = []
        # the answer-first rule: the first part's heading, and what it opens with
        self.first_heading: Heading | None = None
        self.opening: tuple[int, str] | None = None  # line, and "answer" or what it is

    # ── text ──

    def write(self, line: int, markdown: str) -> None:
        if not self.text:
            self.text_line = line
        self.text.append(markdown)

    def flush_text(self) -> None:
        from briefing.blocks.text import Text

        if self.text:
            self.add(Text("\n\n".join(self.text)), self.text_line)
            self.text = []

    def add(self, block: t.Any, line: int) -> None:
        section = self.sections[-1]
        if self.pages and section.title is None:
            raise self.context.error(line, "with 'pages: true', the report starts with a '# Page title' heading.")
        section.blocks.append((block, line))

    # ── parts: what a '##' heading starts ──

    def close_part(self) -> None:
        """Caption the part's charts and tables with its source, or the front matter's."""
        from briefing.blocks.asset import DataTable, Plot, Table

        source = self.part_source or self.document.front.get("source")
        for block, line in self.part_data:
            if source:
                for item in _data_blocks(block):
                    if isinstance(item, Plot | Table | DataTable) and item.caption is None:
                        item.caption = f"Source: {source}"
            elif self.output == "report" and any(isinstance(item, Plot | Table | DataTable)
                                                 for item in _data_blocks(block)):
                what = "chart" if any(isinstance(item, Plot) for item in _data_blocks(block)) else "table"
                self.rules.append((line, "missing-source", f"This {what} has no source: add a 'Source: …' line "
                                                           "under it, or 'source:' to the front matter."))
                break
        self.part_source, self.part_data = None, []

    def opened(self, line: int, what: str) -> None:
        if self.opening is None:
            self.opening = (line, what)

    # ── nodes ──

    def node(self, node: t.Any) -> None:
        from briefing._prose import slug

        context = self.context
        if isinstance(node, Heading):
            title = context.fill(node.title, node.line).replace("\\", "")
            self.close_part()
            self.part_line = node.line
            if node.level == 1 and self.pages:
                self.flush_text()
                self.sections.append(_Section(node.line, title, slug(title) if node.auto else node.name))
                return
            if node.level == 2 and self.output == "report":
                if is_label(title):
                    self.rules.append((node.line, "label-heading", f"The heading {title!r} names a topic: say "
                                                                   "what it found, such as 'Revenue fell 11% in "
                                                                   "December'."))
                if self.first_heading is None and self.opening is None:
                    self.first_heading = node
            anchor = " {#auto}" if node.auto else f" {{#{node.name}}}" if node.name else ""
            self.write(node.line, f"{'#' * node.level} {title}{anchor}")
        elif isinstance(node, Break):
            self.write(node.line, "---")
        elif isinstance(node, SourceLine):
            if self.part_source is not None:
                raise context.error(node.line, "a section has one 'Source:' line; this is its second.")
            self.part_source = context.fill(node.text, node.line)
        elif isinstance(node, Prose):
            self.opened(node.line, "text")
            self.write(node.line, context.fill(node.text, node.line))
        else:
            self.blocks_of(node)

    def blocks_of(self, node: t.Any) -> None:
        from briefing.blocks.asset import DataTable, Plot, Table
        from briefing.blocks.text import Alert, Text
        from briefing.deck._blocks import Slide
        from briefing.deck._slides import KeyMessage

        if isinstance(node, Directive) and node.name in _LEFT_OUT:
            self.rules.append((node.line, "left-out", f"'::: {node.name}' makes a deck's slide; "
                                                      f"{'a report' if self.output == 'report' else 'an email'} "
                                                      "leaves it out."))
            return
        if self.output == "email" and (isinstance(node, Picture) or
                                       isinstance(node, Directive) and node.name in _NOT_IN_EMAIL):
            what = "a picture" if isinstance(node, Picture) else f"'::: {node.name}'"
            self.rules.append((node.line, "left-out", f"An email can't show {what}: mail apps lay out only simple "
                                                      "HTML. It is left out; the full report shows it."))
            return
        if self.output == "email" and isinstance(node, Directive) and node.name == "block":
            self.flush_text()
            for block in self.email_slot(node):
                self.add(block, node.line)
            return
        if isinstance(node, Directive):
            self.opened(node.line, "answer" if node.name in _ANSWERS else f"'::: {node.name}'")
        else:
            self.opened(node.line, "a chart" if isinstance(node, Chart) else "a table" if isinstance(node, PipeTable)
                        else "a picture")
        self.flush_text()
        for piece in node_blocks(node, self.context):
            if isinstance(piece, Beside):
                self.beside(piece)
                continue
            if isinstance(piece, KeyMessage) and self.output == "email":  # a short paragraph
                piece = Text(f"**{piece.message}**" + (f"\n\n{piece.note}" if piece.note else ""))
            elif isinstance(piece, KeyMessage):
                piece = Alert(piece.note or "", title=piece.message) if piece.note else Alert(piece.message)
            elif isinstance(piece, Slide):
                raise self.context.error(node.line, f"a report has no slides: this slot holds a "
                                                    f"{type(piece).__name__}.", "Give it blocks instead.",
                                         code="invalid-value")
            if self.output == "email":
                self.email_blocks(node, piece)
                continue
            if isinstance(piece, Table) and _rows(piece) > MAX_TABLE_ROWS:
                self.rules.append((node.line, "long-table", f"This table has {_rows(piece)} rows: above "
                                                            f"{MAX_TABLE_ROWS}, give it as a DataTable (sortable "
                                                            "and paged), such as from '::: block' in Python, or "
                                                            "keep the rows that make the point."))
            self.add(piece, node.line)
            if any(isinstance(item, Plot | Table | DataTable) for item in _data_blocks(piece)):
                self.part_data.append((piece, node.line))

    def email_slot(self, node: Directive) -> list[t.Any]:
        """A slot in an email: only blocks an email shows (#284); a dataframe is a ``Table``."""
        from briefing._digest import _slot

        name = node.args.strip()
        if name not in self.context.blocks:
            raise self.context.error(node.line, f"no block for the slot {name!r}; blocks has "
                                                f"{sorted(self.context.blocks)!r}.", code="unknown-ref")
        self.context.used.add(name)
        try:
            return _slot(self.context.blocks[name], name, "")
        except BriefingError as exc:
            raise self.context.error(node.line, str(exc).removeprefix(": "), code="invalid-value") from exc

    def email_blocks(self, node: t.Any, piece: t.Any) -> None:
        """What *piece* becomes in an email: a layout's parts one after another, a long table cut."""
        from briefing._digest import convert
        from briefing.blocks.asset import Table
        from briefing.blocks.layout import Group
        from briefing.email import MAX_TABLE_ROWS as EMAIL_ROWS

        if isinstance(piece, Table) and _rows(piece) > EMAIL_ROWS:
            self.rules.append((node.line, "long-table", f"This table has {_rows(piece)} rows: an email shows the "
                                                        f"first {EMAIL_ROWS}. Keep the rows that make the point; "
                                                        "the full report has the rest."))
        parts = piece.blocks if isinstance(node, Directive) and node.name in ("columns", "compare") \
            and isinstance(piece, Group) else [piece]
        from briefing.blocks.asset import DataTable, Plot

        left: list[str] = []
        for part in parts:
            for block in convert(part, left):
                self.add(block, node.line)
                if any(isinstance(item, Plot | Table | DataTable) for item in _data_blocks(block)):
                    self.part_data.append((block, node.line))
        if left:
            self.rules.append((node.line, "left-out", f"An email can't show {', '.join(left)}; it is left out."))

    def beside(self, takeaway: Beside) -> None:
        """A takeaway's card beside the chart or table just before it, 2:1, as in a deck; in an
        email, under it."""
        from briefing.blocks.asset import DataTable, Plot, Table
        from briefing.blocks.layout import Group

        blocks = self.sections[-1].blocks
        last = blocks[-1][0] if blocks and not self.text else None
        if not isinstance(last, Plot | Table | DataTable):
            after = f"a {type(last).__name__}" if last is not None else "text" if self.text else "nothing"
            raise self.context.error(takeaway.line, f"'::: takeaway' goes right after a chart or a table, to sit "
                                                    f"beside it; here it follows {after}.")
        if self.output == "email":
            self.email_blocks(takeaway, takeaway.card)
            return
        group = Group(last, takeaway.card, columns=2, widths=[2, 1])
        blocks[-1] = (group, blocks[-1][1])
        self.part_data = [(group if block is last else block, line) for block, line in self.part_data]

    # ── the report ──

    def answer_first(self) -> None:
        """The first part opens with the answer: a heading that states a finding, or a number or a message."""
        if self.output != "report":
            return
        if self.first_heading is not None and not is_label(self.context.fill(self.first_heading.title,
                                                                             self.first_heading.line)):
            return
        if self.opening is None or self.opening[1] == "answer":
            return
        line, what = self.opening
        self.rules.append((line, "answer-first", f"The report opens with {what}: open with the answer, a heading "
                                                 "that states what was found, or '::: kpis', '::: number' or "
                                                 "'::: message' first."))

    def finish(self) -> None:
        self.flush_text()
        self.close_part()
        self.answer_first()
        unused = sorted(set(self.context.blocks) - self.context.used)
        if unused:
            raise MarkdownError(self.where, 1, "unknown-ref", f"blocks {unused!r} have no slot in {self.where}.",
                                f"Add '::: block {unused[0]}' where it goes, or drop it.")

    def report(self, options: Mapping[str, t.Any]) -> tuple[Briefing, dict[str, int]]:
        from briefing.blocks.layout import Briefing, Page

        self.finish()
        options = {**self.front_options(), **{k: v for k, v in options.items() if v is not None}}
        paths: dict[str, int] = {}
        try:
            if self.pages:
                pages = []
                for index, section in enumerate(self.sections[1:]):
                    if not section.blocks:
                        raise self.context.error(section.line, f"the page {section.title!r} is empty.")
                    paths[f"/blocks/{index}"] = section.line
                    paths.update({f"/blocks/{index}/blocks/{j}": line for j, (_, line) in enumerate(section.blocks)})
                    pages.append(Page(*(block for block, _ in section.blocks), title=section.title,
                                      name=section.name))
                if not pages:
                    raise MarkdownError(self.where, 1, "invalid-markdown", "'pages: true', and there is no "
                                                                           "'# Page title' heading.")
                return Briefing(*pages, **options), paths
            content = self.sections[0].blocks
            if not content:
                raise MarkdownError(self.where, 1, "invalid-markdown", "the report is empty.")
            paths.update({f"/blocks/{j}": line for j, (_, line) in enumerate(content)})
            return Briefing(*(block for block, _ in content), **options), paths
        except MarkdownError:
            raise
        except BriefingError as exc:
            raise MarkdownError(self.where, 1, "invalid-value", str(exc)) from exc

    def front_options(self) -> dict[str, t.Any]:
        """The report's options the front matter sets: its title, header, footer and theme."""
        from briefing.blocks.header import Header

        front, folder = self.document.front, self.document.folder
        options: dict[str, t.Any] = {"title": front.get("title"), "footer": front.get("footer"),
                                     "formatting": self.context.formatting}
        logo = self.context.logo
        if front.get("logo"):
            logo = folder / t.cast(str, front.get("logo"))
            if not logo.is_file():
                raise MarkdownError(self.where, front.lines["logo"], "missing-file",
                                    f"there is no logo file {front.get('logo')!r} next to {self.where}.",
                                    "Give the path of an image file next to the Markdown file.")
        by, date = front.get("by"), front.get("date")
        as_of = date if date and _ISO_DATE.match(date) else None
        author = " · ".join(part for part in (by, None if as_of else date) if part) or None
        if front.get("subtitle") or author or logo or as_of:
            try:
                options["header"] = Header(subtitle=front.get("subtitle"), author=author, logo=logo,
                                           as_of=dt.date.fromisoformat(as_of[:10]) if as_of else None)
            except (BriefingError, ValueError) as exc:
                raise MarkdownError(self.where, front.lines.get("date", 1), "invalid-value", str(exc)) from exc
        return options


def _data_blocks(block: t.Any) -> list[t.Any]:
    """*block* and what it holds: the charts and tables a caption goes on."""
    from briefing.blocks.base import ContainerBlock

    if isinstance(block, ContainerBlock):
        return [item for child in block.blocks for item in _data_blocks(child)]
    return [block] if hasattr(block, "caption") else []


def _rows(block: t.Any) -> int:
    from briefing.deck._rules import _rows as rows

    return rows(block)


def pages_of(document: Document, pages: bool | None) -> bool:
    """*pages* if given, else the front matter's ``pages:``."""
    if pages is not None:
        return pages
    value = (document.front.get("pages") or "false").strip().lower()
    if value not in ("true", "false"):
        raise MarkdownError(document.where, document.front.lines.get("pages", 1), "invalid-value",
                            f"pages is true or false, not {value!r}.")
    return value == "true"


def build_report(
    document: Document,
    values: Mapping[str, t.Any] | None = None,
    blocks: Mapping[str, t.Any] | None = None,
    *,
    pages: bool | None = None,
    record: bool = False,
    data: Mapping[str, t.Any] | None = None,
    theme: object = None,
    options: Mapping[str, t.Any] | None = None,
) -> BuiltReport:
    """The report *document* describes, each block's JSON Pointer with its line, and the report
    rules' findings; with *record*, the warnings its blocks give are kept with their line."""
    check_chart_library(document, "report")
    chosen = front_theme(document, theme)
    context = Context(document.where, dict(values or {}), dict(blocks or {}), document.folder,
                      data=dict(data or {}), formatting=chosen.formatting if chosen else None,
                      logo=chosen.logo if chosen else None)
    builder = _ReportBuilder(document, context, pages_of(document, pages))
    caught: list[tuple[int, str]] = []

    def step(line: int, work: Callable[[], t.Any]) -> t.Any:
        if not record:
            return work()
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter("always")
            result = work()
        caught.extend((line, str(w.message)) for w in seen)
        return result

    for node in document.nodes:
        step(node.line, lambda node=node: builder.node(node))  # type: ignore[misc]
    report, paths = step(1, lambda: builder.report(options or {}))
    return BuiltReport(report, paths, document.where, caught, sorted(builder.rules))


#: About this many words, and an email is read to its end.
MAX_EMAIL_WORDS = 200
#: Mail apps cut a subject longer than this.
MAX_SUBJECT = 60


@dataclass
class BuiltEmail:
    """An email digest built from a Markdown file (#319): the line each of its blocks comes from,
    the warnings building it gave, and the email rules' findings, each with its line and code."""

    digest: Digest
    lines: list[int]
    where: str
    warnings: list[tuple[int, str]] = field(default_factory=list)
    rules: list[tuple[int, str, str]] = field(default_factory=list)


def _words(block: t.Any) -> int:
    from briefing.blocks.layout import Group
    from briefing.blocks.text import Alert, Text

    if isinstance(block, Text):
        return count_words(block.content)
    if isinstance(block, Alert):
        return len(_WORD.findall(f"{block.title or ''} {block.message}"))
    if isinstance(block, Group):
        return sum(_words(child) for child in block.blocks)
    return 0


def build_email(
    document: Document,
    values: Mapping[str, t.Any] | None = None,
    blocks: Mapping[str, t.Any] | None = None,
    *,
    record: bool = False,
    data: Mapping[str, t.Any] | None = None,
    theme: object = None,
    link: str | None = None,
    footer: str | None = None,
) -> BuiltEmail:
    """The email digest *document* describes (#319), each block's line, and the email rules'
    findings; with *record*, the warnings its blocks give are kept with their line."""
    from briefing.blocks.text import Text
    from briefing.email import Digest

    check_chart_library(document, "email")
    chosen = front_theme(document, theme)
    context = Context(document.where, dict(values or {}), dict(blocks or {}), document.folder,
                      data=dict(data or {}), formatting=chosen.formatting if chosen else None,
                      logo=chosen.logo if chosen else None, output="email")
    builder = _ReportBuilder(document, context, pages=False, output="email")
    caught: list[tuple[int, str]] = []

    def step(line: int, work: Callable[[], t.Any]) -> t.Any:
        if not record:
            return work()
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter("always")
            result = work()
        caught.extend((line, str(w.message)) for w in seen)
        return result

    for node in document.nodes:
        step(node.line, lambda node=node: builder.node(node))  # type: ignore[misc]
    step(1, builder.finish)
    front = document.front
    title = front.get("title")
    head: list[tuple[t.Any, int]] = []
    if title:  # the email's first heading, and its subject
        line = front.lines["title"]
        by = " · ".join(part for part in (front.get("by"), front.get("date")) if part)
        text = "\n\n".join(part for part in (f"# {context.fill(title, line)}", front.get("subtitle"),
                                               f"*{by}*" if by else None) if part)
        head.append((Text(text), line))
        if len(title) > MAX_SUBJECT:
            builder.rules.append((line, "long-subject", f"The subject has {len(title)} characters: mail apps cut it "
                                                        f"after about {MAX_SUBJECT}. Say the point in fewer."))
    content = head + builder.sections[0].blocks
    if not content:
        raise MarkdownError(document.where, 1, "invalid-markdown", "the email is empty.")
    link = link or front.get("link")
    if not link:
        builder.rules.append((front.lines.get("title", 1), "missing-link", "The email has no link to the full "
                                                                           "report: add 'link: https://…' to the "
                                                                           "front matter."))
    words = sum(_words(block) for block, _ in content)
    if words > MAX_EMAIL_WORDS:
        builder.rules.append((1, "long-email", f"The email holds {words} words: above about {MAX_EMAIL_WORDS}, it "
                                               "isn't read to its end. Keep the answer and the numbers; the full "
                                               "report has the rest."))

    def made() -> t.Any:
        try:
            return Digest(*(block for block, _ in content), link=link, footer=footer or front.get("footer"),
                          subject=context.fill(title, front.lines["title"]) if title else None,
                          formatting=context.formatting)
        except BriefingError as exc:
            at = front.lines.get("link", 1) if "link" in str(exc) else 1
            raise MarkdownError(document.where, at, "invalid-value", str(exc)) from exc

    digest = step(1, made)
    return BuiltEmail(digest, [line for _, line in content], document.where, caught, sorted(builder.rules))


__all__ = ["LABELS", "MAX_EMAIL_WORDS", "MAX_SUBJECT", "MAX_TABLE_ROWS", "BuiltEmail", "BuiltReport", "build_email",
           "build_report", "is_label", "pages_of"]
