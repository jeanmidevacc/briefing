"""bf.run (#193): a build script's command line, in one call."""
from __future__ import annotations

import argparse
import json
import typing as t
import warnings
import webbrowser
from collections.abc import Callable, Sequence
from pathlib import Path

from briefing._error import BriefingError
from briefing.renderers.size import DEFAULT_MAX_SIZE, format_size, parse_size

if t.TYPE_CHECKING:
    from briefing.renderers.formatting import Formatting


def _max_size(text: str) -> int | None:
    if text.strip().lower() == "none":
        return None
    try:
        return parse_size(text)
    except BriefingError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc


def _refs(value: object) -> set[str]:
    """The objects a report's JSON names by reference (``{"ref": "table-1"}``), anywhere in it."""
    if isinstance(value, dict):
        if set(value) == {"ref"} and isinstance(value["ref"], str):
            return {value["ref"]}
        return {ref for item in value.values() for ref in _refs(item)}
    if isinstance(value, list):
        return {ref for item in value for ref in _refs(item)}
    return set()


def _comparable(saved: Path) -> Path:
    """*saved*, once it is known to hold the whole report: ``--spec`` leaves out what JSON can't hold."""
    try:
        spec = json.loads(saved.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return saved  # bf.diff says what is wrong with the file
    missing = sorted(_refs(spec))
    if missing:
        raise BriefingError(
            f"{saved} doesn't hold {', '.join(missing)}: JSON can't hold a pandas Styler, a Matplotlib figure or a "
            "frame with an index of its own, so --spec left them out (it warned when it saved the file). To compare "
            "runs, give tables as DataTable(formats=) and charts as Plotly figures."
        )
    return saved


def _write_spec(built: t.Any, path: Path) -> None:
    """``--spec``: the JSON of what was built, next to its HTML."""
    from briefing import to_spec

    spec_path = path.with_suffix(".json")
    spec, left_out = to_spec(built, inline=True)
    if left_out:  # objects JSON can't hold: the saved file isn't the whole report
        warnings.warn(f"--spec: {', '.join(sorted(left_out))} can't be written into JSON (a pandas Styler, a "
                      "Matplotlib figure, a frame with an index of its own…), so --diff can't compare with the "
                      "saved JSON. For a frame, reset_index() fixes it.", stacklevel=3)
    spec_path.write_text(json.dumps(spec, indent=1), encoding="utf-8")
    print(f"{spec_path}: {format_size(spec_path.stat().st_size)}")


def run(
    build: Callable[[], t.Any],
    out: str | Path = "reports/index.html",
    name: str = "Report",
    formatting: Formatting | None = None,
    argv: Sequence[str] | None = None,
) -> Path:
    """Build the report and save it, with a command line: ``--out``, ``--open``, ``--spec``, ``--diff``, ….

    Put it at the end of a build script; it prints each file it writes and its size.
    ``--max-size`` sets the size warning, and ``--deck`` also writes a first draft of a slide
    deck (experimental, :func:`briefing.deck.from_report`).

    When ``build`` returns a :class:`~briefing.deck.Deck`, the deck is saved as
    :func:`briefing.deck.save` saves it; ``--spec`` writes its JSON, and ``--diff`` and
    ``--deck``, which are for reports, are errors. When it returns an email
    :class:`~briefing.email.Digest`, ``out`` is the email to look at in a browser
    (:func:`briefing.email.to_preview`) and a ``.eml`` beside it is the message, with
    ``name`` as its subject, to open in a mail app; ``--spec``, ``--diff`` and ``--deck``
    are errors.

    Args:
        build: A function that returns the report (a ``Briefing``, or what ``save`` takes), a
            deck or an email digest.
        out: Where to write the HTML, unless ``--out`` says otherwise.
        name: The report's title.
        formatting: The theme.
        argv: The command line to read (by default, the script's own).

    Example::

        if __name__ == "__main__":
            bf.run(build, out="reports/index.html", name="Daily collection")
            # python build_report.py --open --spec --diff reports/yesterday.json --deck
    """
    from briefing import save, stringify
    from briefing.diff import diff

    parser = argparse.ArgumentParser(description=f"Build {name} and save it as HTML.")
    parser.add_argument("--out", type=Path, default=Path(out), help=f"the HTML file to write (default: {out})")
    parser.add_argument("--open", action="store_true", help="open it in the browser afterwards")
    parser.add_argument("--max-size", type=_max_size, default=DEFAULT_MAX_SIZE, metavar="SIZE",
                        help='warn when the report is bigger than this, such as "25 MB" (default: 10 MB; "none")')
    parser.add_argument("--spec", action="store_true",
                        help="also write the report's JSON next to it, to compare the next run with")
    parser.add_argument("--diff", type=Path, metavar="PREVIOUS.json",
                        help="also write what changed since that run, as <out>-changes.html")
    parser.add_argument("--deck", action="store_true",
                        help="also write a first draft of a slide deck, as <out>-deck.html (experimental)")
    args = parser.parse_args(argv)

    from briefing import deck, email
    from briefing.blocks.layout import Briefing

    built = build()
    path: Path = args.out
    if isinstance(built, email.Digest):
        for flag, given in (("--spec", args.spec), ("--diff", args.diff is not None), ("--deck", args.deck)):
            if given:
                parser.exit(2, f"error: {flag} is for reports, and this script builds an email.\n")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(email.to_preview(built, name=name, formatting=formatting), encoding="utf-8")
        message = email.to_eml(built, path.with_suffix(".eml"), subject=name, formatting=formatting)
        for written in (path, message):
            print(f"{written}: {format_size(written.stat().st_size)}")
        if args.open:
            webbrowser.open(path.resolve().as_uri())
        return path
    if isinstance(built, deck.Deck):
        for flag, given in (("--diff", args.diff is not None), ("--deck", args.deck)):
            if given:
                parser.exit(2, f"error: {flag} is for reports, and this script builds a deck.\n")
        path.parent.mkdir(parents=True, exist_ok=True)
        deck.save(built, path, name=name, formatting=formatting, max_size=args.max_size)
        print(f"{path}: {format_size(path.stat().st_size)}")
        if args.spec:
            _write_spec(built, path)
        if args.open:
            webbrowser.open(path.resolve().as_uri())
        return path

    report = Briefing.wrap(built)
    path.parent.mkdir(parents=True, exist_ok=True)
    save(report, str(path), name=name, formatting=formatting, max_size=args.max_size)
    print(f"{path}: {format_size(path.stat().st_size)}")
    if args.spec:
        _write_spec(report, path)
    if args.diff is not None:
        try:
            changed = diff(_comparable(args.diff), report)
        except BriefingError as exc:
            parser.exit(1, f"error: --diff: {exc}\n")
        changes = path.with_name(f"{path.stem}-changes.html")
        changes.write_text(stringify(changed, name=f"{name}: what changed", formatting=formatting), encoding="utf-8")
        print(f"{changes}: {format_size(changes.stat().st_size)}")
    if args.deck:
        from briefing import deck

        deck_path = path.with_name(f"{path.stem}-deck.html")
        deck.save(deck.from_report(report), deck_path, name=name, formatting=formatting, max_size=args.max_size)
        print(f"{deck_path}: {format_size(deck_path.stat().st_size)}")
    if args.open:
        webbrowser.open(path.resolve().as_uri())
    return path


__all__ = ["run"]
