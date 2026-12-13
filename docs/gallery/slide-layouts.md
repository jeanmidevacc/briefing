# Slide layouts

One slide for each of the 18 layouts a deck needs: the cover, the agenda and the dividers,
the content slides, the data slides, a process, a timeline, an open canvas, a blank slide
and the closing. It runs on the `sales` sample. {doc}`../guides/slide-layouts` explains each
layout: what it's for, its code, and how to design it.

```{briefing-template} slide-layouts
:height: 560
```

Press `O` in the preview to see every slide, and the arrow keys to move between them.

## What to change

- **Start from it:** copy the slides you need into your own deck, and delete the rest.
- **The data:** `load()` returns the `sales` sample's order lines. Each slide's numbers come
  from a few lines of `build()`.
- **The words:** in `deck.md`, or in the titles and `bf.Text` blocks of the Python variant.
- **The look:** `THEME`, a theme from one brand colour ({doc}`../guides/theming`), and the
  `FOOTER` and `SOURCE` lines.
