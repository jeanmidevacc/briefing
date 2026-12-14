"""Command line: ``python -m briefing reference|validate|render|skill|image|pdf``.

``reference``, ``validate``, ``render`` and ``skill`` are for agents writing report JSON
(#32, built on #31); ``image`` and ``pdf`` export saved reports (#49).
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import sys
import typing as t
from collections.abc import Sequence
from importlib.resources import files
from pathlib import Path

from briefing._error import BriefingError
from briefing._mdfile import OUTPUTS
from briefing._mdreference import AGENT_FOLDERS
from briefing._theme import PRESETS as THEME_PRESETS
from briefing.export import PAPERS, PRESETS, save_image, save_pdf
from briefing.renderers.size import DEFAULT_MAX_SIZE, parse_size

_FORMATS = ("png", "jpg", "webp")


def _max_size(value: str) -> str | None:
    """``--max-size``: a size such as "25 MB", or "none"."""
    if value.strip().lower() in ("none", "off"):
        return None
    try:
        parse_size(value)
    except BriefingError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc
    return value


def _page(value: str) -> str | int:
    """``--page``: "all", a 0-based index, or a page title or name; ``--slide``: a number from 1, or a name."""
    return int(value) if value.isdigit() else value


def _is_deck(path: Path) -> bool:
    """Whether the saved HTML at *path* is a slide deck (#197) rather than a report."""
    try:
        return "data-bf-deck" in path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return False  # the export says what's wrong with the file


def _output(source: Path, output: Path | None, suffix: str) -> Path:
    """Where to write: the given file, inside the given directory, or next to the input."""
    if output is None:
        return source.with_suffix(suffix)
    if output.is_dir():
        return output / source.with_suffix(suffix).name
    return output


def _parser() -> argparse.ArgumentParser:
    from briefing import __version__

    parser = argparse.ArgumentParser(
        prog="python -m briefing",
        description="Check and render report JSON, print the reference for agents, or export a saved "
        "report as images or a PDF.",
    )
    parser.add_argument("--version", action="version", version=f"briefing {__version__}")
    commands = parser.add_subparsers(dest="command", required=True,
                                     metavar="{new,reference,validate,render,theme,skill,image,pdf}")

    new = commands.add_parser("new", help="start a project from a template: a build script and its Markdown",
                              description="Write a template of the gallery into a folder, ready to run: "
                              "build_report.py, report.md and a README. --list lists the templates.")
    new.add_argument("folder", type=Path, nargs="?", help="the project's folder (created if needed)")
    new.add_argument("--template", metavar="NAME",
                     help="the template to start from (default: pipeline-health)")
    written = new.add_mutually_exclusive_group()
    written.add_argument("--python-only", action="store_true",
                         help="the template written in Python alone, without its Markdown")
    written.add_argument("--markdown-only", action="store_true",
                         help="the template written in Markdown alone, every number typed in it, rendered by "
                              "python -m briefing render")
    new.add_argument("--list", action="store_true", help="list the templates, and write nothing")
    new.add_argument("--title", help="the title (default: the template's name, or without --template the "
                                      "folder's name)")
    new.add_argument("--force", action="store_true", help="replace the project's files if they are there")

    reference = commands.add_parser("reference", help="print the reference for agents: the JSON format, every "
                                    "block and option", description="Print briefing's reference for agents, for "
                                    "the version installed here.")
    what = reference.add_mutually_exclusive_group()
    what.add_argument("--theme", action="store_true", help="print only the themes: the tokens and the theme "
                                                           "file's rules")
    what.add_argument("--markdown", action="store_true", help="print the Markdown format alone, as one output "
                                                              "makes it (see --as), with a complete example")
    what.add_argument("--source", action="store_true", help="print the guidelines for a source a skill turns "
                                                            "into a deck, a report or an email")
    reference.add_argument("--as", dest="made_as", choices=OUTPUTS, default=None,
                           help="with --markdown: the output, deck, report or email (default: deck)")

    theme = commands.add_parser("theme", help="print a theme file to start from: a theme from one colour, or a preset",
                                description="Print a theme file (every token, as JSON) to save as theme.json and "
                                "edit: python -m briefing theme --accent '#0f766e' > theme.json. --list lists the "
                                "presets.")
    start = theme.add_mutually_exclusive_group(required=True)
    start.add_argument("--accent", metavar="HEX", help="make the whole theme from this colour")
    start.add_argument("--preset", choices=["default", *THEME_PRESETS], metavar="NAME",
                       help="print this preset (--list lists them)")
    start.add_argument("--list", action="store_true", help="list the presets: each one's name, light or dark, "
                                                            "and mood")
    theme.add_argument("--dark", action="store_true", help="with --accent: a dark page")

    data_help = "an object the JSON names by reference, as name=file.csv or name=file.parquet (repeatable)"
    theme_help = ("the theme, which wins over the file's own: a preset (python -m briefing theme --list) or a "
                  "theme file such as brand.json")
    as_help = "what a Markdown file makes: deck, report or email; wins over its 'output:' (default: deck)"
    size_help = 'warn when the report is bigger than this, such as "25 MB" (default: 10 MB; "none": never)'
    validate = commands.add_parser("validate", help="check a report's JSON, or a deck's Markdown file, and list "
                                   "its problems", description="Check a report's JSON (see bf.validate), or a deck "
                                   "written in one Markdown file (each problem at its line). Exits with status 1 "
                                   "when there is an error.")
    validate.add_argument("spec", help='the report\'s JSON file, a deck\'s .md file, or "-" to read JSON from '
                                       'standard input')
    validate.add_argument("--data", action="append", default=[], metavar="NAME=FILE", help=data_help)
    validate.add_argument("--json", action="store_true", help="print the problems as a JSON list")
    validate.add_argument("--max-size", type=_max_size, default=DEFAULT_MAX_SIZE, metavar="SIZE", help=size_help)
    validate.add_argument("--theme", metavar="THEME", help=theme_help)
    validate.add_argument("--as", dest="made_as", choices=OUTPUTS, default=None, help=as_help)

    render = commands.add_parser("render", help="render a report's (or a deck's) JSON, or a deck's Markdown file, "
                                 "to an HTML file", description="Build a report from its JSON (see bf.from_spec), "
                                 "a deck from its JSON with \"slides\" (see bf.deck.from_spec) or from one "
                                 "Markdown file (see bf.deck.from_markdown), and save it as HTML.")
    render.add_argument("spec", help='the report\'s JSON file, a deck\'s .md file, or "-" to read JSON from '
                                     'standard input')
    render.add_argument("-o", "--output", type=Path, help="the HTML file to write (default: next to the input)")
    render.add_argument("--name", default=None, help="the report's title (default: Report, or for a deck its "
                                                     "front matter's title, else Deck)")
    render.add_argument("--deck", type=Path, default=None, metavar="DECK.html",
                        help="also write a first draft of a slide deck from the report (experimental)")
    render.add_argument("--data", action="append", default=[], metavar="NAME=FILE", help=data_help)
    render.add_argument("--max-size", type=_max_size, default=DEFAULT_MAX_SIZE, metavar="SIZE", help=size_help)
    render.add_argument("--theme", metavar="THEME", help=theme_help)
    render.add_argument("--as", dest="made_as", choices=OUTPUTS, default=None, help=as_help)

    skill = commands.add_parser("skill", help="print, or install, the skills that point to the reference",
                                description="Print briefing's skill for its JSON and Python, or install it into "
                                "a project's .claude/skills/briefing/. With --markdown, the three skills that "
                                "make a deck, a report and an email from one Markdown file: briefing-deck, "
                                "briefing-report and briefing-email.")
    skill.add_argument("--markdown", action="store_true", help="the skills for Markdown files, one per output")
    skill.add_argument("--as", dest="made_as", choices=OUTPUTS, default=None,
                       help="with --markdown: only the skill for this output")
    skill.add_argument("--install", action="store_true", help="write each to <name>/SKILL.md in the agent's "
                                                              "folder (see --agent), or in --to")
    skill.add_argument("--agent", choices=list(AGENT_FOLDERS), default=None,
                       help="with --install: the agent whose folder the skills go in, in the project: "
                            + ", ".join(f"{name} {folder}/" for name, folder in AGENT_FOLDERS.items())
                            + " (default: claude)")
    skill.add_argument("--dir", type=Path, default=None, help="the project to install it in (default: here)")
    skill.add_argument("--to", type=Path, default=None, metavar="FOLDER",
                       help="with --install: the skills folder itself, for an agent not listed: each skill goes "
                            "in FOLDER/<name>/SKILL.md")
    skill.add_argument("--force", action="store_true", help="replace a SKILL.md that differs")
    skill.add_argument("--agents-md", action="store_true",
                       help="print a section for AGENTS.md instead, for an agent that reads no skills")

    image = commands.add_parser("image", help="save report pages as PNG, JPEG or WebP images",
                                description="Save report pages as images (see bf.save_image), in headless "
                                'Chromium, offline. Needs pip install "briefing[image]" and, once, '
                                "playwright install chromium.")
    image.add_argument("report", type=Path, help="a saved report or deck .html file")
    image.add_argument("-o", "--output", type=Path,
                       help="output file, or a directory (default: next to the report, same name)")
    image.add_argument("--page", type=_page, default="all",
                       help='"all" (default: one image per page), a page title or name, or a 0-based index')
    image.add_argument("--format", choices=_FORMATS, default=None,
                       help="image format when --output is a directory or omitted (default: png)")
    image.add_argument("--size", choices=sorted(PRESETS), default=None,
                       help="social-card size: og 1200x630, square 1080x1080, portrait 1080x1350 "
                       "(default: full height)")
    image.add_argument("--width", type=int, default=1200, help="layout width in CSS pixels (default: 1200)")
    image.add_argument("--scale", type=float, default=2.0, help="device pixels per CSS pixel (default: 2)")
    image.add_argument("--no-expand", dest="expand", action="store_false", help="leave toggles closed")

    pdf = commands.add_parser("pdf", help="save the report as one PDF",
                              description="Save a report as a PDF (see bf.save_pdf).")
    pdf.add_argument("report", type=Path, help="a saved report or deck .html file")
    pdf.add_argument("-o", "--output", type=Path, help="output .pdf file, or a directory (default: next to the report)")
    pdf.add_argument("--page", type=_page, default="all",
                     help='"all" (default), a page title or name, or a 0-based index')
    pdf.add_argument("--paper", choices=sorted(PAPERS), default="a4", help="paper size (default: a4)")
    pdf.add_argument("--landscape", action="store_true", help="turn the paper sideways")
    for command in (image, pdf):
        command.add_argument("--slide", type=_page, default=None, metavar="SLIDE",
                             help='for a deck: "all" (default), a slide\'s number (1 for the first) or its name')
    return parser


def _export(args: argparse.Namespace) -> int:
    if _is_deck(args.report):
        return _export_deck(args)
    if args.slide is not None:
        raise BriefingError(f"--slide picks a slide of a deck, and {args.report} is a report: use --page.")
    if args.command == "image":
        suffix = "." + (args.format or (args.output.suffix.lstrip(".") if args.output and args.output.suffix
                                        and not args.output.is_dir() else "png"))
        written = save_image(
            args.report, _output(args.report, args.output, suffix),
            page=args.page, width=args.width, scale=args.scale, size=args.size, expand=args.expand,
        )
    else:
        written = [save_pdf(args.report, _output(args.report, args.output, ".pdf"),
                            page=args.page, paper=args.paper, landscape=args.landscape)]
    for path in written:
        print(path)
    return 0


def _export_deck(args: argparse.Namespace) -> int:
    from briefing import deck

    if args.page != "all":
        raise BriefingError(f"{args.report} is a slide deck: pick a slide with --slide (1 for the first), not --page.")
    slide = "all" if args.slide is None else args.slide
    if args.command == "image":
        if args.size is not None or args.width != 1200:
            raise BriefingError("A deck's images are its slides, 1280 x 720: --size and --width are for reports.")
        suffix = "." + (args.format or (args.output.suffix.lstrip(".") if args.output and args.output.suffix
                                        and not args.output.is_dir() else "png"))
        written = deck.save_image(args.report, _output(args.report, args.output, suffix), slide=slide,
                                  scale=args.scale)
    else:
        if args.paper != "a4" or args.landscape:
            raise BriefingError("A deck prints one slide per page, 13.33 x 7.5 in: --paper and --landscape are "
                                "for reports.")
        written = [deck.save_pdf(args.report, _output(args.report, args.output, ".pdf"), slide=slide)]
    for path in written:
        print(path)
    return 0


# ── report JSON, for agents (#32) ─────────────────────────────────────────────


def _reference(args: argparse.Namespace) -> int:
    if args.made_as and not args.markdown:
        raise BriefingError("--as goes with --markdown: python -m briefing reference --markdown --as report")
    if args.source:
        from briefing._sources import reference as source_reference

        sys.stdout.write(source_reference())
        return 0
    if args.markdown:
        from briefing._mdreference import reference as markdown_reference

        sys.stdout.write(markdown_reference(args.made_as or "deck"))
        return 0
    if args.theme:
        from briefing._theme import reference

        sys.stdout.write(reference())
        return 0
    sys.stdout.write((files("briefing") / "reference.md").read_text(encoding="utf-8"))
    return 0


def _theme(args: argparse.Namespace) -> int:
    from briefing._theme import as_dict, contrast, read
    from briefing.renderers.formatting import Formatting

    if args.list:
        presets = Formatting.presets()
        width = max(len(p.name) for p in presets)
        for preset in presets:
            print(f"{preset.name:<{width}}  {'dark ' if preset.dark else 'light'}  {preset.mood}")
        return 0
    if args.dark and args.accent is None:
        raise BriefingError("--dark goes with --accent; for a dark preset, use --preset dark.")
    formatting = Formatting.from_accent(args.accent, dark=args.dark) if args.accent else read(args.preset).formatting
    for problem in contrast(formatting):  # from_accent reaches 4.5:1; say so if a colour can't
        print(f"warning: {problem.message}", file=sys.stderr)
    print(json.dumps(as_dict(formatting, full=True), indent=2, ensure_ascii=False))
    return 0


def _spec(source: str) -> str:
    """The JSON's text from standard input (``-``), or its path as given."""
    return sys.stdin.read() if source == "-" else source


def _data(pairs: list[str]) -> dict[str, t.Any] | None:
    """``--data name=file.csv`` (or ``.parquet``) as ``{name: DataFrame}``; ``None`` when none is given."""
    if not pairs:
        return None
    import pandas as pd

    data: dict[str, t.Any] = {}
    for pair in pairs:
        name, sep, path = pair.partition("=")
        if not sep or not name or not path:
            raise BriefingError(f"--data takes name=file.csv or name=file.parquet, not {pair!r}.")
        file = Path(path).expanduser()
        if not file.is_file():
            raise BriefingError(f"--data {name}: there is no file {path!r}.")
        suffix = file.suffix.lower()
        if suffix == ".csv":
            data[name] = pd.read_csv(file)
        elif suffix in (".parquet", ".pq"):
            try:
                data[name] = pd.read_parquet(file)
            except ImportError as exc:
                raise BriefingError("reading Parquet needs pyarrow: pip install pyarrow") from exc
        else:
            raise BriefingError(f"--data {name}: read .csv and .parquet files, not {file.name!r}.")
    return data


def _references(value: object) -> list[str]:
    """The names a report's JSON refers to, in order."""
    if isinstance(value, dict):
        if set(value) == {"ref"} and isinstance(value["ref"], str):
            return [value["ref"]]
        return [name for item in value.values() for name in _references(item)]
    if isinstance(value, list):
        return [name for item in value for name in _references(item)]
    return []


def _report(problems: list[t.Any], as_json: bool) -> int:
    """Print *problems*, one a line or as a JSON list; status 1 when one is an error."""
    if as_json:
        print(json.dumps([p.to_dict() for p in problems], indent=2, ensure_ascii=False))
    else:
        for problem in problems:
            print(problem)
        if not problems:
            print("No problems found.")
    return 1 if any(p.severity == "error" for p in problems) else 0


def _validate(args: argparse.Namespace) -> int:
    from briefing._mdfile import is_markdown_path, validate_file
    from briefing.spec import validate
    from briefing.spec._convert import load

    spec = _spec(args.spec)
    data = _data(args.data)
    if is_markdown_path(spec):
        return _report(validate_file(spec, data, max_size=args.max_size, theme=args.theme, output=args.made_as),
                       args.json)
    if args.made_as is not None:
        raise BriefingError("--as picks what a Markdown file makes; a JSON file says it itself (\"blocks\" or "
                            "\"slides\"): leave it out.")
    problems = validate(spec, data, max_size=args.max_size)
    if args.theme is not None:
        problems = [*_theme_problems(args.theme), *problems]
    status = _report(problems, args.json)
    loaded, _ = load(spec)
    names = list(dict.fromkeys(_references(loaded)))
    if data is None and names:
        print(f"note: without --data, the reference{'s' if len(names) > 1 else ''} {', '.join(names)} and the "
              "rendering weren't checked; pass --data name=file.csv to check them.", file=sys.stderr)
    return status


def _render(args: argparse.Namespace) -> int:
    from briefing import deck, from_spec, save
    from briefing._mdfile import is_markdown_path

    if args.output is None and args.spec == "-":
        raise BriefingError("pass --output report.html when the JSON comes from standard input.")
    output = args.output or Path(args.spec).with_suffix(".html")
    if is_markdown_path(args.spec):  # a deck in one Markdown file (#313)
        if args.deck is not None:
            raise BriefingError("--deck drafts a deck from a report, and this Markdown file is already a deck: "
                                "leave it out.")
        return _render_markdown(args, output)
    if args.made_as is not None:
        raise BriefingError("--as picks what a Markdown file makes; a JSON file says it itself (\"blocks\" or "
                            "\"slides\"): leave it out.")
    from briefing.spec._convert import load

    text = _spec(args.spec)
    loaded, _ = load(text)  # a problem here is reported by from_spec below
    is_deck = isinstance(loaded, dict) and "slides" in loaded and "blocks" not in loaded
    try:
        built = deck.from_spec(text, _data(args.data)) if is_deck else from_spec(text, _data(args.data))
    except BriefingError as exc:
        if "was passed in data" in str(exc):
            raise BriefingError(f"{exc}\nPass referenced tables as --data name=file.csv.") from exc
        raise
    theme = _read_theme(args.theme) if args.theme is not None else None
    formatting = theme.formatting if theme else None
    if isinstance(built, deck.Deck):
        if args.deck is not None:
            raise BriefingError("--deck drafts a deck from a report, and this JSON is already a deck: leave it out.")
        deck.save(built, output, name=args.name or "Deck", formatting=formatting, max_size=args.max_size)
    else:
        if theme is not None and theme.logo is not None and (built.header is None or built.header.logo is None):
            from briefing.blocks.header import Header  # the theme's logo, when the report has none (#320)

            header = built.header
            built.header = dataclasses.replace(header, logo=theme.logo) if header else Header(logo=theme.logo)
        save(built, str(output), name=args.name, formatting=formatting, max_size=args.max_size)
    print(output)
    if args.deck is not None and not isinstance(built, deck.Deck):
        deck.save(deck.from_report(built), args.deck, name=args.name or built.title or "Report", formatting=formatting,
                  max_size=args.max_size)
        print(args.deck)
    return 0


def _render_markdown(args: argparse.Namespace, output: Path) -> int:
    """A Markdown file as a deck, a report or an email: its ``output:``, or ``--as`` (#318)."""
    from briefing import deck, from_markdown, save
    from briefing._mdfile import DECK_KEYS, output_of, read

    made = output_of(read(Path(args.spec), DECK_KEYS, who="render"), args.made_as)
    data = _data(args.data)
    if made == "deck":
        slides = deck.from_markdown(Path(args.spec), data=data, formatting=args.theme)
        deck.save(slides, output, name=args.name, max_size=args.max_size)
    elif made == "report":
        report = from_markdown(Path(args.spec), data=data, formatting=args.theme)
        save(report, str(output), name=args.name, max_size=args.max_size)
    else:
        from briefing import email

        digest = email.from_markdown(Path(args.spec), data=data, formatting=args.theme)
        output.write_text(email.to_preview(digest, name=args.name), encoding="utf-8")
        message = email.to_eml(digest, output.with_suffix(".eml"), subject=args.name or digest.subject or "Email")
        print(output)
        print(message)
        return 0
    print(output)
    return 0


def _theme_problems(value: str) -> list[t.Any]:
    """``--theme``'s problems, as ``validate`` lists them."""
    from briefing import _theme
    from briefing.spec._diagnostic import Diagnostic

    return [Diagnostic(p.severity, p.code, "--theme" + (f"/{p.key}" if p.key else ""), p.message, p.hint)
            for p in _theme.problems(value, Path.cwd())]


def _read_theme(value: str) -> t.Any:
    from briefing import _theme

    return _theme.read(value, Path.cwd(), where="--theme")


def _skills(args: argparse.Namespace) -> dict[str, str]:
    """The skills the command writes, by name: briefing's own, or with --markdown one per output."""
    if args.made_as and not args.markdown:
        raise BriefingError("--as goes with --markdown: python -m briefing skill --markdown --as deck")
    if not args.markdown:
        from briefing.spec._reference import SKILL

        return {"briefing": SKILL}
    from briefing._mdreference import skill, skill_name

    return {skill_name(output): skill(output) for output in ([args.made_as] if args.made_as else OUTPUTS)}


def _skill(args: argparse.Namespace) -> int:
    if args.agents_md:
        if args.install or args.made_as:
            raise BriefingError("--agents-md prints one section for every output: leave out --install and --as.")
        from briefing._mdreference import agents_md

        sys.stdout.write(agents_md())
        return 0
    if (args.to or args.agent or args.dir) and not args.install:
        raise BriefingError("--agent, --dir and --to say where --install writes: add --install.")
    if args.to and (args.agent or args.dir):
        raise BriefingError("--to is the skills folder itself: give it alone, without --agent or --dir.")
    skills = _skills(args)
    if not args.install:
        sys.stdout.write("\n".join(skills.values()))
        return 0
    folder = args.to or (args.dir or Path.cwd()) / AGENT_FOLDERS[args.agent or "claude"]
    targets = {folder / name / "SKILL.md": text for name, text in skills.items()}
    for target, text in targets.items():  # all or nothing: check every file before writing one
        if target.is_file() and target.read_text(encoding="utf-8") != text and not args.force:
            raise BriefingError(f"{target} exists and differs from briefing's; pass --force to replace it.")
    for target, text in targets.items():
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        print(target)
    return 0


def _new(args: argparse.Namespace) -> int:
    from briefing import gallery
    from briefing._scaffold import DEFAULT_TEMPLATE, SOURCE_TEMPLATE, list_templates, new_project

    if args.list:
        print(list_templates())
        return 0
    if args.folder is None:
        raise BriefingError("new needs a folder to write the project in: python -m briefing new my-report "
                            "[--template NAME]. --list lists the templates.")
    written = new_project(args.folder, title=args.title, force=args.force, template=args.template,
                          python_only=args.python_only, markdown_only=args.markdown_only)
    for path in written:
        print(f"wrote {path}")
    if args.template == SOURCE_TEMPLATE:
        print(f"next: write your notes in {written[0]}; python -m briefing reference --source says what a "
              "skill needs in them")
        return 0
    template = gallery.get(args.template or DEFAULT_TEMPLATE)
    if args.markdown_only:
        print(f"next: pip install {template.installs('markdown_only')}, then cd {args.folder} && python -m briefing "
              f"render {template.markdown}")
        return 0
    print(f"next: pip install {template.install}, then cd {args.folder} && python {template.script} --open")
    return 0


_COMMANDS: dict[str, t.Callable[[argparse.Namespace], int]] = {
    "reference": _reference,
    "new": _new,
    "validate": _validate,
    "render": _render,
    "skill": _skill,
    "theme": _theme,
    "image": _export,
    "pdf": _export,
}


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command line; returns the exit status."""
    args = _parser().parse_args(argv)
    try:
        return _COMMANDS[args.command](args)
    except BriefingError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
