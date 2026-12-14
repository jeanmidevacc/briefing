# Designs

A design is a theme: `bf.Formatting`'s tokens ({doc}`theming`), as a preset's name or a
`theme.json` file. A Markdown file, a report's JSON and a skill can all carry one, so an agent
that writes the content never writes CSS, and the result looks like the team's other work.

## Every built-in look

The same deck, written once in Markdown, rendered in each look with
`python -m briefing render q4.md --theme <look>` ({doc}`theming` shows each look's card, mood
and report; `python -m briefing theme --list` lists them). The dark presets open on a quiet
cover, which keeps the page's background:

````{briefing-designs}
---
title: Q4 review
subtitle: Revenue and what's next
by: Data team · 12 Dec 2026
footer: Sales analytics · Internal
source: Sales sample, 2025
---

## Revenue fell 11% in December

::: kpis
Revenue   | $6,600 | -11.4%
Orders    | 130    | -10.3%
Customers | 95     | -13.6%
:::

## November was the year's best month

```chart bar
month, revenue
Oct, 5020
Nov, 7380
Dec, 6600
highlight: Nov
```

::: takeaway
- Every region fell in December
- January usually recovers
:::

## South fell more than any other region

| Region | November | December |
|--------|---------:|---------:|
| South  | $2,430   | $1,950   |
| East   | $1,416   | $1,220   |

::: message
Churn drops 30% after the onboarding redesign
12 weeks, 48,000 users
:::
````

Each look's colours (point at a swatch for its hex; `python -m briefing theme --preset <look>`
prints them, and each look's section in {doc}`theming` lists them):

```{briefing-swatches}
```

## A brand theme from one colour

`from_accent` builds a whole theme from one brand colour: neutrals tinted toward its hue, and
the accent made light or dark enough to read. Write it as a file to start from:

```bash
python -m briefing theme --accent "#0f766e" > theme.json          # a light page
python -m briefing theme --accent "#0f766e" --dark > theme.json   # a dark one
```

The file lists every token; keep the ones you mean to set, or change them, and add a logo:

```json
{"accent": "#0f766e", "font": "Seravek, 'Gill Sans Nova', Calibri, Ubuntu, 'DejaVu Sans', sans-serif",
 "radius": "0.25rem", "logo": "logo.png"}
```

Then check it, against the deck or report it will dress:

```bash
python -m briefing validate q4.md --theme theme.json
```

`validate` reports a key that isn't a token (`unknown-token`, with the list of those that are),
a colour it can't read (`invalid-color`), and text, muted text or the text on the accent under
4.5:1 contrast with what it sits on (`low-contrast`): a dark page with dark text is an error
here, not a surprise in the PDF.

## Fonts stay offline

A report embeds no web fonts, so `font` names fonts the reader already has: a stack, from the
one you want to the generic family, with one font that ships on macOS, one on Windows and one
on Linux. Close to common brand typefaces:

| If the brand font is like | `font` |
| --- | --- |
| Helvetica, Arial, Inter (grotesque) | `'Helvetica Neue', Helvetica, Arial, 'Nimbus Sans', 'Liberation Sans', sans-serif` |
| Frutiger, Myriad, Open Sans (humanist) | `Seravek, 'Gill Sans Nova', Calibri, Ubuntu, 'DejaVu Sans', sans-serif` |
| Futura, Avenir, Montserrat (geometric) | `Avenir, 'Avenir Next', Corbel, 'URW Gothic', 'URW Gothic L', sans-serif` |
| Georgia, Charter, Source Serif (serif) | `Charter, 'Bitstream Charter', 'Sitka Text', Cambria, Georgia, 'DejaVu Serif', serif` |
| A system's own look | `system-ui, -apple-system, 'Segoe UI', Roboto, 'Noto Sans', 'Liberation Sans', Arial, sans-serif` |

## Shipping a design with a skill

A team puts its design in its skill's `assets/` folder, so a brand is one folder: colours,
font, corners and logo.

```
quarterly-deck/
├── SKILL.md            # "Write the deck with briefing-deck; render it with --theme assets/theme.json"
└── assets/
    ├── theme.json
    └── logo.png         # the cover's, and a report header's, when the file names none
```

Where the theme comes from, the first one found winning:

1. `--theme` on `render` or `validate`: a preset's name, or a theme file;
2. the file's own: `theme:` (a preset, a theme file next to the Markdown file, or inline keys
   such as `theme: {"preset": "dark", "radius": "0"}`) or `accent:` in a Markdown file's front
   matter, and `"formatting"` in a report's or deck's JSON;
3. the default theme.

A theme's `logo` is relative to the theme file. A front matter's `logo:` wins over it.
