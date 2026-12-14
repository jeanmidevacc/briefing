"""One problem :func:`~briefing.validate` found in a report (#31)."""
from __future__ import annotations

import typing as t
from dataclasses import asdict, dataclass

Severity = t.Literal["error", "warning"]

#: Every code :func:`~briefing.validate` reports, with its severity and what it means; the
#: agent reference lists them from here (``tests/test_spec/test_reference.py`` keeps it whole).
CODES: dict[str, tuple[Severity, str]] = {
    "invalid-json": ("error", "The text isn't valid JSON."),
    "unreadable-file": ("error", "The file can't be read."),
    "not-a-spec": ("error", 'The JSON isn\'t a report object {"briefing": 1, "blocks": [...]}.'),
    "missing-version": ("error", 'There is no "briefing": 1.'),
    "unsupported-version": ("error", "A format this briefing doesn't read: upgrade briefing."),
    "unknown-type": ("error", "No block has this type; the hint suggests the closest."),
    "missing-type": ("error", 'A block without "type".'),
    "not-a-block": ("error", "Something in a blocks list that isn't an object."),
    "unknown-option": ("error", "The block has no such option; the hint suggests the closest."),
    "missing-option": ("error", "A required option is missing."),
    "wrong-type": ("error", "An option's value has the wrong type; the message says what it takes."),
    "unknown-ref": ("error", "A reference to an object not passed in data."),
    "invalid-data": ("error", "An inline table, chart or image can't be read."),
    "invalid-value": ("error", "The block itself rejects a value (widths that don't match columns, "
                               "a column missing from the table...)."),
    "mixed-pages": ("error", "Page blocks mixed with other blocks at the top level."),
    "misplaced-page": ("error", "A Page inside another block: pages only go at the top."),
    "empty-container": ("error", "A report, Page or Toggle without blocks."),
    "duplicate-name": ("error", "A name (or a heading's {#name}) used twice in one page."),
    "name-clash": ("error", "A name that matches an id briefing makes up, such as sel-1."),
    "unknown-target": ("error", "selects= names no DataDive in the block's page."),
    "unknown-input": ("error", "An HTML block's data-bf-value names no input of the report (bf.inputs)."),
    "render-error": ("error", "A block fails to render, or a Plot can't draw its figure."),
    "too-deep": ("error", "Blocks nested too deeply to check."),
    "internal-error": ("error", "A bug in briefing itself; please report it."),
    "too-few-panels": ("warning", "A Select with fewer than two panels."),
    "missing-label": ("warning", "A Select panel without a label, or a Page without a title."),
    "deprecated": ("warning", "An option that will go away; the message says what to use."),
    "block-warning": ("warning", "What a block warns about: rows dropped, a sample drawn, LaTeX it "
                                 "can't convert..."),
    "placeholder": ("warning", "A block with nothing to draw shows a warning box instead."),
    "online-map": ("warning", "A Plot whose map loads its tiles from the internet (scatter_map, *_mapbox, a "
                              "Bokeh tile source): blank offline. Outline maps (scatter_geo, choropleth) "
                              "work offline."),
    "invalid-markdown": ("error", "A Markdown file's line can't be read: a directive never closed, a kpis line "
                                  "without its three parts, front matter that isn't 'key: value'..."),
    "unknown-directive": ("error", "A Markdown file names a '::: directive' briefing doesn't have; the hint "
                                   "suggests the closest."),
    "unknown-key": ("error", "A Markdown file's front matter has a key briefing doesn't read; the hint lists "
                             "them."),
    "missing-file": ("error", "A file a Markdown file names (a logo, a picture, a CSV) isn't next to it."),
    "missing-library": ("error", "A Markdown file has a chart, and the library that draws it isn't installed; "
                        "the hint gives the install line."),
    "long-slide": ("warning", "A slide with more than about 120 words of text: shorten it, or split it over two."),
    "missing-source": ("warning", "A slide with a chart, a table or numbers, or a report's chart or table, with "
                                  "no source from its slide or section, or from the front matter."),
    "long-table": ("warning", "A table of more than 7 rows on a slide (keep the rows that make the point, the whole "
                              "table in the appendix), or of more than 20 in a report (give it as a DataTable)."),
    "long-title": ("warning", "A slide title of more than 12 words: say the point in fewer, the rest on the "
                              "slide."),
    "answer-first": ("warning", "A report from a Markdown file opens with something other than its answer: open "
                                "with a heading that states what was found, or a number or a message."),
    "label-heading": ("warning", "A report's heading names a topic ('Overview', 'Revenue') rather than saying what "
                                 "was found."),
    "left-out": ("warning", "A Markdown file holds something its output doesn't show (a deck's agenda or closing "
                            "slide in a report or an email; a picture, steps or a timeline in an email); it is "
                            "left out."),
    "long-email": ("warning", "An email from a Markdown file holds more than about 200 words: keep the answer and "
                              "the numbers, and link to the full report for the rest."),
    "missing-link": ("warning", "An email from a Markdown file has no 'link:' to the full report."),
    "long-subject": ("warning", "An email's subject (its title) is longer than 60 characters, where mail apps cut "
                                "it."),
    "unknown-token": ("error", "A theme names a key that isn't one of bf.Formatting's tokens (or preset, accent, "
                               "logo); the hint lists them. Themes take tokens only, never CSS."),
    "invalid-color": ("error", "A theme's colour that briefing can't read: write it as hex, such as #0f766e."),
    "low-contrast": ("error", "A theme's text, muted text or text on the accent has less than 4.5:1 contrast "
                              "with what it sits on."),
    "palette-too-close": ("warning", "Two colours of a theme's palette are hard to tell apart: move them apart, "
                                     "in hue or lightness."),
    "palette-colour-blind": ("warning", "Two colours of a theme's palette look alike to colour-blind readers "
                                        "(protanopia or deuteranopia): move them apart in lightness."),
    "palette-low-contrast": ("warning", "A colour of a theme's palette has less than 3:1 contrast with the "
                                        "background, so its marks fade into the page."),
    "too-big": ("warning", "The rendered report is bigger than max_size (10 MB by default); the message "
                           "names its largest parts."),
}


@dataclass(frozen=True)
class Diagnostic:
    """A problem in a report or its JSON form, as :func:`~briefing.validate` returns it.

    An error stops the report from being built or rendered; a warning is worth a look
    but the report renders. ``str(diagnostic)`` gives one readable line.

    Args:
        severity: ``"error"`` or ``"warning"``.
        code: What kind of problem, a stable short name such as ``"unknown-option"``,
            ``"wrong-type"`` or ``"duplicate-name"``.
        path: Where, as a JSON Pointer into the JSON form: ``"/blocks/1/blocks/0"`` is the
            first child of the second block, ``"/blocks/1/columns"`` its ``columns``
            option, ``""`` the report itself. In a Markdown file, its name and line:
            ``"q4.md:12"``.
        message: What is wrong.
        hint: What to do about it, when there is something to say.

    Example::

        for problem in bf.validate(spec):
            print(problem)  # error unknown-option at /blocks/0/colums: Group has no option "colums". ...
    """

    severity: Severity
    code: str
    path: str
    message: str
    hint: str | None = None

    def __str__(self) -> str:
        where = self.path or "the report"
        return f"{self.severity} {self.code} at {where}: {self.message}" + (f" {self.hint}" if self.hint else "")

    def to_dict(self) -> dict[str, str | None]:
        """The diagnostic as a plain dict, ready for ``json.dumps``."""
        return asdict(self)
