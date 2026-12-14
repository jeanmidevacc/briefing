# Themes and `Formatting`

Pass a {class}`~briefing.Formatting` to `bf.save` (or `stringify`, `preview`, `save_image`,
`save_pdf`, `bf.deck.save`) to set colours, chart colours, font, corner radius and width. Every
block, the lab blocks included, follows the theme.

## Pick a look

Here is every built-in look: the default, then each preset. Each card shows the same report
and the cover and chart slide of the same deck, the look's chart palette and its up and down
colours, and the three ways to use it: in Python, in a Markdown file's front matter, and on the
command line (`render` and `validate`). Click a card for its section, with the report live.

```{briefing-looks}
```

`python -m briefing theme --list` prints the same list, and `bf.Formatting.presets()` returns it
in Python: each preset's name, mood and whether it is dark. The first five also have a class
method each (`bf.Formatting.dark()`, `.corporate()`, `.minimal()`, `.ocean()`, `.warm()`).

## The looks

Each runs the same report, with `theme.plotly_template()` on its chart so the chart's colours
are the look's; the table under it lists its tokens.

(look-default)=
### `default`

```{briefing-look} default
```

(look-dark)=
### `dark`

```{briefing-look} dark
```

(look-corporate)=
### `corporate`

```{briefing-look} corporate
```

(look-minimal)=
### `minimal`

```{briefing-look} minimal
```

(look-ocean)=
### `ocean`

```{briefing-look} ocean
```

(look-warm)=
### `warm`

```{briefing-look} warm
```

(look-afterglow)=
### `afterglow`

```{briefing-look} afterglow
```

(look-afterglow-night)=
### `afterglow-night`

```{briefing-look} afterglow-night
```

(look-dungeon-ledger)=
### `dungeon-ledger`

```{briefing-look} dungeon-ledger
```

(look-neon-arcade)=
### `neon-arcade`

```{briefing-look} neon-arcade
```

(look-orbital-hud)=
### `orbital-hud`

```{briefing-look} orbital-hud
```

(look-pixel-meadow)=
### `pixel-meadow`

```{briefing-look} pixel-meadow
```

(look-frostbound)=
### `frostbound`

```{briefing-look} frostbound
```

(look-ink-and-vermilion)=
### `ink-and-vermilion`

```{briefing-look} ink-and-vermilion
```

(look-pit-lane)=
### `pit-lane`

```{briefing-look} pit-lane
```

(look-handheld)=
### `handheld`

```{briefing-look} handheld
```

(look-close-quarters)=
### `close-quarters`

```{briefing-look} close-quarters
```

## Adjust a preset

Every preset takes the same keywords as `Formatting`, which win over its own:

```python
bf.Formatting.preset("pit-lane", width=bf.Width.MEDIUM)   # pit-lane, not full width
bf.Formatting.dark(accent_color="#f43f5e")                 # dark, with a rose accent
```

A theme file does the same outside Python: `{"preset": "frostbound", "radius": "0"}`
(see Theme files, below).

## Your own theme

`Formatting.from_accent("#f5479a", dark=True)` builds a whole theme from one brand
colour: neutrals tinted toward its hue, and the accent itself made light or dark enough to
read as a link. Its text, muted text and accent meet WCAG contrast levels (7:1, 4.5:1, 4.5:1).

Or set the tokens yourself:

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
| `palette` | – | The colours charts draw their series in, in order (hex): what plotly_template, mpl_style and a Markdown file's charts use. Without it, categorical derives them from the accent. |
| `cover` | – | A deck's cover, closing and section slides: `"accent"` fills them with the accent colour; `"quiet"` keeps the page's background, the title in the text colour under an accent rule and the section's number in the accent. |
| `preset` | – | Starts from a preset (python -m briefing theme --list lists them); the other keys override it |
| `accent` | – | Makes the whole theme from one colour (Formatting.from_accent); the other keys override it |
| `logo` | – | A picture next to the theme file, on a deck's cover or a report's header when the file names none |
<!-- tokens: end -->

The last three are for theme files, below. briefing's CSS class names aren't part of its API, and
a stylesheet written against them would break on the next release, so a theme has no CSS: a
design that needs more than the tokens is a request for a new token, made as an issue.

- **`palette`** is the series colours charts use in order: `plotly_template()`, `mpl_style()`
  and a Markdown file's charts. A theme without one derives its palette from the accent, as
  before. A chart made in Python takes it through its template:
  `px.line(..., template=theme.plotly_template())`.
- **`cover`** is `"accent"` (the default: a deck's cover, closing and section slides filled with
  the accent) or `"quiet"`: they keep the page's background, with the title in the text colour
  and a rule, the section's number and the agenda's current item in the accent. The dark
  presets use it.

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
  from one colour; `python -m briefing theme --preset warm` prints a preset to edit, and
  `python -m briefing theme --list` lists the presets.
- `render deck.md --theme theme.json` (or `--theme corporate`) wins over the file's own theme;
  then a Markdown file's `theme:` (a preset, a file next to it, or inline JSON) or `accent:`, and
  `"formatting"` in a report's or deck's JSON; then the default theme.
- In Python, `bf.Briefing(..., formatting=...)` and `bf.deck.Deck(..., formatting=...)` take the
  same forms, and a `formatting=` given to `save` wins over them.
- `validate` checks a theme: a key that isn't a token (`unknown-token`), a colour it can't read
  (`invalid-color`) and text under 4.5:1 contrast (`low-contrast`) are errors. A `palette` is
  checked as charts would use it, against the background: colours too faint to see
  (`palette-low-contrast`), too close to tell apart (`palette-too-close`) or that colour-blind
  readers can't tell apart (`palette-colour-blind`) are warnings; the report still renders.

{doc}`designs` shows the same deck in every built-in look, and how to ship a brand's theme
with a skill.

## Colours that mean something

Scales, legends, chart palettes and the palette check have a page of their own:
{doc}`colours`.
