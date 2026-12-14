"""``python -m briefing new`` (#193, #278): a project from the template gallery that runs as it is."""
from __future__ import annotations

import re
from pathlib import Path

from briefing import gallery
from briefing._error import BriefingError

#: The template ``new`` writes when it isn't given one: the project it wrote before the gallery.
DEFAULT_TEMPLATE = "pipeline-health"

#: Not a report but its source (#324): ``notes.md`` alone, with the parts a skill recognises.
SOURCE_TEMPLATE = "source-notes"

_TITLE = re.compile(r"^TITLE = .*$", re.M)
_FRONT_TITLE = re.compile(r"\A(---\n(?:.*\n)*?)title: .*$", re.M)

_README = '''# __TITLE__

__A_OUTPUT__ built with [briefing](https://pypi.org/project/briefing/), from its
__TEMPLATE__ template: __SUMMARY__

```bash
pip install __INSTALL__
python __SCRIPT__ --open
```

| File | What it holds |
| --- | --- |
__FILES__| `reports/` | __WRITES__ |

To use your own data, change `load()` in `__SCRIPT__`: __DATA__. The theme is `THEME`, near
the top.

__OPTIONS__

For an agent: `python -m briefing reference` prints every block and option.
'''

#: The README of the Markdown-only variant (#322): one file, rendered by briefing itself.
_README_MARKDOWN = '''# __TITLE__

__A_OUTPUT__ written in one Markdown file, from the __TEMPLATE__ template of
[briefing](https://pypi.org/project/briefing/): __SUMMARY__

```bash
pip install __INSTALL__
python -m briefing validate __FILE__
python -m briefing render __FILE__
```

| File | What it holds |
| --- | --- |
| `__FILE__` | Everything: the words, the numbers, the tables and each chart's rows, typed in. |
| `__HTML__` | __WRITES__ |

To use your own numbers, change them in `__FILE__`: nothing works them out, so `validate`
checks the file before `render` draws it. The front matter at the top holds the title, the
source and the theme (`accent:`).

`python -m briefing reference --markdown --as __OUTPUT__` prints everything the file can hold;
`python -m briefing skill --markdown --as __OUTPUT__ --install` gives an agent a skill that
writes one.
'''

#: What ``render`` writes from the Markdown-only variant, for each kind of output.
_WRITES_MARKDOWN = {
    "report": "What `render` writes, next to the Markdown: the report.",
    "deck": "What `render` writes, next to the Markdown: the deck. Click it, then use the arrow keys; "
            "F goes full screen.",
    "email": "What `render` writes, next to the Markdown: the email to look at, and `email.eml`, the message.",
}

_ROLES = {
    "markdown": {
        "md": "The words, with `{values}` and `::: block` slots. Edit the words here.",
        "py": "`load()` reads the data; `build()` works out the numbers and builds the blocks.",
    },
    "python": {
        "py": "Everything: `load()` reads the data; `build()` works out the numbers and writes the words and "
              "the blocks.",
    },
}


def _python_string(text: str) -> str:
    """*text* as a Python string, in double quotes when it can be."""
    return f'"{text}"' if '"' not in text and "\\" not in text and text.isprintable() else repr(text)


#: What ``--help`` lists, for each kind of output.
_OPTIONS = {
    "report": "`python __SCRIPT__ --help` lists the options: `--open`, `--max-size`, `--spec`, and\n"
              "`--diff reports/index.json` to see what changed since the last saved run, and `--deck` for a\n"
              "first draft of a slide deck from the report (experimental: `reports/index-deck.html`).",
    "deck": "`python __SCRIPT__ --help` lists the options: `--open`, `--max-size`, and `--spec` for the\n"
            "deck's JSON. The deck's guide has the keys to present it and how to print it to PDF.",
    "email": "`python __SCRIPT__ --open` opens the email in a browser. Open `reports/index.eml` in a mail\n"
             "app to see it there, or send it from Python with `bf.email.to_message` (the email guide).",
}
#: What the build writes, for each kind of output.
_WRITES = {
    "report": "What the build writes: `index.html`, and with `--spec` its JSON.",
    "deck": "What the build writes: `index.html`, and with `--spec` its JSON.",
    "email": "What the build writes: `index.html` to look at, and `index.eml`, the message.",
}


def _a(output: str) -> str:
    """*output* with its article: ``A report``, ``An email``."""
    return f"{'An' if output[0] in 'aeiou' else 'A'} {output}"


def _readme(template: gallery.Template, variant: str, title: str) -> str:
    if variant == "markdown_only":
        replace = {"__TITLE__": title, "__A_OUTPUT__": _a(template.output), "__OUTPUT__": template.output,
                   "__TEMPLATE__": template.title, "__SUMMARY__": template.summary[0].lower() + template.summary[1:],
                   "__INSTALL__": template.installs(variant), "__FILE__": template.markdown,
                   "__HTML__": f"{template.output}.html", "__WRITES__": _WRITES_MARKDOWN[template.output]}
        return re.sub("|".join(replace), lambda m: replace[m.group(0)], _README_MARKDOWN)
    rows = "".join(f"| `{file}` | {_ROLES[variant]['md' if file.endswith('.md') else 'py']} |\n"
                   for file in template.files(variant))
    replace = {"__TITLE__": title, "__A_OUTPUT__": _a(template.output), "__OUTPUT__": template.output,
               "__TEMPLATE__": template.title, "__SUMMARY__": template.summary[0].lower() + template.summary[1:],
               "__INSTALL__": template.install,
               "__SCRIPT__": template.script, "__FILES__": rows, "__WRITES__": _WRITES[template.output],
               "__DATA__": f"today it loads the `{template.data}` sample from `bf.datasets`" if template.data
               else "today its rows are written in it"}
    text = _README.replace("__OPTIONS__", _OPTIONS[template.output])
    return re.sub("|".join(replace), lambda m: replace[m.group(0)], text)


def new_project(
    folder: str | Path,
    title: str | None = None,
    force: bool = False,
    template: str | None = None,
    python_only: bool = False,
    markdown_only: bool = False,
) -> list[Path]:
    """Write a template of the gallery into *folder*, ready to run; returns the files written.

    Args:
        folder: The project's folder; created if needed.
        title: The report's title. Without it, the template's own name (``KPI review``) when
            *template* is given, else the folder's name.
        force: Replace the project's files if they are already there.
        template: The template's name, as ``python -m briefing new --list`` lists them; without
            it, ``pipeline-health``.
        python_only: Write the variant in Python alone, without its Markdown.
        markdown_only: Write the variant in Markdown alone (#322), every number typed in it,
            without a build script.
    """
    if python_only and markdown_only:
        raise BriefingError("--python-only and --markdown-only each pick one way of writing it: pass one of them.")
    if template == SOURCE_TEMPLATE:
        return [_source_notes(Path(folder).expanduser(), title, force, python_only)]
    chosen = gallery.get(template or DEFAULT_TEMPLATE)
    variant = "python" if python_only else "markdown_only" if markdown_only else "markdown"
    root = Path(folder).expanduser()
    if not title:  # a template's own name is a better title than a folder's (#311)
        folder_name = root.resolve().name.replace("-", " ").replace("_", " ").strip().capitalize()
        title = chosen.title if template else folder_name
    title = title or "Report"
    plain = title.replace("\n", " ")
    names = [*chosen.files(variant)[::-1], "README.md"]  # the script first, as before
    there = [name for name in names if (root / name).exists()]
    if there and not force:
        raise BriefingError(f"{root} already holds {', '.join(there)}: choose another folder, or pass --force "
                            "to replace them.")
    contents = {file: chosen.path(variant, file).read_text(encoding="utf-8") for file in chosen.files(variant)}
    if variant == "markdown_only":
        contents[chosen.markdown] = _FRONT_TITLE.sub(lambda m: f"{m.group(1)}title: {plain.strip()}",
                                                     contents[chosen.markdown], count=1)
    else:
        contents[chosen.script] = _TITLE.sub(lambda _: f"TITLE = {_python_string(plain)}", contents[chosen.script],
                                             count=1)
    contents["README.md"] = _readme(chosen, variant, plain)
    root.mkdir(parents=True, exist_ok=True)
    written = []
    for name in names:
        path = root / name
        path.write_text(contents[name], encoding="utf-8")
        written.append(path)
    return written


def _source_notes(root: Path, title: str | None, force: bool, python_only: bool) -> Path:
    """Write ``notes.md``, the source-notes skeleton, its first heading the title when one is given."""
    from briefing._sources import SKELETON, skeleton

    if python_only:
        raise BriefingError(f"{SOURCE_TEMPLATE} is notes in Markdown, with no Python: leave out --python-only.")
    path = root / SKELETON
    if path.exists() and not force:
        raise BriefingError(f"{root} already holds {SKELETON}: choose another folder, or pass --force to replace it.")
    text = skeleton()
    if title:
        text = re.sub(r"^# .*$", lambda _: f"# {title.strip()}", text, count=1, flags=re.M)
    root.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def list_templates() -> str:
    """The gallery's templates, one per line, grouped by what they make: what ``new --list`` prints."""
    lines = []
    for output in ("report", "deck", "email"):
        chosen = [t for t in gallery.TEMPLATES if t.output == output]
        if not chosen:
            continue
        lines.append(f"{output.capitalize()}s:")
        width = max(len(t.name) for t in chosen)
        lines += [f"  {t.name:<{width}}  {t.title}: {t.summary}" for t in chosen]
    lines += ["Sources:", f"  {SOURCE_TEMPLATE}  Source notes: notes.md with the parts a skill turns into a deck, "
                          "a report or an email (python -m briefing reference --source)"]
    return "\n".join(lines)


__all__ = ["DEFAULT_TEMPLATE", "list_templates", "new_project"]
