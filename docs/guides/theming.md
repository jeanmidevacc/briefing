# Themes and `Formatting`

Pass a {class}`~briefing.Formatting` to `bf.save` (or `stringify`, `preview`,
`save_image`, `save_pdf`) to set colours, font, corner radius and width. Every
block, the lab blocks included, follows the theme.

## Presets

| Preset | Look |
| --- | --- |
| `Formatting()` | the default: white, indigo accent |
| `Formatting.dark()` | slate dark, for dashboards |
| `Formatting.corporate()` | clean blue, neutral tones, sharp corners, Helvetica-style font |
| `Formatting.minimal()` | white space, black text, hairline borders, geometric font (Avenir, Corbel) |
| `Formatting.ocean()` | deep teal, emerald accent, humanist font (Seravek, Calibri, Ubuntu) |
| `Formatting.warm()` | cream background, amber accent, serif font (Charter, Cambria) |

```{briefing-example}
:title: The dark preset

import briefing as bf

report = [
    bf.Text("# Dark preset\n\nEvery block follows the theme."),
    bf.Group(
        bf.BigNumber("Uptime", "99.94 %", change="+0.02 pt", is_upward_change=True),
        bf.BigNumber("Incidents", 3, change="-2", is_upward_change=False, is_positive_intent=True),
        columns=2,
    ),
    bf.Alert("Maintenance window on Sunday, 02:00–04:00 UTC.", level="warning"),
    bf.Select(bf.Text("First tab", label="One"), bf.Text("Second tab", label="Two")),
]
bf.save(report, "dark.html", name="Dark preset", formatting=bf.Formatting.dark())
```

`Formatting.from_accent("#f5479a", dark=True)` builds a whole theme from one brand
colour: neutrals tinted toward its hue, and the accent itself made light or dark enough to
read as a link. Its text, muted text and accent meet WCAG contrast levels (7:1, 4.5:1, 4.5:1).

Every preset accepts the same keywords as `Formatting`, to adjust it:

```python
bf.Formatting.dark(accent_color="#f43f5e")      # dark, with a rose accent
bf.Formatting.corporate(width=bf.Width.FULL)    # corporate, full width
```

## Your own theme

```{briefing-example}
:title: A custom theme

import briefing as bf

brand = bf.Formatting(
    accent_color="#0f766e",
    bg_color="#f8fafc",
    surface_color="#e2e8f0",
    border_color="#cbd5e1",
    text_color="#0f172a",
    muted_color="#64748b",
    radius="0.25rem",
    width=bf.Width.NARROW,
)
report = [
    bf.Text("# Custom theme\n\nA narrow, teal report with square-ish corners."),
    bf.Alert("Accent, surfaces and borders all come from `Formatting`.", title="Note"),
]
bf.save(report, "custom.html", name="Custom theme", formatting=brand)
```

## Tokens

A theme is these tokens and nothing else. This table is generated from `bf.Formatting`, so
it lists exactly what the installed version takes; `python -m briefing reference --theme`
prints it too.

<!-- tokens: start -->
| Token | CSS variable | What it sets |
| --- | --- | --- |
| `accent_color` | `--bf-accent` | Tab underlines, active borders, links and focus rings. |
| `bg_color` | `--bf-bg` | Page background (hex or `rgb()`; banner veils use it). |
| `text_color` | `--bf-text` | Body and heading text. |
| `muted_color` | `--bf-muted` | Labels, captions, axis text and icons. |
| `border_color` | `--bf-border` | Table, card and divider borders. |
| `surface_color` | `--bf-surface` | Card, table-header and code-block backgrounds. |
| `up_color` | `--bf-up` | Things that went up: a BigNumber's ▲, and `"up"` chips and accents. |
| `down_color` | `--bf-down` | Things that went down: a BigNumber's ▼, and `"down"` chips and accents. |
| `font` | `--bf-font` | CSS `font-family` stack. |
| `radius` | `--bf-radius` | Corner radius of cards, badges and buttons. |
| `width` | `--bf-max-width` | Content width: a Width (`NARROW`, `MEDIUM`, `FULL`) or a CSS value. |
| `text_alignment` | `--bf-text-align` | Paragraph alignment in `Text` blocks (a TextAlignment). |
| `preset` | – | Starts from a preset (dark, corporate, minimal, ocean, warm); the other keys override it |
| `accent` | – | Makes the whole theme from one colour (Formatting.from_accent); the other keys override it |
| `logo` | – | A picture next to the theme file, on a deck's cover or a report's header when the file names none |
<!-- tokens: end -->

The last three are for theme files, below. briefing's CSS class names aren't part of its API, and
a stylesheet written against them would break on the next release, so a theme has no CSS: a
design that needs more than the tokens is a request for a new token, made as an issue.

The font must be installed on the reader's machine; reports embed no web fonts, so
the stack should end with a generic family such as `sans-serif`. The presets use only
fonts that ship with macOS, Windows or common Linux systems, with one for each in every
stack, so a preset looks the same to everyone.

## Theme files

Outside Python, a theme is a preset's name or a JSON file of the same tokens, so a Markdown
file, a report's JSON or a skill can carry a design:

```json
{"preset": "corporate", "accent_color": "#0f766e", "radius": "0.25rem", "logo": "logo.png"}
```

- `python -m briefing theme --accent "#0f766e" > theme.json` writes every token of a theme made
  from one colour; `python -m briefing theme --preset warm` prints a preset to edit.
- `render deck.md --theme theme.json` (or `--theme corporate`) wins over the file's own theme;
  then a Markdown file's `theme:` (a preset, a file next to it, or inline JSON) or `accent:`, and
  `"formatting"` in a report's or deck's JSON; then the default theme.
- In Python, `bf.Briefing(..., formatting=...)` and `bf.deck.Deck(..., formatting=...)` take the
  same forms, and a `formatting=` given to `save` wins over them.
- `validate` checks a theme: a key that isn't a token (`unknown-token`), a colour it can't read
  (`invalid-color`) and text under 4.5:1 contrast (`low-contrast`) are errors.

{doc}`designs` shows the same deck in every built-in look, and how to ship a brand's theme
with a skill.

## Colours that mean something

Scales, legends, chart palettes and the palette check have a page of their own:
{doc}`colours`.
