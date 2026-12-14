"""Themes outside Python (#320): a theme file, a preset's name or inline keys, made of
:class:`~briefing.Formatting`'s tokens and nothing else.

A theme file (``theme.json``) holds Formatting's keys, plus three shortcuts::

    {"preset": "corporate", "accent_color": "#0f766e", "radius": "0.25rem", "logo": "logo.png"}

``preset`` starts from a preset, ``accent`` makes the whole theme from one colour
(:meth:`Formatting.from_accent`), and ``logo`` names a picture next to the file for a
deck's cover. The other keys override. :func:`problems` says what is wrong with one, with
the codes ``validate`` reports; :func:`read` turns one into a :class:`Theme`.
"""
from __future__ import annotations

import dataclasses
import json
import re
import typing as t
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from briefing._error import BriefingError
from briefing.renderers.formatting import COVERS, PRESET_NAMES, Formatting, TextAlignment

#: The built-in looks besides the default (#350: sixteen), each ``Formatting.preset(name)``.
PRESETS: tuple[str, ...] = PRESET_NAMES
#: The CSS variable each token sets (``Formatting.to_css_vars``).
CSS_VARIABLES: dict[str, str] = {
    "accent_color": "--bf-accent", "bg_color": "--bf-bg", "text_color": "--bf-text", "muted_color": "--bf-muted",
    "border_color": "--bf-border", "surface_color": "--bf-surface", "up_color": "--bf-up",
    "down_color": "--bf-down", "font": "--bf-font", "radius": "--bf-radius", "width": "--bf-max-width",
    "text_alignment": "--bf-text-align",
}
#: The tokens that set no CSS variable: the charts' colours and a deck's covers (#350).
NOT_CSS: tuple[str, ...] = ("palette", "cover")
#: A ``bf.color.check`` finding on a theme's palette, as the ``validate`` code it gives (#350).
PALETTE_CODES: dict[str, str] = {"low-contrast": "palette-low-contrast", "too-close": "palette-too-close",
                                 "colour-blind": "palette-colour-blind"}
#: The keys a theme takes besides the tokens.
SHORTCUTS: dict[str, str] = {
    "preset": "starts from a preset (python -m briefing theme --list lists them); the other keys override it",
    "accent": "makes the whole theme from one colour (Formatting.from_accent); the other keys override it",
    "logo": "a picture next to the theme file, on a deck's cover or a report's header when the file names none",
}
#: Text that must read on what it sits on: (foreground token, background token), 4.5:1 at least.
CONTRAST_PAIRS: tuple[tuple[str, str], ...] = (("text_color", "bg_color"), ("muted_color", "bg_color"))
MIN_CONTRAST = 4.5
_ALIGNMENTS = tuple(a.value for a in TextAlignment)

_HEX = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
_RGB = re.compile(r"^rgba?\(\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}\s*(?:,\s*[\d.]+\s*)?\)$")


def tokens() -> list[str]:
    """Formatting's tokens, in its order."""
    return [f.name for f in dataclasses.fields(Formatting)]


def colours() -> list[str]:
    return [name for name in tokens() if name.endswith("_color")]


def describe(token: str) -> str:
    """What *token* sets, from Formatting's ``Args:`` docstring."""
    from briefing.spec._model import _arg_docs

    return _arg_docs(Formatting.__doc__ or "").get(token, "")


@dataclass(frozen=True)
class Problem:
    """What is wrong with a theme: a ``validate`` code, the key it concerns, and what to say."""

    severity: t.Literal["error", "warning"]
    code: str
    key: str
    message: str
    hint: str | None = None


@dataclass(frozen=True)
class Theme:
    """A theme read: the Formatting it makes, and its logo if it names one."""

    formatting: Formatting
    logo: Path | None = None


def _source(value: object, folder: Path | None) -> tuple[object, Path | None, str]:
    """A theme given as a preset name, a file, inline JSON or a mapping: the value, its folder and what it is."""
    if isinstance(value, Path) or (isinstance(value, str) and value.strip().lower().endswith(".json")):
        path = Path(value).expanduser()
        path = path if path.is_absolute() or folder is None else folder / path
        if not path.is_file():
            raise BriefingError(f"there is no theme file {str(value)!r}.")
        try:
            return json.loads(path.read_text(encoding="utf-8")), path.parent, path.name
        except (OSError, ValueError) as exc:
            raise BriefingError(f"the theme file {path.name!r} isn't valid JSON: {exc}") from exc
    if isinstance(value, str) and value.strip().startswith("{"):
        try:
            return json.loads(value), folder, "the theme"
        except ValueError as exc:
            raise BriefingError(f"the inline theme isn't valid JSON: {exc}") from exc
    return value, folder, "the theme"


def problems(value: object, folder: Path | None = None) -> list[Problem]:
    """Everything wrong with a theme: unknown tokens, unreadable colours, text under 4.5:1. A
    preset's name, a ``.json`` path (from *folder*), inline JSON or a mapping."""
    try:
        theme, here, _ = _source(value, folder)
    except BriefingError as exc:
        code = "missing-file" if "no theme file" in str(exc) else "invalid-value"
        return [Problem("error", code, "", str(exc))]
    if isinstance(theme, str):
        if theme in (*PRESETS, "default"):
            return []
        return [Problem("error", "invalid-value", "", f"there is no preset {theme!r}.",
                        f"The presets are {', '.join(PRESETS)} (python -m briefing theme --list); or give a "
                        "theme file, theme.json.")]
    if not isinstance(theme, Mapping):
        return [Problem("error", "wrong-type", "", f"a theme is a preset's name, a .json file or an object of "
                                                   f"tokens, not {theme!r}.")]
    found: list[Problem] = []
    allowed = [*tokens(), *SHORTCUTS]
    for key, item in theme.items():
        if key not in allowed:
            found.append(Problem("error", "unknown-token", str(key), f"a theme has no token {key!r}.",
                                 f"It takes: {', '.join(allowed)}. A design that needs more is a request for a "
                                 "new token."))
        elif key == "palette":
            found += _palette_problems(item)
        elif not isinstance(item, str):
            found.append(Problem("error", "wrong-type", key, f"{key!r} is text, not {item!r}."))
        elif (key in colours() or key == "accent") and not (_HEX.match(item.strip()) or _RGB.match(item.strip())):
            found.append(Problem("error", "invalid-color", key, f"{key!r} isn't a colour briefing reads: {item!r}.",
                                 "Write it as hex, such as '#0f766e'."))
    if isinstance(theme.get("text_alignment"), str) and theme["text_alignment"] not in _ALIGNMENTS:
        found.append(Problem("error", "invalid-value", "text_alignment",
                             f"'text_alignment' is one of {', '.join(_ALIGNMENTS)}, not {theme['text_alignment']!r}."))
    if isinstance(theme.get("cover"), str) and theme["cover"] not in COVERS:
        found.append(Problem("error", "invalid-value", "cover",
                             f"'cover' is {' or '.join(map(repr, COVERS))}, not {theme['cover']!r}."))
    if "preset" in theme and "accent" in theme:
        found.append(Problem("error", "invalid-value", "accent", "a theme starts from a 'preset' or from an "
                                                                 "'accent', not both.",
                             "Keep the preset and set 'accent_color', or keep 'accent'."))
    if isinstance(theme.get("preset"), str) and theme["preset"] not in (*PRESETS, "default"):
        found.append(Problem("error", "invalid-value", "preset", f"there is no preset {theme['preset']!r}.",
                             f"The presets are {', '.join(PRESETS)} (python -m briefing theme --list)."))
    if isinstance(theme.get("logo"), str) and here is not None and not (here / theme["logo"]).is_file():
        found.append(Problem("error", "missing-file", "logo", f"there is no logo file {theme['logo']!r} next to "
                                                              "the theme."))
    if found:
        return found
    try:
        formatting = _build(theme)
    except BriefingError as exc:
        return [Problem("error", "invalid-value", "", str(exc))]
    return [*contrast(formatting, set(theme)), *(palette_warnings(formatting) if "palette" in theme else [])]


def _palette_problems(value: object) -> list[Problem]:
    """A theme file's ``palette``: a list of colours briefing reads."""
    if isinstance(value, str) or not isinstance(value, list | tuple) or not value:
        return [Problem("error", "wrong-type", "palette", f"'palette' is a list of colours, such as "
                                                          f"[\"#a8452c\", \"#2a9d8f\"], not {value!r}.")]
    bad = [c for c in value if not (isinstance(c, str) and _HEX.match(c.strip()))]
    if bad:
        return [Problem("error", "invalid-color", "palette", f"'palette' holds a colour briefing can't read: "
                                                             f"{bad[0]!r}.", "Write each as hex, such as '#0f766e'.")]
    return []


def palette_warnings(formatting: Formatting) -> list[Problem]:
    """What ``bf.color.check`` finds in the theme's palette, on its background (#350): warnings."""
    from briefing import color

    if not formatting.palette:
        return []
    return [Problem("warning", PALETTE_CODES[f.code], "palette", f.message,
                    "Move the colours apart, in lightness too, or check them with bf.color.check.")
            for f in color.check(formatting.palette, background=formatting.bg_color)
            if f.level == "warning" and f.code in PALETTE_CODES]


def contrast(formatting: Formatting, given: set[str] | None = None) -> list[Problem]:
    """Text, muted text and the colour on the accent under 4.5:1 against what they sit on."""
    from briefing import color
    from briefing.deck._render import on_accent

    found: list[Problem] = []
    pairs = [*((fg, getattr(formatting, fg), bg, getattr(formatting, bg)) for fg, bg in CONTRAST_PAIRS)]
    # briefing picks white or the darkest text for it, so today this never falls under 4.5:1 (4.58 at worst):
    # checked anyway, so a change to on_accent can't ship a theme whose cover can't be read.
    pairs.append(("the text on the accent", on_accent(formatting), "accent_color", formatting.accent_color))
    for fg_name, fg, bg_name, bg in pairs:
        if not (_HEX.match(fg) and _HEX.match(bg)):
            continue
        ratio = color.contrast(fg, bg)
        if ratio < MIN_CONTRAST:
            key = fg_name if fg_name.endswith("_color") else bg_name
            found.append(Problem("error", "low-contrast", key if given is None or key in given else "",
                                 f"{fg_name} ({fg}) on {bg_name} ({bg}) has a contrast of {ratio:.1f}:1; text needs "
                                 f"{MIN_CONTRAST}:1 to read.", "Darken one of them, or lighten the other: "
                                                               "python -m briefing theme --accent makes a theme "
                                                               "that passes."))
    return found


def _build(theme: Mapping[str, t.Any]) -> Formatting:
    overrides = {k: v for k, v in theme.items() if k not in SHORTCUTS}
    if "accent" in theme:
        dark = "bg_color" in overrides and _HEX.match(overrides["bg_color"]) is not None and \
            _lightness(overrides["bg_color"]) < 0.5
        return Formatting.from_accent(theme["accent"], dark=dark, **overrides)
    return Formatting.preset(theme.get("preset", "default"), **overrides)


def _lightness(colour: str) -> float:
    from briefing import color

    return color.lightness(color.check_hex(colour))


def read(value: object, folder: Path | None = None, where: str = "theme") -> Theme:
    """The :class:`Theme` *value* makes: a Formatting, a preset's name, a ``.json`` file (read from
    *folder*), inline JSON or a mapping. Raise :class:`BriefingError` with the first problem."""
    if isinstance(value, Formatting):
        return Theme(value)
    if isinstance(value, Theme):
        return value
    found = [p for p in problems(value, folder) if p.severity == "error"]
    if found:
        first = found[0]
        at = f" ({first.key})" if first.key else ""
        raise BriefingError(f"{where}{at}: {first.message}" + (f" {first.hint}" if first.hint else ""))
    theme, here, _ = _source(value, folder)
    if isinstance(theme, str):
        return Theme(Formatting.preset(theme))
    mapping = t.cast(Mapping[str, t.Any], theme)
    logo = (here or Path.cwd()) / mapping["logo"] if "logo" in mapping else None
    return Theme(_build(mapping), logo)


def formatting_of(value: object, where: str) -> Formatting | None:
    """The Formatting a ``formatting=`` option holds (a Formatting, a preset, a file or a mapping), or None."""
    if value is None:
        return None
    theme = read(value, where=where)
    if theme.logo is not None:
        raise BriefingError(f"{where}: a theme's 'logo' is for a Markdown deck's cover; give a cover its "
                            "logo= instead.")
    return theme.formatting


def as_dict(formatting: Formatting, full: bool = False) -> dict[str, t.Any]:
    """*formatting* as a theme file's keys: every token with *full*, else those that differ from the
    default. A palette is a list; a theme without one leaves it out, its charts' colours derived."""
    default = Formatting()
    found: dict[str, t.Any] = {}
    for name in tokens():
        item = getattr(formatting, name)
        if name == "palette":
            if item is not None and (full or item != default.palette):
                found[name] = list(item)
        elif full or str(item) != str(getattr(default, name)):
            found[name] = str(item)
    return found


def token_table() -> str:
    """The tokens as a Markdown table, read from Formatting: the reference and the theming page print it."""
    rows = ["| Token | CSS variable | What it sets |", "| --- | --- | --- |"]
    rows += [f"| `{name}` | {f'`{CSS_VARIABLES[name]}`' if name in CSS_VARIABLES else '–'} | {_cell(describe(name))} |"
             for name in tokens()]
    rows += [f"| `{name}` | – | {_cell(what[0].upper() + what[1:])} |" for name, what in SHORTCUTS.items()]
    return "\n".join(rows)


def _cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "\\|")


def reference() -> str:
    """The reference's "Themes" section: ``python -m briefing reference --theme`` prints it alone."""
    return f"""\
## Themes

A theme sets the look with `bf.Formatting`'s tokens and nothing else: no CSS. It is a preset's
name (`{'`, `'.join(PRESETS)}`; `python -m briefing theme --list` gives each one's mood), or an
object of tokens: a report's or deck's `"formatting"`, or a theme file (`theme.json`) holding
the same object, plus a `"logo"`:

```json
{{"briefing": 1, "formatting": {{"preset": "corporate", "accent_color": "#0f766e", "radius": "0.25rem"}},
 "blocks": [{{"type": "Text", "text": "# Q4 review"}}]}}
```

{token_table()}

- Where a theme comes from, the first one found winning: `render file --theme brand.json` (or
  `--theme corporate`); then the file's own: `theme:` in a Markdown file's front matter (a preset,
  a theme file next to it, or inline keys such as `theme: {{"accent": "#0f766e"}}`) or `accent:`,
  and `"formatting"` in a report's or deck's JSON (a preset or the keys, without `logo`); then the
  default theme.
- `python -m briefing theme --accent "#0f766e" > theme.json` writes a starting file;
  `python -m briefing theme --preset warm` prints a preset to edit. Check one with
  `python -m briefing validate file --theme theme.json`.
- `validate` reports a key that isn't a token (`unknown-token`), a colour it can't read
  (`invalid-color`) and text, muted text or the text on the accent under {MIN_CONTRAST}:1 contrast
  with what it sits on (`low-contrast`). They are errors: the file isn't rendered. A `palette`
  whose colours readers can't tell apart, colour-blind readers too, or that fades into the
  background, is a warning (`palette-too-close`, `palette-colour-blind`, `palette-low-contrast`).
- `palette` is a list of colours, the series charts draw in order; without it, they are derived
  from the accent. `cover: "quiet"` keeps a deck's cover, closing and section slides on the
  page's background, as the dark presets do; `"accent"` (the default) fills them with the accent.
- Reports embed no web fonts: `font` names a stack of installed fonts, ending in a generic family,
  such as `"Seravek, 'Gill Sans Nova', Ubuntu, Calibri, 'DejaVu Sans', sans-serif"`.
- `logo` names a picture next to the theme file: a deck's cover, or a report's header, shows it
  when the file names none.
- A design that needs more than the tokens is a request for a new token, not a stylesheet.
"""
